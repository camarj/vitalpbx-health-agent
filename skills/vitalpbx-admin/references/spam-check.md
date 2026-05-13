# Revisión de Spam en Números

## Contexto

VitalPBX NO expone un endpoint API dedicado a "Spam Score" o listas negras de números. La detección de spam debe hacerse mediante heurísticas sobre CDRs y, si existe, revisión del módulo Spam Filter del GUI vía SSH.

## Estrategia 1: Heurística sobre CDRs

Consultar CDRs recientes (últimos 7-30 días) buscando patrones sospechosos:

### Indicadores de spam
1. **Llamadas de duración 0-3 segundos** con disposition `ANSWERED` o `NO ANSWER`
2. **Mismo source llamando repetidamente** (>5 veces en 24h) sin dejar voicemail
3. **Disposición `CONGESTION` o `FAILED` repetida** desde mismo origen
4. **Llamadas entrantes** (`calltype=2`) con source numérico corto o invalido
5. **Disposición `NO ANSWER` + `billsec=0`** en bucle

### Queries CDR útiles

Llamadas cortas entrantes últimos 7 días:
```
start_date=2025-05-06&end_date=2025-05-13&calltype=2&billsec=0,3&limit=all=true
```

Nota: El API CDR de VitalPBX NO tiene filtro directo `billsec`, se debe filtrar post-procesando el JSON.

Llamadas repetidas desde mismo número:
```
start_date=2025-05-06&end_date=2025-05-13&calltype=2&limit=all=true
```
Luego agrupar por `source` y contar ocurrencias con `jq` o python3.

### Script para detectar números spam vía CDR

```bash
# Extraer CDRs últimos 7 días, llamadas entrantes
./scripts/vitalpbx-api.sh PBX-PROD-1 GET /api/v2/cdr "start_date=$(date -v-7d +%Y-%m-%d)&end_date=$(date +%Y-%m-%d)&calltype=2&limit=all=true" | sed '$d' > /tmp/cdr_in.json

# Procesar con python3 para detectar sospechosos
python3 -c "
import json, sys, collections
with open('/tmp/cdr_in.json') as f:
    data = json.load(f)
records = data.get('data', {}).get('result', [])
counters = collections.Counter(r['source'] for r in records if r.get('source'))
short_calls = [r for r in records if r.get('billsec', 0) <= 3 and r.get('disposition') in ('ANSWERED','NO ANSWER')]
print('=== Números con más llamadas (top 20) ===')
for num, count in counters.most_common(20):
    print(f'{num}: {count} llamadas')
print()
print('=== Llamadas cortas sospechosas (<=3s) ===')
for r in short_calls[:20]:
    print(f\"{r['source']} -> {r['destination']} | {r['disposition']} | {r['billsec']}s\")
"
```

## Estrategia 2: Revisar módulo Spam Filter vía SSH

Si VitalPBX tiene activo el módulo Call Screening / Spam Filter, revisar:

```bash
# Revisar si existe tabla o config de spam
mysql -u root ombutel -e "SHOW TABLES LIKE '%spam%';"
mysql -u root ombutel -e "SHOW TABLES LIKE '%block%';"

# Revisar configuración de blacklist si existe
asterisk -rx "database show" | grep -i spam
```

## Estrategia 3: Verificar reputación externa

Para números de salida (outbound DIDs), revisar si están listados en:
- Twilio Lookup (requiere API key)
- Numverify
- LocalCaller.com
- FTCC Do Not Call

Esto requiere conectividad externa y claves de API que deben configurarse aparte.

## Reporte de Spam

Generar reporte con:
- PBX y Tenant afectado
- Número sospechoso
- Cantidad de llamadas
- Duración promedio
- Disposición predominante
- Recomendación: bloquear / monitorear / ignorar
