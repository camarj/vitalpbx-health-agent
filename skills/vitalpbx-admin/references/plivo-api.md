# API de Plivo — Referencia

Cliente para consultar la API REST de Plivo (Zentrunk/SIP Trunking).
Usa Basic Auth con AUTH_ID y AUTH_TOKEN desde variables de entorno.

## Modelo de seguridad: Variables de entorno

**Ningún dato sensible se guarda en archivos del repo.**

Las credenciales se leen exclusivamente desde **variables de entorno**:

| Variable | Cuenta 1 | Cuenta N | Descripción |
|---|---|---|---|
| Auth ID | `PLIVO_AUTH_ID_1` | `PLIVO_AUTH_ID_N` | ID de autenticación de Plivo (ej: `MAXXXX...`) |
| Auth Token | `PLIVO_AUTH_TOKEN_1` | `PLIVO_AUTH_TOKEN_N` | Token de autenticación |

### Configuración rápida

```bash
# En .env
export PLIVO_AUTH_ID_1="MAXXXXXXXXXXXXXXXXXXXX"
export PLIVO_AUTH_TOKEN_1="tu-auth-token"
```

El archivo `.vitalpbx-config.json` solo contiene nombres descriptivos de cuentas — **sin credenciales**:

```json
{
  "plivo_accounts": [
    { "name": "PLIVO-MAIN", "description": "Cuenta principal" }
  ]
}
```

## Script: `scripts/plivo-api.sh`

```bash
./scripts/plivo-api.sh <ACCOUNT_NAME> <METHOD> <ENDPOINT> [QUERY_STRING]
```

### Ejemplos

```bash
# Saldo de cuenta
./scripts/plivo-api.sh PLIVO-MAIN GET /v1/Account/

# Listar CDRs outbound de los últimos 7 días
./scripts/plivo-api.sh PLIVO-MAIN GET /v1/Account/Zentrunk/Call/ "call_direction=outbound&end_time__gte=2024-01-01 00:00&limit=20"

# CDRs hacia un destino específico
./scripts/plivo-api.sh PLIVO-MAIN GET /v1/Account/Zentrunk/Call/ "to_number__startswith=54911&limit=20&offset=0"

# Detalle de una llamada específica
./scripts/plivo-api.sh PLIVO-MAIN GET /v1/Account/Zentrunk/Call/90b6eb07-796c-4d86-a4fd-44ed11667ddb/

# Insights de calidad (RTT, jitter, packet loss, MOS)
./scripts/plivo-api.sh PLIVO-MAIN GET /v1/Account/Zentrunk/Call/90b6eb07-796c-4d86-a4fd-44ed11667ddb/Insights/
```

Salida: JSON de la API seguido de código HTTP en la última línea.
Para parsear solo el JSON:
```bash
./scripts/plivo-api.sh PLIVO-MAIN GET /v1/Account/ | sed '$d' | python3 -m json.tool
```

### Nota sobre el endpoint

El script resuelve automáticamente el `{auth_id}` en el endpoint.
Podés usar `{auth_id}` como placeholder o directamente rutas relativas a `/v1/Account/`:

```bash
# Ambas formas son equivalentes:
./scripts/plivo-api.sh PLIVO-MAIN GET /v1/Account/{auth_id}/
./scripts/plivo-api.sh PLIVO-MAIN GET /v1/Account/
```

## Endpoints disponibles

### 1. Datos de cuenta (incluye saldo)

```
GET /v1/Account/{auth_id}/
```

**Campos clave de la respuesta:**
| Campo | Descripción |
|---|---|
| `cash_credits` | Saldo disponible en USD |
| `billing_mode` | `prepaid` o `postpaid` |
| `auto_recharge` | Si tiene recarga automática |
| `account_type` | `standard` o `developer` |
| `name` | Nombre del titular |
| `address`, `city`, `state` | Dirección fiscal |

**Ejemplo de respuesta:**
```json
{
  "cash_credits": "45.23000",
  "billing_mode": "prepaid",
  "auto_recharge": false,
  "account_type": "standard",
  "name": "Empresa SA",
  "city": "Buenos Aires"
}
```

### 2. Listar CDRs (Call Detail Records)

```
GET /v1/Account/{auth_id}/Zentrunk/Call/
```

**Parámetros de filtro (query string):**

| Parámetro | Descripción | Ejemplo |
|---|---|---|
| `call_direction` | `inbound` o `outbound` | `call_direction=outbound` |
| `from_number` | Número origen (exacto o prefijo) | `from_number=+5411...` |
| `to_number__startswith` | Prefijo de destino | `to_number__startswith=54911` |
| `bill_duration__gt` | Duración facturada mayor a N segundos | `bill_duration__gt=30` |
| `bill_duration__lt` | Duración facturada menor a N segundos | `bill_duration__lt=5` |
| `end_time__gte` | Llamadas desde fecha (UTC) | `end_time__gte=2024-06-01 00:00` |
| `end_time__lte` | Llamadas hasta fecha (UTC) | `end_time__lte=2024-06-07 23:59` |
| `hangup_source` | Quién colgó: `customer`, `carrier`, `zentrunk` | `hangup_source=carrier` |
| `limit` | Resultados por página (max 20) | `limit=20` |
| `offset` | Offset de paginación | `offset=0` |

**Campos clave de cada CDR:**
| Campo | Descripción |
|---|---|
| `call_uuid` | ID único de la llamada |
| `from_number` | Caller ID |
| `to_number` | Destino |
| `call_direction` | `inbound` o `outbound` |
| `call_duration` | Duración real en segundos |
| `bill_duration` | Duración facturada en segundos |
| `total_amount` | Costo total en USD |
| `total_rate` | Tarifa por minuto |
| `initiation_time` | Inicio (UTC) |
| `answer_time` | Contestada (UTC) |
| `end_time` | Fin (UTC) |
| `hangup_cause_name` | Causa de desconexión |
| `hangup_source` | Quién colgó |
| `from_country`, `to_country` | Países ISO2 |

### 3. Detalle de una llamada

```
GET /v1/Account/{auth_id}/Zentrunk/Call/{call_uuid}/
```

Mismos campos que el listado, pero para una llamada específica.

### 4. Insights de calidad

```
GET /v1/Account/{auth_id}/Zentrunk/Call/{call_uuid}/Insights/
```

**Campos clave:**
| Campo | Descripción | Rango ideal |
|---|---|---|
| `rtt` | Round-trip time (ms) | < 100ms |
| `jitter` | Variación de latencia (ms) | < 30ms |
| `packet_loss` | Pérdida de paquetes (%) | 0% |
| `post_dial_delay` | Delay hasta ringing (ms) | < 2000ms |
| `plivo_quality_score` | Puntaje MOS (1-5) | > 3.0 |
| `from.carrier`, `to.carrier` | Carriers origen/destino | |
| `hangup_cause` | Causa de desconexión | |
| `hangup_source` | Quién colgó | |

**Guía de calidad:**
| Score | Calidad |
|---|---|
| 4.0 - 5.0 | Excelente |
| 3.0 - 4.0 | Buena |
| 2.0 - 3.0 | Regular |
| 1.0 - 2.0 | Pobre |

## Paginación

La API de Plivo devuelve máximo 20 resultados por página.
Para obtener todos los CDRs de un período, hay que paginar:

```bash
# Página 1
./scripts/plivo-api.sh PLIVO-MAIN GET /v1/Account/Zentrunk/Call/ "end_time__gte=2024-06-01 00:00&limit=20&offset=0"

# Página 2
./scripts/plivo-api.sh PLIVO-MAIN GET /v1/Account/Zentrunk/Call/ "end_time__gte=2024-06-01 00:00&limit=20&offset=20"
```

El campo `meta.total_count` indica el total de resultados.
Iterar hasta que `offset >= total_count`.

## Manejo de errores

| Código HTTP | Significado | Acción |
|---|---|---|
| 200 | OK | Procesar JSON |
| 401 | Auth ID o Token inválido | Verificar credenciales en `.env` |
| 404 | Endpoint o recurso no encontrado | Verificar call_uuid o ruta |
| 429 | Rate limit excedido | Esperar y reintentar |
| 000 | Error de conexión | Verificar conectividad a `api.plivo.com` |

Si la respuesta no es 200, reportar:
- Cuenta Plivo afectada
- Endpoint consultado
- Código HTTP y mensaje de error
- Sugerir verificar `source .env`

## Costo por Tenant (cruce Plivo ↔ VitalPBX)

Para calcular cuánto gastó cada tenant de VitalPBX en llamadas Plivo, usar el script `scripts/plivo-tenant-cost.py`.

### Funcionamiento

El script aplica atribución híbrida en este orden:
1. **trunk_domain**: si el CDR tiene un `trunk_domain` configurado en `trunk_mapping` del config, se atribuye a ese tenant
2. **DID (from_number)**: consulta la DB de VitalPBX para saber qué tenant es dueño del DID usado como caller ID
3. **sin_asignar**: si no matchea por ninguno de los dos métodos

### Uso

```bash
# Ver resumen en consola
python3 scripts/plivo-tenant-cost.py \
    --account PLIVO-MAIN \
    --start "2024-06-01 00:00" \
    --end "2024-06-11 23:59" \
    --pbx PBX-PROD-1 \
    --output summary

# Generar JSON para reporte
python3 scripts/plivo-tenant-cost.py \
    --account PLIVO-MAIN \
    --start "2024-06-01 00:00" \
    --end "2024-06-11 23:59" \
    --pbx PBX-PROD-1 \
    --output json \
    --output-file reports/data-plivo-tenant-cost.json
```

### Configuración de trunk_mapping

En `.vitalpbx-config.json`, dentro de cada cuenta Plivo:
```json
{
  "name": "PLIVO-MAIN",
  "trunk_mapping": {
    "93667062664669661.zt.plivo.com": "vitalpbx",
    "93667062664669662.zt.plivo.com": "ventas"
  }
}
```

El `trunk_domain` se puede obtener de los CDRs de Plivo (campo `trunk_domain` en cada CDR).
Este mapeo es **opcional** — si no se configura, el script usa solo atribución por DID.

### Requisitos

- Acceso SSH a la PBX para consultar MySQL (`tenant_inbound_numbers`)
- Variables de entorno cargadas (`source .env`)
- Credenciales de Plivo y VitalPBX configuradas

## Fechas

Todas las fechas en la API de Plivo están en **UTC**.
Formato: `YYYY-MM-DD HH:MM:SS` o `YYYY-MM-DD HH:MM`.

Para convertir desde hora local (Argentina GMT-3):
```bash
# Si querés CDRs desde las 00:00 de Argentina del 1 de junio:
# UTC = local + 3h → 2024-06-01 03:00:00
./scripts/plivo-api.sh PLIVO-MAIN GET /v1/Account/Zentrunk/Call/ "end_time__gte=2024-06-01 03:00"
```
