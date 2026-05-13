# Análisis de Salud de DIDs (DID Health Check)

## Concepto

Replica la lógica del DID Manager de GoSmart para detectar DIDs "quemados" o en riesgo de ser marcados como spam.

## Métricas calculadas

| Métrica | Fórmula | Umbral crítico | Umbral bajo |
|---------|---------|----------------|-------------|
| **ASR** | answered / calls | < 20% | < 40% |
| **ACD** | sum_billsec / answered | < 15s | < 45s |
| **Short Ratio** | short_calls / answered | > 40% | > 15% |

Short call = llamada con billsec < 6 segundos.

## Health Score (0-100)

El score inicia en 100 y se penaliza:

| Condición | Penalización |
|-----------|-------------|
| ASR < 20% | -35 |
| ASR < 40% | -15 |
| ACD < 15s | -30 |
| ACD < 45s | -10 |
| Short Ratio > 40% | -30 |
| Short Ratio > 15% | -10 |
| ACD cayó 50% vs baseline | -10 |
| Short Ratio subió +20pp vs baseline | -10 |

## Veredictos

| Score | Veredicto | Acción |
|-------|-----------|--------|
| >= 70 | **healthy** | ✅ DID sano |
| 40-69 | **degrading** | ⚠️ Monitorear, revisar rutas |
| < 40 | **burned** | 🔴 Riesgo de spam, rotar DID |
| < 30 llamadas | **insufficient_data** | 📊 No hay datos suficientes |

## Ventanas de análisis

- **Ventana**: Últimas N horas (default: 24h)
- **Baseline**: Período anterior de M días (default: 7 días antes de la ventana)
- **Mínimo de llamadas**: 30 (para calcular score significativo)

## Fuentes de datos

Se consulta directamente la base de datos MariaDB de VitalPBX vía SSH:

### DIDs
```sql
SELECT t.tenant_id, t.name, td.did, td.description
FROM ombutel.ombu_tenant_dids td
JOIN ombutel.ombu_tenants t ON td.tenant_id = t.tenant_id
```

### CDRs outbound
```sql
SELECT src, dst, disposition, duration, billsec, calldate, tenant
FROM asterisk.cdr
WHERE calltype = 3
  AND CHAR_LENGTH(dst) >= 10
  AND calldate > 'YYYY-MM-DD HH:MM:SS'
ORDER BY calldate ASC
```

## Análisis Cognitivo (Claude nativo)

En lugar de llamar a la API de OpenAI, el agente usa su propio razonamiento para analizar los datos:

1. Lee el JSON generado por `did-health-check.py`
2. Identifica patrones: ¿mejora vs baseline? ¿deterioro? ¿crónico?
3. Genera 4 campos en `ai_analysis`:
   - `diagnosis`: Narrativa del estado del DID
   - `risk_assessment`: Nivel de riesgo + probabilidad de spam
   - `recommendations`: Acciones concretas basadas en datos
   - `action_plan`: Timeline priorizado (HOY → 48h → 1 semana)
4. Se inyecta en el JSON y se renderiza en el reporte HTML

## Comparación con DID Manager original

| Aspecto | DID Manager (Next.js) | Agente VitalPBX |
|---------|----------------------|-----------------|
| DB persistente | PostgreSQL local | Sin DB, consulta en tiempo real |
| Scheduling | Workers cron | On-demand por solicitud del usuario |
| Ingestión CDR | Incremental desde last_ingested | Query directa a MariaDB |
| Agregación | did_metrics_hourly (tabla) | En memoria con Python |
| AI Analysis | OpenAI GPT | ✅ **Claude nativo** (sin API key externa) |
| Reportes | Dashboard web | HTML/PDF con branding GoSmart |

## Script

`scripts/did-health-check.py`

```bash
# Análisis de 24h con baseline de 7 días
python3 scripts/did-health-check.py --pbx PBX-PROD-1 --hours 24 --baseline-days 7

# Análisis de un tenant específico
python3 scripts/did-health-check.py --pbx PBX-PROD-1 --tenant interlife --hours 48

# Con output JSON para generar reporte HTML
python3 scripts/did-health-check.py --pbx PBX-PROD-1 --output reports/data-did-health.json
```

## Reporte HTML

```bash
source .venv/bin/activate
python3 scripts/report-generator.py \
  --format html \
  --input reports/data-did-health.json \
  --template did-health \
  --output reports/did-health-PBX-PROD-1.html \
  --title "Salud de DIDs PBX-PROD-1" \
  --subtitle "Análisis ASR/ACD/Short Ratio"
```
