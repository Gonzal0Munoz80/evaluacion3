# Pastelería Dulce Encanto

## Aplicación publicada

Sitio: https://evaluacion3-production.up.railway.app/

## Integrantes

- Gonzalo Muñoz

## Ejecutar en local

Requisitos: Python instalado y PowerShell abierto en la carpeta del proyecto.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

La aplicación requiere una clave secreta incluso en desarrollo. Genera una:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Copia el resultado y configúralo en la terminal, junto con el modo de desarrollo:

```powershell
$env:DJANGO_SECRET_KEY = "PEGA_AQUI_LA_CLAVE_GENERADA"
$env:DJANGO_DEBUG = "True"
python manage.py migrate
python manage.py runserver
```

Abre http://127.0.0.1:8000/. Para entrar al panel, visita
http://127.0.0.1:8000/admin/.

### Si usas CMD en vez de PowerShell

Los comandos de PowerShell (`$env:...` y `Activate.ps1`) no funcionan en CMD.
Abre CMD en la carpeta del proyecto y usa estos comandos:

```cmd
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Copia la clave que se imprime y configúrala en CMD. Después ejecuta el servidor:

```cmd
set "DJANGO_SECRET_KEY=PEGA_AQUI_LA_CLAVE_GENERADA"
set "DJANGO_DEBUG=True"
python manage.py migrate
python manage.py runserver
```

Las variables definidas con `set` duran mientras esa ventana de CMD siga abierta.
Si la cierras, abre otra y vuelve a configurarlas antes de iniciar Django.

## Usuarios de prueba

La base de datos de desarrollo contiene estas cuentas:

| Usuario | Tipo |
|---|---|
| `admin` | Superusuario |
| `Cocina` | Staff |
| `cliente1` | Cliente |
| `cliente2` | Cliente |

Las contraseñas no se incluyen en este archivo ni en el repositorio. Solicítalas
al integrante responsable o al docente.

## API

La API está disponible bajo `/api/`. Los tokens de acceso duran 30 minutos.
Estos comandos usan `curl.exe` desde PowerShell:

```powershell
$BASE = "https://evaluacion3-production.up.railway.app"
$TOKEN = "<ACCESS_TOKEN>"
$STAFF_TOKEN = "<ACCESS_TOKEN_STAFF>"
```

| Método | Ruta | Token | Ejemplo de petición |
|---|---|---|---|
| `GET` | `/api/lineas/` | No | `curl.exe "$BASE/api/lineas/"` |
| `GET` | `/api/lineas/<id>/` | No | `curl.exe "$BASE/api/lineas/1/"` |
| `GET` | `/api/productos/` | No | `curl.exe "$BASE/api/productos/?linea=2&buscar=torta"` |
| `GET` | `/api/productos/<id>/` | No para productos públicos; JWT de staff para consultar productos no disponibles | `curl.exe "$BASE/api/productos/1/"` |
| `PATCH` | `/api/productos/<id>/` | JWT de staff | `curl.exe -X PATCH "$BASE/api/productos/1/" -H "Authorization: Bearer $STAFF_TOKEN" -H "Content-Type: application/json" -d '{"stock":10}'` |
| `GET` | `/api/encargos/` | JWT | `curl.exe "$BASE/api/encargos/" -H "Authorization: Bearer $TOKEN"` |
| `GET` | `/api/encargos/<id>/` | JWT | `curl.exe "$BASE/api/encargos/1/" -H "Authorization: Bearer $TOKEN"` |
| `POST` | `/api/encargos/` | JWT | `curl.exe -X POST "$BASE/api/encargos/" -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{"producto":1,"cantidad":2,"fecha_retiro":"2030-01-15"}'` |
| `POST` | `/api/token/` | No | `curl.exe -X POST "$BASE/api/token/" -H "Content-Type: application/json" -d '{"username":"cliente1","password":"<CLAVE>"}'` |
| `POST` | `/api/token/refresh/` | Token de renovación en el cuerpo | `curl.exe -X POST "$BASE/api/token/refresh/" -H "Content-Type: application/json" -d '{"refresh":"<REFRESH_TOKEN>"}'` |

En `/api/productos/` se puede filtrar por línea y buscar por nombre; por ejemplo:
`/api/productos/?linea=2&buscar=torta`. Los productos públicos deben estar
visibles y tener stock. El staff autenticado puede consultar también los no
disponibles. No se permite eliminar registros; los encargos tampoco se pueden
modificar por la API. Esos métodos responden `405 Method Not Allowed`.
Reemplaza las claves y tokens de ejemplo; para crear encargos, usa el ID de un
producto disponible y una fecha futura. Las rutas no listadas y los métodos no
permitidos no están habilitados.

### Ejemplos de la API en CMD

Estos ejemplos son para **CMD**, no PowerShell. Abre CMD y define la dirección
del sitio:

```cmd
set "BASE=https://evaluacion3-production.up.railway.app"
```

Consultar líneas y productos (también se puede filtrar por línea y nombre):

```cmd
curl.exe "%BASE%/api/lineas/"
curl.exe "%BASE%/api/productos/?linea=2&buscar=torta"
curl.exe "%BASE%/api/productos/1/"
```

Obtener tokens. Reemplaza la contraseña por la de tu cuenta. La respuesta
contiene `access` y `refresh`; copia el valor de `access` para las siguientes
peticiones:

```cmd
curl.exe -X POST "%BASE%/api/token/" -H "Content-Type: application/json" -d "{\"username\":\"cliente1\",\"password\":\"TU_CONTRASEÑA\"}"
```

En CMD, guarda el access token en una variable. Pega el valor sin comillas:

```cmd
set "TOKEN=PEGA_AQUI_EL_ACCESS"
```

Consultar los encargos de esa cuenta:

```cmd
curl.exe "%BASE%/api/encargos/" -H "Authorization: Bearer %TOKEN%"
```

Crear un encargo. Cambia el producto por un ID disponible y usa una fecha
futura en formato `AAAA-MM-DD`. El dueño se obtiene del token; no envíes un
campo `usuario`:

```cmd
curl.exe -X POST "%BASE%/api/encargos/" -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"producto\":1,\"cantidad\":1,\"fecha_retiro\":\"2030-01-15\"}"
```

Para consultar un encargo propio, reemplaza `ID_ENCARGO` por el `id` devuelto:

```cmd
curl.exe "%BASE%/api/encargos/ID_ENCARGO/" -H "Authorization: Bearer %TOKEN%"
```

Para renovar el access, copia el `refresh` recibido inicialmente:

```cmd
set "REFRESH=PEGA_AQUI_EL_REFRESH"
curl.exe -X POST "%BASE%/api/token/refresh/" -H "Content-Type: application/json" -d "{\"refresh\":\"%REFRESH%\"}"
```

Solo staff puede modificar productos. Guarda el access de una cuenta staff en
`STAFF_TOKEN` antes de usar este ejemplo:

```cmd
set "STAFF_TOKEN=PEGA_AQUI_EL_ACCESS_DE_STAFF"
curl.exe -X PATCH "%BASE%/api/productos/1/" -H "Authorization: Bearer %STAFF_TOKEN%" -H "Content-Type: application/json" -d "{\"stock\":10}"
```

En CMD, pega cada comando `curl.exe` completo en una sola línea; el acento
grave usado para continuar líneas en PowerShell no funciona en CMD. No publiques
capturas que muestren contraseñas o tokens.
