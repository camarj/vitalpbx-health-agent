# Monitoreo de Disco y Sistema

## Métricas clave vía SSH

### Espacio en disco
```bash
df -h
```
Columnas relevantes: `Size`, `Used`, `Avail`, `Use%`, `Mounted on`

Alertar si alguna partición supera el umbral configurado (default 80% warning, 90% critical).

### Espacio de grabaciones
```bash
du -sh /var/spool/asterisk/monitor/
du -sh /var/lib/asterisk/sounds/custom/
find /var/spool/asterisk/monitor/ -type f -mtime +90 | wc -l
```

### Uso de memoria
```bash
free -h
```

### Carga del sistema
```bash
uptime
cat /proc/loadavg
```

### Servicios críticos
```bash
systemctl status asterisk
systemctl status httpd    # o apache2
systemctl status mariadb
systemctl status fail2ban
```

### Procesos de Asterisk
```bash
asterisk -rx "core show uptime"
asterisk -rx "core show channels count"
```

## Parseo automatizado de `df -h`

Extraer porcentajes y comparar contra umbrales:
```bash
df -h | awk 'NR>1 {
  gsub(/%/,"",$5)
  if ($5 >= 90) print "CRITICAL", $6, $5 "%"
  else if ($5 >= 80) print "WARNING", $6, $5 "%"
  else print "OK", $6, $5 "%"
}'
```

## Reporte de monitoreo

Para cada PBX generar:
- Estado de servicios (running/stopped)
- Uso de disco por partición
- Uso de grabaciones
- Uptime de Asterisk
- Canales activos
- Carga CPU

Estructura del reporte:
```
# Monitoreo PBX: <nombre>
- Fecha: ...
- Uptime sistema: ...
- Uptime Asterisk: ...

## Disco
| Partición | Uso | Estado |
| / | 45% | OK |
| /var | 87% | WARNING |

## Grabaciones
- Total usado: 45GB
- Archivos >90 días: 1,240

## Servicios
| Servicio | Estado |
| asterisk | running |
| mariadb  | running |
```
