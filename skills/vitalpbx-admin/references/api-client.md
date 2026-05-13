# Cliente API y SSH para VitalPBX

## Modelo de seguridad: Variables de entorno

**Ningún dato sensible se guarda en archivos del repo.**

Las credenciales y endpoints se leen exclusivamente desde **variables de entorno**:

| Variable | PBX 1 | PBX 2 | Descripción |
|---|---|---|---|
| API Key | `VITALPBX_API_KEY_1` | `VITALPBX_API_KEY_2` | Header `app-key` para la API REST |
| API Base URL | `VITALPBX_API_BASE_URL_1` | `VITALPBX_API_BASE_URL_2` | URL base de la API (ej: `https://pbx.ejemplo.com`) |
| Default Tenant | `VITALPBX_DEFAULT_TENANT_1` | `VITALPBX_DEFAULT_TENANT_2` | Tenant default para API calls |
| SSH Host | `VITALPBX_SSH_HOST_1` | `VITALPBX_SSH_HOST_2` | Host para conexión SSH |
| SSH Port | `VITALPBX_SSH_PORT_1` | `VITALPBX_SSH_PORT_2` | Puerto SSH (default: 22) |
| SSH User | `VITALPBX_SSH_USER_1` | `VITALPBX_SSH_USER_2` | Usuario SSH (default: root) |
| SSH Password | `VITALPBX_SSH_PASS_1` | `VITALPBX_SSH_PASS_2` | Contraseña SSH (usada con `sshpass`) |
| SSH Key (opcional) | `VITALPBX_SSH_KEY_1` | `VITALPBX_SSH_KEY_2` | Ruta a key SSH (preferida sobre pass) |

### Configuración rápida

```bash
# 1. Copiar el template
cp .env.example .env

# 2. Editar .env con tus credenciales reales
# 3. Cargar en la sesión actual
source .env
```

El archivo `.env` está en `.gitignore` y **nunca debe commitearse**.

El archivo `.vitalpbx-config.json` solo contiene nombres de PBX y tenants default — **sin hosts, URLs, ni credenciales**. Es seguro para commitear en repos públicos.

## Scripts disponibles

### `scripts/vitalpbx-api.sh`

```bash
./scripts/vitalpbx-api.sh <PBX_NAME> <METHOD> <ENDPOINT> [QUERY_STRING] [TENANT]
```

Ejemplos:
```bash
./scripts/vitalpbx-api.sh PBX-PROD-1 GET /api/v2/tenants
./scripts/vitalpbx-api.sh PBX-PROD-1 GET /api/v2/extensions "" vitalpbx
./scripts/vitalpbx-api.sh PBX-PROD-1 GET /api/v2/cdr "start_date=2025-05-01&end_date=2025-05-13&limit=100"
```

Salida: JSON de la API seguido de código HTTP en la última línea.
Para parsear solo el JSON (ignorando HTTP code):
```bash
./scripts/vitalpbx-api.sh PBX-PROD-1 GET /api/v2/tenants | sed '$d' | python3 -m json.tool
```

### `scripts/vitalpbx-ssh.sh`

Soporta **dos modos** de autenticación (en orden de preferencia):

1. **SSH Key** (más seguro): define `VITALPBX_SSH_KEY_N`
2. **Password** (vía `sshpass`): define `VITALPBX_SSH_PASS_N`

```bash
./scripts/vitalpbx-ssh.sh <PBX_NAME> "<COMANDO>"
```

Ejemplos:
```bash
./scripts/vitalpbx-ssh.sh PBX-PROD-1 "df -h"
./scripts/vitalpbx-ssh.sh PBX-PROD-1 "asterisk -rx 'pjsip show endpoints'"
./scripts/vitalpbx-ssh.sh PBX-PROD-1 "free -h"
```

**Requisito para password:** instalar `sshpass`:
```bash
# macOS
brew install sshpass

# Ubuntu/Debian
sudo apt-get install sshpass
```

## Manejo de errores

Si la API devuelve `status: error` o HTTP != 200, reportar claramente:
- PBX afectado
- Endpoint
- Mensaje de error
- Código HTTP

Si SSH falla (timeout, auth denied, sshpass no instalado), reportar inmediatamente.

## Campos comunes de respuesta API

Todas las respuestas siguen este patrón:
```json
{
  "status": "success|error|not_found|validation",
  "message": "...",
  "data": [...] | {...}
}
```

## Headers requeridos

- `app-key`: API key configurada en Admin > Admin > Application Keys
- `tenant`: Nombre del tenant (default: `vitalpbx`)

## Tenants múltiples

Siempre iterar sobre todos los tenants cuando se reporte por tenant, a menos que el usuario especifique uno.
