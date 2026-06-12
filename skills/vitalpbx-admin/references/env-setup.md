# Configuración de Variables de Entorno

## Por qué variables de entorno

- **Ningún dato sensible se guarda en archivos del repo**
- `.env` está en `.gitignore`
- El `.vitalpbx-config.json` solo tiene nombres de PBX y tenants — **sin hosts, URLs, ni credenciales**
- Cada desarrollador/ambiente usa sus propias credenciales
- Compatible con CI/CD secrets (GitHub Actions, GitLab CI, etc.)

## Paso a paso

### 1. Crear archivo `.env`

```bash
cp .env.example .env
```

### 2. Editar `.env`

Reemplaza los valores de ejemplo con tus credenciales reales:

```bash
# PBX 1
export VITALPBX_API_KEY_1="sk_live_abc123..."
export VITALPBX_API_BASE_URL_1="https://pbx1.tuempresa.com"
export VITALPBX_DEFAULT_TENANT_1="vitalpbx"
export VITALPBX_SSH_HOST_1="pbx1.tuempresa.com"
export VITALPBX_SSH_PORT_1="22"
export VITALPBX_SSH_USER_1="root"
export VITALPBX_SSH_PASS_1="MiPasswordSeguro123"

# PBX 2
export VITALPBX_API_KEY_2="sk_live_xyz789..."
export VITALPBX_API_BASE_URL_2="https://pbx2.tuempresa.com"
export VITALPBX_DEFAULT_TENANT_2="vitalpbx"
export VITALPBX_SSH_HOST_2="pbx2.tuempresa.com"
export VITALPBX_SSH_PORT_2="22"
export VITALPBX_SSH_USER_2="root"
export VITALPBX_SSH_PASS_2="OtroPassword456"
```

### 3. Cargar variables

```bash
source .env
```

Para que se carguen automáticamente en cada terminal, agrega al final de `~/.zshrc` o `~/.bashrc`:

```bash
# VitalPBX Agent
[ -f ~/ruta/al/proyecto/.env ] && source ~/ruta/al/proyecto/.env
```

## Usar SSH Key en lugar de contraseña (recomendado)

Si prefieres autenticación por key (más seguro que password):

```bash
# Generar key (si no tienes)
ssh-keygen -t ed25519 -f ~/.ssh/id_rsa_pbx1 -C "agente-pbx1"

# Copiar key al servidor
ssh-copy-id -i ~/.ssh/id_rsa_pbx1 root@pbx1.tuempresa.com

# En .env, usa key en lugar de pass:
export VITALPBX_SSH_KEY_1="~/.ssh/id_rsa_pbx1"
# Ya no necesitas VITALPBX_SSH_PASS_1
```

## Verificar que las variables están cargadas

```bash
source .env
echo $VITALPBX_API_KEY_1 | cut -c1-10
echo $VITALPBX_API_BASE_URL_1
echo $VITALPBX_SSH_HOST_1
```

## Variables soportadas

| Variable | Formato | Requerida | Uso |
|---|---|---|---|
| `VITALPBX_API_KEY_N` | string | Sí | Header `app-key` en API calls |
| `VITALPBX_API_BASE_URL_N` | URL | Sí | Base URL de la API REST |
| `VITALPBX_DEFAULT_TENANT_N` | string | No (default: vitalpbx) | Tenant default para API calls |
| `VITALPBX_SSH_HOST_N` | hostname/IP | Sí | Host para conexión SSH |
| `VITALPBX_SSH_PORT_N` | número | No (default: 22) | Puerto SSH |
| `VITALPBX_SSH_USER_N` | string | No (default: root) | Usuario SSH |
| `VITALPBX_SSH_PASS_N` | string | No* | Contraseña SSH (si no usas key) |
| `VITALPBX_SSH_KEY_N` | ruta | No* | Ruta a private key SSH |

*Necesitas al menos una: password o key. Key tiene prioridad sobre password.

`N` = índice del PBX en `.vitalpbx-config.json` (1-based).

### Variables Plivo (cuentas SIP trunk)

| Variable | Formato | Requerida | Uso |
|---|---|---|---|
| `PLIVO_AUTH_ID_N` | string (ej: `MAXXXX...`) | Sí | Auth ID para Basic Auth en API de Plivo |
| `PLIVO_AUTH_TOKEN_N` | string | Sí | Auth Token para Basic Auth en API de Plivo |

`N` = índice de la cuenta Plivo en `.vitalpbx-config.json` → `plivo_accounts` (1-based).

## Seguridad del repositorio público

### `.vitalpbx-config.json` — seguro para commitear

```json
{
  "pbxs": [
    { "name": "PBX-PROD-1", "default_tenant": "vitalpbx" },
    { "name": "PBX-PROD-2", "default_tenant": "vitalpbx" }
  ],
  "global": { ... }
}
```

**Solo contiene**: nombres de PBX y tenants default. **Sin hosts, URLs, ni credenciales**.

### `.env` — NUNCA commitear

```bash
# .gitignore
.env
.env.local
reports/*.md
```

Ya está configurado en `.gitignore`.

### Scripts — leen todo desde env vars

- `scripts/vitalpbx-api.sh` → lee `VITALPBX_API_KEY_N` + `VITALPBX_API_BASE_URL_N`
- `scripts/vitalpbx-ssh.sh` → lee `VITALPBX_SSH_HOST_N`, `VITALPBX_SSH_PORT_N`, `VITALPBX_SSH_USER_N`, `VITALPBX_SSH_PASS_N`/`VITALPBX_SSH_KEY_N`
- `scripts/plivo-api.sh` → lee `PLIVO_AUTH_ID_N` + `PLIVO_AUTH_TOKEN_N`

## Troubleshooting

### "Variable de entorno VITALPBX_API_KEY_1 no definida"

No cargaste el `.env`. Ejecuta `source .env` desde el directorio del proyecto.

### "Variable de entorno VITALPBX_API_BASE_URL_1 no definida"

Falta la URL base. Revisa tu `.env` contra `.env.example`.

### "Variable de entorno VITALPBX_SSH_HOST_1 no definida"

Falta el host SSH. Asegúrate de que `VITALPBX_SSH_HOST_1` esté definida.

### "sshpass no está instalado"

```bash
brew install sshpass
```

### "Permission denied (publickey,password)"

- Verifica que `VITALPBX_SSH_PASS_N` o `VITALPBX_SSH_KEY_N` sean correctos
- Si usas key, verifica permisos: `chmod 600 ~/.ssh/id_rsa_pbx1`
- Si usas password, verifica que `sshpass` esté instalado
