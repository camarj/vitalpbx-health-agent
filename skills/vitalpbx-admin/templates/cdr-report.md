# Reporte CDR — {{pbx_name}} — {{tenant_name}}

**Período:** {{start_date}} al {{end_date}}  
**Generado:** {{generated_at}}

## Resumen

| Métrica | Valor |
|---|---|
| Total llamadas | {{total_calls}} |
| Llamadas internas | {{internal_calls}} |
| Llamadas entrantes | {{incoming_calls}} |
| Llamadas salientes | {{outgoing_calls}} |
| Llamadas transit | {{transit_calls}} |
| Contestadas | {{answered}} |
| No contestadas | {{no_answer}} |
| Ocupadas | {{busy}} |
| Falladas | {{failed}} |
| Duración total | {{total_duration}} |
| Duración promedio | {{avg_duration}} |

## Top 10 extensiones más activas (por llamadas)

| Extensión | Nombre | Llamadas | Minutos |
|---|---|---|---|
{{#top_extensions}}
| {{extension}} | {{name}} | {{calls}} | {{minutes}} |
{{/top_extensions}}

## Top 10 números entrantes

| Número | Llamadas | Duración total |
|---|---|---|
{{#top_sources}}
| {{source}} | {{calls}} | {{duration}} |
{{/top_sources}}

## Llamadas perdidas (NO ANSWER) últimas 24h

| Fecha | Origen | Destino | Duración |
|---|---|---|---|
{{#missed_calls}}
| {{calldate}} | {{source}} | {{destination}} | {{duration}}s |
{{/missed_calls}}

---
*Datos extraídos de VitalPBX API v2*
