import csv
import json
from pathlib import Path
from datetime import datetime
ROOT = Path(__file__).resolve().parent
with (ROOT / "Historico_148.csv").open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f, delimiter=";"))
if not rows: raise RuntimeError("Histórico vazio")
for row in rows:
    date = row.get("data_coleta", "")
    if date.count("-") == 2:
        try: row["data_coleta"] = datetime.strptime(date, "%Y-%m-%d").strftime("%d/%m/%Y")
        except ValueError: pass
raw = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
template = (ROOT / "site_template.html").read_text(encoding="utf-8")
if template.count("__HISTORICO_JSON__") != 1: raise RuntimeError("Marcador de dados ausente")
(ROOT / "index.html").write_text(template.replace("__HISTORICO_JSON__", raw), encoding="utf-8")
print(f"Site atualizado com {len(rows)} registros")
