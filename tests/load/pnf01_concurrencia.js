// pnf01_concurrencia.js — PNF-01: concurrencia y rendimiento (RNF-03, RN-15).
//
// Umbral acordado (ACUERDOS ETAPA 2 §11): 30 VUs × 5 min sobre 3 nodos,
// ≥ 95 % de lecturas ≤ 2 s y 0 % de pérdida de escrituras confirmadas.
//
// Dos escenarios:
//   A) carrera_cupo — los VUs disputan el ÚLTIMO cupo de una franja (RN-15).
//      Exactamente `cupo_restante` respuestas 201; el resto 409 ERR_SIN_CUPO.
//      Valida que el UPDATE de cupos_ocupados sea atómico (sin sobreventa).
//   B) mixto — carga sostenida: lecturas (franjas, expediente, verificación
//      de carné, salud) + escrituras POST /citas sobre franjas con cupo.
//
// Autenticación: tests/load/tokens.json mapea {"<sub>": "<credencial>"}.
// La credencial puede ser:
//   - un sid de sesión (UUID) -> se envía Cookie: carne_sesion=<sid>.f
//     (la genera monitor/app.py -> Utilidades -> "Sesiones de carga";
//      es la misma credencial que usa el navegador en producción, BFF)
//   - un JWT -> se envía Authorization: Bearer <jwt>
// Alternativa: AUTH_TOKEN único (modo degradado: solo 1 escritura puede
// confirmarse por titular por RN-15).
//
// Variables de entorno:
//   BASE_URL        https://localhost (defecto)
//   FRANJA_LLENA_ID id de la franja semilla "LLENA" (defecto 67 -> ver seed)
//   FRANJA_CON_CUPO_ID  id de la franja semilla "CON_CUPO" (defecto 68)
//   TOKENS_FILE     ruta a tokens.json (defecto: ./tokens.json)
//   ENCARGADO_TOKEN token de encargado_test para GET /citas/franjas si el
//                   listado exige rol superior (opcional)
//
// Ejecución:
//   k6 run tests/load/pnf01_concurrencia.js
//   k6 run -e BASE_URL=https://host tests/load/pnf01_concurrencia.js
//
// Verificación post-ejecución (manual, ver protocolo PNF-01 en el documento):
//   SELECT count(*) FROM citas_foto WHERE estado='CONFIRMADA'
//     AND creada_en >= '<inicio>' AND creada_en <= '<fin>';
//   debe igualar el contador `citas_201` del resumen.

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Counter, Trend } from 'k6/metrics';
import { SharedArray } from 'k6/data';
import encoding from 'k6/encoding';

const BASE = (__ENV.BASE_URL || 'https://localhost').replace(/\/$/, '');
const FRANJA_LLENA = __ENV.FRANJA_LLENA_ID || '67';      // cupo 1/1 -> ERR_SIN_CUPO
const FRANJA_CON_CUPO = __ENV.FRANJA_CON_CUPO_ID || '68'; // cupo 5/2 -> 3 libres
const TOKENS_FILE = __ENV.TOKENS_FILE || './tokens.json';
const ENCARGADO_TOKEN = __ENV.ENCARGADO_TOKEN || '';

// --- métricas propias -------------------------------------------------------
const citas201 = new Counter('citas_201');
const citas409 = new Counter('citas_409_sin_cupo');
const citasOtros = new Counter('citas_otros_status');
const lecturasOk = new Counter('lecturas_2xx');
const lecturasLentas = new Counter('lecturas_gt_2s');
const durLectura = new Trend('lectura_duration_ms', true);

// Pool de tokens: {sub: token}. SharedArray lo comparte entre VUs sin duplicar.
function cargarTokens() {
  try {
    const crudo = open(TOKENS_FILE);
    const mapa = JSON.parse(crudo);
    return Object.entries(mapa).map(([sub, token]) => ({ sub, token }));
  } catch (e) {
    return [{ sub: 'default', token: __ENV.AUTH_TOKEN || '' }];
  }
}
const TOKENS = new SharedArray('tokens', cargarTokens);

// Cabeceras por petición: X-Request-Id único + credencial BFF (cookie si es
// sid, Bearer si es JWT).
function headers(cred) {
  const h = {
    'Content-Type': 'application/json',
    'X-Request-Id': encoding.b64encode(String(Math.random())).slice(0, 16),
  };
  // JWT (dos puntos) -> Bearer; sid de sesión (UUID, sin puntos) -> cookie BFF.
  if (cred && cred.includes('.')) h['Authorization'] = `Bearer ${cred}`;
  else if (cred) h['Cookie'] = `carne_sesion=${cred}.f`;
  return { headers: h };
}

// Token por VU: round-robin sobre el pool (cada VU actúa como un usuario).
function tokenDe(vu) {
  if (TOKENS.length === 0 || !TOKENS[0].token) return '';
  return TOKENS[(vu - 1) % TOKENS.length].token;
}

// --- escenarios -------------------------------------------------------------
export const options = {
  scenarios: {
    // A) Todos los VUs pegan a la vez al mismo endpoint de cupo.
    carrera_cupo: {
      executor: 'shared-iterations',
      vus: 30,
      iterations: 30,
      exec: 'carreraCupo',
      startTime: '0s',
    },
    // B) Carga mixta sostenida 5 min (se solapa con la carrera).
    mixto: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: '30s', target: 30 },
        { duration: '4m', target: 30 },
        { duration: '30s', target: 0 },
      ],
      exec: 'mixto',
      startTime: '30s',
    },
  },
  thresholds: {
    'citas_201{scenario:carrera_cupo}': ['count==3'],
    'citas_409_sin_cupo{scenario:carrera_cupo}': ['count==27'],
    'citas_otros_status{scenario:carrera_cupo}': ['count==0'],
    // RNF-03: ≥95% de LECTURAS ≤ 2 s  ->  p(95) del Trend de lecturas < 2000 ms
    lectura_duration_ms: ['p(95)<=2000'],
    // 0% pérdida de escrituras confirmadas: se verifica post-ejecución
    // comparando citas_201 con el SELECT del protocolo (ver cabecera).
  },
};

// --- helpers ----------------------------------------------------------------
function getJson(url, token) {
  const res = http.get(`${BASE}${url}`, headers(token));
  return res;
}

function postCita(token, franjaId) {
  return http.post(`${BASE}/api/v1/citas`,
    JSON.stringify({ franja_id: franjaId }),
    headers(token));
}

function esErrorCupo(res) {
  try {
    return res.json('error_code') === 'ERR_SIN_CUPO';
  } catch (e) { return false; }
}

// --- escenario A: carrera por el cupo (RN-15) --------------------------------
// Cada VU intenta reservar en la MISMA franja; el servidor debe aceptar solo
// los cupos restantes y rechazar el resto con 409 ERR_SIN_CUPO (RN-15).
export function carreraCupo() {
  const token = tokenDe(__VU);
  if (!token) {
    // Sin pool de tokens no hay identidad distinta por VU: se reporta y se omite.
    citasOtros.add(1);
    return;
  }
  const res = postCita(token, FRANJA_CON_CUPO);
  if (res.status === 201) {
    citas201.add(1);
    check(res, { 'cita creada con comprobante': (r) => !!r.json('comprobante') });
  } else if (res.status === 409 && esErrorCupo(res)) {
    citas409.add(1);   // rechazo correcto: cupo agotado o titular ya tenía cita
  } else {
    citasOtros.add(1);
  }
}

// --- escenario B: carga mixta -------------------------------------------------
// ~80 % lecturas (miden latencia) y ~20 % escrituras (misma carrera de cupo).
const LECTURAS = [
  '/api/v1/citas/franjas',
  '/api/v1/mi-expediente',
  '/api/v1/carnes/EM26001/verificacion',
  '/api/v1/entorno',
  '/api/v1/salud',
];

export function mixto() {
  const token = tokenDe(__VU);
  if (!token) { sleep(1); return; }

  if (Math.random() < 0.8) {
    const ruta = LECTURAS[Math.floor(Math.random() * LECTURAS.length)];
    const t0 = Date.now();
    const res = getJson(ruta, token);
    durLectura.add(Date.now() - t0);
    if (res.status >= 200 && res.status < 300) {
      lecturasOk.add(1);
      if (Date.now() - t0 > 2000) lecturasLentas.add(1);
    }
    check(res, { 'lectura < 500': (r) => r.status < 500 });
  } else {
    const res = postCita(token, FRANJA_CON_CUPO);
    if (res.status === 201) citas201.add(1);
    else if (res.status === 409) citas409.add(1);
    else citasOtros.add(1);
  }
  sleep(Math.random() * 2 + 0.5);
}

// --- resumen ------------------------------------------------------------------
export function handleSummary(data) {
  const m = data.metrics;
  const resumen = {
    carrera_201: m['citas_201{scenario:carrera_cupo}']?.values.count ?? 0,
    carrera_409: m['citas_409_sin_cupo{scenario:carrera_cupo}']?.values.count ?? 0,
    carrera_otros: m['citas_otros_status{scenario:carrera_cupo}']?.values.count ?? 0,
    citas_201: m.citas_201?.values.count ?? 0,
    citas_409_sin_cupo: m.citas_409_sin_cupo?.values.count ?? 0,
    citas_otros: m.citas_otros_status?.values.count ?? 0,
    lecturas_2xx: m.lecturas_2xx?.values.count ?? 0,
    lecturas_gt_2s: m.lecturas_gt_2s?.values.count ?? 0,
    lectura_p95_ms: m.lectura_duration_ms?.values['p(95)'] ?? null,
    http_p95_ms: m.http_req_duration?.values['p(95)'] ?? null,
    veredicto:
      (m.lectura_duration_ms?.values['p(95)'] ?? Infinity) <= 2000
        ? 'P95 lecturas bajo 2s: OK'
        : 'P95 lecturas sobre 2s: NO CUMPLE O SIN DATOS',
  };
  console.log('PNF-01 resumen:', JSON.stringify(resumen, null, 2));
  return {
    stdout: JSON.stringify(resumen, null, 2) + '\n',
    'pnf01-resumen.json': JSON.stringify(resumen, null, 2),
  };
}
