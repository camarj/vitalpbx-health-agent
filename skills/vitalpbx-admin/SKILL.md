---
name: vitalpbx-admin
description: >
  Administrar, monitorear y generar reportes para PBX VitalPBX.
  Usar cuando el usuario diga: "monitorea las pbx", "revisa estado de las pbx",
  "genera reporte cdr", "cdr report", "revisa extensiones", "estado de extension",
  "extension offline", "espacio en disco", "disco pbx", "monitor disk",
  "números por tenant", "tenant numbers", "revisa spam", "llamadas spam",
  "números marcados como spam", "extension sin uso", "reporte de llamadas",
  "monitorear vitalpbx", "chequea las pbx", "health check pbx",
  "cantidad de números por tenant", "informe cdr", "revisar pbx".
  También activar para cualquier tarea de administración de PBX VitalPBX
  como consultas API, SSH, reportes de CDR, estado de extensiones,
  monitoreo de disco, o revisión de tenants.
argument-hint: "[acción] [pbx-name] [tenant] [extension]"
disable-model-invocation: false
user-invocable: true
allowed-tools: Read, Bash, Edit, Write
---

# Agente Administrador de VitalPBX

Administra 2 PBX VitalPBX mediante API REST v2 y SSH.
Lee la configuración desde `.vitalpbx-config.json` en el directorio raíz.

## Paso 0: Validar configuración y credenciales

1. Verificar que existe `.vitalpbx-config.json` (solo nombres de PBX y tenants default — **sin hosts, URLs, ni credenciales**).
2. Validar que los scripts `scripts/vitalpbx-api.sh` y `scripts/vitalpbx-ssh.sh` existen y son ejecutables.
3. Verificar que las **variables de entorno** están cargadas:
   - `VITALPBX_API_KEY_1` y `VITALPBX_API_KEY_2`
   - `VITALPBX_API_BASE_URL_1` y `VITALPBX_API_BASE_URL_2`
   - `VITALPBX_DEFAULT_TENANT_1` y `VITALPBX_DEFAULT_TENANT_2`
   - `VITALPBX_SSH_HOST_1` y `VITALPBX_SSH_HOST_2`
   - `VITALPBX_SSH_PASS_1`/`VITALPBX_SSH_KEY_1` (y equivalentes para PBX 2)
4. Si faltan variables, leer [references/env-setup.md](references/env-setup.md) e instruir al usuario a crear `.env` y ejecutar `source .env`.
5. Si se usará SSH por contraseña, verificar que `sshpass` está instalado (`which sshpass`).

## Paso 1: Identificar la tarea solicitada

Basado en el mensaje del usuario, determinar la tarea:

| Intención | Palabras clave | Acción |
|---|---|---|
| Monitoreo general | monitorea, health, estado, chequea, revisa pbx | `monitor` |
| Reporte CDR | cdr, llamadas, reporte de llamadas, historial | `cdr-report` |
| Estado extensiones | extensiones, extension, offline, online, registro | `extension-status` |
| Números por tenant | tenant, números por tenant, cantidad de números, dids | `tenant-numbers` |
| Revisión spam | spam, marcado como spam, llamadas spam, sospechosas | `spam-check` |
| Disco | disco, espacio, disk, monitor disk, df -h | `disk-monitor` |
| Salud de DIDs | did health, salud de dids, dids quemados, burned dids, asr, acd, revisar dids, did degradado | `did-health` |

**Formato de salida**: Si el usuario pide "en PDF", "formato PDF", "HTML", "archivo", usar ese formato.
Default: **HTML** (más rápido, se abre en navegador). Si no especifica, generar ambos (HTML + PDF).

Si no se especifica PBX, ejecutar sobre **AMBAS** PBX configuradas.
Si no se especifica tenant, usar el `default_tenant` de cada PBX.

## Paso 2: Ejecutar la acción

### Acción: `monitor`

Para cada PBX:
1. Leer referencia [references/disk-monitor.md](references/disk-monitor.md)
2. Ejecutar SSH: `df -h`, `free -h`, `uptime`, `systemctl status asterisk mariadb httpd fail2ban`
3. Ejecutar SSH: `asterisk -rx "core show uptime"`, `asterisk -rx "core show channels count"`
4. Obtener extensiones vía API: `GET /api/v2/extensions`
5. Obtener estado PJSIP vía SSH: `asterisk -rx "pjsip show endpoints"`
6. Cruzar datos y construir JSON de datos para el generador
7. Generar reporte con branding GoSmart usando `scripts/report-generator.py`:
   ```bash
   source .venv/bin/activate
   python3 scripts/report-generator.py --format html --input reports/data-monitor-<pbx>.json --template monitor --output reports/monitor-<pbx>-<fecha>.html --title "Monitoreo <pbx>" --subtitle "GoSmart PBX"
   ```
8. Si se pidió PDF o ambos, generar también:
   ```bash
   python3 scripts/report-generator.py --format pdf --input reports/data-monitor-<pbx>.json --template monitor --output reports/monitor-<pbx>-<fecha>.pdf --title "Monitoreo <pbx>" --subtitle "GoSmart PBX"
   ```

### Acción: `cdr-report`

1. Determinar rango de fechas:
   - Si el usuario especifica fechas, usarlas.
   - Si no, usar últimos 7 días.
2. Para cada PBX y tenant:
   - Llamar API: `GET /api/v2/cdr` con `start_date`, `end_date`, `limit=all=true`
   - Leer referencia [references/cdr-queries.md](references/cdr-queries.md) para parámetros
   - Procesar JSON con python3: contar por tipo, disposición, extensiones, top sources
3. Construir JSON de datos y generar reporte con branding GoSmart:
   ```bash
   python3 scripts/report-generator.py --format html --input reports/data-cdr-<pbx>.json --template cdr --output reports/cdr-<pbx>-<tenant>-<fecha>.html --title "Reporte CDR <pbx>" --subtitle "Período: <start> al <end>"
   ```
4. Generar PDF si se solicitó.

### Acción: `extension-status`

1. Para cada PBX y tenant:
   - API: `GET /api/v2/extensions` para obtener lista completa
   - SSH: `asterisk -rx "pjsip show endpoints"` para estado real
   - Si el usuario pidió una extensión específica, filtrar por `extension-id` o número
   - Leer referencia [references/extension-status.md](references/extension-status.md)
2. Cruzar configuración API con estado SSH
3. Generar reporte con branding GoSmart:
   ```bash
   python3 scripts/report-generator.py --format html --input reports/data-ext-<pbx>.json --template extension --output reports/extensions-<pbx>-<tenant>-<fecha>.html --title "Estado de Extensiones <pbx>"
   ```
4. Generar PDF si se solicitó.

### Acción: `tenant-numbers`

1. Para cada PBX:
   - API: `GET /api/v2/tenants` para listar tenants
   - Para cada tenant:
     - API: `GET /api/v2/extensions` (con header tenant) para contar extensiones
     - SSH: consultar DB `ombutel` para obtener DIDs asignados
     - SSH: consultar CDR reciente para identificar extensiones sin uso
   - Leer referencia [references/tenant-numbers.md](references/tenant-numbers.md)
2. Generar reporte con branding GoSmart:
   ```bash
   python3 scripts/report-generator.py --format html --input reports/data-tenant-<pbx>.json --template tenant --output reports/tenants-<pbx>-<fecha>.html --title "Números por Tenant <pbx>"
   ```
3. Generar PDF si se solicitó.

### Acción: `spam-check`

1. Para cada PBX y tenant:
   - API: `GET /api/v2/cdr` últimos 7 días, `calltype=2`, `limit=all=true`
   - Procesar con python3:
     - Contar llamadas por source
     - Filtrar llamadas con `billsec <= 3` y disposition `ANSWERED`/`NO ANSWER`
     - Detectar repetición (>5 llamadas en 24h desde mismo origen)
   - SSH: revisar si existe tabla de blacklist/spam en DB `ombutel`
   - Leer referencia [references/spam-check.md](references/spam-check.md)
2. Generar reporte con branding GoSmart:
   ```bash
   python3 scripts/report-generator.py --format html --input reports/data-spam-<pbx>.json --template spam --output reports/spam-check-<pbx>-<tenant>-<fecha>.html --title "Revisión Spam <pbx>"
   ```
3. Generar PDF si se solicitó.

### Acción: `did-health`

1. Para cada PBX:
   - Leer referencia [references/did-health.md](references/did-health.md)
   - SSH: Consultar DIDs desde `ombutel.ombu_tenant_dids`
   - SSH: Consultar CDRs outbound desde `asterisk.cdr` (calltype=3)
   - Ejecutar `scripts/did-health-check.py` con ventana deseada (default 24h) y baseline (default 7 días)
   - Calcular ASR, ACD, Short Ratio para cada DID
   - Calcular Health Score (0-100) con la misma lógica del DID Manager:
     - ASR < 20%: -35, < 40%: -15
     - ACD < 15s: -30, < 45s: -10
     - Short Ratio > 40%: -30, > 15%: -10
     - Comparación vs baseline si hay suficientes datos
   - Veredictos: healthy (>=70), degrading (40-69), burned (<40), insufficient_data
2. **Análisis Cognitivo (Claude nativo)** — NO usar OpenAI. Leer el JSON generado y, usando el propio razonamiento del agente, generar:
   - `diagnosis`: interpretación del patrón de métricas (¿es crónico? ¿agudo? ¿mejorando?)
   - `risk_assessment`: nivel de riesgo y probabilidad de quemarse
   - `recommendations`: 4-6 acciones específicas basadas en los datos
   - `action_plan`: timeline priorizado (HOY → 48h → 1 semana)
   - Inyectar el objeto `ai_analysis` en el JSON del reporte
3. Generar reporte con branding GoSmart:
   ```bash
   python3 scripts/report-generator.py --format html --input reports/data-did-health-<pbx>.json --template did-health --output reports/did-health-<pbx>-<fecha>.html --title "Salud de DIDs <pbx>"
   ```
4. Generar PDF si se solicitó.
5. Mostrar DIDs quemados primero, luego degradados, luego healthy.

### Acción: `disk-monitor`

1. Para cada PBX:
   - SSH: `df -h` y parsear con awk para identificar umbrales
   - SSH: `du -sh /var/spool/asterisk/monitor/`
   - SSH: `find /var/spool/asterisk/monitor/ -type f -mtime +90 | wc -l`
   - Leer referencia [references/disk-monitor.md](references/disk-monitor.md)
2. Alertar si alguna partición >80% (warning) o >90% (critical)
3. Generar reporte con branding GoSmart (template `monitor`) si se solicita visualización.

## Paso 3: Generar reportes con branding GoSmart

1. Activar skill `gosmart-brand` para aplicar formato visual.
2. Para cada reporte generado:
   - Construir JSON de datos estructurados (ver `scripts/report-generator.py`)
   - Generar HTML con branding GoSmart (logo, colores #295BA1 y #F18D4C, tipografía Inter)
   - Si se solicitó PDF, generar vía weasyprint
   - Guardar en `reports/` con nombre descriptivo
3. Mostrar resumen ejecutivo al usuario en el chat.
4. Indicar rutas de los reportes generados (HTML y/o PDF).
5. Si hay alertas críticas (servicio caído, disco >90%, extensiones offline masivas), destacarlas primero.

## Manejo de errores

- **Variables de entorno faltantes**: Si falta `VITALPBX_API_KEY_N` o `VITALPBX_SSH_PASS_N`/`VITALPBX_SSH_KEY_N`, indicar claramente qué variable falta y cómo configurarla (`source .env`).
- **sshpass no instalado**: Si se usa contraseña SSH y `sshpass` no está disponible, instruir al usuario a instalarlo: `brew install sshpass`.
- **API key inválida**: Si la API devuelve 403/401, informar que la API key está incorrecta o expirada.
- **SSH falla**: Si `vitalpbx-ssh.sh` devuelve timeout o auth error, reportar que no se puede acceder por SSH y que debe verificar password/key, IP o puerto.
- **Endpoint no disponible**: Si VitalPBX responde 404 en un endpoint, anotar que esa funcionalidad no está disponible en esa versión.
- **Sin datos CDR**: Si no hay registros, reportar claramente "Sin llamadas en el período solicitado".

## Requisitos de calidad

- Siempre iterar sobre **AMBAS** PBX a menos que el usuario especifique una.
- Para SSH, usar timeout de 10 segundos para no bloquear.
- Para API, usar `--max-time 60` en curl.
- Las credenciales **nunca** se escriben en archivos de reporte ni se exponen en logs.
- Los reportes deben incluir timestamp, nombre de PBX, y branding GoSmart.
- No incluir passwords ni API keys en los reportes generados.
- Si una PBX falla, continuar con la otra y reportar el fallo al final.
- Para PDF: activar `.venv` antes de ejecutar report-generator.py.
- Si weasyprint falla, generar solo HTML y notificar al usuario.
