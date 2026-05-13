# VitalPBX Health Agent

Agente de monitoreo y generación de reportes para PBX VitalPBX. Administra múltiples instancias de VitalPBX via API REST v2 y SSH, generando reportes visuales en HTML/PDF con análisis cognitivo integrado.

## Características

- **Monitoreo completo**: Estado de servicios, disco, memoria, uptime, canales activos
- **Health Check de DIDs**: Análisis de salud de números outbound (ASR, ACD, Short Ratio) replicando la lógica del DID Manager
- **Reportes CDR**: Llamadas por tipo, disposición, extensiones más activas, llamadas perdidas
- **Estado de extensiones**: Online/offline/en llamada via Asterisk PJSIP
- **Análisis de spam**: Detección heurística de números sospechosos
- **Reportes HTML/PDF**: Generación con branding visual profesional (colores corporativos, logo)
- **Análisis cognitivo nativo**: Sin dependencia de APIs externas de IA
- **Seguridad**: Variables de entorno para credenciales, repo público seguro

## Requisitos

- Python 3.10+
- `bash`, `curl`, `sshpass`
- VitalPBX 4.x con API REST v2 habilitada
- Acceso SSH a las PBX

## Instalación

```bash
git clone https://github.com/camarj/vitalpbx-health-agent.git
cd vitalpbx-health-agent

# Crear virtualenv e instalar dependencias
python3 -m venv .venv
source .venv/bin/activate
pip install weasyprint

# Configurar credenciales
cp .env.example .env
# Editar .env con tus credenciales reales
source .env
```

## Configuración

Edita `.env` con los datos de tus PBX:

```bash
# PBX 1
export VITALPBX_API_KEY_1="tu-api-key"
export VITALPBX_API_BASE_URL_1="https://pbx1.tu-dominio.com"
export VITALPBX_DEFAULT_TENANT_1="vitalpbx"
export VITALPBX_SSH_HOST_1="pbx1.tu-dominio.com"
export VITALPBX_SSH_PORT_1="22"
export VITALPBX_SSH_USER_1="root"
export VITALPBX_SSH_PASS_1="tu-password"

# PBX 2
export VITALPBX_API_KEY_2="tu-api-key"
export VITALPBX_API_BASE_URL_2="https://pbx2.tu-dominio.com"
export VITALPBX_DEFAULT_TENANT_2="vitalpbx"
export VITALPBX_SSH_HOST_2="pbx2.tu-dominio.com"
export VITALPBX_SSH_PORT_2="22"
export VITALPBX_SSH_USER_2="root"
export VITALPBX_SSH_PASS_2="tu-password"
```

> **Seguridad**: `.env` está en `.gitignore` y nunca debe commitearse.

## Uso

### Monitoreo general

```bash
# Monitorear ambas PBX
./scripts/vitalpbx-api.sh PBX-PROD-1 GET /api/v2/tenants
./scripts/vitalpbx-ssh.sh PBX-PROD-1 "df -h"
```

### Health Check de DIDs

```bash
# Análisis de 24h con baseline de 7 días
python3 scripts/did-health-check.py --pbx PBX-PROD-1 --hours 24 --baseline-days 7

# Generar reporte HTML con branding
python3 scripts/report-generator.py \
  --format html \
  --input reports/data-did-health-pbx1.json \
  --template did-health \
  --output reports/did-health-PBX-PROD-1.html
```

### Reporte CDR

```bash
# Consultar CDRs
./scripts/vitalpbx-api.sh PBX-PROD-1 GET /api/v2/cdr "start_date=2025-05-01&end_date=2025-05-13&limit=100"
```

### Generar PDF

```bash
source .venv/bin/activate
python3 scripts/report-generator.py \
  --format pdf \
  --input reports/data-did-health-pbx1.json \
  --template did-health \
  --output reports/did-health-PBX-PROD-1.pdf
```

## Estructura del proyecto

```
vitalpbx-health-agent/
├── .env.example              # Template de variables de entorno
├── .gitignore                # Excluye .env, reports/, logs
├── .vitalpbx-config.json     # Solo nombres de PBX (sin datos sensibles)
├── image/                    # Logos para reportes
├── scripts/
│   ├── did-health-check.py   # Análisis de salud de DIDs
│   ├── report-generator.py   # Generador HTML/PDF con branding
│   ├── vitalpbx-api.sh       # Cliente API REST v2
│   └── vitalpbx-ssh.sh       # Cliente SSH
├── skills/
│   ├── gosmart-brand/        # Branding visual para reportes
│   └── vitalpbx-admin/       # Skill principal de monitoreo
└── reports/                  # Reportes generados (excluido de git)
```

## Skills de Pi (Claude Code)

El proyecto incluye skills para el agente de coding [Pi](https://github.com/earendil-works/pi-coding-agent):

- **`vitalpbx-admin`**: Monitoreo, reportes CDR, estado de extensiones, health check de DIDs, spam
- **`gosmart-brand`**: Generación de reportes HTML/PDF con branding visual

## Seguridad

- **Ninguna credencial en el repositorio**: hosts, URLs, API keys, passwords y tenants están en variables de entorno
- `.env` en `.gitignore`
- `reports/` en `.gitignore` (contiene datos potencialmente sensibles)
- Scripts validan variables de entorno antes de ejecutar

## Health Score de DIDs

El agente replica la lógica del DID Manager para detectar números "quemados":

| Métrica | Fórmula | Umbral crítico |
|---------|---------|----------------|
| **ASR** | answered / calls | < 20% |
| **ACD** | sum_billsec / answered | < 15s |
| **Short Ratio** | short_calls / answered | > 40% |

**Veredictos:**
- `healthy` (score ≥ 70): DID sano
- `degrading` (40-69): Señales de deterioro, monitorear
- `burned` (< 40): Riesgo de spam, rotar DID
- `insufficient_data` (< 30 llamadas): Sin datos suficientes

## Licencia

MIT — Libre para uso y modificación.
