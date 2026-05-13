# Reporte de Monitoreo — {{pbx_name}}

**Fecha:** {{generated_at}}

## Estado de Servicios

| Servicio | Estado | Notas |
|---|---|---|
| Asterisk | {{asterisk_status}} | {{asterisk_uptime}} |
| Apache/HTTP | {{apache_status}} | |
| MariaDB | {{mariadb_status}} | |
| Fail2Ban | {{fail2ban_status}} | |

## Disco

| Partición | Tamaño | Usado | Disponible | % Uso | Estado |
|---|---|---|---|---|---|
{{#disk_partitions}}
| {{mount}} | {{size}} | {{used}} | {{avail}} | {{use_percent}}% | {{status}} |
{{/disk_partitions}}

## Grabaciones

| Métrica | Valor |
|---|---|
| Espacio total grabaciones | {{recordings_size}} |
| Archivos >90 días | {{old_recordings_count}} |

## Asterisk

| Métrica | Valor |
|---|---|
| Uptime | {{asterisk_uptime}} |
| Canales activos | {{active_channels}} |
| Extensiones online | {{online_extensions}} |
| Extensiones offline | {{offline_extensions}} |

## Carga del Sistema

| Métrica | Valor |
|---|---|
| Uptime SO | {{system_uptime}} |
| Load Average | {{loadavg}} |
| Memoria usada | {{memory_used}} / {{memory_total}} |

## Alertas

{{#alerts}}
- **{{severity}}**: {{message}}
{{/alerts}}
{{^alerts}}
- Sin alertas activas.
{{/alerts}}

---
*Monitoreo generado por agente VitalPBX*
