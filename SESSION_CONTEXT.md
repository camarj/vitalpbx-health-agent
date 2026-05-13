# Session Context — VitalPBX Health Agent
> Checkpoint: 2026-05-13 13:30 UTC
> Estado: ✅ Funcional y publicado en GitHub

---

## 🎯 Resumen del proyecto

Se construyó un agente completo para administrar y monitorear 2 PBX VitalPBX con las siguientes capacidades:

1. Monitoreo general (servicios, disco, memoria, uptime, Asterisk)
2. Reportes CDR (llamadas por tipo, disposición, top extensiones)
3. Estado de extensiones (online/offline/en llamada via PJSIP)
4. Números por tenant (extensiones usadas/no usadas, DIDs)
5. Revisión de spam (heurística sobre CDRs)
6. **Health Check de DIDs** (ASR/ACD/Short Ratio) — réplica del DID Manager de GoSmart
7. Reportes HTML/PDF con branding GoSmart (colores #295BA1 / #F18D4C)
8. **Análisis cognitivo nativo** (Claude, sin OpenAI)

---

## 📂 Estructura del proyecto

```
vpbx-gosmart/
├── .env                          ← 🔒 NO commitear (en .gitignore)
├── .env.example                  ← Template para nuevos usuarios
├── .gitignore                    ← Excluye .env, reports/, .venv/
├── .vitalpbx-config.json         ← Solo nombres de PBX (público seguro)
├── README.md                     ← Documentación completa
├── SESSION_CONTEXT.md            ← Este archivo (checkpoint)
├── image/                        ← 4 logos GoSmart
│   ├── branding-desktop-logo.png
│   ├── branding-desktop_dark-logo.png
│   ├── branding-mobile-logo.png
│   └── branding-mobile_dark-logo.png
├── reports/                      ← 🔒 Excluido de git
│   ├── data-did-health-pbx1.json ← Resultado health check PBX-PROD-1
│   ├── data-did-health-pbx2.json ← Resultado health check PBX-PROD-2
│   ├── did-health-PBX-PROD-1-2026-05-13.html
│   ├── did-health-PBX-PROD-2-2026-05-13.html
│   └── monitor-PBX-PROD-1/2-2026-05-13.html (generados anteriormente)
├── scripts/
│   ├── did-health-check.py       ← Health check de DIDs (SSH + API fallback)
│   ├── report-generator.py       ← Generador HTML/PDF con branding
│   ├── vitalpbx-api.sh           ← Cliente API REST v2
│   └── vitalpbx-ssh.sh           ← Cliente SSH (password o key)
├── .venv/                        ← Virtualenv con weasyprint
└── skills/
    ├── gosmart-brand/
    │   ├── SKILL.md
    │   ├── references/brand-guide.md
    │   └── templates/html-base.html
    └── vitalpbx-admin/
        ├── SKILL.md
        ├── references/
        │   ├── api-client.md
        │   ├── cdr-queries.md
        │   ├── did-health.md
        │   ├── disk-monitor.md
        │   ├── env-setup.md
        │   ├── extension-status.md
        │   ├── spam-check.md
        │   └── tenant-numbers.md
        └── templates/
            ├── cdr-report.md
            ├── extension-report.md
            ├── monitor-report.md
            └── tenant-report.md
```

---

## 🔐 Configuración de variables de entorno (.env)

| Variable | PBX 1 | PBX 2 | Descripción |
|---|---|---|---|
| `VITALPBX_API_KEY_N` | ✅ | ✅ | API key VitalPBX |
| `VITALPBX_API_BASE_URL_N` | ✅ | ✅ | URL base API (https://...) |
| `VITALPBX_DEFAULT_TENANT_N` | ✅ | ✅ | Tenant default |
| `VITALPBX_SSH_HOST_N` | ✅ | ✅ | Host SSH |
| `VITALPBX_SSH_PORT_N` | ✅ | ✅ | Puerto SSH (22) |
| `VITALPBX_SSH_USER_N` | ✅ | ✅ | Usuario SSH (root) |
| `VITALPBX_SSH_PASS_N` | ✅ | ✅ | Password SSH |

**Archivos sensibles que NO están en git:** `.env`, `reports/`, `.venv/`, PDFs, logs

---

## 📡 Estado de conectividad (última verificación)

### PBX-PROD-1 `vpbx1.gosmartpbx.com`
- **API REST**: ✅ HTTP 200 — 15 tenants detectados
- **SSH**: ✅ Funcionando (intermitente por rate limiting, IP pública: 181.199.42.88)
- **Uptime**: 56 días (sistema), 8 semanas 22h (Asterisk)
- **Tenants**: vitalpbx, soyrebeca, cambridge, interlife, serenity, centro_de_ayuda_hispano, gtc, agent_master, bty_travel, latin_prime, tenant_global-insurance, oml, invictus_group, vitalshield, om

### PBX-PROD-2 `vpbx3a.gosmartpbx.com`
- **API REST**: ✅ HTTP 200 — 10 tenants detectados
- **SSH**: ✅ Funcionando
- **Uptime**: 118 días (sistema), 16 semanas 6d (Asterisk)
- **Tenants**: vitalpbx, dosreis, tenant_hispano_ayuda, fdc_insurance, empoware, hunity, pbx_roney, ay_insurance

---

## 📊 Reportes generados en esta sesión

### PBX-PROD-1
- `monitor-PBX-PROD-1-2026-05-13.html` — Monitoreo general
- `did-health-PBX-PROD-1-2026-05-13.html` — Health check DIDs
  - 1 DID healthy (+1 954 839-8866, score 90)
  - 1 DID degrading (+1 786 693-5243, score 55, short ratio 69%)
  - 57 DIDs insufficient_data

### PBX-PROD-2
- `monitor-PBX-PROD-2-2026-05-13.html` — Monitoreo general
- `did-health-PBX-PROD-2-2026-05-13.html` — Health check DIDs
  - 1 DID degrading (+1 305 507-1933, score 60, short ratio 70%)
  - 61 DIDs insufficient_data

---

## 🛠️ Cómo reanudar en otra sesión

### 1. Activar entorno
```bash
cd /Users/camarj/Documents/Proyectos/vpbx-gosmart
source .env
source .venv/bin/activate
```

### 2. Verificar conectividad
```bash
./scripts/vitalpbx-api.sh PBX-PROD-1 GET /api/v2/tenants | sed '$d' | python3 -m json.tool
./scripts/vitalpbx-ssh.sh PBX-PROD-1 "uptime"
```

### 3. Ejecutar tareas
```bash
# Health check DIDs (24h)
python3 scripts/did-health-check.py --pbx PBX-PROD-1 --hours 24 --baseline-days 7

# Generar reporte HTML
python3 scripts/report-generator.py --format html \
  --input reports/data-did-health-pbx1.json \
  --template did-health \
  --output reports/did-health-PBX-PROD-1.html

# Generar reporte PDF
python3 scripts/report-generator.py --format pdf \
  --input reports/data-did-health-pbx1.json \
  --template did-health \
  --output reports/did-health-PBX-PROD-1.pdf
```

---

## 🎯 Skills de Pi disponibles

| Skill | Activación | Descripción |
|---|---|---|
| `vitalpbx-admin` | "monitorea las pbx", "revisa estado", "genera reporte cdr", "dids quemados", "health check dids" | Administra PBX: monitoreo, CDR, extensiones, tenants, spam, DID health |
| `gosmart-brand` | "aplica branding", "formato HTML", "formato PDF", "colores GoSmart" | Genera reportes con branding visual |

---

## 🔧 Pendientes / Mejoras futuras

1. **Agregar README al skill de pi** para que el agente recuerde la estructura
2. **Dashboard web** (Next.js como el DID Manager original) para visualización en tiempo real
3. **Scheduling automático** (cron) para health checks periódicos
4. **Alertas por email/Slack** cuando un DID baje a "burned"
5. **Comparación entre PBX** — análisis cruzado de rendimiento
6. **AI Analysis mejorado** — agregar detección de patrones de uso ineficiente
7. **Exportar a CSV/Excel** además de HTML/PDF
8. **Webhooks** para integración con sistemas externos
9. **Dockerizar** para deployment fácil
10. **Tests unitarios** para los scripts

---

## 📝 Notas del desarrollador

- El script `did-health-check.py` usa **SSH como primario** y **API REST como fallback** cuando SSH falla (rate limiting, puerto bloqueado, etc.)
- El análisis cognitivo (AI) se inyecta como campo `ai_analysis` en el JSON antes de generar el reporte HTML
- El logo `branding-desktop_dark-logo.png` se usa en el header oscuro (gradiente azul)
- WeasyPrint requiere el virtualenv activado para generar PDFs
- La IP pública del agente es **181.199.42.88** — puede ser baneada por fail2ban en las PBX

---

## 🔗 Enlaces

- **Repo GitHub**: https://github.com/camarj/vitalpbx-health-agent
- **API VitalPBX**: https://documenter.getpostman.com/view/5481262/2s935hQmgP
- **Proyecto DID Manager original**: /Users/camarj/Documents/Proyectos/gosmart-did-manager
