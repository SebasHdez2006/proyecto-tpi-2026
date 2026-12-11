# Procedimiento 08 — Un compañero nuevo se une al grupo

> Caso: un integrante nuevo (o alguien del otro grupo) necesita conectarse
> y usar la app. Este manual es para **el que recibe** (le das los datos) y
> para **el nuevo** (sigue los pasos).

Dos pistas que se cruzan en el punto de entrega de credenciales:

```mermaid
flowchart LR
    subgraph A["A. Coordinador da de alta"]
        A1["vpncmd: UserCreate g2_nombre<br/>+ UserPasswordSet"] --> A2["Comparte: servidor · hub ·<br/>usuario · clave · URL app"]
        A2 --> A3["Verifica que recibió<br/>IP 10.77.2.x"]
    end
    subgraph B["B. Nuevo integrante"]
        B1["Instala SoftEther VPN Client"] --> B2["Conexión:<br/>vpn-ues.vpnazure.net:443<br/>hub HUB_GRUPO2"]
        B2 --> B3["Login VPN con g2_*"]
        B3 --> B4["Abre https://registro.campus.dpdns.org:8443<br/>(cert válido, sin advertencias)"]
        B4 --> B5["Login app: ST24xxx<br/>u OIDC si aplica"]
    end
    A2 -.->|"datos de acceso"| B2
```

## A. Para el que recibe (coordinador) — dar de alta

### 1. Crearle usuario VPN en el hub

```sh
"C:\Program Files\SoftEther VPN Client\vpncmd.exe" \
  /SERVER:vpn-ues.vpnazure.net /HUB:HUB_GRUPO2 /PASSWORD:<CLAVE_HUB>
# <CLAVE_HUB> está en secrets/credenciales.md §2 (no va en el repo)
# Dentro de vpncmd (Hub):
UserCreate g2_nombre_apellido     # crea el usuario
UserPasswordSet g2_nombre_apellido # asigna clave
```

> El usuario debe seguir el patrón `g2_<nombre>` del grupo. La clave la
> eliges tú o la generas — compártela por canal seguro.

### 2. Compartirle los datos de acceso

| Dato | Valor |
|---|---|
| Servidor VPN | `vpn-ues.vpnazure.net` puerto `443` |
| Hub | `HUB_GRUPO2` |
| Usuario VPN | `g2_<su_nombre>` (el que creaste) |
| Clave VPN | la que asignaste |
| URL de la app (oficial) | `https://registro.campus.dpdns.org:8443` — cert válido |
| URL de la app (fallback) | `https://10.77.2.10:9443` — directo, cert autofirmado |
| Login de prueba | `estudiante_test` / `encargado_test` / `admin_test` o cualquier `ST24xxx` |

### 3. Verificar que quedó bien

Cuando te avise que conectó, verifica que recibió IP del rango del grupo:
```sh
# Desde tu equipo no puedes ver su IP directamente, pero si la app le carga
# y el balanceo responde, está bien. Si no, revisa UserList en el hub.
```

## B. Para el nuevo integrante — conectarse y usar

### 1. Instalar el cliente SoftEther VPN

- Descargar de `https://www.softether-download.com` (SoftEther VPN Client
  para Windows) o usar el que ya esté en `C:\Program Files\SoftEther VPN Client`.
- Alternativa: OpenVPN-compatible u otra app SoftEther si el docente lo permite.

### 2. Crear la conexión

En **SoftEther VPN Client Manager**:
1. **New VPN Connection Setting**:
   - Connection name: `g2_<tu_nombre>` (o el que te dieron)
   - Host: `vpn-ues.vpnazure.net`
   - Port: `443`
   - Proxy: ninguno
   - Hub: `HUB_GRUPO2`
2. Doble clic en la conexión → ingresar usuario y clave → **Connect**.

### 3. Verificar la conexión

```sh
ipconfig | findstr "10.77"     # debe mostrar 10.77.2.x
```

### 4. Abrir la app

1. Navegador → `https://registro.campus.dpdns.org:8443` (cert válido, sin
   advertencias). Fallback directo: `https://10.77.2.10:9443` — ahí sí hay
   que aceptar el cert autofirmado (Avanzado → Continuar, una vez por
   dispositivo).
2. Login con el identificador de prueba que te dieron.

### 5. Instalar la PWA (opcional pero recomendado)

- En el navegador del teléfono/PC → "Instalar app" / "Agregar a pantalla de
  inicio" → queda el ícono "Carné UES".

## C. Problemas frecuentes del nuevo integrante

| Problema | Solución |
|---|---|
| No conecta a la VPN | Verificar servidor `vpn-ues.vpnazure.net:443`, hub `HUB_GRUPO2`, usuario/clave correctos |
| Conecta pero `ipconfig` no muestra 10.77 | Reconectar; revisar que el adaptador SoftEther esté activo |
| La app no carga | Verificar VPN activa + URL exacta: oficial `https://registro.campus.dpdns.org:8443`, fallback `https://10.77.2.10:9443` |
| "Certificado no seguro" | Solo pasa por las URLs directas `10.77.2.10:9443` / `*.duckdns.org:9443` / `*.nip.io:9443` (cert mkcert) → usar la oficial `registro.campus.dpdns.org:8443`, o correr `scripts/windows/Instalar-Certificado-App.bat` una vez, o Avanzado → Continuar |
| Login rechazado | Usar un identificador del seed (`estudiante_test`, `ST24001`…) |
| Otro grupo no lo ve | Debe estar en `HUB_GRUPO2` — no en `VPNTests` ni otro hub |

## D. Si el nuevo es de OTRO grupo (prueba inter-grupos)

Para la prueba formal de la guía (otro equipo consume tu API):

1. Debe conectar a **tu hub** `HUB_GRUPO2` con un usuario que tú crees
   (o el docente le da acceso).
2. Desde su equipo:
   ```sh
   BASE="https://registro.campus.dpdns.org:8443/api/v1"   # oficial (TLS válido)
   # fallback: BASE="https://10.77.2.10:9443/api/v1" y agregar -k a cada curl
   curl "$BASE/info"                                     # debe rotar nodos
   curl "$BASE/health"                                   # ok
   curl -X POST "$BASE/sesion" \
     -H "Content-Type: application/json" \
     -c cookies.txt \
     -d '{"code":"estudiante_test","code_verifier":"v"}'   # cookies
   # API de servicio (Bearer): la clave está en database/secrets/service_credentials.local.txt
   #   → curl "$BASE/estudiantes/ST24001/cuota-mensual" \
   #        -H "Authorization: Bearer $(grep '^colecturia_test=' ../../database/secrets/service_credentials.local.txt | cut -d= -f2)"
   ```
3. Documentar la evidencia (capturas) para la defensa.
