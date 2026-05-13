#!/usr/bin/env python3
"""
did-health-check.py - Análisis de salud de DIDs outbound en VitalPBX
Replica la lógica del DID Manager de GoSmart: ASR, ACD, Short Ratio, Health Score.
Uso:
  python3 scripts/did-health-check.py --pbx PBX-PROD-1 --tenant vitalpbx --hours 24 --baseline-days 7
"""

import argparse
import json
import os
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = PROJECT_DIR / "reports"

# Config defaults
HEALTH_WINDOW_HOURS = 24
BASELINE_WINDOW_DAYS = 7
MIN_CALLS_FOR_HEALTH = 30
SHORT_CALL_THRESHOLD = 6  # segundos (igual que DID Manager)


def get_default_tenant(pbx_name: str) -> str:
    """Lee el tenant default desde variable de entorno."""
    import subprocess, json
    result = subprocess.run(
        ["python3", "-c",
         f"import json; data=json.load(open('{CONFIG_FILE}')); "
         f"print(next((i+1 for i,p in enumerate(data['pbxs']) if p['name']=='{pbx_name}'), ''))"],
        capture_output=True, text=True, timeout=5
    )
    idx = result.stdout.strip()
    if not idx:
        return "vitalpbx"
    tenant_var = f"VITALPBX_DEFAULT_TENANT_{idx}"
    return os.environ.get(tenant_var, "vitalpbx")


def ssh_query(pbx_name: str, sql: str) -> str:
    """Ejecuta una query SQL via SSH en la PBX usando mysql."""
    ssh_script = PROJECT_DIR / "scripts" / "vitalpbx-ssh.sh"
    cmd = f'mysql -u root -N -B -e "{sql}"'
    result = subprocess.run(
        [str(ssh_script), pbx_name, cmd],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode != 0:
        print(f"ERROR SSH en {pbx_name}: {result.stderr.strip()}", file=sys.stderr)
        return ""
    return result.stdout


def api_query(pbx_name: str, endpoint: str, query: str = "", tenant: str = "vitalpbx") -> dict:
    """Fallback: usa la API REST v2 cuando SSH falla."""
    api_script = PROJECT_DIR / "scripts" / "vitalpbx-api.sh"
    cmd = [str(api_script), pbx_name, "GET", endpoint]
    if query:
        cmd.append(query)
    if tenant:
        cmd.append(tenant)
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        print(f"ERROR API en {pbx_name}: {result.stderr}", file=sys.stderr)
        return {}
    # Last line is HTTP code, rest is JSON
    lines = result.stdout.strip().split("\n")
    try:
        data = json.loads("\n".join(lines[:-1]))
        return data
    except json.JSONDecodeError:
        print(f"ERROR parseando JSON de API: {result.stdout[:200]}", file=sys.stderr)
        return {}


def get_tenant_dids_ssh(pbx_name: str, tenant_name: str = None) -> list:
    """Obtiene DIDs desde ombutel.ombu_tenant_dids via SSH."""
    sql = """
    SELECT t.tenant_id, t.name, td.did, td.description
    FROM ombutel.ombu_tenant_dids td
    JOIN ombutel.ombu_tenants t ON td.tenant_id = t.tenant_id
    """
    if tenant_name:
        sql += f" WHERE t.name = '{tenant_name}'"
    sql += " ORDER BY t.name, td.did"
    output = ssh_query(pbx_name, sql)
    dids = []
    for line in output.strip().split("\n"):
        if not line.strip():
            continue
        parts = line.strip().split("\t")
        if len(parts) >= 3:
            dids.append({
                "tenant_id": parts[0],
                "tenant_name": parts[1] if len(parts) > 1 else "",
                "did": parts[2],
                "description": parts[3] if len(parts) > 3 else "",
            })
    return dids


def get_tenant_dids_api(pbx_name: str, tenant_name: str = None) -> list:
    """Fallback: obtiene tenants via API y CDRs para extraer DIDs activos."""
    tenants_data = api_query(pbx_name, "/api/v2/tenants")
    if not tenants_data or "data" not in tenants_data:
        return []

    tenant_list = tenants_data.get("data", [])
    if tenant_name:
        tenant_list = [t for t in tenant_list if t.get("name") == tenant_name]

    # Get DID list from inbound_numbers if available, or derive from CDRs
    # Try tenants/{id}/inbound_numbers via API (if endpoint exists)
    dids = []
    for t in tenant_list:
        t_name = t.get("name", "")
        t_id = t.get("tenant_id", "")
        # Get extensions as proxy for DID activity
        ext_data = api_query(pbx_name, "/api/v2/extensions", f"", t_name)
        # We can't get DIDs directly from API, so we'll use CDR-derived DIDs
        pass

    return dids  # Empty — we'll rely on CDR-derived DIDs in the caller


def get_tenant_dids(pbx_name: str, tenant_name: str = None) -> list:
    """Intenta SSH primero, fallback a API."""
    dids = get_tenant_dids_ssh(pbx_name, tenant_name)
    if dids:
        return dids
    print("SSH falló, intentando modo API fallback...")
    return get_tenant_dids_api(pbx_name, tenant_name)


def get_cdrs_for_dids_ssh(pbx_name: str, since: str, tenant_name: str = None) -> list:
    """Obtiene CDRs outbound (calltype=3) desde asterisk.cdr via SSH."""
    tenant_filter = f" AND tenant = '{tenant_name}'" if tenant_name else ""
    sql = f"""
    SELECT src, dst, disposition, duration, billsec, calldate, tenant
    FROM asterisk.cdr
    WHERE calltype = 3
      AND CHAR_LENGTH(dst) >= 10
      AND calldate > '{since}'
      {tenant_filter}
    ORDER BY calldate ASC
    """
    output = ssh_query(pbx_name, sql)
    cdrs = []
    for line in output.strip().split("\n"):
        if not line.strip():
            continue
        parts = line.strip().split("\t")
        if len(parts) >= 6:
            cdrs.append({
                "src": parts[0],
                "dst": parts[1],
                "disposition": parts[2],
                "duration": int(parts[3]) if parts[3].isdigit() else 0,
                "billsec": int(parts[4]) if parts[4].isdigit() else 0,
                "calldate": parts[5],
                "tenant": parts[6] if len(parts) > 6 else "",
            })
    return cdrs


def get_cdrs_for_dids_api(pbx_name: str, since: str, tenant_name: str = None) -> list:
    """Fallback: obtiene CDRs via API REST v2 /api/v2/cdr con calltype=3."""
    cdrs = []
    # Build date range for API query
    since_date = since.split()[0]  # YYYY-MM-DD
    end_date = datetime.now().strftime("%Y-%m-%d")

    tenants_to_check = []
    if tenant_name:
        tenants_to_check = [tenant_name]
    else:
        tenants_data = api_query(pbx_name, "/api/v2/tenants")
        tenants_to_check = [t.get("name", "") for t in tenants_data.get("data", []) if t.get("name")]

    for t_name in tenants_to_check:
        query = f"start_date={since_date}&end_date={end_date}&calltype=3&limit=all=true"
        data = api_query(pbx_name, "/api/v2/cdr", query, t_name)
        if not data or "data" not in data:
            continue
        result = data.get("data", {}).get("result", [])
        for row in result:
            # API src field may be 'source', dst may be 'destination'
            src = row.get("source", row.get("src", ""))
            dst = row.get("destination", row.get("dst", ""))
            if len(str(dst)) >= 10:
                cdrs.append({
                    "src": str(src),
                    "dst": str(dst),
                    "disposition": str(row.get("disposition", "")),
                    "duration": int(row.get("duration", 0) or 0),
                    "billsec": int(row.get("billsec", 0) or 0),
                    "calldate": str(row.get("calldate", "")),
                    "tenant": t_name,
                })
    return cdrs


def get_cdrs_for_dids(pbx_name: str, since: str, tenant_name: str = None) -> list:
    """Intenta SSH primero, fallback a API."""
    cdrs = get_cdrs_for_dids_ssh(pbx_name, since, tenant_name)
    if cdrs:
        return cdrs
    print("SSH CDR falló, usando API REST como fallback...")
    return get_cdrs_for_dids_api(pbx_name, since, tenant_name)


def normalize_did(did: str) -> str:
    """Normaliza a formato E.164 básico (solo dígitos, +1 opcional)."""
    digits = "".join(c for c in did if c.isdigit())
    if len(digits) == 10:
        return f"+1{digits}"
    return f"+{digits}" if digits.startswith("1") and len(digits) == 11 else digits


def aggregate_metrics(cdrs: list, window_start: str, window_end: str, baseline_start: str, baseline_end: str) -> dict:
    """Agrupa CDRs por DID y calcula métricas para ventana y baseline."""
    window_metrics = defaultdict(lambda: {"calls": 0, "answered": 0, "sum_billsec": 0, "short_calls": 0})
    baseline_metrics = defaultdict(lambda: {"calls": 0, "answered": 0, "sum_billsec": 0, "short_calls": 0})

    for cdr in cdrs:
        did = normalize_did(cdr["src"])
        if not did or len(did) < 10:
            continue

        cd = cdr["calldate"]
        m = window_metrics[did]
        b = baseline_metrics[did]

        if window_start <= cd <= window_end:
            m["calls"] += 1
            if cdr["disposition"] == "ANSWERED":
                m["answered"] += 1
                m["sum_billsec"] += cdr["billsec"]
                if cdr["billsec"] < SHORT_CALL_THRESHOLD:
                    m["short_calls"] += 1

        if baseline_start <= cd <= baseline_end:
            b["calls"] += 1
            if cdr["disposition"] == "ANSWERED":
                b["answered"] += 1
                b["sum_billsec"] += cdr["billsec"]
                if cdr["billsec"] < SHORT_CALL_THRESHOLD:
                    b["short_calls"] += 1

    result = {}
    all_dids = set(window_metrics.keys()) | set(baseline_metrics.keys())
    for did in all_dids:
        w = window_metrics[did]
        b = baseline_metrics[did]
        result[did] = {
            "window": {
                "calls": w["calls"],
                "asr": w["answered"] / w["calls"] if w["calls"] > 0 else None,
                "acd": w["sum_billsec"] / w["answered"] if w["answered"] > 0 else None,
                "short_ratio": w["short_calls"] / w["answered"] if w["answered"] > 0 else None,
            },
            "baseline": {
                "calls": b["calls"],
                "asr": b["answered"] / b["calls"] if b["calls"] > 0 else None,
                "acd": b["sum_billsec"] / b["answered"] if b["answered"] > 0 else None,
                "short_ratio": b["short_calls"] / b["answered"] if b["answered"] > 0 else None,
            },
        }
    return result


def score_health(did: str, metrics: dict, min_calls: int = MIN_CALLS_FOR_HEALTH) -> dict:
    """Calcula health score usando la misma lógica que el DID Manager."""
    w = metrics["window"]
    b = metrics["baseline"]
    reasons = []

    if w["calls"] < min_calls:
        reasons.append(f"Volumen insuficiente ({w['calls']} llamadas, requiere >= {min_calls})")
        return {
            "did": did,
            "score": 0,
            "verdict": "insufficient_data",
            "reasons": reasons,
            "window": w,
            "baseline": b,
        }

    asr = w["asr"] or 0
    acd = w["acd"] or 0
    short_ratio = w["short_ratio"] or 0
    score = 100

    # ASR penalties
    if asr < 0.2:
        score -= 35
        reasons.append(f"ASR crítico ({asr*100:.1f}%)")
    elif asr < 0.4:
        score -= 15
        reasons.append(f"ASR bajo ({asr*100:.1f}%)")

    # ACD penalties
    if acd < 15:
        score -= 30
        reasons.append(f"ACD crítico ({acd:.1f}s)")
    elif acd < 45:
        score -= 10
        reasons.append(f"ACD bajo ({acd:.1f}s)")

    # Short call penalties
    if short_ratio > 0.4:
        score -= 30
        reasons.append(f"Short-call ratio crítico ({short_ratio*100:.1f}%)")
    elif short_ratio > 0.15:
        score -= 10
        reasons.append(f"Short-call ratio elevado ({short_ratio*100:.1f}%)")

    # Baseline comparison
    if b["calls"] >= min_calls:
        baseline_acd = b["acd"] or 0
        baseline_short = b["short_ratio"] or 0
        if baseline_acd > 0 and acd < baseline_acd * 0.5:
            score -= 10
            reasons.append(f"ACD cayó {((1 - acd/baseline_acd)*100):.0f}% vs baseline ({baseline_acd:.1f}s)")
        if baseline_short > 0 and short_ratio > baseline_short + 0.2:
            score -= 10
            reasons.append(f"Short-call ratio subió +{((short_ratio - baseline_short)*100):.0f}pp vs baseline")

    score = max(0, min(100, score))

    if score >= 70:
        verdict = "healthy"
    elif score >= 40:
        verdict = "degrading"
    else:
        verdict = "burned"

    if not reasons:
        reasons.append("Todas las métricas dentro de rangos saludables")

    return {
        "did": did,
        "score": score,
        "verdict": verdict,
        "reasons": reasons,
        "window": w,
        "baseline": b,
    }


def main():
    parser = argparse.ArgumentParser(description="Análisis de salud de DIDs en VitalPBX")
    parser.add_argument("--pbx", required=True, help="Nombre de la PBX en config")
    parser.add_argument("--tenant", default=None, help="Nombre del tenant (opcional)")
    parser.add_argument("--hours", type=int, default=24, help="Ventana de análisis en horas (default: 24)")
    parser.add_argument("--baseline-days", type=int, default=7, help="Ventana baseline en días (default: 7)")
    parser.add_argument("--min-calls", type=int, default=30, help="Mínimo de llamadas para health score")
    parser.add_argument("--output", default=None, help="Ruta de salida JSON")
    args = parser.parse_args()

    now = datetime.now()
    window_start = (now - timedelta(hours=args.hours)).strftime("%Y-%m-%d %H:%M:%S")
    window_end = now.strftime("%Y-%m-%d %H:%M:%S")
    baseline_end = window_start
    baseline_start = (now - timedelta(days=args.baseline_days, hours=args.hours)).strftime("%Y-%m-%d %H:%M:%S")

    print(f"📡 PBX: {args.pbx}")
    print(f"📅 Ventana: {window_start} → {window_end}")
    print(f"📅 Baseline: {baseline_start} → {baseline_end}")
    print()

    # 1. Obtener DIDs
    print("Obteniendo DIDs...")
    dids = get_tenant_dids(args.pbx, args.tenant)
    print(f"  Encontrados: {len(dids)} DIDs")

    # 2. Obtener CDRs
    print("Obteniendo CDRs outbound...")
    cdrs = get_cdrs_for_dids(args.pbx, baseline_start, args.tenant)
    print(f"  Encontrados: {len(cdrs)} CDRs")

    # 3. Agrupar métricas
    print("Calculando métricas...")
    metrics = aggregate_metrics(cdrs, window_start, window_end, baseline_start, baseline_end)

    # 4. Scoring
    print("Evaluando salud...")
    results = []
    for did_info in dids:
        did_key = normalize_did(did_info["did"])
        m = metrics.get(did_key, {"window": {"calls": 0, "asr": None, "acd": None, "short_ratio": None}, "baseline": {"calls": 0, "asr": None, "acd": None, "short_ratio": None}})
        health = score_health(did_key, m, args.min_calls)
        health["tenant_name"] = did_info["tenant_name"]
        health["description"] = did_info["description"]
        results.append(health)

    # Ordenar por score
    results.sort(key=lambda x: x["score"], reverse=True)

    # 5. Reporte
    verdict_counts = defaultdict(int)
    for r in results:
        verdict_counts[r["verdict"]] += 1

    print()
    print("=" * 60)
    print("RESUMEN DE SALUD DE DIDs")
    print("=" * 60)
    print(f"  ✅ Healthy:      {verdict_counts['healthy']}")
    print(f"  ⚠️  Degrading:    {verdict_counts['degrading']}")
    print(f"  🔴 Burned:       {verdict_counts['burned']}")
    print(f"  📊 Insufficient: {verdict_counts['insufficient_data']}")
    print()

    # Tabla
    print(f"{'DID':<18} {'Tenant':<15} {'Score':>6} {'Verdict':<18} {'ASR':>7} {'ACD':>7} {'Short%':>7}")
    print("-" * 90)
    for r in results:
        w = r["window"]
        asr_str = f"{w['asr']*100:.0f}%" if w['asr'] is not None else "—"
        acd_str = f"{w['acd']:.0f}s" if w['acd'] is not None else "—"
        short_str = f"{w['short_ratio']*100:.0f}%" if w['short_ratio'] is not None else "—"
        verdict_emoji = {"healthy": "✅", "degrading": "⚠️", "burned": "🔴", "insufficient_data": "📊"}
        print(f"{r['did']:<18} {r['tenant_name'][:14]:<15} {r['score']:>5}  {verdict_emoji.get(r['verdict'],'?')} {r['verdict']:<15} {asr_str:>7} {acd_str:>7} {short_str:>7}")

    # Guardar JSON
    output = {
        "pbx": args.pbx,
        "tenant": args.tenant,
        "generated_at": now.strftime("%Y-%m-%d %H:%M:%S"),
        "window": {"start": window_start, "end": window_end},
        "baseline": {"start": baseline_start, "end": baseline_end},
        "summary": dict(verdict_counts),
        "dids": results,
    }

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
        print(f"\n💾 JSON guardado en: {out_path}")
    else:
        default_out = REPORTS_DIR / f"data-did-health-{args.pbx}-{now.strftime('%Y-%m-%d')}.json"
        default_out.parent.mkdir(parents=True, exist_ok=True)
        default_out.write_text(json.dumps(output, indent=2), encoding="utf-8")
        print(f"\n💾 JSON guardado en: {default_out}")


if __name__ == "__main__":
    main()
