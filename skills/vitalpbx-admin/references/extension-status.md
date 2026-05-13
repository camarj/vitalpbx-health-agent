# Estado de Extensiones

## Configuración vía API

Endpoint: `GET /api/v2/extensions`

Devuelve la configuración de TODAS las extensiones del tenant:
```json
{
  "extension_id": 1,
  "extension": "100",
  "name": "Jhone Doe",
  "email": null,
  "enabled": true,         // NOTA: no existe campo enabled en extensiones
  "tenant_id": 1,
  "devices": [...]
}
```

Endpoint específico: `GET /api/v2/extensions/{extension-id}`

## Estado REAL-TIME de registro (SSH obligatorio)

La API REST NO devuelve si una extensión está registrada online. Para esto usar SSH:

### PJSIP (VitalPBX 4 usa PJSIP por defecto)
```bash
asterisk -rx "pjsip show endpoints" | grep -E "Endpoint|Contact"
```

### SIP Legacy (si aplica)
```bash
asterisk -rx "sip show peers" | grep -v "Monitor"
```

### Interpretar salida PJSIP

```
Endpoint:  100/100                                              Not in use    0 of inf
  Contact:  100/sip:100@192.168.0.10:51701        Avail        7.506
```

- `Avail`: Contacto disponible (online)
- `Unavail`: No disponible (offline)
- `Not in use`: No está en llamada
- `In use`: En llamada
- `Busy`: Ocupado
- `Ringing`: Sonando

## Script recomendado para parsear estado

```bash
asterisk -rx "pjsip show endpoints" | awk '
/Endpoint:/ { ext=$2; state=$3 }
/Contact:/  { contact=$2; status=$(NF-1); print ext, status, contact }
'
```

O más simple para contar online/offline:
```bash
asterisk -rx "pjsip show endpoints" | grep -c "Avail"
asterisk -rx "pjsip show endpoints" | grep -c "Unavail"
```

## Dispositivos de una extensión

`GET /api/v2/extensions/{id}/devices` devuelve los devices configurados:
```json
{
  "device_id": "2",
  "user": "dev-101",
  "technology": "sip",
  "tenant_id": "1"
}
```

## Reporte de estado completo

Para cada PBX y cada tenant:
1. Listar extensiones vía API
2. Obtener estado PJSIP vía SSH
3. Cruzar datos: extension | nombre | technology | reg_status | call_status
4. Reportar extensiones offline o con problemas
