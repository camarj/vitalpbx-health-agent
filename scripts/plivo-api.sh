#!/bin/bash
set -euo pipefail

# plivo-api.sh - Cliente API para Plivo (Zentrunk/SIP Trunking)
# Lee AUTH_ID y AUTH_TOKEN desde variables de entorno PLIVO_AUTH_ID_N y PLIVO_AUTH_TOKEN_N
# Uso: ./plivo-api.sh <ACCOUNT_NAME> <METHOD> <ENDPOINT> [QUERY_STRING]
#
# Ejemplos:
#   # Saldo de cuenta
#   ./plivo-api.sh PLIVO-MAIN GET /v1/Account/
#
#   # Listar CDRs (últimos 7 días, outbound)
#   ./plivo-api.sh PLIVO-MAIN GET /v1/Account/Zentrunk/Call/ "call_direction=outbound&end_time__gte=2024-01-01 00:00&limit=20"
#
#   # Detalle de una llamada específica
#   ./plivo-api.sh PLIVO-MAIN GET /v1/Account/Zentrunk/Call/90b6eb07-796c-4d86-a4fd-44ed11667ddb/
#
#   # Insights de calidad de una llamada
#   ./plivo-api.sh PLIVO-MAIN GET /v1/Account/Zentrunk/Call/90b6eb07-796c-4d86-a4fd-44ed11667ddb/Insights/

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
CONFIG_FILE="${PROJECT_DIR}/.vitalpbx-config.json"

ACCOUNT_NAME="${1:-}"
METHOD="${2:-GET}"
ENDPOINT="${3:-}"
QUERY="${4:-}"

if [ -z "$ACCOUNT_NAME" ]; then
	echo '{"status":"error","message":"Falta argumento ACCOUNT_NAME"}'
	exit 1
fi

if [ -z "$ENDPOINT" ]; then
	echo '{"status":"error","message":"Falta argumento ENDPOINT"}'
	exit 1
fi

if [ ! -f "$CONFIG_FILE" ]; then
	echo "{\"status\":\"error\",\"message\":\"No existe configuración: $CONFIG_FILE\"}"
	exit 1
fi

# Extraer índice y auth_id de la cuenta Plivo desde JSON
python3 -c "
import json, sys
try:
    with open('$CONFIG_FILE') as f:
        config = json.load(f)
    for idx, acct in enumerate(config.get('plivo_accounts', []), start=1):
        if acct['name'] == '$ACCOUNT_NAME':
            print(str(idx) + ' ' + acct.get('auth_id', ''))
            sys.exit(0)
    sys.exit(1)
except Exception as e:
    print(str(e), file=sys.stderr)
    sys.exit(1)
" >/tmp/plivo_api_$$.txt

if [ $? -ne 0 ]; then
	echo "{\"status\":\"error\",\"message\":\"Cuenta Plivo $ACCOUNT_NAME no encontrada en config\"}"
	rm -f /tmp/plivo_api_$$.txt
	exit 1
fi

ACCT_IDX=$(awk '{print $1}' /tmp/plivo_api_$$.txt)
CONFIG_AUTH_ID=$(awk '{print $2}' /tmp/plivo_api_$$.txt)
rm -f /tmp/plivo_api_$$.txt

# Leer AUTH_ID y AUTH_TOKEN desde variables de entorno
AUTH_ID_VAR="PLIVO_AUTH_ID_${ACCT_IDX}"
AUTH_ID="${!AUTH_ID_VAR:-}"

AUTH_TOKEN_VAR="PLIVO_AUTH_TOKEN_${ACCT_IDX}"
AUTH_TOKEN="${!AUTH_TOKEN_VAR:-}"

if [ -z "$AUTH_ID" ]; then
	echo "{\"status\":\"error\",\"message\":\"Variable de entorno $AUTH_ID_VAR no definida\"}"
	exit 1
fi

if [ -z "$AUTH_TOKEN" ]; then
	echo "{\"status\":\"error\",\"message\":\"Variable de entorno $AUTH_TOKEN_VAR no definida\"}"
	exit 1
fi

# Usar auth_id del config si no se especificó en .env
# (el auth_id del config es opcional; si está en .env tiene prioridad)
EFFECTIVE_AUTH_ID="${AUTH_ID}"

# Construir URL base de Plivo
PLIVO_API_BASE="https://api.plivo.com"

# Si el endpoint no empieza con /v1/Account/, lo prefijamos
# El endpoint ya debe venir con /v1/Account/{auth_id}/... o similar
# Reemplazamos {auth_id} en el endpoint si está presente
ENDPOINT_RESOLVED="${ENDPOINT//\{auth_id\}/$EFFECTIVE_AUTH_ID}"

# Resolver el endpoint:
# - Si contiene {auth_id}, lo reemplazamos
# - Si ya contiene el auth_id real, lo dejamos como está
# - Si no, insertamos el auth_id después de /v1/Account/
ENDPOINT_RESOLVED="${ENDPOINT//\{auth_id\}/$EFFECTIVE_AUTH_ID}"

if [[ "$ENDPOINT_RESOLVED" != *"$EFFECTIVE_AUTH_ID"* ]]; then
	# El endpoint no contiene el auth_id real — hay que insertarlo
	if [[ "$ENDPOINT_RESOLVED" == /v1/Account/* ]]; then
		# Ya tiene /v1/Account/ pero sin auth_id: insertar después
		ENDPOINT_RESOLVED="/v1/Account/${EFFECTIVE_AUTH_ID}/${ENDPOINT_RESOLVED#/v1/Account/}"
	else
		# No tiene /v1/Account/: prefijar todo
		ENDPOINT_RESOLVED="/v1/Account/${EFFECTIVE_AUTH_ID}${ENDPOINT_RESOLVED}"
	fi
fi
# Limpiar doble slash si queda
ENDPOINT_RESOLVED="${ENDPOINT_RESOLVED//\/\///}"

URL="${PLIVO_API_BASE}${ENDPOINT_RESOLVED}"
if [ -n "$QUERY" ]; then
	# Encodear espacios en el query string (la API de Plivo espera %20 o +)
	QUERY="${QUERY// /%20}"
	if [[ "$ENDPOINT_RESOLVED" == *\?* ]]; then
		URL="${URL}&${QUERY}"
	else
		URL="${URL}?${QUERY}"
	fi
fi

# Ejecutar curl con Basic Auth
# Plivo usa Basic Auth: AUTH_ID:AUTH_TOKEN
# --max-time 60 para consultas grandes de CDR
# Seguimos redirects (-L) porque Plivo a veces redirige
curl -sS --connect-timeout 10 --max-time 60 \
	-u "${AUTH_ID}:${AUTH_TOKEN}" \
	-X "$METHOD" \
	-w "\n%{http_code}" \
	"$URL" 2>/dev/null || echo -e "\n000"
