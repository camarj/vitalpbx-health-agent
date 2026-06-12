#!/usr/bin/env python3
"""
plivo-tenant-cost.py — Calcula costos de Plivo desglosados por tenant de VitalPBX.

Estrategia de atribución híbrida:
  1. trunk_domain → tenant (mapeo configurado en .vitalpbx-config.json)
  2. from_number (DID) → tenant (consultado desde VitalPBX vía MySQL)
  3. Sin match → bucket "sin_asignar"

Uso:
  python3 scripts/plivo-tenant-cost.py \\
      --account PLIVO-MAIN \\
      --start 2024-06-01 --end 2024-06-11 \\
      --pbx PBX-PROD-1 \\
      [--output json|summary]

El script llama a plivo-api.sh y vitalpbx-ssh.sh como subprocesos.
Requiere que las variables de entorno estén cargadas (source .env).
"""

import argparse
import json
import os
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

PROJECT_DIR = Path(__file__).resolve().parent.parent
CONFIG_FILE = PROJECT_DIR / ".vitalpbx-config.json"
SCRIPTS_DIR = PROJECT_DIR / "scripts"

PLIVO_API_SCRIPT = SCRIPTS_DIR / "plivo-api.sh"
VITALPBX_SSH_SCRIPT = SCRIPTS_DIR / "vitalpbx-ssh.sh"


def load_config() -> dict:
    with open(CONFIG_FILE) as f:
        return json.load(f)


def get_plivo_accounts() -> list[dict]:
    config = load_config()
    return config.get("plivo_accounts", [])


def find_plivo_account(name: str) -> Optional[dict]:
    for acct in get_plivo_accounts():
        if acct["name"] == name:
            return acct
    return None


def get_trunk_mapping(account: dict) -> dict[str, str]:
    """Returns {trunk_domain: tenant_name} mapping from config."""
    return account.get("trunk_mapping", {})


# ---------------------------------------------------------------------------
# Plivo CDR fetching
# ---------------------------------------------------------------------------


def fetch_plivo_cdrs(
    account_name: str, start_date: str, end_date: str
) -> list[dict]:
    """
    Fetch all CDRs from Plivo for the given date range.
    Handles pagination automatically.
    Dates in UTC: YYYY-MM-DD or YYYY-MM-DD HH:MM.
    """
    all_cdrs = []
    offset = 0
    limit = 20

    while True:
        query = (
            f"end_time__gte={start_date}&end_time__lte={end_date}"
            f"&limit={limit}&offset={offset}"
        )
        result = subprocess.run(
            [
                str(PLIVO_API_SCRIPT),
                account_name,
                "GET",
                "/v1/Account/Zentrunk/Call/",
                query,
            ],
            capture_output=True,
            text=True,
            timeout=90,
        )

        if result.returncode != 0:
            print(f"Error fetching Plivo CDRs: {result.stderr}", file=sys.stderr)
            break

        # Last line is HTTP status code
        lines = result.stdout.strip().split("\n")
        if len(lines) < 2:
            break

        http_code = lines[-1].strip()
        json_text = "\n".join(lines[:-1])

        if http_code != "200":
            print(f"Plivo API returned HTTP {http_code}: {json_text[:200]}", file=sys.stderr)
            break

        try:
            data = json.loads(json_text)
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}", file=sys.stderr)
            break

        objects = data.get("objects", [])
        all_cdrs.extend(objects)

        meta = data.get("meta", {})
        total = meta.get("total_count", 0)
        offset += limit

        if offset >= total:
            break

    return all_cdrs


# ---------------------------------------------------------------------------
# DID → Tenant mapping from VitalPBX
# ---------------------------------------------------------------------------


def fetch_trunk_tenant_mapping(pbx_name: str) -> dict[str, str]:
    """
    Query VitalPBX MySQL to get trunk_domain → Tenant mapping.
    Returns {outgoing_host: tenant_name}.
    """
    query = (
        "mysql -u root ombutel -N -e "
        '"SELECT tp.value, t.name FROM ombu_trunk_parameters tp '
        "JOIN ombu_trunks tr ON tp.trunk_id = tr.trunk_id "
        "JOIN ombu_tenants t ON tr.tenant_id = t.tenant_id "
        'WHERE tp.param = \\"outgoing_host\\";\"'
    )

    result = subprocess.run(
        [str(VITALPBX_SSH_SCRIPT), pbx_name, query],
        capture_output=True,
        text=True,
        timeout=30,
    )

    if result.returncode != 0:
        print(f"SSH trunk query failed: {result.stderr}", file=sys.stderr)
        return {}

    mapping = {}
    for line in result.stdout.strip().split("\n"):
        line = line.strip()
        if not line:
            continue
        parts = line.split("\t")
        if len(parts) >= 2:
            domain = parts[0].strip()
            tenant = parts[1].strip()
            if domain and tenant:
                mapping[domain] = tenant

    return mapping


def fetch_did_tenant_mapping(pbx_name: str) -> dict[str, str]:
    """
    Query VitalPBX MySQL to get DID → Tenant mapping.
    Returns {did_number: tenant_name}.
    """
    query = (
        "mysql -u root ombutel -N -e "
        '"SELECT d.did, t.name FROM ombu_tenant_dids d '
        "JOIN ombu_tenants t ON t.tenant_id = d.tenant_id ORDER BY t.name;\""
    )

    result = subprocess.run(
        [str(VITALPBX_SSH_SCRIPT), pbx_name, query],
        capture_output=True,
        text=True,
        timeout=30,
    )

    if result.returncode != 0:
        print(f"SSH query failed: {result.stderr}", file=sys.stderr)
        return {}

    mapping = {}
    for line in result.stdout.strip().split("\n"):
        line = line.strip()
        if not line:
            continue
        parts = line.split("\t")
        if len(parts) >= 2:
            did = parts[0].strip()
            tenant = parts[1].strip()
            if did and tenant:
                mapping[did] = tenant

    return mapping


# ---------------------------------------------------------------------------
# Attribution logic
# ---------------------------------------------------------------------------


def attribute_cdr_to_tenant(
    cdr: dict,
    trunk_mapping: dict[str, str],
    did_mapping: dict[str, str],
) -> tuple[str, str]:
    """
    Returns (tenant_name, attribution_source) for a CDR.
    Priority: trunk_domain > from_number (DID) > "sin_asignar".
    """
    # 1. Try trunk_domain mapping
    trunk_domain = cdr.get("trunk_domain", "")
    if trunk_domain and trunk_domain in trunk_mapping:
        return trunk_mapping[trunk_domain], "trunk_domain"

    # 2. Try from_number → DID mapping
    from_number = cdr.get("from_number", "")
    if from_number:
        # Plivo numbers may have + prefix, DID in DB may not
        clean_number = from_number.lstrip("+")
        if clean_number in did_mapping:
            return did_mapping[clean_number], "did"
        # Also try with + prefix
        if from_number in did_mapping:
            return did_mapping[from_number], "did"

    # 3. No match
    return "sin_asignar", "none"


# ---------------------------------------------------------------------------
# Cost calculation
# ---------------------------------------------------------------------------


def calculate_tenant_costs(
    cdrs: list[dict],
    trunk_mapping: dict[str, str],
    did_mapping: dict[str, str],
) -> dict:
    """
    Aggregate CDRs by tenant.
    Returns structured dict with per-tenant breakdown.
    """
    tenants: dict[str, dict] = defaultdict(
        lambda: {
            "total_cost": 0.0,
            "total_minutes": 0.0,
            "total_calls": 0,
            "by_destination": defaultdict(lambda: {"cost": 0.0, "minutes": 0.0, "calls": 0}),
            "attribution_sources": defaultdict(int),
            "matched_cdrs": 0,
            "unmatched_cdrs": 0,
        }
    )

    total_cost = 0.0
    total_calls = len(cdrs)
    total_minutes = 0.0
    unmatched = 0

    for cdr in cdrs:
        tenant, source = attribute_cdr_to_tenant(cdr, trunk_mapping, did_mapping)

        try:
            cost = float(cdr.get("total_amount", 0))
        except (ValueError, TypeError):
            cost = 0.0

        try:
            bill_sec = int(cdr.get("bill_duration", 0))
        except (ValueError, TypeError):
            bill_sec = 0

        minutes = bill_sec / 60.0
        to_country = cdr.get("to_country", "??")
        to_number = cdr.get("to_number", "")[:6]  # prefix for grouping

        t = tenants[tenant]
        t["total_cost"] += cost
        t["total_minutes"] += minutes
        t["total_calls"] += 1
        t["attribution_sources"][source] += 1

        dest_key = f"{to_country} ({to_number}...)"
        t["by_destination"][dest_key]["cost"] += cost
        t["by_destination"][dest_key]["minutes"] += minutes
        t["by_destination"][dest_key]["calls"] += 1

        if source == "none":
            t["unmatched_cdrs"] += 1
            unmatched += 1
        else:
            t["matched_cdrs"] += 1

        total_cost += cost
        total_minutes += minutes

    # Sort destinations by cost
    for tenant_data in tenants.values():
        sorted_dests = sorted(
            tenant_data["by_destination"].items(),
            key=lambda x: x[1]["cost"],
            reverse=True,
        )
        tenant_data["by_destination"] = dict(sorted_dests)

    return {
        "tenants": dict(tenants),
        "global": {
            "total_cost": round(total_cost, 4),
            "total_minutes": round(total_minutes, 2),
            "total_calls": total_calls,
            "matched_calls": total_calls - unmatched,
            "unmatched_calls": unmatched,
            "match_rate": (
                round((total_calls - unmatched) / total_calls * 100, 1)
                if total_calls > 0
                else 0
            ),
        },
        "attribution_method": "hybrid (trunk_domain → DID → sin_asignar)",
    }


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------


def format_currency(amount: float) -> str:
    return f"${amount:,.2f} USD"


def print_summary(data: dict, account_name: str, start: str, end: str):
    """Print a human-readable summary to stdout."""
    tenants = data["tenants"]
    global_ = data["global"]

    print(f"\n{'='*60}")
    print(f"  Plivo Tenant Cost Report")
    print(f"  Account: {account_name}")
    print(f"  Period:  {start} → {end} (UTC)")
    print(f"{'='*60}")
    print(f"  Total:    {format_currency(global_['total_cost'])}")
    print(f"  Minutes:  {global_['total_minutes']:,.1f}")
    print(f"  Calls:    {global_['total_calls']:,}")
    print(f"  Matched:  {global_['matched_calls']:,} ({global_['match_rate']}%)")
    if global_["unmatched_calls"] > 0:
        print(f"  ⚠ Sin asignar: {global_['unmatched_calls']:,} llamadas")
    print(f"{'='*60}")

    # Sort tenants by cost
    sorted_tenants = sorted(
        tenants.items(), key=lambda x: x[1]["total_cost"], reverse=True
    )

    for tenant_name, tdata in sorted_tenants:
        print(f"\n  📊 {tenant_name}")
        print(f"     Costo:     {format_currency(tdata['total_cost'])}")
        print(f"     Minutos:   {tdata['total_minutes']:,.1f}")
        print(f"     Llamadas:  {tdata['total_calls']:,}")
        print(f"     Atribución: ", end="")
        sources = []
        if tdata["attribution_sources"].get("trunk_domain", 0) > 0:
            sources.append(f"{tdata['attribution_sources']['trunk_domain']} por trunk")
        if tdata["attribution_sources"].get("did", 0) > 0:
            sources.append(f"{tdata['attribution_sources']['did']} por DID")
        print(", ".join(sources) if sources else "sin datos")

        # Top 5 destinations
        dests = list(tdata["by_destination"].items())[:5]
        if dests:
            print(f"     Top 5 destinos:")
            for dest_key, dd in dests:
                print(
                    f"       {dest_key:30s}  {format_currency(dd['cost']):>12s}  "
                    f"{dd['minutes']:>8,.1f} min  {dd['calls']:>5,} calls"
                )

    print(f"\n{'='*60}")
    print(f"  Método de atribución: {data['attribution_method']}")
    print(f"{'='*60}\n")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Calcula costos de Plivo desglosados por tenant de VitalPBX"
    )
    parser.add_argument(
        "--account", required=True, help="Nombre de la cuenta Plivo (ej: PLIVO-MAIN)"
    )
    parser.add_argument(
        "--start", required=True, help="Fecha inicio (YYYY-MM-DD o YYYY-MM-DD HH:MM) UTC"
    )
    parser.add_argument(
        "--end", required=True, help="Fecha fin (YYYY-MM-DD o YYYY-MM-DD HH:MM) UTC"
    )
    parser.add_argument(
        "--pbx",
        help="Nombre de la PBX para consultar mapeo DID→Tenant (ej: PBX-PROD-1). "
        "Si no se especifica, solo se usa trunk_domain mapping.",
    )
    parser.add_argument(
        "--output",
        choices=["json", "summary"],
        default="summary",
        help="Formato de salida (default: summary)",
    )
    parser.add_argument(
        "--output-file",
        help="Guardar JSON en archivo (para usar con report-generator.py)",
    )
    args = parser.parse_args()

    # Validate account exists
    account = find_plivo_account(args.account)
    if not account:
        print(f"Error: cuenta Plivo '{args.account}' no encontrada en {CONFIG_FILE}")
        sys.exit(1)

    # Validate scripts exist
    for script in [PLIVO_API_SCRIPT, VITALPBX_SSH_SCRIPT]:
        if not script.exists():
            print(f"Error: script no encontrado: {script}")
            sys.exit(1)

    print(f"🔍 Consultando CDRs de Plivo ({args.account})...", file=sys.stderr)
    cdrs = fetch_plivo_cdrs(args.account, args.start, args.end)
    print(f"   → {len(cdrs)} CDRs obtenidos", file=sys.stderr)

    if not cdrs:
        print("Sin llamadas en el período.", file=sys.stderr)
        sys.exit(0)

    # Load trunk mapping from config
    config_trunk_mapping = get_trunk_mapping(account)
    if config_trunk_mapping:
        print(f"   → {len(config_trunk_mapping)} mapeos trunk_domain desde config", file=sys.stderr)

    # Load trunk mapping from VitalPBX DB + DID mapping (if pbx specified)
    db_trunk_mapping: dict[str, str] = {}
    did_mapping: dict[str, str] = {}
    if args.pbx:
        print(f"🔍 Consultando mapeo trunk→tenant ({args.pbx})...", file=sys.stderr)
        db_trunk_mapping = fetch_trunk_tenant_mapping(args.pbx)
        print(f"   → {len(db_trunk_mapping)} trunks mapeados desde VitalPBX", file=sys.stderr)

        print(f"🔍 Consultando DIDs por tenant ({args.pbx})...", file=sys.stderr)
        did_mapping = fetch_did_tenant_mapping(args.pbx)
        print(f"   → {len(did_mapping)} DIDs mapeados a tenants", file=sys.stderr)

    # Merge: DB mapping wins over config (DB is always up to date)
    trunk_mapping = {**config_trunk_mapping, **db_trunk_mapping}
    if trunk_mapping:
        total_trunk = len(trunk_mapping)
        print(f"   → {total_trunk} mapeos trunk→tenant totales", file=sys.stderr)

    # Calculate
    print("📊 Calculando costos por tenant...", file=sys.stderr)
    data = calculate_tenant_costs(cdrs, trunk_mapping, did_mapping)

    # Add metadata
    data["metadata"] = {
        "account": args.account,
        "start_date": args.start,
        "end_date": args.end,
        "pbx": args.pbx,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "trunk_mappings_used": len(trunk_mapping),
        "did_mappings_used": len(did_mapping),
    }

    if args.output == "summary":
        print_summary(data, args.account, args.start, args.end)

    elif args.output == "json":
        print(json.dumps(data, indent=2, ensure_ascii=False))

    if args.output_file:
        with open(args.output_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"📄 JSON guardado en: {args.output_file}", file=sys.stderr)


if __name__ == "__main__":
    main()
