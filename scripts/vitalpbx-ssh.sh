#!/bin/bash
set -euo pipefail

# vitalpbx-ssh.sh - Ejecuta comandos SSH en PBX VitalPBX
# Lee host, puerto, usuario y credenciales desde variables de entorno
# Soporta contraseña (via sshpass) o SSH key
# Uso: ./vitalpbx-ssh.sh <PBX_NAME> "<COMANDO>"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
CONFIG_FILE="${PROJECT_DIR}/.vitalpbx-config.json"

PBX_NAME="${1:-}"
COMMAND="${2:-}"

if [ -z "$PBX_NAME" ] || [ -z "$COMMAND" ]; then
    echo "Uso: $0 <PBX_NAME> <COMANDO>"
    exit 1
fi

if [ ! -f "$CONFIG_FILE" ]; then
    echo "ERROR: No existe $CONFIG_FILE"
    exit 1
fi

# Extraer índice del PBX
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
" > /tmp/vitalpbx_ssh_$$.txt

if [ $? -ne 0 ]; then
    echo "ERROR: PBX $PBX_NAME no encontrado"
    rm -f /tmp/vitalpbx_ssh_$$.txt
    exit 1
fi

PBX_IDX=$(sed -n '1p' /tmp/vitalpbx_ssh_$$.txt)
rm -f /tmp/vitalpbx_ssh_$$.txt

# Leer credenciales desde variables de entorno
PASS_VAR="VITALPBX_SSH_PASS_${PBX_IDX}"
KEY_VAR="VITALPBX_SSH_KEY_${PBX_IDX}"
HOST_VAR="VITALPBX_SSH_HOST_${PBX_IDX}"
PORT_VAR="VITALPBX_SSH_PORT_${PBX_IDX}"
USER_VAR="VITALPBX_SSH_USER_${PBX_IDX}"

SSH_PASS="${!PASS_VAR:-}"
SSH_KEY="${!KEY_VAR:-}"
SSH_HOST="${!HOST_VAR:-}"
SSH_PORT="${!PORT_VAR:-22}"
SSH_USER="${!USER_VAR:-root}"

if [ -z "$SSH_HOST" ]; then
    echo "ERROR: VITALPBX_SSH_HOST_${PBX_IDX} no definida para $PBX_NAME"
    exit 1
fi

SSH_OPTS="-o StrictHostKeyChecking=no -o ConnectTimeout=10 -o BatchMode=no -p ${SSH_PORT}"

# Preferir SSH key si está definida
if [ -n "$SSH_KEY" ]; then
    KEY_PATH="${SSH_KEY/#\~/$HOME}"
    if [ -f "$KEY_PATH" ]; then
        SSH_OPTS="$SSH_OPTS -i ${KEY_PATH}"
        ssh $SSH_OPTS "${SSH_USER}@${SSH_HOST}" "$COMMAND"
        exit $?
    fi
fi

# Si no hay key, usar contraseña via sshpass
if [ -n "$SSH_PASS" ]; then
    if command -v sshpass &>/dev/null; then
        sshpass -p "$SSH_PASS" ssh $SSH_OPTS "${SSH_USER}@${SSH_HOST}" "$COMMAND"
        exit $?
    else
        echo "ERROR: sshpass no está instalado. Instálalo con: brew install sshpass"
        echo "       O configura VITALPBX_SSH_KEY_${PBX_IDX} con la ruta a tu key SSH."
        exit 1
    fi
fi

echo "ERROR: No hay credenciales SSH definidas para $PBX_NAME"
echo "       Define VITALPBX_SSH_PASS_${PBX_IDX} o VITALPBX_SSH_KEY_${PBX_IDX}"
echo "       Asegúrate también de que VITALPBX_SSH_HOST_${PBX_IDX} esté definida."
exit 1
