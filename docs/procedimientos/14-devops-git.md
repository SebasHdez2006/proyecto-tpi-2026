# Procedimiento 14 — DevOps: flujo de trabajo con Git

> Caso: hay que **commitear, subir (push), bajar (pull) o deshacer** cambios
> del proyecto. Este manual cubre el uso diario de git del equipo.
>
> **Contexto del repo**: código en GitHub
> (`github.com/SebasHdez2006/proyecto-tpi-2026`), rama de trabajo `main`,
> **sin CI ni pull requests** — la verificación es local antes de subir.
> El servidor VPN corre lo que está en `main` (ver
> [`10-actualizacion.md`](10-actualizacion.md) para llevarlo a producción).

## 0. Reglas duras del repo (antes de cualquier commit)

| Regla | Detalle |
|---|---|
| **Autor** | Siempre el dueño del repo (`SebasHdez2006 <he24006@ues.edu.sv>` — ya configurado en `git config` local). **No cambiar la identidad de git.** |
| **Sin trailers de bot** | Prohibido `Co-Authored-By`, `Generated with`, o cualquier referencia a herramientas IA en el mensaje de commit (regla de `AGENTS.md`). |
| **Sin secretos** | Nunca commitear `.env`, `deploy/certs/*.crt|*.key`, `database/secrets/`, `secrets/`, `tests/load/tokens.json`. Ver §4. |
| **Verificación local** | No hay CI: si algo falla en el servidor, falló porque se subió sin probar. Corre los tests del §8 antes de push. |

## 1. Configuración inicial (una sola vez por máquina)

```sh
git config --global user.name "SebasHdez2006"
git config --global user.email "he24006@ues.edu.sv"
git config --global init.defaultBranch main
```

> Si `git config user.name` ya muestra tu nombre, no toques nada — la
> configuración del equipo ya está bien.

## 2. El ciclo diario — commit y push

### 2.1 Ver qué cambió

```sh
git status              # archivos modificados / nuevos / borrados
git diff                # cambios de texto en archivos trackeados
git diff --stat         # resumen por archivo
git log --oneline -10   # últimos commits (estilo de mensajes)
```

### 2.2 Preparar el commit

```sh
git add <archivo>       # agregar archivos ESPECÍFICOS (recomendado)
git add -p              # agregar por hunks (más quirúrgico)
git status              # confirmar qué quedó en staging
```

> ⚠️ Evita `git add .` a ciegas: puede arrastrar `.env`, archivos generados
> o capturas de pantalla de prueba. Revisa `git status` antes.

### 2.3 Escribir el mensaje

Estilo del repo: **conventional commits en español, minúscula, sin punto
final**. Tipo según el cambio:

| Prefijo | Cuándo |
|---|---|
| `feat:` | Funcionalidad nueva (endpoint, vista, herramienta) |
| `fix:` / `fix(area):` | Corrección de bug (`fix(ui):`, `fix(nginx):`) |
| `docs:` | Solo documentación (`docs/`, `README.md`, manuales) |
| `test:` | Tests (`tests/`, `*.test.js`, pytest) |
| `chore:` | Mantenimiento (`.gitignore`, configs, deps menores) |
| `refactor:` | Reestructuración sin cambio de comportamiento |
| `security:` | Correcciones/cambios de seguridad |
| `perf:` | Optimización |

```sh
git commit -m "feat(monitor): panel CRUD standalone para cuentas y objetos"

# o multilinea con cuerpo explicando el PORQUÉ:
git commit -m "fix(frontend): corregir detección de fechas inválidas

Number.isNaN(date) nunca es true para Date inválido; usar getTime()."
```

**Ejemplos reales del historial** (para copiar el estilo):

```text
09a24da docs: agregar diagramas mermaid a toda la documentación
b4417c2 docs: regenerar capturas del manual de usuario
a849472 fix(ui): usar tokens CSS reales en views.css
70a92a3 refactor: reestructurar carpetas del proyecto y añadir manuales operativos
b31adab fix(nginx): sw.js e index.html sin cache + headers de seguridad en assets
e619972 chore: plantillas .env actualizadas a la nomenclatura vigente
749654a feat: cierre de sesion OIDC completo (RP-Initiated Logout)
1c460fe security: retirar credenciales de archivos trackeados (repo público)
```

> El mensaje dice **qué y por qué**, no el detalle línea a línea — el diff
> ya muestra el "cómo".

### 2.4 Subir al remoto

```sh
git push origin main
```

Si es tu primer push o cambiaste de rama:
```sh
git push -u origin main
```

### 2.5 Traer cambios de otros

```sh
git pull origin main        # fetch + merge (lo normal)
git fetch origin           # solo ver qué hay nuevo, sin mezclar
```

**Antes de commitear tuyo**: `git pull` primero — si hay commits nuevos de
otros, integro antes de seguir para no divergir.

**Si `git push` dice `rejected` (non-fast-forward)**: alguien más subió
cambios. Solución:

```sh
git pull origin main       # mergea los cambios remotos en tu local
git push origin main       # ahora sí sube
```

Si el merge genera conflictos → §7.

## 3. Branches — ¿cuándo usar una?

El equipo trabaja **directo sobre `main`** (historial lo confirma). Aun así:

| Situación | Recomendación |
|---|---|
| Cambio pequeño y verificado (texto, fix puntual) | Directo a `main` |
| Cambio grande o riesgoso (esquema BD, refactor amplio) | Rama temporal `feat/x` o `fix/y`, merge a `main` cuando esté probado |
| Experimento que quizá se descarte | Rama — si sale mal se borra sin tocar `main` |

```sh
git checkout -b feat/exportar-datos     # crear y cambiar de rama
git push -u origin feat/exportar-datos  # subir la rama
git checkout main                       # volver
# merge local cuando esté listo:
git merge feat/exportar-datos
git push origin main
git branch -d feat/exportar-datos       # borrar la rama ya fusionada
```

## 4. Qué NUNCA se commitea

`.gitignore` ya cubre lo esencial — esto es la lista para verificar a ojo:

| Ruta | Por qué |
|---|---|
| `deploy/env/.env` y `deploy/.env` | Secretos reales (passwords, tokens) — las **plantillas** `.env.intranet`/`.env.internet`/`.env.example` SÍ se versionan |
| `deploy/certs/server.crt`, `server.key` | Llaves TLS — solo `README.md` y `mkcert-rootCA.pem` (cert público) van al repo |
| `database/secrets/` | Credenciales de servicio generadas por el seed |
| `secrets/` | `credenciales.md` consolidado (VPN, IdP, BD) |
| `tests/load/tokens.json` | Sesiones vivas de k6 |
| `tests/load/results/` | Salidas de pruebas de carga |
| `node_modules/`, `frontend/dist/`, `__pycache__/`, `.venv/` | Generados — se reconstruyen |
| `*.pem`, `*.key` | Material criptográfico |

**Verificación rápida antes de `git add .`**:

```sh
git status --ignored | grep '^!!'   # lo ignorado (no debe colarse)
git diff --cached --stat            # lo que realmente va al commit
```

### Si un secreto se commiteó por accidente

```sh
# 1. Sacarlo del índice (conserva el archivo local)
git rm --cached deploy/env/.env
# 2. Confirmar que .gitignore lo cubre
git check-ignore -v deploy/env/.env
# 3. Commit del retiro
git commit -m "security: retirar archivo con secretos del índice"
git push origin main
# 4. IMPORTANTE: el secreto ya quedó en el historial — ROTARLO
#    (cambiar password/token en el servicio correspondiente)
```

> Quitar el archivo del último commit no borra su historial: si el secreto
> fue real, hay que **rotarlo** en el servicio, no solo borrarlo del repo.

## 5. Deshacer sin perder trabajo

### Descartar cambios sin commitear (cuidado: se pierden)

```sh
git restore <archivo>          # descarta cambios de UN archivo
git restore .                  # descarta TODO lo modificado (peligroso)
git clean -fd                  # borra archivos NO trackeados (node_modules NO — está ignorado)
```

### Corregir el último commit (aún no pusheado)

```sh
git commit --amend -m "mensaje corregido"   # edita mensaje y/o staged
```

> ⚠️ **Nunca `--amend` ni `reset` sobre commits ya pusheados** — reescribe
> el historial y rompe el repo de los demás.

### Revertir un commit ya publicado (la forma segura)

```sh
git revert <hash>     # crea un commit NUEVO que deshace los cambios
git push origin main
```

### Guardar trabajo a medias (stash)

```sh
git stash                  # guarda los cambios y limpia el árbol
git stash pop              # recupera el último stash
git stash list             # ver stashes guardados
git stash drop             # borrar el último (sin recuperar)
```

### Recuperar un archivo de un commit viejo

```sh
git show <hash>:ruta/al/archivo > archivo   # ver contenido viejo
git checkout <hash> -- ruta/al/archivo      # traerlo al working tree
```

## 6. Tags — marcar hitos

El proyecto no usa releases formales, pero para la **defensa** y demos
conviene congelar el estado:

```sh
git tag -a v1.0-defensa -m "Congelamiento pre-defensa"
git push origin v1.0-defensa

# Volver a ese punto después:
git checkout v1.0-defensa     # HEAD detached (solo lectura)
git checkout main             # volver
```

## 7. Conflictos de merge (cuando dos tocaron lo mismo)

`git pull` o `git merge` puede dejar marcadores en el archivo:

```text
<<<<<<< HEAD
código tuyo
=======
código de ellos
>>>>>>> hash-del-commit
```

Pasos:

1. Abrir el archivo, **elegir** la versión correcta (o combinar ambas a mano).
2. Borrar las líneas `<<<<<<<`, `=======`, `>>>>>>>`.
3. `git add <archivo>` → `git commit` (o `git merge --continue`).
4. Verificar que la app sigue funcionando antes de push.

> Si el conflicto es feo o no sabes resolverlo: `git merge --abort`
> (en pull: `git reset --hard ORIG_HEAD` con cuidado) te devuelve al estado
> anterior sin perder nada de lo remoto.

## 8. Checklist pre-push

```sh
# 1. Árbol revisado — nada sensible, nada generado
git status
git diff --stat

# 2. Tests locales (no hay CI — esto ES el control de calidad)
cd backend 2>/dev/null; python -m pytest ../tests/api -q   # ~5 min
cd ../frontend && npx vitest run                            # ~1 min
cd ..

# 3. Build del frontend compila (lo hace nginx en Docker, pero verifica antes)
cd frontend && npm run build && cd ..

# 4. Commit con mensaje convencional
git add <archivos-específicos>
git commit -m "tipo: descripción"
git push origin main
```

> Para cambios solo de documentación (`docs/`), los tests son opcionales.
> Para cambios de código, **no subir sin tests verdes**.

## 9. GitHub — operaciones web útiles

- **Ver/editar archivos**: `github.com/SebasHdez2006/proyecto-tpi-2026` → navegar al archivo → lápiz.
- **Comparar cambios**: `…/compare/main...rama` antes de mergear una rama.
- **Historial**: `…/commits/main` — el mismo `git log` en web.
- **Descargar ZIP**: `…/archive/refs/heads/main.zip` (para alguien sin git).
- **Issues**: no se usan — las tareas se coordinan por chat/grupo.

## 10. Problemas frecuentes

| Problema | Causa | Solución |
|---|---|---|
| `warning: LF will be replaced by CRLF` | Git normaliza fines de línea Windows↔Linux | **Inofensivo** — el repo guarda LF; el working copy usa CRLF. Ignorar. |
| `! [rejected] main -> main (non-fast-forward)` | El remoto tiene commits que no tienes | `git pull origin main` y resuelve conflictos si los hay → push |
| `fatal: not a git repository` | No estás dentro del repo o el `.git` falta | `cd` a la raíz del proyecto |
| `error: failed to push some refs` | Igual que rejected, o sin permisos | Pull primero; si es permiso → revisar login de GitHub (`git remote -v`) |
| `You have divergent branches` | Commits locales y remotos distintos | `git pull` (merge) o `git pull --rebase` (re-aplica los tuyos encima) |
| Archivo aparece como borrado que no borré | Ruta con espacios/tilde en Windows | `git status` para ver el nombre real; `git checkout -- <archivo>` restaura |
| `detached HEAD` | Hiciste checkout de un tag/commit | `git checkout main` para volver a la rama |
| Commit vacío por error | `git commit --allow-empty` o hooks | `git reset --soft HEAD~1` lo deshace sin tocar archivos |
| `.env` se ve como modificado siempre | Los `.env` están ignorados; si uno trackeado cambió | Verificar que sea el `.env` correcto — los `.env.intranet`/`.internet` SÍ se versionan |

## 11. Flujo completo de ejemplo (fin de una tarea)

```sh
cd "D:\Backup_Sebas\UES\Ciclo 6\TPI115\Proyecto_TPI115_2026"

git status                          # 1. ver qué toqué
git diff backend/app/core/config.py # 2. revisar el cambio
git pull origin main                # 3. traer lo último de otros

python -m pytest tests/api -q       # 4. tests verdes
cd frontend && npx vitest run && cd ..

git add backend/app/core/config.py docs/tecnico/arquitectura.md   # 5. staging selectivo
git commit -m "feat: agregar configuración X para Y"
git push origin main                # 6. subir
```

> Si el cambio debe llegar al servidor VPN: después del push sigue
> [`10-actualizacion.md`](10-actualizacion.md) §2–§4 (`git pull` en el
> servidor — que es este mismo equipo — + `compose up -d --build`).
