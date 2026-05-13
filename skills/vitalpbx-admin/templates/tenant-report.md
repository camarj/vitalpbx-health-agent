# Reporte de Números por Tenant — {{pbx_name}}

**Fecha:** {{generated_at}}

## Resumen por Tenant

| Tenant | ID | Habilitado | Extensiones | Sin uso | DIDs | Trunks |
|---|---|---|---|---|---|---|
{{#tenants}}
| {{name}} | {{tenant_id}} | {{enabled}} | {{extension_count}} | {{unused_count}} | {{did_count}} | {{trunk_count}} |
{{/tenants}}

## Detalle de Extensiones sin uso (>30 días sin CDR)

### Tenant: {{tenant_name}}

| Extensión | Nombre | Última llamada | Dispositivos |
|---|---|---|---|
{{#unused_extensions}}
| {{extension}} | {{name}} | {{last_call}} | {{device_count}} |
{{/unused_extensions}}

## DIDs Asignados por Tenant

### Tenant: {{tenant_name}}

| DID | Estado | Ruta |
|---|---|---|
{{#dids}}
| {{number}} | {{status}} | {{route}} |
{{/dids}}

---
*Datos: API REST + DB directa vía SSH*
