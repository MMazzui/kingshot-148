import csv
import json
from pathlib import Path
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
HISTORY = ROOT / "Historico_148.csv"
COUNTRIES = ROOT / "Pais_ID_atualizado.xlsx"
TEMPLATE = ROOT / "site_template.html"
OUTPUT = ROOT / "index.html"


def main():
    if not HISTORY.exists():
        raise FileNotFoundError(f"Historical CSV missing: {HISTORY}")
    with HISTORY.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    if not rows:
        raise RuntimeError("Historical CSV is empty; preserving existing site")

    wb = load_workbook(COUNTRIES, read_only=True, data_only=True)
    mapping = {}
    for code, fid in list(wb.active.values)[1:]:
        if fid is None:
            continue
        key = str(fid).strip().removesuffix(".0")
        code = str(code or "").strip().upper()
        if key in mapping and mapping[key] != code:
            raise ValueError(f"Conflicting country for ID {key}")
        mapping[key] = code
    wb.close()

    for row in rows:
        row["pais"] = mapping.get(str(row.get("fid", "")).strip(), "")
    template = TEMPLATE.read_text(encoding="utf-8")
    marker = "__HISTORICO_JSON__"
    if template.count(marker) != 1:
        raise RuntimeError("Template must contain exactly one data placeholder")
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    extra_path = ROOT / "Kingshot_Extra_148.json"
    extra = json.loads(extra_path.read_text(encoding="utf-8")) if extra_path.exists() else {}
    extra_payload = json.dumps(extra, ensure_ascii=False, separators=(",", ":"))
    extra_payload = extra_payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    extra_marker = "__EXTRA_JSON__"
    occurrences = template.count(extra_marker)
    if occurrences == 0:
        raise RuntimeError("Missing __EXTRA_JSON__ in site_template.html")
    # Supports the older template with a typeof fallback (two occurrences)
    # and the newer template with one occurrence.
    if occurrences == 2 and "typeof __EXTRA_JSON__" in template:
        template = template.replace(extra_marker, "{}", 1)
    result = template.replace(marker, payload).replace(extra_marker, extra_payload)
    OUTPUT.write_text(result, encoding="utf-8")
    print(f"Site generated: {len(rows)} snapshots, {len(set(r['fid'] for r in rows))} player IDs")


if __name__ == "__main__":
    main()
