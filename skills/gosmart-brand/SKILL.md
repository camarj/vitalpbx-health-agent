---
name: gosmart-brand
description: >
  Aplicar branding visual de GoSmart PBX a documentos, reportes y presentaciones.
  Usar cuando el usuario diga: "aplica el branding", "con el estilo de GoSmart",
  "colores de GoSmart", "logo de GoSmart", "brand GoSmart", "estilo corporativo",
  "diseño GoSmart", "formato HTML", "formato PDF", o cualquier variación que implique
  dar formato visual profesional con la identidad de GoSmart PBX.
  También activar cuando se generen reportes, informes, dashboards o documentos
  que deban incluir el logo y los colores corporativos.
argument-hint: "[formato: html|pdf]"
disable-model-invocation: false
user-invocable: false
allowed-tools: Read, Write, Bash
---

# GoSmart Brand — Identidad Visual Corporativa

## Colores oficiales

| Rol | Hex | Uso |
|---|---|---|
| **Primary Blue** | `#295BA1` | Headers, títulos, bordes principales, cloud icon |
| **Primary Orange** | `#F18D4C` | Acentos, badges de alerta, iconos WiFi, highlights |
| **Accent Orange Dark** | `#E84E1B` | Alertas críticas, gradientes, énfasis fuerte |
| **Background Light** | `#F8FAFC` | Fondo de página |
| **Card Background** | `#FFFFFF` | Tarjetas, tablas |
| **Text Primary** | `#1E293B` | Texto principal (slate-800) |
| **Text Secondary** | `#64748B` | Texto secundario, metadatos (slate-500) |
| **Border** | `#E2E8F0` | Bordes sutiles (slate-200) |
| **Success** | `#10B981` | Estados OK, online (emerald-500) |
| **Warning** | `#F59E0B` | Estados warning (amber-500) |
| **Danger** | `#EF4444` | Estados críticos, offline (red-500) |

## Tipografía

- **Headings**: `Inter`, `Segoe UI`, `system-ui`, sans-serif
- **Body**: `Inter`, `Segoe UI`, `system-ui`, sans-serif
- **Mono/Datos**: `JetBrains Mono`, `SF Mono`, `Consolas`, monospace

## Logo

- **Ruta desktop logo**: `image/branding-desktop-logo.png`
- **Ruta mobile logo**: `image/branding-mobile-logo.png`
- **Uso**: Siempre en header, ancho máximo 220px, centrado o alineado izquierda
- **Fondo**: Sobre fondo blanco o `#F8FAFC`

## Estilo de reportes

- Encabezado con logo GoSmart PBX + título del reporte + fecha
- Footer con "GoSmart PBX — Reporte Generado por Agente IA" + página
- Tablas con bordes redondeados, filas alternadas `#F8FAFC` / `#FFFFFF`
- Badges de estado: success (verde), warning (ámbar), danger (rojo), info (azul)
- Cards/contenedores con sombra suave y bordes redondeados (8px)
- Secciones separadas por líneas sutiles `#E2E8F0`

## Instrucciones de uso

Cuando se genere cualquier reporte o documento:
1. Leer `references/brand-guide.md` para detalles de implementación CSS
2. Usar `templates/html-base.html` como template base
3. Inyectar contenido dinámico en el bloque `{% content %}`
4. Para PDF: usar el script `scripts/report-generator.py` con `--format pdf`
5. Para HTML: usar `--format html`

## Formato de salida

- Los reportes HTML se guardan en `reports/` con extensión `.html`
- Los reportes PDF se guardan en `reports/` con extensión `.pdf`
- El nombre del archivo debe incluir: tipo-reporte, pbx, fecha
