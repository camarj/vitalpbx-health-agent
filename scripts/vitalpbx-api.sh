#!/bin/bash
set -euo pipefail

# vitalpbx-api.sh - Cliente API para VitalPBX v2
# Lee API keys y URLs desde variables de entorno VITALPBX_API_KEY_N y VITALPBX_API_BASE_URL_N
# Uso: ./vitalpbx-api.sh <PBX_NAME> <METHOD> <ENDPOINT> [QUERY_STRING] [TENANT]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
CONFIG_FILE="${PROJECT_DIR}/.vitalpbx-config.json"

PBX_NAME="${1:-}"
METHOD="${2:-GET}"
ENDPOINT="${3:-/api/v2/tenants}"
QUERY="${4:-}"
TENANT="${5:-}"

if [ -z "$PBX_NAME" ]; then
    echo '{"status":"error","message":"Falta argumento PBX_NAME"}'
    exit 1
fi

if [ ! -f "$CONFIG_FILE" ]; then
    echo "{\"status\":\"error\",\"message\":\"No existe configuración: $CONFIG_FILE\"}"
    exit 1
fi

# Extraer índice del PBX desde JSON
python3 -c "
import json, sys
try:
    with open('$CONFIG_FILE') as f:
        config = json.load(f)
    for idx, pbx in enumerate(config.get('pbxs', []), start=1):
        if pbx['name'] == '$PBX_NAME':
            print(idx)
            sys.exit(0)
    sys.exit(1)
except Exception as e:
    print(str(e), file=sys.stderr)
    sys.exit(1)
" > /tmp/vitalpbx_api_$$.txt

if [ $? -ne 0 ]; then
    echo "{\"status\":\"error\",\"message\":\"PBX $PBX_NAME no encontrado o config inválido\"}"
    rm -f /tmp/vitalpbx_api_$$.txt
    exit 1
fi

PBX_IDX=$(sed -n '1p' /tmp/vitalpbx_api_$$.txt)
rm -f /tmp/vitalpbx_api_$$.txt

# Leer API key, base URL y default tenant desde variables de entorno
API_KEY_VAR="VITALPBX_API_KEY_${PBX_IDX}"
API_KEY="${!API_KEY_VAR:-}"

BASE_URL_VAR="VITALPBX_API_BASE_URL_${PBX_IDX}"
BASE_URL="${!BASE_URL_VAR:-}"

DEFAULT_TENANT_VAR="VITALPBX_DEFAULT_TENANT_${PBX_IDX}"
DEFAULT_TENANT="${!DEFAULT_TENANT_VAR:-vitalpbx}"

if [ -z "$API_KEY" ]; then
    echo "{\"status\":\"error\",\"message\":\"Variable de entorno $API_KEY_VAR no definida\"}"
    exit 1
fi

if [ -z "$BASE_URL" ]; then
    echo "{\"status\":\"error\",\"message\":\"Variable de entorno $BASE_URL_VAR no definida\"}"
    exit 1
fi

TENANT="${TENANT:-$DEFAULT_TENANT}"

URL="${BASE_URL}${ENDPOINT}"
if [ -n "$QUERY" ]; then
    if [[ "$ENDPOINT" == *\?* ]]; then
        URL="${URL}&${QUERY}"
    else
        URL="${URL}?${QUERY}"
    fi
fi

# Ejecutar curl
curl -sS --connect-timeout 10 --max-time 60 \
    -H "app-key: ${API_KEY}" \
    -H "tenant: ${TENANT}" \
    -X "$METHOD" \
    -w "\n%{http_code}" \
    "$URL" 2>/dev/null || echo -e "\n000"
