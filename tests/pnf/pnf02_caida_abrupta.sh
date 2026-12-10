#!/usr/bin/env bash
# PNF-02: validacion complementaria con caida abrupta.
set -u

BASE="${BASE:-https://localhost:9443}"
COMPOSE="docker compose -f deploy/docker-compose.yml"
LOG="${PNF02_LOG:-docs/evidencias/pnf02-intento-02.log}"
JAR=$(mktemp)
PASS=0
FAIL=0
DETENIDO=0

mkdir -p "$(dirname "$LOG")"
: > "$LOG"

TS() { date '+%H:%M:%S'; }

log() {
  echo "[$(TS)] $*" | tee -a "$LOG"
}

chk() {
  if echo "$3" | grep -qiE "$2"; then
    PASS=$((PASS+1))
    log "  ok  $1"
  else
    FAIL=$((FAIL+1))
    log "  XX  $1"
  fi
}

req() {
  curl -sk --max-time 30 -w '\n%{http_code}' "$@"
}

body() { echo "$1" | head -n -1; }
code() { echo "$1" | tail -1; }

cleanup() {
  if [ "$DETENIDO" -eq 1 ]; then
    log "Recuperacion de emergencia de PostgreSQL"
    $COMPOSE start postgres
  fi
  rm -f "$JAR"
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

verificar_error() {
  local nombre="$1"
  local respuesta="$2"

  log "$nombre - HTTP $(code "$respuesta")"
  log "Respuesta: $(body "$respuesta")"

  chk "$nombre responde 503" '^503$' "$(code "$respuesta")"
  chk "$nombre codigo de error correcto" \
      'ERR_BD_NO_DISPONIBLE' "$(body "$respuesta")"

  if echo "$(body "$respuesta")" |
      grep -qiE 'Traceback|sqlalchemy\.exc|psycopg\.|File ".*\.py"|OperationalError|postgresql://|postgresql\+psycopg://'; then
    FAIL=$((FAIL+1))
    log "  XX  Posible exposicion de trazas internas"
  else
    PASS=$((PASS+1))
    log "  ok  Sin patrones de trazas internas detectados"
  fi
}

log "== PNF-02: caida abrupta de PostgreSQL =="

# 1. Precondiciones
R=$(req -c "$JAR" -X POST "$BASE/api/v1/sesion" \
    -H 'Content-Type: application/json' \
    -d '{"code":"estudiante_test","code_verifier":"pnf02"}')

chk "Login HTTP 201" '^201$' "$(code "$R")"
chk "Login estudiante" '"rol":"ESTUDIANTE"' "$(body "$R")"

R=$(req -b "$JAR" "$BASE/api/v1/sesion/actual")
chk "Sesion inicial HTTP 200" '^200$' "$(code "$R")"
chk "Sesion inicial vigente" '"rol":"ESTUDIANTE"' "$(body "$R")"

R=$(req -b "$JAR" "$BASE/api/v1/mi-expediente")
chk "Expediente inicial HTTP 200" '^200$' "$(code "$R")"
chk "Titular esperado" '"identificador":"ST24001"' "$(body "$R")"

TELEFONO_ANTES=$(body "$R" | grep -oE '"telefono"[[:space:]]*:[[:space:]]*("[^"]*"|null)' | head -n 1)

if [ -z "$TELEFONO_ANTES" ]; then
  log "No se pudo identificar el telefono inicial. Abortando."
  exit 1
fi

if echo "$TELEFONO_ANTES" | grep -q '9999-0000'; then
  log "El telefono inicial coincide con el valor de prueba. Abortando."
  exit 1
fi

if [ "$FAIL" -ne 0 ]; then
  log "Precondiciones incumplidas. Abortando."
  exit 1
fi

# 2. Caida abrupta
log "Terminando PostgreSQL mediante SIGKILL"
DETENIDO=1

if ! $COMPOSE kill -s SIGKILL postgres; then
  log "No se pudo detener PostgreSQL"
  exit 1
fi

sleep 3

ESTADO=$(docker inspect deploy-postgres-1 \
    --format '{{.State.Running}}')

chk "PostgreSQL detenido" '^false$' "$ESTADO"

if [ "$ESTADO" != "false" ]; then
  log "No se confirma la caida. Abortando."
  exit 1
fi

R=$(req -b "$JAR" "$BASE/api/v1/sesion/actual")
verificar_error "GET sesion" "$R"

R=$(req -b "$JAR" "$BASE/api/v1/titulares/1")
verificar_error "GET titular" "$R"

R=$(req -b "$JAR" -X PATCH \
    "$BASE/api/v1/mi-expediente/contacto" \
    -H 'Content-Type: application/json' \
    -d '{"telefono":"9999-0000"}')

verificar_error "PATCH contacto" "$R"

# 3. Recuperacion
log "Restableciendo PostgreSQL"
INICIO=$(date +%s)

if ! $COMPOSE start postgres; then
  log "Error al iniciar PostgreSQL"
  exit 1
fi

DETENIDO=0
RECUPERADO=0

while [ "$(($(date +%s)-INICIO))" -lt 300 ]; do
  sleep 2
  R=$(req "$BASE/api/v1/health")
  if [ "$(code "$R")" = "200" ]; then
    RECUPERADO=1
    break
  fi
done

TIEMPO=$(($(date +%s)-INICIO))
log "Tiempo de recuperacion observado: ${TIEMPO} segundos"

if [ "$RECUPERADO" -eq 1 ] && [ "$TIEMPO" -le 300 ]; then
  PASS=$((PASS+1))
  log "  ok  API recuperada en <=300 segundos"
else
  FAIL=$((FAIL+1))
  log "  XX  Recuperacion fuera del umbral"
fi

R=$(req -b "$JAR" "$BASE/api/v1/sesion/actual")
chk "Sesion recuperada HTTP 200" '^200$' "$(code "$R")"
chk "Misma sesion vigente" '"rol":"ESTUDIANTE"' "$(body "$R")"

R=$(req -b "$JAR" "$BASE/api/v1/mi-expediente")
chk "Expediente recuperado HTTP 200" '^200$' "$(code "$R")"
chk "Expediente del mismo titular" \
    '"identificador":"ST24001"' "$(body "$R")"

TELEFONO_DESPUES=$(body "$R" | grep -oE '"telefono"[[:space:]]*:[[:space:]]*("[^"]*"|null)' | head -n 1)

if [ "$TELEFONO_ANTES" = "$TELEFONO_DESPUES" ]; then
  PASS=$((PASS+1))
  log "  ok  Telefono intacto: escritura no persistida"
else
  FAIL=$((FAIL+1))
  log "  XX  El telefono cambio o no pudo verificarse"
fi

log "Resumen: $PASS ok, $FAIL fallos"
log "Evidencia: $LOG"

[ "$FAIL" -eq 0 ]
