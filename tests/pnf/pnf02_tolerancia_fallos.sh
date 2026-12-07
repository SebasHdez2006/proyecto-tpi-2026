#!/usr/bin/env bash
# pnf02_tolerancia_fallos.sh — PNF-02 opción (b): tolerancia a fallos de la
# base de datos y sesión compartida en el almacén central (Redis).
#
# Qué verifica (diseño §3.6.3 PNF-02, EF-03/EF-11, RNF-01/RNF-05, RESTR-05):
#   1. Con una sesión activa, la API responde 200 en /sesion/actual.
#   2. `docker stop postgres` (caída forzada, no apagado controlado):
#      las operaciones que requieren BD responden
#      503 ERR_BD_NO_DISPONIBLE en formato único de error, y NINGUNA
#      escritura queda confirmada a medias.
#   3. `docker start postgres`: la sesión SIGUE VIVA (vivía en Redis,
#      compartido por los 3 nodos — sin sticky sessions) y la API se
#      recupera en segundos; /health vuelve a 200.
#
# Evidencia: cada paso imprime timestamp + resultado; el transcript se
# guarda con `PNF02_LOG=docs/evidencias/pnf02_$(date +%Y%m%d_%H%M).log`.
#
# Uso:   bash tests/pnf/pnf02_tolerancia_fallos.sh
#   BASE=https://localhost:9443 bash tests/pnf/pnf02_tolerancia_fallos.sh
# Requiere: stack arriba (`ops up`), seed aplicado, curl, docker.
set -u
BASE="${BASE:-https://localhost:${HTTPS_PORT:-9443}}"
COMPOSE="docker compose -f deploy/docker-compose.yml"
JAR=$(mktemp)
PASS=0 FAIL=0
TS() { date '+%H:%M:%S'; }
LOG="${PNF02_LOG:-}"
log() { echo "[$(TS)] $*"; [ -n "$LOG" ] && echo "[$(TS)] $*" >> "$LOG"; }
chk() { # chk <desc> <esperado_substr> <actual>
  if echo "$3" | grep -qiE "$2"; then PASS=$((PASS+1)); log "  ok  $1"
  else FAIL=$((FAIL+1)); log "  XX  $1 -> ${3:0:300}"; fi
}
req() { curl -sk -w '\n%{http_code}' "$@"; }
body() { echo "$1" | head -n -1; }
code() { echo "$1" | tail -1; }
[ -n "$LOG" ] && mkdir -p "$(dirname "$LOG")" && : > "$LOG"

echo "== PNF-02 (b): caída de PostgreSQL =="
log "BASE=$BASE compose=$COMPOSE"

# --- 1. Sesión activa y API sana -----------------------------------------
R=$(req -c "$JAR" -X POST "$BASE/api/v1/sesion" \
      -H 'Content-Type: application/json' \
      -d '{"code":"estudiante_test","code_verifier":"pnf02"}')
chk "login estudiante_test" '"rol":"ESTUDIANTE"' "$(body "$R")"
R=$(req -b "$JAR" "$BASE/api/v1/sesion/actual")
chk "sesión vigente antes de la caída" '"rol":"ESTUDIANTE"' "$(body "$R")"

# --- 2. Caída forzada de PostgreSQL ---------------------------------------
log "deteniendo postgres ($(TS))"
$COMPOSE stop postgres >/dev/null 2>&1
sleep 3
R=$(req -b "$JAR" "$BASE/api/v1/sesion/actual")
chk "GET sesión con BD caída → 503" '^503' "$(code "$R")"
chk "error_code ERR_BD_NO_DISPONIBLE" 'ERR_BD_NO_DISPONIBLE' "$(body "$R")"
R=$(req -b "$JAR" "$BASE/api/v1/titulares/1")
chk "GET titular con BD caída → 503" '^503' "$(code "$R")"
chk "mismo formato único de error" 'ERR_BD_NO_DISPONIBLE' "$(body "$R")"
# Escritura que NO debe confirmarse a medias:
R=$(req -b "$JAR" -X PATCH "$BASE/api/v1/mi-expediente/contacto" \
      -H 'Content-Type: application/json' -d '{"telefono":"9999-0000"}')
chk "PATCH contacto con BD caída → 503/500" '^(503|500)' "$(code "$R")"
log "postgres detenido ($(TS)) — la sesión sigue en Redis, la API falla cerrada"

# --- 3. Recuperación ------------------------------------------------------
log "levantando postgres ($(TS))"
$COMPOSE start postgres >/dev/null 2>&1
# Espera a que /health responda de nuevo (pool_pre_ping reconecta solo).
OK=""; for i in $(seq 1 60); do
  sleep 2
  R=$(req "$BASE/api/v1/health")
  if [ "$(code "$R")" = "200" ]; then OK=1; break; fi
done
chk "API recuperada (≤120 s)" '^200' "$(code "$R")"
R=$(req -b "$JAR" "$BASE/api/v1/sesion/actual")
chk "la MISMA sesión sigue viva tras la caída" '"rol":"ESTUDIANTE"' "$(body "$R")"
R=$(req -b "$JAR" "$BASE/api/v1/mi-expediente")
chk "expediente legible tras recuperación" '"identificador":"ST24001"' "$(body "$R")"
# La escritura fallida NO quedó confirmada:
R=$(req -b "$JAR" "$BASE/api/v1/mi-expediente")
if echo "$(body "$R")" | grep -q "9999-0000"; then
  FAIL=$((FAIL+1)); log "  XX  teléfono quedó modificado por la escritura caída"
else PASS=$((PASS+1)); log "  ok  teléfono NO quedó modificado por la escritura caída"; fi

log "resumen: $PASS ok, $FAIL fallos — evidencia en ${LOG:-stdout}"
rm -f "$JAR"
[ "$FAIL" -eq 0 ]
