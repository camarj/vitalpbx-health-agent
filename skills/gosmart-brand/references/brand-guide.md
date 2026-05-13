# Guía de Implementación de Brand GoSmart

## CSS Base para reportes HTML

El archivo `templates/html-base.html` contiene el template completo. Acá los tokens clave:

### Variables CSS

```css
:root {
  --gosmart-blue: #295BA1;
  --gosmart-orange: #F18D4C;
  --gosmart-orange-dark: #E84E1B;
  --bg-page: #F8FAFC;
  --bg-card: #FFFFFF;
  --text-primary: #1E293B;
  --text-secondary: #64748B;
  --border-color: #E2E8F0;
  --success: #10B981;
  --warning: #F59E0B;
  --danger: #EF4444;
  --radius: 8px;
  --shadow: 0 1px 3px rgba(0,0,0,0.08), 0 1px 2px rgba(0,0,0,0.04);
  --shadow-lg: 0 10px 15px -3px rgba(0,0,0,0.08), 0 4px 6px -2px rgba(0,0,0,0.04);
}
```

### Componentes

**Header del reporte**
- Fondo: gradiente de `--gosmart-blue` a `#1E3A5F`
- Logo GoSmart: max-width 200px, blanco o versión original sobre fondo claro
- Título: blanco, 24px, weight 700
- Fecha: blanco 80% opacidad, 14px

**Badges de estado**
```css
.badge { display: inline-block; padding: 4px 12px; border-radius: 9999px; font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; }
.badge-success { background: #D1FAE5; color: #065F46; }
.badge-warning { background: #FEF3C7; color: #92400E; }
.badge-danger  { background: #FEE2E2; color: #991B1B; }
.badge-info    { background: #DBEAFE; color: #1E40AF; }
```

**Tablas**
- Width 100%, border-collapse separate, border-spacing 0
- Header: fondo `--gosmart-blue`, texto blanco
- Filas alternadas: `--bg-page` / `--bg-card`
- Celdas: padding 12px 16px, border-bottom 1px `--border-color`
- Bordes redondeados en primera/última fila

**Cards**
- Background: `--bg-card`
- Border-radius: `--radius`
- Box-shadow: `--shadow`
- Padding: 24px
- Border-top: 3px solid `--gosmart-orange` para cards destacadas

**Footer**
- Fondo: `#1E293B`
- Texto: `#94A3B8`
- Altura: 60px
- Contenido: logo pequeño + "GoSmart PBX — Reporte Generado por Agente IA"

## Conversión a PDF

### Opción 1: weasyprint (recomendada)

```bash
cd /Users/camarj/Documents/Proyectos/vpbx-gosmart
source .venv/bin/activate
weasyprint input.html output.pdf
```

Ventajas: CSS3 completo, fuentes web, gráficos SVG.

### Opción 2: wkhtmltopdf (si está instalado)

```bash
wkhtmltopdf --enable-local-file-access --page-size Letter input.html output.pdf
```

### Opción 3: Navegador (fallback)

Abrir HTML en Chrome → Imprimir → Guardar como PDF.

## Assets

| Asset | Ruta relativa al proyecto |
|---|---|
| Logo desktop (fondo claro) | `image/branding-desktop-logo.png` |
| Logo desktop (fondo oscuro) | `image/branding-desktop_dark-logo.png` |
| Logo mobile | `image/branding-mobile-logo.png` |

**Regla de uso del logo:**
- **Header oscuro** (gradiente azul #295BA1 → #1E3A5F): usar `branding-desktop_dark-logo.png` (nube y texto en blanco)
- **Fondo claro** (blanco o #F8FAFC): usar `branding-desktop-logo.png` (nube y texto en azul #295BA1)

En HTML usar rutas absolutas con `file://` o copiar assets a `reports/assets/`.

## Reglas

- Nunca usar colores fuera de la paleta oficial sin justificación.
- El logo siempre debe tener espacio de respiro (padding mínimo 20px).
- No distorsionar el logo (proporción original).
- Fuentes fallback siempre presentes por si no carga Inter.
