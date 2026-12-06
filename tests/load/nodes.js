// nodes.js — prueba de carga k6: verifica la ROTACIÓN del balanceador.
//
// Golpea GET /api/v1/info con 10 VUs durante 30 s y cuenta cuántas veces
// responde cada nodo (app1/app2/app3). En un despliegue sano los tres
// contadores deben ser parecidos (round-robin de nginx).
//
// Uso:  k6 run tests/load/nodes.js
//       k6 run -e BASE_URL=https://localhost tests/load/nodes.js
import http from 'k6/http';
import { check } from 'k6';
import { Counter } from 'k6/metrics';

const BASE = __ENV.BASE_URL || 'https://localhost';

// Un contador por nodo: el node_id de /info identifica al contenedor appN.
const perNode = {
  app1: new Counter('hits_app1'),
  app2: new Counter('hits_app2'),
  app3: new Counter('hits_app3'),
};

export const options = {
  vus: 10,
  duration: '30s',
  insecureSkipTLSVerify: true,   // certs del proyecto (mkcert/autofirmado)
};

export default function () {
  const res = http.get(`${BASE}/api/v1/info`);
  check(res, { 'status 200': (r) => r.status === 200 });
  const node = res.json('node_id');
  if (perNode[node]) perNode[node].add(1);
}

// Resumen: imprime la distribución por nodo como JSON en stdout.
export function handleSummary(data) {
  const counts = {};
  for (const n of ['app1', 'app2', 'app3']) {
    counts[n] = data.metrics[`hits_${n}`]?.values.count ?? 0;
  }
  console.log('Distribución por nodo:', JSON.stringify(counts));
  return { stdout: JSON.stringify({ nodes: counts }, null, 2) + '\n' };
}
