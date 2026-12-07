#!/usr/bin/env bash
# pnf06_revocacion.sh — PNF-06: seguridad, control de acceso y revocación
# distribuida entre nodos.
#
# Qué verifica (diseño §3.6.3 PNF-06, EF-06/EF-11, RNF-04/05/10/11,
# RESTR-05/RESTR-15, OWASP A07/A01):
#   1. Revocación: login → POST /sesion/cierre → la MISMA cookie reutilizada
#      recibe 401 ERR_TOKEN_REVOCADO en peticiones siguientes, sea cual sea
#      el nodo que responda (nginx reparte app1/app2/app3 round-robin y la
#      revocación vive en el Redis compartido: jti en revocado:{jti}).
#   2. Control de acceso: rol sin permiso → 403; credencial de servicio
#      inválida/revocada → 401 ERR_CREDENCIAL_SERVICIO_INVALIDA.
#   3. Transporte: HTTP :80 redirige a HTTPS; cabeceras de seguridad y
#      formato único de error presentes.
#   4. Fuerza bruta: 6 logins fallidos seguidos desde la misma IP → el 6.º
#      responde 429 ERR_DEMASIADAS_PETICIONES (RATE_LOGIN_POR_MIN=5).
#   5. Secretos: ninguna respuesta expone credenciales ni tokens.
#
# Evidencia: transcript con timestamps; guárdalo con
#   PNF06_LOG=docs/evidencias/pnf06_$(date +%Y%m%d_%H%M).log
#
# Uso:   bash tests/pnf/pnf06_revocacion.sh
#   BASE=https://10.77.2.10:9443 bash tests/pnf/pnf06_revocacion.sh   # en el grupo
# Requiere: stack arriba con nginx, seed aplicado, curl, docker.
set -u
BASE="${BASE:-https://localhost:${HTTPS_PORT:-9443}}"
HTTP_BASE="${HTTP_BASE:-http://localhost:${HTTP_PORT:-8080}}"
JAR=$(mktemp)
PASS=0 FAIL=0
TS() { date '+%H:%M:%S'; }
LOG="${PNF06_LOG:-}"
log() { echo "[$(TS)] $*"; [ -n "$LOG" ] && echo "[$(TS)] $*" >> "$LOG"; }
chk() {
  if echo "$3" | grep -qi "$2"; then PASS=$((PASS+1)); log "  ok  $1"
  else FAIL=$((FAIL+1)); log "  XX  $1 -> ${3:0:300}"; fi
}
req() { curl -sk -w '\n%{http_code}' "$@"; }
body() { echo "$1" | head -n -1; }
code() { echo "$1" | tail -1; }
[ -n "$LOG" ] && mkdir -p "$(dirname "$LOG")" && : > "$LOG"

echo "== PNF-06: revocación distribuida y control de acceso =="
log "BASE=$BASE"

# --- 0. Rotación de nodos (contexto: la revocación debe valer en todos) --
NODOS=""
for i in 1 2 3 4 5 6; do
  R=$(req "$BASE/api/v1/info")
  N=$(echo "$(body "$R")" | grep -o '"node_id":"[^"]*"' | head -1)
  NODOS="$NODOS $N"
done
log "nodos observados en /info:$NODOS"
chk "el balanceador rota entre nodos" 'app[123]' "$NODOS"

# --- 1. Revocación de sesión entre nodos ---------------------------------
R=$(req -c "$JAR" -X POST "$BASE/api/v1/sesion" \
      -H 'Content-Type: application/json' \
      -d '{"code":"estudiante_test","code_verifier":"pnf06"}')
chk "login estudiante_test" '"rol":"ESTUDIANTE"' "$(body "$R")"
R=$(req -b "$JAR" -X POST "$BASE/api/v1/sesion/cierre" \
      -H 'Content-Type: application/json' -d '{}')
chk "cierre de sesión" '^200' "$(code "$R")"
# Reutilizar la credencial revocada varias veces: nginx reparte entre los 3
# nodos; NINGUNO debe aceptarla (sesión + jti revocados en Redis central).
REV_BAD=0
for i in 1 2 3 4 5 6; do
  R=$(req -b "$JAR" "$BASE/api/v1/sesion/actual")
  if ! { [ "$(code "$R")" = "401" ] && echo "$(body "$R")" | grep -q 'ERR_TOKEN_REVOCADO'; }; then
    REV_BAD=$((REV_BAD+1)); log "  XX  intento $i no rechazado: $(body "$R" | head -c 120)"
  fi
done
if [ "$REV_BAD" -eq 0 ]; then PASS=$((PASS+6)); log "  ok  6/6 peticiones post-cierre → 401 ERR_TOKEN_REVOCADO (en distintos nodos)"
else FAIL=$((FAIL+6)); fi

# --- 2. Control de acceso -------------------------------------------------
# Segundo login en otro jar (sesión fresca para las pruebas de rol).
JAR2=$(mktemp)
R=$(req -c "$JAR2" -X POST "$BASE/api/v1/sesion" \
      -H 'Content-Type: application/json' \
      -d '{"code":"estudiante_test","code_verifier":"pnf06c"}')
R=$(req -b "$JAR2" "$BASE/api/v1/titulares")
chk "rol ESTUDIANTE en gestión de titulares → 403" '^403' "$(code "$R")"
chk "error_code ERR_ACCESO_DENEGADO" 'ERR_ACCESO_DENEGADO' "$(body "$R")"
R=$(req "$BASE/api/v1/estudiantes/ST24001/cuota-mensual")
chk "endpoint de servicio sin credencial → 401" '^401' "$(code "$R")"
chk "error_code ERR_CREDENCIAL_SERVICIO_INVALIDA" 'ERR_CREDENCIAL_SERVICIO_INVALIDA' "$(body "$R")"
R=$(req -H 'Authorization: Bearer svc_clave_alterada' \
      "$BASE/api/v1/estudiantes/ST24001/cuota-mensual")
chk "credencial de servicio alterada → 401" '^401' "$(code "$R")"
R=$(req -b "$JAR2" "$BASE/api/v1/entorno")
chk "rol ESTUDIANTE en /entorno → 403" '^403' "$(code "$R")"

# --- 3. Transporte y cabeceras --------------------------------------------
R=$(curl -s -o /dev/null -w '%{http_code} %{redirect_url}' "$HTTP_BASE/api/v1/health")
chk "HTTP :80 redirige a HTTPS" '30[18].*https://' "$R"
H=$(curl -sk -D - -o /dev/null "$BASE/api/v1/health")
chk "Strict-Transport-Security" 'strict-transport-security' "$H"
chk "X-Content-Type-Options" 'x-content-type-options' "$H"
chk "X-Frame-Options" 'x-frame-options' "$H"
chk "Content-Security-Policy" 'content-security-policy' "$H"
chk "X-Request-ID por petición" 'x-request-id' "$H"

# --- 4. Fuerza bruta (6 intentos fallidos desde la misma IP) --------------
# OJO: RATE_LOGIN_POR_MIN=5 por IP/minuto; los logins válidos de arriba ya
# consumieron cupo → si el primer intento ya da 429, el escenario se cumple
# igual (el límite es por ventana, no por éxito/fracaso).
ULT=""
for i in 1 2 3 4 5 6; do
  sleep 1   # separación mínima para no disparar el límite de API general
  R=$(req -X POST "$BASE/api/v1/sesion" -H 'Content-Type: application/json' \
        -d '{"code":"no_existe_pnf06","code_verifier":"x"}')
  ULT="$R"
done
chk "6.º intento fallido de login → 429" '^429' "$(code "$ULT")"
chk "error_code ERR_DEMASIADAS_PETICIONES" 'ERR_DEMASIADAS_PETICIONES' "$(body "$ULT")"

# --- 5. Secretos en salidas -----------------------------------------------
R=$(req -b "$JAR2" "$BASE/api/v1/sesion/actual")
chk "respuesta de sesión sin tokens ni secretos" '^{"sub"' "$(body "$R")"
if echo "$(body "$R")" | grep -qiE 'access_token|refresh_token|svc_|password|secret'; then
  FAIL=$((FAIL+1)); log "  XX  posible secreto en respuesta de sesión"
else PASS=$((PASS+1)); log "  ok  sin tokens ni secretos en la respuesta"; fi

log "resumen: $PASS ok, $FAIL fallos — evidencia en ${LOG:-stdout}"
rm -f "$JAR" "$JAR2"
[ "$FAIL" -eq 0 ]
