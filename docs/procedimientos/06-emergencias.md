# Procedimiento 06 — Emergencias y troubleshooting

> Caso: algo no funciona. Este manual es un **árbol de decisión** — empieza
> por el síntoma y sigue la rama. La mayoría de problemas se resuelven con
> `docker compose` + `curl` + `ipconfig`.
>
> **Regla**: siempre diagnostica **primero**, reinicia **después**. Y anota
> qué pasó para no repetirlo.

## 0. Diagnóstico rápido (30 segundos)

Ejecuta esto siempre que algo falle:

```sh
# 1. ¿VPN conectada?
ipconfig | findstr "10.77"          # debe mostrar 10.77.2.x

# 2. ¿Docker corriendo?
docker compose -f deploy/docker-compose.yml ps

# 3. ¿La app responde localmente?
curl -k https://localhost:9443/api/v1/health

# 4. ¿Responde por la IP VPN?
curl -k https://10.77.2.10:9443/api/v1/health
```

| Resultado | Significado | Ir a |
|---|---|---|
| Sin `10.77.x` en ipconfig | VPN desconectada | §1 |
| Contenedores `exited`/`restarting` | Docker/app caída | §2 |
| Local OK, VPN no | Red/firewall/puerto | §3 |
| Todo OK pero login falla | Sesión/IdP/cuentas | §4 |

El mismo diagnóstico como árbol de decisión:

```mermaid
flowchart TD
    Q{"ipconfig muestra<br/>10.77.x?"}
    Q -->|"no"| S1["§1 VPN caída<br/>reconectar SoftEther"]
    Q -->|"sí"| Q2{"compose ps:<br/>contenedores up?"}
    Q2 -->|"no"| S2["§2 Contenedores caídos<br/>logs + compose up -d"]
    Q2 -->|"sí"| Q3{"curl :9443/api/v1/health<br/>local responde?"}
    Q3 -->|"no"| S3["§2 App/puerto<br/>HTTPS_PORT=9443 si 443 ocupado"]
    Q3 -->|"sí"| Q4{"curl por 10.77.2.10<br/>responde?"}
    Q4 -->|"no"| S4["§3 Red/firewall<br/>o DHCP cambió la IP"]
    Q4 -->|"sí"| S5["§4 Login/sesión/IdP<br/>AUTH_* + cuentas"]
```

## 1. La VPN no conecta o se cayó

| Síntoma | Causa | Solución |
|---|---|---|
| Cliente dice "connecting" eterno | Servidor inalcanzable o clave mala | Verificar `vpn-ues.vpnazure.net:443`, usuario `g2_*` y clave correctos |
| Conecta pero sin IP `10.77.x` | DHCP del hub no respondió | Desconectar y reconectar; si persiste, avisar al docente |
| Servidor perdió IP fija `.10` | Adaptador volvió a DHCP o configuración cambió | Restaurar `10.77.2.10` con `scripts/vpn/Fijar-IP-VPN.bat`; seguir proc.04 §2 |

**Reconexión rápida**:
```sh
# SoftEther VPN Client Manager -> doble clic en g2_david_hernandez -> Connect
# o por línea de comandos si está instalado:
"C:\Program Files\SoftEther VPN Client\vpncmd.exe" /CLIENT /CMD AccountConnect g2_david_hernandez
```

## 2. Los contenedores están caídos o en restart

```sh
cd deploy
docker compose ps                          # ver estado
docker compose logs --tail=50 app1         # por qué falló
```

| Log dice… | Causa | Solución |
|---|---|---|
| `port is already allocated` / `bind` | 443 ocupado por vpnserver | `HTTPS_PORT=9443` en `deploy/.env` |
| `connection refused` a postgres/redis | dependencia no lista | `docker compose up -d` (espera healthchecks) |
| `ImportError`/`SyntaxError` | código roto tras un cambio | `git log` → revertir o corregir → rebuild |
| `FATAL: password authentication failed` | `.env` de BD cambió | restaurar `deploy/env/.env` correcto |
| `out of memory`/`OOMKilled` | Docker sin RAM | cerrar apps pesadas, `docker system prune`, restart Docker Desktop |

**Reinicio limpio**:
```sh
docker compose down          # para todo (NO borra volúmenes)
docker compose up -d --build # levanta de nuevo
```

> `down`/`up` **no borra** los datos (volúmenes persisten). Solo
> `docker compose down -v` los borra — **evítalo** salvo que quieras
> resetear a fábrica.

## 3. Local funciona pero la VPN/otros no entran

| Síntoma | Causa | Solución |
|---|---|---|
| `curl localhost:9443` OK, `curl 10.77.2.10:9443` falla | nginx no bindea la IP VPN | Docker publica en `0.0.0.0` → debería funcionar; revisar firewall |
| Otros equipos no abren la URL | Firewall Windows bloquea 9443 | Regla inbound para 9443 (proc.04 §4) |
| "Connection refused" desde otro equipo | VPN no enruta a tu IP | Verificar que el otro equipo está en `HUB_GRUPO2` y su IP es `10.77.2.x` |
| Timeout | Red VPN lenta o servidor caído | Probar `ping 10.77.2.1` (gateway) — si no responde, problema de la VPN de la UES |

**Firewall (PowerShell como admin)**:
```powershell
New-NetFirewallRule -DisplayName "App-HTTPS-9443" -Direction Inbound -Protocol TCP -LocalPort 9443 -Action Allow -Profile Any
New-NetFirewallRule -DisplayName "App-HTTP-8080" -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow -Profile Any
```

## 4. Login / sesión falla

| Síntoma | Causa | Solución |
|---|---|---|
| `ERR_NO_AUTENTICADO` 401 | Sin cookie ni token | Volver a hacer login |
| `ERR_TOKEN_REVOCADO` | Sesión expirada (8h) o cerrada | Login de nuevo |
| `ERR_ACCESO_DENEGADO` 403 después de `token_verified` | No existe una cuenta Campus activa para el par `issuer + sub`, o el rol del token no coincide | Verificar la cuenta local por consulta controlada; no copiar `sub` ni secretos a logs |
| Login OK pero "sin permisos" | Rol local distinto al del token, o titular requerido inactivo | Corregir la vinculación privada con el grupo de identidad; no cambiar roles manualmente para saltarse RBAC |
| Tras cerrar sesión no aparece otra cuenta | Campus no ofrece logout global o quedó una transacción OIDC anterior | Pulsar **Probar con otra cuenta**; debe enviarse `prompt=login`. Si persiste, limpiar la cookie de sitio y revisar `carne_oidc_tx` |
| Error TLS en la pantalla del IdP | CA Campus no confiada en el navegador | Instalar `deploy/certs/campus-ca.crt`; la CA mkcert de la app directa es distinta |
| Todo da 401 tras rebuild | Redis se reinició y perdió sesiones | Es normal — volver a loguear (las sesiones no sobreviven a `down -v` de redis) |
| `ERR_DEMASIADAS_PETICIONES` 429 | Rate limit (5 login/min, 30 req/s) | Esperar 1 min |

**Sesión desde cero**:
```sh
# Forzar cierre de todas las sesiones de un usuario (limpia Redis)
docker compose exec redis redis-cli --scan --pattern "sesion:*" | xargs docker compose exec redis redis-cli del
```

## 5. La base de datos falla o se corrompió

| Síntoma | Causa | Solución |
|---|---|---|
| `ERR_BD_NO_DISPONIBLE` 503 | Postgres caído | `docker compose restart postgres` + `logs postgres` |
| Datos desaparecieron | `down -v` o volumen borrado | Re-sembrar (ver §6) — **no hay backup automático** |
| Queries muy lentas | Volumen creció / índices | `VACUUM ANALYZE` o revisar `pg_stat_activity` |

**Estado de la BD**:
```sh
docker compose exec postgres psql -U tpi115 -d tpi115 -c "SELECT count(*) FROM titulares;"
```

## 6. Reseteo completo a datos de prueba (último recurso)

⚠️ **Destructivo** — borra TODOS los datos del sistema:

```sh
# 1. Sembrar esquema + datos de prueba
cd ..
APP_ENTORNO=PRUEBAS python database/seed/seed_data_v2.py
# 2. Reiniciar apps para que recarguen stubs_map
cd deploy && docker compose restart app1 app2 app3
```

> El seed hace TRUNCATE — pierdes todo lo creado en la sesión (citas,
> trámites, cuentas extra). Úsalo solo si la BD está corrupta o quieres un
> estado limpio conocido.

## 7. Certificado / TLS falla

| Síntoma | Causa | Solución |
|---|---|---|
| Advertencia "no seguro" | URL directa de la app usa cert interno | Usar la URL oficial con cert público, o instalar la CA mkcert; si el aviso aparece en el IdP, instalar la CA Campus |
| `ERR_SSL` / handshake fail | cert corrupto o key no coincide | Verificar `deploy/certs/server.crt` y `.key` son pareja |
| nginx no levanta por cert | archivos mal nombrados | deben ser exactamente `server.crt` y `server.key` en `deploy/certs/` |
| Cert expiró | autofirmado dura 365 días | regenerar o poner cert real |

## 8. Docker Desktop no arranca

```sh
# Verificar que el engine responde
docker info
# Si falla: abrir Docker Desktop, esperar a que "Engine running"
# Si sigue: reiniciar Docker Desktop o 'wsl --shutdown' y reabrir
```

## 9. Árbol de decisión resumido

```
¿La app no responde?
├─ ¿VPN conectada? → no → reconectar VPN (proc.04 §1)
├─ ¿Docker corriendo? → no → abrir Docker Desktop
├─ ¿Contenedores up? → no → docker compose up -d (logs si falla)
├─ ¿Local OK, VPN no? → firewall / IP cambió (proc.04 §3-4)
├─ ¿Health degraded? → postgres o redis caído → restart + logs
├─ ¿Login falla? → sesión expirada / cuenta / rate limit (§4)
└─ ¿Datos mal? → seed corrupto → reseteo (§6) o restaurar backup (proc.09)
```

## 10. Qué reportar si no logras resolverlo

Antes de pedir ayuda, junta esta info:

```sh
docker compose -f deploy/docker-compose.yml ps
docker compose logs --tail=30 app1 nginx postgres redis
curl -k https://10.77.2.10:9443/api/v1/health
ipconfig | findstr "10.77"
git log --oneline -5
```

Con eso se diagnostica el 90% de los problemas.
