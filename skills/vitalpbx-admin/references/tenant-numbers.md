# Números por Tenant

## Listar Tenants

`GET /api/v2/tenants`

Respuesta:
```json
{
  "status": "success",
  "data": [
    {
      "tenant_id": 1,
      "name": "vitalpbx",
      "description": "My PBX",
      "default": true,
      "enabled": true
    }
  ]
}
```

## Detalle de Tenant

`GET /api/v2/tenants/{id}`

Respuesta:
```json
{
  "tenant_id": 1,
  "name": "vitalpbx",
  "description": "My PBX",
  "default": true,
  "path": "43b4298b09648469",
  "prefix": null,
  "enabled": true
}
```

## Inbound Numbers (DIDs)

**IMPORTANTE:** La API NO tiene endpoint GET directo para inbound_numbers de un tenant.
Los endpoints disponibles son:
- `PATCH /api/v2/tenants/{id}/inbound_numbers` - Agregar DIDs
- `DELETE /api/v2/tenants/{id}/inbound_numbers` - Eliminar DIDs

Para **leer** los DIDs asociados a un tenant, se deben obtener indirectamente:
1. Revisar las rutas entrantes (inbound routes) si estuvieran expuestas
2. O usar SSH para consultar la base de datos de VitalPBX

### SSH: Consultar DIDs en DB

```bash
mysql -u root ombutel -e "SELECT tenant_id, number FROM tenant_inbound_numbers WHERE tenant_id = {tenant_id};"
```

O para todos los tenants:
```bash
mysql -u root ombutel -e "SELECT t.name, tin.number FROM tenants t JOIN tenant_inbound_numbers tin ON t.tenant_id = tin.tenant_id ORDER BY t.name;"
```

### SSH: Contar extensiones por tenant desde DB

```bash
mysql -u root ombutel -e "SELECT tenant_id, COUNT(*) as total FROM extensions GROUP BY tenant_id;"
```

### SSH: Extensiones sin actividad reciente (últimos N días)

```bash
mysql -u root ombutel -e "SELECT e.extension, e.name, MAX(c.calldate) as last_call FROM extensions e LEFT JOIN cdr c ON e.extension = c.source OR e.extension = c.destination WHERE e.tenant_id = {tenant_id} GROUP BY e.extension;"
```

## Estrategia de reporte

Para cada PBX:
1. Listar todos los tenants vía API
2. Para cada tenant:
   a. Contar extensiones vía API (`/api/v2/extensions` con header tenant)
   b. Contar/obtener DIDs vía SSH/DB
   c. Opcional: marcar extensiones "sin uso" si no tienen CDR reciente
3. Generar tabla resumen:
   - Tenant | Extensiones Total | Extensiones sin uso | DIDs Asignados | Estado

## Extensiones sin uso (heurística)

Una extensión se considera "sin uso" si:
- No tiene CDR en los últimos N días (default 30)
- No tiene dispositivos registrados activos
- Tiene `mailbox` sin mensajes nuevos (opcional)

Usar endpoint CDR con `extensions={ext}` y `start_date={hace N días}` para verificar.
