#!/usr/bin/env python3
"""
report-generator.py - Genera reportes HTML y PDF con branding GoSmart PBX
Uso:
  python3 scripts/report-generator.py --format html --input data.json --template monitor --output reports/monitor.html
  python3 scripts/report-generator.py --format pdf --input data.json --template cdr --output reports/cdr.pdf

Templates disponibles: monitor, cdr, extension, tenant, spam
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = PROJECT_DIR / "reports"
TEMPLATES_DIR = PROJECT_DIR / "skills" / "gosmart-brand" / "templates"
IMAGE_DIR = PROJECT_DIR / "image"
HTML_BASE = TEMPLATES_DIR / "html-base.html"

# Brand colors reference
BRAND = {
    "blue": "#295BA1",
    "orange": "#F18D4C",
    "orange_dark": "#E84E1B",
}


def load_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def render_template(template_name: str, data: dict) -> str:
    """Renderiza el contenido interno de un template específico."""
    renderers = {
        "monitor": render_monitor,
        "cdr": render_cdr,
        "extension": render_extension,
        "tenant": render_tenant,
        "spam": render_spam,
        "did-health": render_did_health,
        "plivo-tenant-cost": render_plivo_tenant_cost,
    }
    renderer = renderers.get(template_name, render_monitor)
    return renderer(data)


def _badge(status: str) -> str:
    mapping = {
        "ok": '<span class="badge badge-success">OK</span>',
        "success": '<span class="badge badge-success">OK</span>',
        "online": '<span class="badge badge-success">ONLINE</span>',
        "warning": '<span class="badge badge-warning">WARNING</span>',
        "critical": '<span class="badge badge-danger">CRITICAL</span>',
        "danger": '<span class="badge badge-danger">CRITICAL</span>',
        "error": '<span class="badge badge-danger">ERROR</span>',
        "offline": '<span class="badge badge-danger">OFFLINE</span>',
        "info": '<span class="badge badge-info">INFO</span>',
        "neutral": '<span class="badge badge-neutral">—</span>',
    }
    return mapping.get(status.lower(), f'<span class="badge badge-neutral">{status.upper()}</span>')


def render_monitor(data: dict) -> str:
    parts = []
    pbx = data.get("pbx_name", "PBX")
    alerts = data.get("alerts", [])

    if alerts:
        parts.append('<div class="card">')
        parts.append('<div class="card-header"><div class="icon">!</div><h2>Alertas Activas</h2></div>')
        for alert in alerts:
            severity = alert.get("severity", "warning")
            cls = f"alert-{severity}"
            parts.append(f'<div class="alert {cls}"><div><div class="alert-title">{severity.upper()}</div>{alert.get("message", "")}</div></div>')
        parts.append('</div>')

    # Metrics
    metrics = data.get("metrics", {})
    if metrics:
        parts.append('<div class="metrics-grid">')
        for key, val in metrics.items():
            color = "orange" if "warning" in key.lower() or "critical" in key.lower() else ""
            parts.append(f'<div class="metric {color}"><div class="value">{val}</div><div class="label">{key}</div></div>')
        parts.append('</div>')

    # Disk
    disk = data.get("disk", [])
    if disk:
        parts.append('<div class="card"><div class="card-header"><div class="icon">D</div><h2>Uso de Disco</h2></div>')
        parts.append('<table><thead><tr><th>Partición</th><th>Tamaño</th><th>Usado</th><th>Disponible</th><th>% Uso</th><th>Estado</th></tr></thead><tbody>')
        for part in disk:
            status = part.get("status", "ok")
            parts.append(f'<tr><td>{part.get("mount","—")}</td><td>{part.get("size","—")}</td><td>{part.get("used","—")}</td><td>{part.get("avail","—")}</td><td>{part.get("use_percent","—")}%</td><td>{_badge(status)}</td></tr>')
        parts.append('</tbody></table></div>')

    # Services
    services = data.get("services", [])
    if services:
        parts.append('<div class="card"><div class="card-header"><div class="icon">S</div><h2>Servicios</h2></div>')
        parts.append('<table><thead><tr><th>Servicio</th><th>Estado</th><th>Detalle</th></tr></thead><tbody>')
        for svc in services:
            status = svc.get("status", "unknown")
            parts.append(f'<tr><td>{svc.get("name","—")}</td><td>{_badge(status)}</td><td>{svc.get("detail","—")}</td></tr>')
        parts.append('</tbody></table></div>')

    # Asterisk
    asterisk = data.get("asterisk", {})
    if asterisk:
        parts.append('<div class="card"><div class="card-header"><div class="icon">A</div><h2>Asterisk</h2></div>')
        parts.append('<div class="metrics-grid">')
        for key, val in asterisk.items():
            parts.append(f'<div class="metric"><div class="value">{val}</div><div class="label">{key}</div></div>')
        parts.append('</div></div>')

    return "\n".join(parts)


def render_cdr(data: dict) -> str:
    parts = []
    summary = data.get("summary", {})

    if summary:
        parts.append('<div class="metrics-grid">')
        for key, val in summary.items():
            parts.append(f'<div class="metric"><div class="value">{val}</div><div class="label">{key}</div></div>')
        parts.append('</div>')

    top_ext = data.get("top_extensions", [])
    if top_ext:
        parts.append('<div class="card"><div class="card-header"><div class="icon">E</div><h2>Top Extensiones</h2></div>')
        parts.append('<table><thead><tr><th>Extensión</th><th>Nombre</th><th>Llamadas</th><th>Minutos</th></tr></thead><tbody>')
        for row in top_ext:
            parts.append(f'<tr><td>{row.get("extension","—")}</td><td>{row.get("name","—")}</td><td class="text-right">{row.get("calls","—")}</td><td class="text-right">{row.get("minutes","—")}</td></tr>')
        parts.append('</tbody></table></div>')

    missed = data.get("missed_calls", [])
    if missed:
        parts.append('<div class="card"><div class="card-header"><div class="icon">M</div><h2>Llamadas Perdidas</h2></div>')
        parts.append('<table><thead><tr><th>Fecha</th><th>Origen</th><th>Destino</th><th>Duración</th></tr></thead><tbody>')
        for row in missed:
            parts.append(f'<tr><td>{row.get("calldate","—")}</td><td>{row.get("source","—")}</td><td>{row.get("destination","—")}</td><td class="text-right">{row.get("duration","—")}s</td></tr>')
        parts.append('</tbody></table></div>')

    return "\n".join(parts)


def render_extension(data: dict) -> str:
    parts = []
    summary = data.get("summary", {})
    if summary:
        parts.append('<div class="metrics-grid">')
        for key, val in summary.items():
            color = "danger" if "offline" in key.lower() or "error" in key.lower() else ("success" if "online" in key.lower() else "")
            parts.append(f'<div class="metric {color}"><div class="value">{val}</div><div class="label">{key}</div></div>')
        parts.append('</div>')

    exts = data.get("extensions", [])
    if exts:
        parts.append('<div class="card"><div class="card-header"><div class="icon">X</div><h2>Detalle de Extensiones</h2></div>')
        parts.append('<table><thead><tr><th>Extensión</th><th>Nombre</th><th>Tecnología</th><th>Registro</th><th>Estado</th><th>Último CDR</th></tr></thead><tbody>')
        for row in exts:
            reg = row.get("reg_status", "unknown")
            parts.append(f'<tr><td>{row.get("extension","—")}</td><td>{row.get("name","—")}</td><td>{row.get("tech","—")}</td><td>{_badge(reg)}</td><td>{row.get("call_status","—")}</td><td>{row.get("last_cdr","—")}</td></tr>')
        parts.append('</tbody></table></div>')

    offline = data.get("offline_extensions", [])
    if offline:
        parts.append('<div class="card"><div class="card-header"><div class="icon">!</div><h2>Extensiones Offline</h2></div>')
        parts.append('<ul>')
        for row in offline:
            parts.append(f'<li><strong>{row.get("extension","—")}</strong> ({row.get("name","—")}) — {row.get("tech","—")}</li>')
        parts.append('</ul></div>')

    return "\n".join(parts)


def render_tenant(data: dict) -> str:
    parts = []
    tenants = data.get("tenants", [])
    if tenants:
        parts.append('<div class="card"><div class="card-header"><div class="icon">T</div><h2>Resumen por Tenant</h2></div>')
        parts.append('<table><thead><tr><th>Tenant</th><th>ID</th><th>Habilitado</th><th>Extensiones</th><th>Sin uso</th><th>DIDs</th><th>Trunks</th></tr></thead><tbody>')
        for row in tenants:
            enabled = _badge("success" if row.get("enabled") else "neutral")
            parts.append(f'<tr><td>{row.get("name","—")}</td><td>{row.get("tenant_id","—")}</td><td>{enabled}</td><td class="text-right">{row.get("extension_count","—")}</td><td class="text-right">{row.get("unused_count","—")}</td><td class="text-right">{row.get("did_count","—")}</td><td class="text-right">{row.get("trunk_count","—")}</td></tr>')
        parts.append('</tbody></table></div>')

    unused = data.get("unused_extensions", [])
    if unused:
        parts.append('<div class="card"><div class="card-header"><div class="icon">U</div><h2>Extensiones sin uso (>30 días)</h2></div>')
        parts.append('<table><thead><tr><th>Extensión</th><th>Nombre</th><th>Última llamada</th><th>Dispositivos</th></tr></thead><tbody>')
        for row in unused:
            parts.append(f'<tr><td>{row.get("extension","—")}</td><td>{row.get("name","—")}</td><td>{row.get("last_call","—")}</td><td class="text-right">{row.get("device_count","—")}</td></tr>')
        parts.append('</tbody></table></div>')

    return "\n".join(parts)


def render_did_health(data: dict) -> str:
    parts = []
    summary = data.get("summary", {})
    dids = data.get("dids", [])
    window = data.get("window", {})
    baseline = data.get("baseline", {})

    # Summary metrics
    parts.append('<div class="metrics-grid">')
    for key, val in summary.items():
        emoji = {"healthy": "✅", "degrading": "⚠️", "burned": "🔴", "insufficient_data": "📊"}
        parts.append(f'<div class="metric"><div class="value">{val}</div><div class="label">{emoji.get(key, "")} {key.replace("_", " ").title()}</div></div>')
    parts.append('</div>')

    # DIDs table
    if dids:
        parts.append('<div class="card"><div class="card-header"><div class="icon">D</div><h2>Salud por DID</h2></div>')
        parts.append('<table><thead><tr><th>DID</th><th>Tenant</th><th>Score</th><th>Veredicto</th><th>ASR</th><th>ACD</th><th>Short%</th><th>Llamadas</th><th>Señales</th></tr></thead><tbody>')
        for row in dids:
            verdict = row.get("verdict", "unknown")
            w = row.get("window", {})
            asr_str = f"{w.get('asr',0)*100:.0f}%" if w.get('asr') is not None else "—"
            acd_str = f"{w.get('acd',0):.0f}s" if w.get('acd') is not None else "—"
            short_str = f"{w.get('short_ratio',0)*100:.0f}%" if w.get('short_ratio') is not None else "—"
            calls_str = str(w.get('calls', 0))
            score = row.get('score', 0)
            score_color = 'success' if score >= 70 else ('warning' if score >= 40 else 'danger')
            verdict_badge = _badge(verdict)
            reasons = "; ".join(row.get("reasons", [])[:2])
            parts.append(f'<tr><td>{row.get("did","—")}</td><td>{row.get("tenant_name","—")}</td><td><span class="badge badge-{score_color}">{score}</span></td><td>{verdict_badge}</td><td class="text-right">{asr_str}</td><td class="text-right">{acd_str}</td><td class="text-right">{short_str}</td><td class="text-right">{calls_str}</td><td><small>{reasons}</small></td></tr>')
        parts.append('</tbody></table></div>')

    # Burned/Danger section
    burned = [r for r in dids if r.get("verdict") == "burned"]
    if burned:
        parts.append('<div class="card"><div class="card-header"><div class="icon">!</div><h2>DIDs Quemados (Burned)</h2></div>')
        parts.append('<div class="alert alert-danger"><div><div class="alert-title">Atención</div>Los siguientes DIDs tienen un score &lt; 40 y podrían estar marcados como spam.</div></div>')
        parts.append('<table><thead><tr><th>DID</th><th>Tenant</th><th>Score</th><th>ASR</th><th>ACD</th><th>Short%</th><th>Señales</th></tr></thead><tbody>')
        for row in burned:
            w = row.get("window", {})
            asr_str = f"{w.get('asr',0)*100:.0f}%" if w.get('asr') is not None else "—"
            acd_str = f"{w.get('acd',0):.0f}s" if w.get('acd') is not None else "—"
            short_str = f"{w.get('short_ratio',0)*100:.0f}%" if w.get('short_ratio') is not None else "—"
            reasons = "; ".join(row.get("reasons", []))
            parts.append(f'<tr><td>{row.get("did","—")}</td><td>{row.get("tenant_name","—")}</td><td>{row.get("score",0)}</td><td class="text-right">{asr_str}</td><td class="text-right">{acd_str}</td><td class="text-right">{short_str}</td><td><small>{reasons}</small></td></tr>')
        parts.append('</tbody></table></div>')

    # Degrading section
    degrading = [r for r in dids if r.get("verdict") == "degrading"]
    if degrading:
        parts.append('<div class="card"><div class="card-header"><div class="icon">⚠</div><h2>DIDs en Degradación</h2></div>')
        parts.append('<div class="alert alert-warning"><div><div class="alert-title">Precaución</div>Estos DIDs muestran señales de deterioro (score 40-69).</div></div>')
        parts.append('<table><thead><tr><th>DID</th><th>Tenant</th><th>Score</th><th>ASR</th><th>ACD</th><th>Short%</th><th>Señales</th></tr></thead><tbody>')
        for row in degrading:
            w = row.get("window", {})
            asr_str = f"{w.get('asr',0)*100:.0f}%" if w.get('asr') is not None else "—"
            acd_str = f"{w.get('acd',0):.0f}s" if w.get('acd') is not None else "—"
            short_str = f"{w.get('short_ratio',0)*100:.0f}%" if w.get('short_ratio') is not None else "—"
            reasons = "; ".join(row.get("reasons", []))
            parts.append(f'<tr><td>{row.get("did","—")}</td><td>{row.get("tenant_name","—")}</td><td>{row.get("score",0)}</td><td class="text-right">{asr_str}</td><td class="text-right">{acd_str}</td><td class="text-right">{short_str}</td><td><small>{reasons}</small></td></tr>')
        parts.append('</tbody></table></div>')

    # AI Analysis section
    ai = data.get("ai_analysis", {})
    if ai:
        diagnosis = ai.get("diagnosis", "")
        recommendations = ai.get("recommendations", [])
        risk_assessment = ai.get("risk_assessment", "")
        action_plan = ai.get("action_plan", [])

        if diagnosis or recommendations:
            parts.append('<div class="card" style="border-top: 3px solid #10B981;"><div class="card-header"><div class="icon" style="background:#10B981;">AI</div><h2>Análisis Cognitivo — Agente Claude</h2></div>')

            if diagnosis:
                parts.append(f'<div class="alert alert-info"><div><div class="alert-title">Diagnóstico</div>{diagnosis}</div></div>')

            if risk_assessment:
                parts.append(f'<div class="mt-4"><h3 style="color:#295BA1;font-size:14px;margin-bottom:8px;">🎯 Evaluación de Riesgo</h3><p style="color:#64748B;">{risk_assessment}</p></div>')

            if recommendations:
                parts.append('<div class="mt-4"><h3 style="color:#295BA1;font-size:14px;margin-bottom:8px;">📋 Recomendaciones</h3><ul style="color:#64748B;">')
                for rec in recommendations:
                    parts.append(f'<li style="margin-bottom:6px;">{rec}</li>')
                parts.append('</ul></div>')

            if action_plan:
                parts.append('<div class="mt-4"><h3 style="color:#295BA1;font-size:14px;margin-bottom:8px;">⚡ Plan de Acción Priorizado</h3><ol style="color:#64748B;">')
                for act in action_plan:
                    parts.append(f'<li style="margin-bottom:6px;"><strong>{act}</strong></li>')
                parts.append('</ol></div>')

            parts.append('</div>')

    return "\n".join(parts)


def render_plivo_tenant_cost(data: dict) -> str:
    """Renderiza el reporte de costos Plivo por tenant."""
    parts = []
    tenants_data = data.get("tenants", {})
    global_ = data.get("global", {})
    metadata = data.get("metadata", {})

    # Summary metrics
    parts.append('<div class="metrics-grid">')
    parts.append(f'<div class="metric"><div class="value">\\${global_.get("total_cost", 0):,.2f}</div><div class="label">Costo Total USD</div></div>')
    parts.append(f'<div class="metric"><div class="value">{global_.get("total_minutes", 0):,.0f}</div><div class="label">Minutos</div></div>')
    parts.append(f'<div class="metric"><div class="value">{global_.get("total_calls", 0):,}</div><div class="label">Llamadas</div></div>')
    parts.append(f'<div class="metric"><div class="value">{global_.get("match_rate", 0)}%</div><div class="label">Atribución</div></div>')
    parts.append('</div>')

    # Sort tenants by cost
    sorted_tenants = sorted(tenants_data.items(), key=lambda x: x[1]["total_cost"], reverse=True)

    for tenant_name, tdata in sorted_tenants:
        cost = tdata.get("total_cost", 0)
        minutes = tdata.get("total_minutes", 0)
        calls = tdata.get("total_calls", 0)
        sources = tdata.get("attribution_sources", {})
        dests = tdata.get("by_destination", {})

        is_unassigned = tenant_name == "sin_asignar"
        badge_class = "badge-warning" if is_unassigned else "badge-success"
        badge_text = "Sin asignar" if is_unassigned else tenant_name

        parts.append('<div class="card">')
        parts.append(f'<div class="card-header"><div class="icon">{ "?" if is_unassigned else "T" }</div><h2>{badge_text}</h2><span class="badge {badge_class}">\\${cost:,.2f} USD</span></div>')

        # Tenant metrics
        parts.append('<div class="metrics-grid">')
        parts.append(f'<div class="metric"><div class="value">{minutes:,.1f}</div><div class="label">Minutos</div></div>')
        parts.append(f'<div class="metric"><div class="value">{calls:,}</div><div class="label">Llamadas</div></div>')
        src_str = ", ".join(f"{v} por {k.replace('_',' ')}" for k, v in sources.items()) if sources else "sin datos"
        parts.append(f'<div class="metric"><div class="value" style="font-size:12px;">{src_str}</div><div class="label">Atribución</div></div>')
        parts.append('</div>')

        # Top destinations
        dest_items = list(dests.items())[:10]
        if dest_items:
            parts.append('<table><thead><tr><th>Destino</th><th class="text-right">Costo</th><th class="text-right">Minutos</th><th class="text-right">Llamadas</th></tr></thead><tbody>')
            for dest_key, dd in dest_items:
                parts.append(f'<tr><td>{dest_key}</td><td class="text-right">\\${dd["cost"]:,.2f}</td><td class="text-right">{dd["minutes"]:,.1f}</td><td class="text-right">{dd["calls"]:,}</td></tr>')
            parts.append('</tbody></table>')

        parts.append('</div>')

    # Unmatched warning
    unmatched = global_.get("unmatched_calls", 0)
    if unmatched > 0:
        pct = round(unmatched / max(global_.get("total_calls", 1), 1) * 100, 1)
        parts.append(f'<div class="alert alert-warning"><div><div class="alert-title">⚠️ {unmatched} llamadas sin asignar ({pct}%)</div>Revisá el mapeo trunk_domain en .vitalpbx-config.json o la asignación de DIDs en VitalPBX.</div></div>')

    # Metadata footer
    if metadata:
        parts.append(f'<p style="color:#94a3b8;font-size:12px;margin-top:16px;">Cuenta: {metadata.get("account","—")} | Período: {metadata.get("start_date","—")} → {metadata.get("end_date","—")} (UTC) | PBX: {metadata.get("pbx","—")} | Generado: {metadata.get("generated_at","—")}</p>')

    return "\n".join(parts)


def render_spam(data: dict) -> str:
    parts = []
    suspicious = data.get("suspicious_numbers", [])
    if suspicious:
        parts.append('<div class="card"><div class="card-header"><div class="icon">!</div><h2>Números Sospechosos</h2></div>')
        parts.append('<table><thead><tr><th>Número</th><th>Llamadas</th><th>Duración Promedio</th><th>Disposición</th><th>Recomendación</th></tr></thead><tbody>')
        for row in suspicious:
            rec = row.get("recommendation", "monitorear")
            rec_badge = _badge("danger" if rec == "bloquear" else ("warning" if rec == "monitorear" else "info"))
            parts.append(f'<tr><td>{row.get("number","—")}</td><td class="text-right">{row.get("calls","—")}</td><td class="text-right">{row.get("avg_duration","—")}s</td><td>{row.get("disposition","—")}</td><td>{rec_badge}</td></tr>')
        parts.append('</tbody></table></div>')
    else:
        parts.append('<div class="alert alert-success"><div><div class="alert-title">Todo bien</div>No se detectaron números sospechosos en el período analizado.</div></div>')

    short_calls = data.get("short_calls", [])
    if short_calls:
        parts.append('<div class="card"><div class="card-header"><div class="icon">S</div><h2>Llamadas Cortas (≤3s)</h2></div>')
        parts.append('<table><thead><tr><th>Fecha</th><th>Origen</th><th>Destino</th><th>Duración</th><th>Disposición</th></tr></thead><tbody>')
        for row in short_calls[:50]:
            parts.append(f'<tr><td>{row.get("calldate","—")}</td><td>{row.get("source","—")}</td><td>{row.get("destination","—")}</td><td class="text-right">{row.get("billsec","—")}s</td><td>{row.get("disposition","—")}</td></tr>')
        parts.append('</tbody></table></div>')

    return "\n".join(parts)


def build_html(template_name: str, data: dict) -> str:
    """Inyecta el contenido renderizado en el template HTML base."""
    if not HTML_BASE.exists():
        raise FileNotFoundError(f"Template base no encontrado: {HTML_BASE}")

    base = HTML_BASE.read_text(encoding="utf-8")

    title = data.get("title", f"Reporte {template_name.title()}")
    subtitle = data.get("subtitle", "GoSmart PBX")
    generated_at = data.get("generated_at", datetime.now().strftime("%Y-%m-%d %H:%M"))

    logo_dark_path = data.get("logo_dark_path", str(IMAGE_DIR / "branding-desktop_dark-logo.png"))
    # Convertir a file:// para PDF local
    if not logo_dark_path.startswith(("http", "data:")):
        logo_dark_path = "file://" + os.path.abspath(logo_dark_path)

    content = render_template(template_name, data)

    html = base
    html = html.replace("{{title}}", title)
    html = html.replace("{{subtitle}}", subtitle)
    html = html.replace("{{generated_at}}", generated_at)
    html = html.replace("{{logo_dark_path}}", logo_dark_path)
    html = html.replace("{{content}}", content)

    return html


def generate_pdf(html_path: Path, pdf_path: Path):
    """Convierte HTML a PDF usando weasyprint."""
    try:
        from weasyprint import HTML
        HTML(str(html_path)).write_pdf(str(pdf_path))
        print(f"PDF generado: {pdf_path}")
    except ImportError:
        print("ERROR: weasyprint no está instalado.")
        print("Ejecuta: source .venv/bin/activate && pip install weasyprint")
        sys.exit(1)
    except Exception as e:
        print(f"ERROR generando PDF: {e}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Generador de reportes GoSmart PBX")
    parser.add_argument("--format", choices=["html", "pdf"], required=True, help="Formato de salida")
    parser.add_argument("--input", required=True, help="Ruta al archivo JSON con datos")
    parser.add_argument("--template", required=True, choices=["monitor", "cdr", "extension", "tenant", "spam", "did-health", "plivo-tenant-cost"], help="Template a usar")
    parser.add_argument("--output", required=True, help="Ruta de salida")
    parser.add_argument("--title", default="", help="Título del reporte")
    parser.add_argument("--subtitle", default="", help="Subtítulo del reporte")
    args = parser.parse_args()

    data = load_json(args.input)
    if args.title:
        data["title"] = args.title
    if args.subtitle:
        data["subtitle"] = args.subtitle

    html = build_html(args.template, data)

    if args.format == "html":
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html, encoding="utf-8")
        print(f"HTML generado: {out_path}")
    else:
        # Para PDF, primero generar HTML temporal, luego convertir
        temp_html = REPORTS_DIR / f"_{args.template}_temp.html"
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        temp_html.write_text(html, encoding="utf-8")
        generate_pdf(temp_html, Path(args.output))
        temp_html.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
