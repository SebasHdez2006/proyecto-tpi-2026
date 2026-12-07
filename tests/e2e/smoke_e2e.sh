#!/usr/bin/env bash
# smoke_e2e.sh — Prueba de humo E2E del backend Etapa 2 contra el stack real.
#
# Qué hace: recorre los flujos críticos del sistema contra la API en vivo
# (docker-compose.dev.yml): salud/infra, sesión OIDC-STUB y RBAC, CRUD de
# titulares, contacto propio, citas con cupo, fotos, carnés, cartas de
# egresado, APIs de servicio (Bearer), bitácora y cierre de sesión.
#
# Por qué existe: es la verificación rápida post-`ops up --dev` — si este
# script pasa en verde, el pipeline seed -> API -> Redis -> Postgres ->
# integraciones STUB está sano de punta a punta.
#
# Requisitos:
#   - Stack levantado: python scripts/ops.py up --dev  (o docker compose)
#   - Seed aplicado (titulares/cuentas/fotos del seed_data_v2)
#   - Credenciales: database/secrets/service_credentials.local.txt (gitignored)
#   - bash + curl + python3 (+ Pillow para generar la foto de prueba)
#
# Uso:  bash tests/e2e/smoke_e2e.sh
#       BASE=http://localhost:8002/api/v1 bash tests/e2e/smoke_e2e.sh  # otro nodo
#
# Cada aserción imprime "  ok <desc>" o "  XX <desc> -> <salida>"; al final
# resume PASS/FAIL y sale con código != 0 si hubo fallos (sirve para CI).
set -u
BASE="${BASE:-http://localhost:8001/api/v1}"
# JAR_*: cookie jars de curl, uno por sesión (admin/estudiante/encargado).
# mktemp los crea fuera del repo y se borran al final.
JAR_ADMIN=$(mktemp) JAR_EST=$(mktemp) JAR_ENC=$(mktemp)
PASS=0 FAIL=0
# IDT/IDD/IDF: identificadores únicos por corrida para no chocar con datos
# previos del seed (el smoke es reejecutable).
IDT="SMK$(date +%s | tail -c 6)"; IDD="${IDT}D"; IDF="${IDT}F"
# chk <desc> <regex_esperado> <salida_actual>: grep -q sobre la salida;
# PASS/FAIL contadores globales.
chk() { # chk <desc> <expected_substr> <actual>
  if echo "$3" | grep -q "$2"; then PASS=$((PASS+1)); echo "  ok  $1"
  else FAIL=$((FAIL+1)); echo "  XX  $1 -> $3"; fi
}
# La pausa mantiene el smoke por debajo de RATE_API_POR_SEG (30/s por IP).
req() { sleep 0.05; curl -s -w '\n%{http_code}' "$@"; }
# body() = todo menos la última línea (el http_code que añade -w).
body() { echo "$1" | head -n -1; }
code() { echo "$1" | tail -1; }

echo "== INT-15/infra =="
# Endpoints públicos de infraestructura: salud funcional, health con checks
# de dependencias (redis/database) e identidad del nodo (para probar la
# rotación del balanceador nginx app1/app2/app3).
R=$(req $BASE/salud);            chk "GET /salud" '"estado":"OK"' "$(body "$R")"
R=$(req $BASE/health);           chk "GET /health" '"status":"ok"' "$(body "$R")"
R=$(req $BASE/info);             chk "GET /info node_id" 'app1' "$(body "$R")"

echo "== INT-09 sesión =="
# Login STUB: POST /sesion con {"code":"<sub>","code_verifier":"v"} crea la
# sesión BFF (cookies en $JAR_EST). Se valida: login ok (201 + rol),
# /sesion/actual devuelve ESTUDIANTE, /mi-expediente trae ST24001,
# sin cookie -> 401, sub inexistente -> 403 ERR_ACCESO_DENEGADO.
R=$(req -X POST $BASE/sesion -H 'Content-Type: application/json' \
      -d '{"code":"estudiante_test","code_verifier":"v"}' -c "$JAR_EST")
chk "POST /sesion estudiante" '"rol"' "$(body "$R")"; chk "  http 201" '^201$' "$(code "$R")"
R=$(req -b "$JAR_EST" $BASE/sesion/actual)
chk "GET /sesion/actual" '"rol":"ESTUDIANTE"' "$(body "$R")"
R=$(req -b "$JAR_EST" $BASE/mi-expediente)
chk "GET /mi-expediente" 'ST24001' "$(body "$R")"
R=$(req $BASE/sesion/actual)
chk "  sin auth -> 401" 'ERR_NO_AUTENTICADO' "$(body "$R")"; chk "  http 401" '^401$' "$(code "$R")"
R=$(req -X POST $BASE/sesion -H 'Content-Type: application/json' \
      -d '{"code":"no_existe","code_verifier":"v"}')
chk "  login sub inexistente -> 403" 'ERR_ACCESO_DENEGADO' "$(body "$R")"

echo "== INT-10 RBAC titulares =="
# RBAC: estudiante no puede listar titulares (403); admin sí. Luego CRUD:
# alta de titular con identificador único (POST -> contiene IDT), duplicado
# -> 409 ERR_IDENTIFICADOR_DUPLICADO, facultad inexistente -> 422
# ERR_ADSCRIPCION_INVALIDA (catálogo FAC/escuela/carrera), y catálogo público
# de adscripciones.
R=$(req -b "$JAR_EST" "$BASE/titulares?tamano=5"); chk "  estudiante /titulares -> 403" 'ERR_ACCESO_DENEGADO' "$(body "$R")"
R=$(req -X POST $BASE/sesion -H 'Content-Type: application/json' \
      -d '{"code":"admin_test","code_verifier":"v"}' -c "$JAR_ADMIN")
chk "POST /sesion admin" '"rol"' "$(body "$R")"
R=$(req -b "$JAR_ADMIN" "$BASE/titulares?q=Estudiante&tamano=3")
chk "GET /titulares (admin)" '"total"' "$(body "$R")"
R=$(req -b "$JAR_ADMIN" -X POST $BASE/titulares -H 'Content-Type: application/json' -d "{\"identificador\":\"$IDT\",\"tipo\":\"ESTUDIANTE\",\"nombre_completo\":\"Prueba Humo Uno\",\"facultad_codigo\":\"FIA\",\"escuela_codigo\":\"ESFIA\",\"tipo_carta\":\"NUEVO_INGRESO\",\"carta_referencia\":\"SMOKE\"}")
chk "POST /titulares crea" "$IDT" "$(body "$R")"
# Extrae el id numérico del titular recién creado para las pruebas de carta.
TID=$(echo "$R" | head -n -1 | python -c "import sys,json;print(json.load(sys.stdin)['id'])" 2>/dev/null)
R=$(req -b "$JAR_ADMIN" -X POST $BASE/titulares -H 'Content-Type: application/json' -d "{\"identificador\":\"$IDT\",\"tipo\":\"ESTUDIANTE\",\"nombre_completo\":\"Duplicado\",\"facultad_codigo\":\"FIA\",\"escuela_codigo\":\"ESFIA\",\"tipo_carta\":\"NUEVO_INGRESO\",\"carta_referencia\":\"X\"}")
chk "  duplicado -> 409" 'ERR_IDENTIFICADOR_DUPLICADO' "$(body "$R")"
R=$(req -b "$JAR_ADMIN" -X POST $BASE/titulares -H 'Content-Type: application/json' -d "{\"identificador\":\"$IDD\",\"tipo\":\"ESTUDIANTE\",\"nombre_completo\":\"Adscripcion Mala\",\"facultad_codigo\":\"XXX\",\"escuela_codigo\":\"ESFIA\",\"tipo_carta\":\"NUEVO_INGRESO\",\"carta_referencia\":\"X\"}")
chk "  facultad inválida -> 422" 'ERR_ADSCRIPCION_INVALIDA' "$(body "$R")"
R=$(req -b "$JAR_ADMIN" $BASE/catalogos/adscripciones); chk "GET /catalogos/adscripciones" 'facultad\|FIA\|items' "$(body "$R")"

echo "== INT-14 contacto propio =="
# INT-14: el titular edita solo sus datos de contacto (PATCH /mi-expediente/
# contacto). Se valida que persiste el teléfono y que un PATCH sobre un
# titular ajeno/inexistente no pasa (404/403 — nunca 200).
R=$(req -b "$JAR_EST" -X PATCH $BASE/mi-expediente/contacto -H 'Content-Type: application/json' \
      -d '{"telefono":"+503 7000-0000"}')
chk "PATCH /mi-expediente/contacto" '+503 7000-0000' "$(body "$R")"
R=$(req -b "$JAR_EST" -X PATCH "$BASE/titulares/999999" -H 'Content-Type: application/json' \
      -d '{"telefono":"x"}')
chk "  titular ajeno/inexistente -> 404/403" 'ERR_' "$(body "$R")"

echo "== INT-16 citas =="
# INT-16/RN-15: listar franjas, reservar una con cupo (POST -> comprobante
# CIT-*), segunda reserva del mismo titular -> 409 ERR_CITA_DUPLICADA, y
# cancelación (DELETE -> estado CANCELADA). Si no hay franjas con cupo se
# omite con un aviso (el seed puede estar agotado en corridas repetidas).
R=$(req -b "$JAR_EST" "$BASE/citas/franjas?tamano=5"); chk "GET /citas/franjas" '"items"' "$(body "$R")"
# FRANJA = primer id con disponibles>0 (si existe).
FRANJA=$(echo "$R" | head -n -1 | python -c "
import sys,json
d=json.load(sys.stdin)
print(next((f['id'] for f in d['items'] if f['disponibles']>0),''))" 2>/dev/null)
if [ -n "$FRANJA" ]; then
  R=$(req -b "$JAR_EST" -X POST $BASE/citas -H 'Content-Type: application/json' -d "{\"franja_id\":$FRANJA}")
  chk "POST /citas reserva" 'CIT-' "$(body "$R")"
  CITA=$(echo "$R" | head -n -1 | python -c "import sys,json;print(json.load(sys.stdin)['id'])" 2>/dev/null)
  R=$(req -b "$JAR_EST" -X POST $BASE/citas -H 'Content-Type: application/json' -d "{\"franja_id\":$FRANJA}")
  chk "  segunda cita -> 409" 'ERR_CITA_DUPLICADA' "$(body "$R")"
  R=$(req -b "$JAR_EST" -X DELETE "$BASE/citas/$CITA"); chk "DELETE /citas cancela" 'CANCELADA' "$(body "$R")"
else echo "  --  sin franjas con cupo"; fi

echo "== INT-11 fotos =="
# INT-11: genera una foto JPEG de prueba con Pillow, la sube como
# estudiante_test (POST -> CARGADA), la descarga (GET contenido -> image/jpeg),
# prueba confirmación sin "presente" -> 422 ERR_PRESENCIA_REQUERIDA (RN-14:
# el personal debe declarar que el titular está presente) y luego con
# presente:true -> CONFIRMADA. La foto queda disponible para la prueba de
# carné de abajo.
python - <<'PY'
from PIL import Image
Image.new('RGB',(80,100),(200,30,30)).save('tests/e2e/.foto_smoke.jpg','JPEG')
PY
R=$(req -b "$JAR_EST" -X POST "$BASE/titulares/1/fotografias" -F "file=@tests/e2e/.foto_smoke.jpg;type=image/jpeg")
chk "POST foto (estudiante)" '"estado":"CARGADA"' "$(body "$R")"
FID=$(echo "$R" | head -n -1 | python -c "import sys,json;print(json.load(sys.stdin)['id'])" 2>/dev/null)
R=$(req -b "$JAR_EST" "$BASE/fotografias/$FID/contenido" -o /dev/null -w '%{http_code} %{content_type}')
chk "GET foto/contenido" 'image/jpeg' "$R"
R=$(req -b "$JAR_ADMIN" -X POST "$BASE/fotografias/$FID/confirmacion" -H 'Content-Type: application/json' -d '{"presente":false}')
chk "  confirmación sin presente -> 422" 'ERR_PRESENCIA_REQUERIDA' "$(body "$R")"
R=$(req -b "$JAR_ADMIN" -X POST "$BASE/fotografias/$FID/confirmacion" -H 'Content-Type: application/json' -d '{"presente":true}')
chk "POST confirmación (admin)" '"estado":"CONFIRMADA"' "$(body "$R")"
echo "== INT-12 carnés =="
# INT-12/RN-16/RN-22: emisión de carné para titular 1 (estudiante_test) con
# la foto recién confirmada. Si ya tenía carné vigente, reintenta como
# RENOVACION. Se valida: código formato XX99999, GET por código, imprimible
# (con foto_url), verificación autenticada del QR (RN-21: usuario o
# servicio BIBLIOTECA), carné del titular,
# re-emisión -> 409 ERR_CARNE_YA_EMITIDO y borrado de foto vinculada -> 409
# ERR_FOTO_VINCULADA.
# titular 1 (estudiante_test) tiene foto confirmada recién; necesita solvencia stub
if [ -n "$FID" ]; then
  R=$(req -b "$JAR_ADMIN" -X POST $BASE/carnes -H 'Content-Type: application/json' \
      -d "{\"titular_id\":1,\"fotografia_id\":$FID,\"tipo_tramite\":\"EMISION\"}")
  if echo "$R" | grep -q 'ERR_CARNE_YA_EMITIDO'; then
    R=$(req -b "$JAR_ADMIN" -X POST $BASE/carnes -H 'Content-Type: application/json' \
        -d "{\"titular_id\":1,\"fotografia_id\":$FID,\"tipo_tramite\":\"RENOVACION\"}")
    chk "POST /carnes renovación" '"codigo":"[A-Z][A-Z][0-9][0-9][0-9][0-9][0-9]"' "$(body "$R")"
  else
    chk "POST /carnes emisión" '"codigo":"[A-Z][A-Z][0-9][0-9][0-9][0-9][0-9]"' "$(body "$R")"
  fi
else
  R='{}'; chk "POST /carnes emisión (sin foto)" 'ERR_' "$(body "$R")"
fi
CARNE=$(echo "$R" | head -n -1 | python -c "import sys,json;print(json.load(sys.stdin).get('codigo',''))" 2>/dev/null)
if [ -n "$CARNE" ]; then
  R=$(req -b "$JAR_ADMIN" "$BASE/carnes/$CARNE"); chk "GET /carnes/{codigo}" "$CARNE" "$(body "$R")"
  R=$(req -b "$JAR_ADMIN" "$BASE/carnes/$CARNE/imprimible"); chk "GET /imprimible" 'foto_url' "$(body "$R")"
  R=$(req "$BASE/carnes/$CARNE/verificacion"); chk "  verificacion sin auth -> 401" 'ERR_NO_AUTENTICADO' "$(body "$R")"
  R=$(req -b "$JAR_ADMIN" "$BASE/carnes/$CARNE/verificacion"); chk "GET /verificacion" '"vigente":true' "$(body "$R")"
  R=$(req -b "$JAR_EST" "$BASE/titulares/1/carne"); chk "GET /titulares/1/carne" "$CARNE" "$(body "$R")"
  R=$(req -b "$JAR_ADMIN" -X POST $BASE/carnes -H 'Content-Type: application/json' -d "{\"titular_id\":1,\"fotografia_id\":$FID,\"tipo_tramite\":\"EMISION\"}")
  chk "  re-emisión -> 409" 'ERR_CARNE_YA_EMITIDO' "$(body "$R")"
  R=$(req -b "$JAR_EST" -X DELETE "$BASE/fotografias/$FID")
  chk "  borrar foto vinculada -> 409" 'ERR_FOTO_VINCULADA' "$(body "$R")"
fi

echo "== INT-13 carta egresado =="
# INT-13/EF-13: carta de egresado requiere calidad EGRESADO + CUM>=7.0 +
# carrera finalizada. El titular recién creado (SMOKE*) no tiene datos
# académicos: se le inserta EGRESADO/8.5 directo en Postgres vía docker exec
# (los 78 egresados del seed ya tienen carta emitida, por eso el fixture).
if [ -n "$TID" ]; then
  docker compose -f deploy/docker-compose.yml exec -T postgres psql -U tpi115 -d tpi115 -q -c     "INSERT INTO datos_academicos (titular_id, calidad, cum, carrera_finalizada, cuota_mensual) VALUES ($TID,'EGRESADO',8.5,true,0) ON CONFLICT (titular_id) DO UPDATE SET calidad='EGRESADO', cum=8.5, carrera_finalizada=true" >/dev/null
  R=$(req -b "$JAR_ADMIN" -X POST $BASE/cartas-egresado -H 'Content-Type: application/json' -d "{\"titular_id\":$TID}")
  chk "POST carta (EG 8.5)" 'CE-' "$(body "$R")"
else
  R='{}'; chk "POST carta (sin titular)" 'ERR_' "$(body "$R")"
fi
CARTA=$(echo "$R" | head -n -1 | python -c "import sys,json;print(json.load(sys.stdin).get('numero',''))" 2>/dev/null)
if [ -n "$CARTA" ]; then
  R=$(req -b "$JAR_ADMIN" "$BASE/cartas-egresado/$CARTA"); chk "GET carta" "$CARTA" "$(body "$R")"
  R=$(req -b "$JAR_ADMIN" "$BASE/cartas-egresado/$CARTA/documento"); chk "GET /documento html" 'Carta de egresado' "$(body "$R")"
fi
# Casos negativos de elegibilidad: EG24069 (CUM 6.9 <7.0) ->
# 422 ERR_REQUISITOS_CARTA_NO_CUMPLIDOS. El id depende del orden del seed,
# así que se resuelve por identificador (el titular_id=6 fijo quedó obsoleto
# cuando el seed sumó OIDCEST01). Repetir la emisión del mismo titular ->
# ERR_ (duplicada o requisitos).
TID_EG=$(docker compose -f deploy/docker-compose.yml exec -T postgres psql -U tpi115 -d tpi115 -t -A \
         -c "SELECT id FROM titulares WHERE identificador='EG24069'" 2>/dev/null | tr -d '[:space:]')
R=$(req -b "$JAR_ADMIN" -X POST $BASE/cartas-egresado -H 'Content-Type: application/json' -d "{\"titular_id\":$TID_EG}")
chk "  CUM 6.9 -> 422" 'ERR_REQUISITOS_CARTA_NO_CUMPLIDOS' "$(body "$R")"
R=$(req -b "$JAR_ADMIN" -X POST $BASE/cartas-egresado -H 'Content-Type: application/json' -d "{\"titular_id\":$TID}")
chk "  duplicada -> ERR_" 'ERR_' "$(body "$R")"

echo "== INT-03/05/08 ofrecidas (Bearer servicio) =="
# APIs ofrecidas a otros sistemas (INT-03 cuota, INT-05 datos académicos,
# INT-08 vigencia de carné): autenticación por API key Bearer de
# clientes_servicio (RN-21), NO por sesión de usuario. La key se lee del
# archivo gitignored database/secrets/service_credentials.local.txt —
# nunca hardcodear credenciales en el repo (AGENTS.md).
SVC_FILE="$(dirname "$0")/../../database/secrets/service_credentials.local.txt"
svc_key() { grep "^$1=" "$SVC_FILE" | cut -d= -f2 | tr -d '[:space:]'; }
KEY_COLECT=$(svc_key colecturia_test); KEY_PROCESO=$(svc_key proceso_grado_test); KEY_BIBLIO=$(svc_key biblioteca_test)
if [ -z "$KEY_COLECT" ] || [ -z "$KEY_PROCESO" ] || [ -z "$KEY_BIBLIO" ]; then echo "  XX  sin service_credentials.local.txt"; FAIL=$((FAIL+1)); else
# RN-21: cada endpoint ofrecido exige la credencial de SU servicio —
# cuota→colecturía, datos académicos→proceso de grado, vigencia→biblioteca.
R=$(req -H "Authorization: Bearer $KEY_COLECT" "$BASE/estudiantes/ST24001/cuota-mensual"); chk "cuota-mensual" 'cuota_mensual' "$(body "$R")"
R=$(req -H "Authorization: Bearer $KEY_PROCESO" "$BASE/estudiantes/EG24070/datos-academicos"); chk "datos-academicos" '"calidad":"EGRESADO"' "$(body "$R")"
[ -n "$CARNE" ] && { R=$(req -H "Authorization: Bearer $KEY_BIBLIO" "$BASE/carnes/$CARNE/vigencia"); chk "carnes/vigencia" '"estado":"EMITIDO"' "$(body "$R")"; }
R=$(req "$BASE/estudiantes/ST24001/cuota-mensual"); chk "  sin credencial -> 401" 'ERR_' "$(body "$R")"
R=$(req -H "Authorization: Bearer svc_mala" "$BASE/estudiantes/ST24001/cuota-mensual")
chk "  credencial mala -> 401" 'ERR_CREDENCIAL_SERVICIO_INVALIDA' "$(body "$R")"
fi

echo "== INT-17 bitácora + admin =="
# INT-17/RF-13: bitácora de auditoría solo para ADMINISTRADOR (estudiante ->
# 403) y /entorno (info del nodo, modo auth, integraciones) igual.
R=$(req -b "$JAR_ADMIN" "$BASE/bitacora?tamano=5"); chk "GET /bitacora" '"total"' "$(body "$R")"
R=$(req -b "$JAR_EST" "$BASE/bitacora"); chk "  estudiante /bitacora -> 403" 'ERR_ACCESO_DENEGADO' "$(body "$R")"
R=$(req -b "$JAR_ADMIN" "$BASE/entorno"); chk "GET /entorno" 'app_env_mode' "$(body "$R")"
R=$(req -b "$JAR_EST" "$BASE/entorno"); chk "  estudiante /entorno -> 403" 'ERR_ACCESO_DENEGADO' "$(body "$R")"

echo "== cierre de sesión =="
# Logout BFF: POST /sesion/cierre borra la sesión del store (Redis) y las
# cookies; el token queda revocado -> /sesion/actual posterior da 401
# (ERR_TOKEN_REVOCADO o ERR_NO_AUTENTICADO según el camino).
R=$(req -b "$JAR_EST" -X POST $BASE/sesion/cierre); chk "POST /sesion/cierre 200" '^200$' "$(code "$R")"
R=$(req -b "$JAR_EST" $BASE/sesion/actual); chk "  token revocado -> 401" 'ERR_TOKEN_REVOCADO\|ERR_NO_AUTENTICADO' "$(body "$R")"

echo; echo "RESULTADO: $PASS ok, $FAIL fallos"
rm -f "$JAR_ADMIN" "$JAR_EST" "$JAR_ENC"
[ $FAIL -eq 0 ]
