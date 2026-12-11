# Reinstalación del equipo del proyecto

Guía para preparar una copia segura antes de formatear el SSD y recuperar el
proyecto TPI115 en Windows. Se basa en la configuración del repositorio al
**11 de diciembre de 2026**.

> **Antes de formatear:** hay cambios locales de código que aún no están
> guardados en Git. Copia el proyecto completo, incluida la carpeta `.git`,
> los archivos ignorados y los archivos nuevos. No basta con volver a clonar
> el repositorio.

## 1. Copias que hay que hacer antes del formateo

Usa un disco externo o una ubicación cifrada que no esté en el SSD que vas a
borrar. La carpeta `backups/` actual también está en el disco del proyecto y
por sí sola no protege los datos del formateo.

### 1.1 Copia integral del proyecto

Al formatear, perderás todo lo que no se copie. Copia la carpeta completa
`Proyecto_TPI115_2026`, incluyendo elementos ocultos como `.git`.
Esto conserva el código modificado, archivos no rastreados, documentación,
configuración local, secretos y respaldos ya existentes.

Ejemplo desde PowerShell (cambia `E:` por el disco externo):

```powershell
$origen = "D:\Backup_Sebas\UES\Ciclo 6\TPI115\Proyecto_TPI115_2026"
$destino = "E:\Respaldo_PC\Proyecto_TPI115_2026"
robocopy $origen $destino /E /COPY:DAT /DCOPY:DAT /R:2 /W:2 /XJ
```

Robocopy puede devolver códigos de salida de `0` a `7` cuando la copia se
completó; `8` o más indica errores. Abre la copia y confirma que existan
`.git`, `secrets`, `deploy/env`, `database/secrets` y `backups`.

### 1.2 Respaldo de PostgreSQL y configuración de despliegue

Con Docker encendido y el stack funcionando, genera un respaldo en el disco
externo:

```powershell
New-Item -ItemType Directory -Force "E:\Respaldo_PC\TPI115"
python scripts/ops.py backup --destino "E:\Respaldo_PC\TPI115"
```

Revisa que la carpeta nueva incluya `tpi115.dump`, `MANIFIESTO.json` y
`config`. Este respaldo incluye la base de datos PostgreSQL y la configuración
local de despliegue, certificados y `database/secrets`. **No incluye la
carpeta raíz `secrets/`**; por eso también se debe copiar el proyecto completo.
El respaldo contiene credenciales: guárdalo cifrado y no lo subas a Git.

### 1.3 Realm local de Keycloak (si quieres conservarlo)

El despliegue de intranet persiste Keycloak en un volumen Docker separado
(`keycloak-data`). El comando anterior respalda PostgreSQL, pero no ese
volumen. Si hay usuarios o cambios manuales del realm `tpi115` que se deben
conservar, detén Keycloak y copia también su volumen antes de formatear:

```powershell
docker compose -f deploy/docker-compose.yml -f deploy/docker-compose.intranet.yml --profile idp stop keycloak
docker volume ls --format "{{.Name}}" | findstr keycloak
```

Usa el nombre que muestre el segundo comando en lugar de
`deploy_keycloak-data` si es distinto:

```powershell
docker run --rm -v deploy_keycloak-data:/data -v "E:\Respaldo_PC\TPI115:/backup" alpine sh -c "tar czf /backup/keycloak-data.tar.gz -C /data ."
```

Si no hay cambios propios que preservar, el script
`scripts/oidc/keycloak_setup.py` permite volver a crear el realm, el cliente y
las cuentas de prueba. Las sesiones Redis son temporales; los usuarios tendrán
que iniciar sesión de nuevo.

### 1.4 Otros archivos fuera del repositorio

- Guarda también documentos personales, Escritorio, Descargas, marcadores y
  cualquier archivo del curso que esté fuera de la carpeta del proyecto.
- Conserva el acceso a las cuentas y credenciales de VPN necesarias para
  reconstruir la conexión SoftEther. La configuración local del cliente VPN
  de Windows no está en Git.
- Si el equipo usa una IP VPN fija, conserva el plan del grupo y el script
  `scripts/vpn/Fijar-IP-VPN.bat` (ambos están en el proyecto).

## 2. Inventario de `secrets/` (rutas y nombres solamente)

La carpeta está excluida de Git. Asegúrate de que la copia integral la incluya.
No es seguro reconstruirla desde un `git clone` ni pegar sus valores en este
documento.

```text
secrets/
├── credenciales.md
├── entrega-grupo5-colecturia/
│   ├── CA-VPN-GRUPO2-mkcert-rootCA.pem
│   ├── CREDENCIAL-SVC-COLECTURIA.txt
│   └── PAQUETE-PRIVADO-GRUPO5-COLECTURIA.zip
└── identidad-campus-grupo1-3/
    ├── compose-env-before-campus.env
    ├── deploy-backend.example.env
    ├── deploy-env-before-campus.env
    ├── deploy-frontend.example.env
    ├── grupo-02-app.secret
    ├── grupo-02-catalogos.key
    ├── mensaje-coordinador.md
    ├── README.md
    └── vinculos-grupo02.md
```

También hay archivos locales sensibles fuera de esa carpeta:

```text
database/secrets/
├── duckdns_token.txt
├── service_credentials.local.txt
└── sync-campus-subs.sql

deploy/.env
deploy/env/.env
deploy/env/.env.bak
deploy/env/.env.intranet-backup
launcher/config.json
deploy/.ops.json
```

Conserva igualmente `backups/` y `launcher/auto.log` si quieres mantener los
respaldos existentes y el historial operativo. `.env.example` y
`.env.intranet`/`.env.internet` son plantillas del repositorio; los archivos
`.env` activos y los que terminan en `.bak` o `-backup` pueden tener valores
locales.

### Certificados que se deben preservar

Copia `deploy/certs/` completa; puede contener claves privadas o certificados
necesarios para el acceso directo y las integraciones:

```text
deploy/certs/
├── biblioteca-grupo4.crt
├── biblioteca-grupo4.key
├── campus-ca.crt
├── mkcert-rootCA.pem
├── server.crt
└── server.key
```

No todos son secretos, pero `*.key` sí son claves privadas. No las publiques
ni las incluyas en commits.

## 3. Qué reinstalar en Windows

### Necesario para operar este proyecto

- **Git for Windows**, incluido Git Bash: permite trabajar con Git y ejecutar
  los scripts de prueba que usan `bash` y `curl`.
- **Docker Desktop** con backend WSL 2 y Compose v2: Postgres, Redis, Nginx,
  Keycloak y las aplicaciones corren en contenedores.
- **Python 3.10 o superior** para `scripts/ops.py` y el launcher. Python 3.12
  es una opción compatible con el backend del proyecto.
- **Node.js 20 o superior** (incluye npm) para instalar, compilar y probar el
  frontend.
- **Cliente SoftEther VPN**, si este equipo necesita conectarse a la VPN UES.
  Vuelve a crear el adaptador virtual y la conexión del grupo usando los datos
  guardados de forma privada. Si este equipo también aloja el servidor
  SoftEther del grupo, reinstala además SoftEther VPN Server.

### Opcionales, según las tareas que uses

- **mkcert**: solo para generar certificados locales confiables. La URL
  oficial del campus ya usa el certificado del proxy. Consulta
  `deploy/certs/README.md`.
- **Chromium para Playwright**: necesario para la suite de UI del proyecto.
- **k6**: necesario solo para las pruebas de carga de `tests/load/`.
- **Paquete de idioma español de OCR de Windows**: solo si usas
  `scripts/ocr-image.ps1`; el OCR se ejecuta con componentes de Windows.

No instales PostgreSQL, Redis, Keycloak, Nginx ni las dependencias de FastAPI
como servicios separados de Windows para operar el despliegue normal. Docker
descarga y ejecuta esos componentes desde las imágenes definidas por Compose.

## 4. Dependencias del código del repositorio

Las listas de versiones están en estos archivos; no hace falta mantener una
lista manual aparte:

| Área | Archivo de dependencias | Cómo reinstalar |
|---|---|---|
| Backend FastAPI, SQLAlchemy, Alembic, Redis, PostgreSQL y utilidades | `backend/requirements.txt` | `python -m pip install -r backend/requirements.txt` |
| Pruebas Python (incluye las dependencias del backend) | `tests/requirements-test.txt` | `python -m pip install -r tests/requirements-test.txt` |
| Datos semilla local (Faker, Argon2, psycopg, Pillow) | `database/seed/requirements-seed.txt` | `python -m pip install -r database/seed/requirements-seed.txt` |
| Monitor CRUD si se ejecuta directamente en Windows | `monitor/requirements.txt` | `python -m pip install -r monitor/requirements.txt` |
| Frontend React/Vite, PWA, Vitest, axe y Playwright | `frontend/package-lock.json` + `frontend/package.json` | `npm ci` desde `frontend/` |

Para mantener los paquetes Python aislados, se recomienda crear un entorno
virtual en la raíz:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r tests/requirements-test.txt
python -m pip install -r database/seed/requirements-seed.txt
```

Instala `monitor/requirements.txt` solo si vas a ejecutar el monitor
directamente en Windows; `python scripts/ops.py monitor` lo ejecuta en un
contenedor sin paquetes adicionales en el host.

Para frontend y navegador de Playwright:

```powershell
Set-Location frontend
npm ci
npx playwright install chromium
```

La instalación de Chromium es opcional si no ejecutarás las pruebas de UI.

## 5. Recuperar el proyecto después de instalar Windows

1. Instala las herramientas necesarias de la sección 3 y actualiza los
   controladores de red del equipo.
2. Copia la carpeta integral respaldada al equipo. Recupera también los
   archivos locales y el respaldo de PostgreSQL de las secciones anteriores.
   No ejecutes `git clean`, no borres `.git` y no sustituyas el respaldo por un
   clon limpio.
3. Inicia Docker Desktop y confirma que `docker info` responde.
4. Reconecta la VPN SoftEther si esta máquina es el servidor del proyecto.
   Confirma que conserve la IP fija `10.77.2.10` según el plan del grupo.
5. Si respaldaste el volumen de Keycloak, recupéralo **antes de iniciar el
   stack**. Usa el nombre real del volumen que verificaste antes de
   formatear; este ejemplo supone `deploy_keycloak-data`:

   ```powershell
   docker volume create deploy_keycloak-data
   docker run --rm -v deploy_keycloak-data:/data -v "E:\Respaldo_PC\TPI115:/backup" alpine sh -c "tar xzf /backup/keycloak-data.tar.gz -C /data"
   ```

   Si el respaldo no incluía ese volumen, puedes volver a crear el realm y las
   cuentas de prueba con `python scripts/oidc/keycloak_setup.py` después de
   iniciar Keycloak.
6. Si recuperas una copia de `tpi115.dump`, levanta el stack y restaura desde
   la carpeta creada por `ops backup`:

   ```powershell
   python scripts/ops.py up --build
   python scripts/ops.py restore "E:\Respaldo_PC\TPI115\<carpeta-del-respaldo>" --si --config
   python scripts/ops.py health
   ```

   Sustituye `<carpeta-del-respaldo>` por el nombre con fecha/hora. `restore`
   restaura base de datos y configuración; `--si` confirma la operación.
7. Inicia Keycloak si el stack todavía no lo levantó:

   ```powershell
   docker compose -f deploy/docker-compose.yml -f deploy/docker-compose.intranet.yml --profile idp up -d keycloak
   ```

8. Si el equipo vuelve a servir la app, verifica que la configuración activa
   recuperada use el modo previsto (actualmente `INTERNET` + `PRUEBAS`) y
   ejecuta `python scripts/ops.py readiness` antes de avisar que está arriba.
   Health: `https://localhost:9443/api/v1/health`; URL oficial dentro de la
   VPN: `https://registro.campus.dpdns.org:8443`.
9. Para acceso directo sin aviso de certificado, vuelve a instalar la CA
   local si corresponde con `scripts/windows/Instalar-Certificado-App.bat`.

Si vas a crear un entorno de pruebas nuevo en vez de restaurar los datos,
inicializa la configuración y el stack así:

```powershell
python scripts/ops.py init --plantilla example
python scripts/ops.py up --build --dev
python scripts/ops.py migrate
python scripts/ops.py seed --si
```

`seed --si` regenera datos y credenciales de prueba; úsalo solo para una base
nueva, porque altera los datos existentes.

## 6. Referencias del proyecto

- [README principal](../../README.md)
- [Automatización operativa y respaldos](../procedimientos/20-automatizacion-operativa.md)
- [Encendido y apagado del servidor](../procedimientos/17-arranque-y-apagado.md)
- [Conexión VPN](conexiones.md)
- [Certificados TLS](../../deploy/certs/README.md)
- [Plan de IP fija del grupo](../vpn/PLAN-IP-FIJAS-GRUPO2.md)
