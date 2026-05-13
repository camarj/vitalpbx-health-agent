# Estado de Extensiones — {{pbx_name}} — {{tenant_name}}

**Fecha:** {{generated_at}}

## Resumen

| Métrica | Valor |
|---|---|
| Total extensiones | {{total_extensions}} |
| Con dispositivo PJSIP | {{pjsip_count}} |
| Con dispositivo SIP | {{sip_count}} |
| Online | {{online_count}} |
| Offline | {{offline_count}} |
| En llamada | {{inuse_count}} |

## Detalle por Extensión

| Extensión | Nombre | Tecnología | Registro | Estado Llamada | Último CDR |
|---|---|---|---|---|---|
{{#extensions}}
| {{extension}} | {{name}} | {{tech}} | {{reg_status}} | {{call_status}} | {{last_cdr}} |
{{/extensions}}

## Extensiones Offline

{{#offline_extensions}}
- **{{extension}}** ({{name}}) — {{tech}}
{{/offline_extensions}}
{{^offline_extensions}}
- Todas las extensiones están online.
{{/offline_extensions}}

## Extensiones sin CDR reciente (>30 días)

{{#inactive_extensions}}
- **{{extension}}** ({{name}}) — Última llamada: {{last_cdr}}
{{/inactive_extensions}}
{{^inactive_extensions}}
- Todas las extensiones tienen actividad reciente.
{{/inactive_extensions}}

---
*Datos: API REST + Asterisk PJSIP*
