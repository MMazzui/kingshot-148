import csv
import os
import re
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import requests
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
HISTORY = ROOT / "Historico_148.csv"
ERRORS = ROOT / "Erros_148.csv"
EXCEL = ROOT / "Membros_BRT.xlsx"
BASE_URL = "https://api.mightpulse.com/v1"
KEY = os.environ.get("MIGHTPULSE_API_KEY", "").strip()
TZ = ZoneInfo("America/Sao_Paulo")
ALLIANCES = ("BRT", "CJs", "BTS")
KINGDOM = 148
FIELDS = ["data_coleta", "hora_coleta", "fid", "uid", "jogador", "reino", "alianca", "cargo", "poder_total", "kills", "centro_cidade", "vip", "coordenada_x", "coordenada_y", "infantaria_tier", "infantaria_truegold", "infantaria_truegold_level", "cavalaria_tier", "cavalaria_truegold", "cavalaria_truegold_level", "arqueiro_tier", "arqueiro_truegold", "arqueiro_truegold_level", "poder_tropas", "rank_poder_tropas", "poder_construcao", "poder_pesquisa", "poder_herois", "poder_equip_herois", "poder_total_herois", "poder_equip_governador", "poder_amuleto", "poder_pets", "poder_mestres", "base_fresh", "troops_updated_at", "stats_updated_at", "stats_fresh", "prova_mistica", "rank_prova_mistica", "coliseu", "floresta_da_vida", "caverna_de_cristal", "nexo_do_conhecimento", "forte_fundido", "torre_radiante", "master_power"]
SESSION = requests.Session()
SESSION.headers.update({"Authorization": f"Bearer {KEY}", "Accept": "application/json"})

def api(path, params=None):
    for attempt in range(5):
        try:
            response = SESSION.get(BASE_URL + path, params=params, timeout=85)
            if response.status_code in (202, 429, 500, 502, 503, 504):
                retry = response.headers.get("Retry-After", "")
                try: delay = min(120, max(2, float(retry)))
                except ValueError: delay = min(60, 5 * (attempt + 1))
                time.sleep(delay)
                continue
            response.raise_for_status()
            data = response.json()
            if data.get("ok") is not True:
                raise RuntimeError(f"Resposta inesperada em {path}: ok != true")
            return data
        except requests.RequestException:
            if attempt == 4: raise
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"API indisponível: {path}")

def historical_ids():
    ids = set()
    if HISTORY.exists():
        with HISTORY.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f, delimiter=";"):
                if re.fullmatch(r"[0-9]+", str(row.get("fid", ""))): ids.add(row["fid"])
    if EXCEL.exists():
        wb = load_workbook(EXCEL, read_only=True, data_only=True)
        ws = wb.active
        for row in ws.iter_rows(min_row=2, max_col=1, values_only=True):
            val = str(row[0] or "").strip().removesuffix(".0")
            if re.fullmatch(r"[0-9]+", val): ids.add(val)
        wb.close()
    return ids

def roster_ids():
    ids = set()
    for tag in ALLIANCES:
        try:
            payload = api(f"/alliances/{KINGDOM}/{tag}", {"include": "info,roster", "wait": 20})
            members = payload.get("members") or (payload.get("alliance") or {}).get("members") or []
            count = 0
            for member in members:
                fid = str(member.get("governor_id") or member.get("fid") or "")
                if fid.isdigit(): ids.add(fid); count += 1
            print(f"Aliança {tag}: {count} IDs no roster")
        except Exception as e:
            print(f"Aviso: roster {tag} indisponível: {type(e).__name__}: {e}")
    return ids

def power(stats, key, part):
    item = stats.get(key)
    return item.get(part) if isinstance(item, dict) else None

def collect(fid):
    base = api(f"/players/{fid}", {"include": "base,troops,ranks", "wait": 20})
    p = base.get("player") or {}
    if str(p.get("kid")) != str(KINGDOM):
        raise ValueError("Jogador não pertence ao Reino 148")
    if not p.get("nick_name"):
        raise ValueError("Resposta sem jogador válido")
    troops = base.get("troops") or {}
    ranks = base.get("ranks") or {}
    alliance = p.get("alliance") or {}
    # Os níveis das fases ficam em ranks.leaderboards, não em mystic_trial.
    # Conservamos o valor original da API (ex.: "85-7"), sem inventar conversões.
    stage_names = {
        "coliseum": "coliseu",
        "forest_of_life": "floresta_da_vida",
        "crystal_cave": "caverna_de_cristal",
        "knowledge_nexus": "nexo_do_conhecimento",
        "molten_fort": "forte_fundido",
        "radiant_spire": "torre_radiante",
    }
    stages = {column: None for column in stage_names.values()}
    for entry in ranks.get("leaderboards") or []:
        if not isinstance(entry, dict):
            continue
        name = str(entry.get("name") or "").strip().lower()
        name = "".join(c for c in __import__("unicodedata").normalize("NFKD", name) if not __import__("unicodedata").combining(c))
        name = "_".join(name.replace("-", " ").split())
        aliases = {"coliseu": "coliseum", "floresta_da_vida": "forest_of_life", "caverna_de_cristal": "crystal_cave", "nexo_do_conhecimento": "knowledge_nexus", "forte_fundido": "molten_fort", "torre_radiante": "radiant_spire", "colosseum": "coliseum", "forest_of_life": "forest_of_life", "crystal_cave": "crystal_cave", "knowledge_nexus": "knowledge_nexus", "molten_fort": "molten_fort", "radiant_spire": "radiant_spire"}
        name = aliases.get(name, name)
        if name in stage_names:
            stages[stage_names[name]] = entry.get("value")
    try: stats_data = api(f"/players/{fid}/stats", {"wait": 20})
    except Exception as e:
        print(f"Aviso: stats indisponíveis para {fid}: {e}")
        stats_data = {}
    stats = stats_data.get("stats") or {}
    now = datetime.now(TZ)
    row = {"data_coleta": now.strftime("%d/%m/%Y"), "hora_coleta": now.strftime("%H:%M:%S"), "fid": str(p.get("governor_id") or fid), "uid": p.get("uid"), "jogador": p.get("nick_name"), "reino": p.get("kid"), "alianca": alliance.get("abbr"), "cargo": alliance.get("rank_label"), "poder_total": p.get("power"), "kills": p.get("kills"), "centro_cidade": p.get("town_center_level"), "vip": p.get("vip"), "coordenada_x": p.get("x"), "coordenada_y": p.get("y"), "base_fresh": base.get("fresh"), "troops_updated_at": troops.get("updated_at"), "stats_updated_at": stats.get("updated_at"), "stats_fresh": stats_data.get("fresh"), "prova_mistica": ranks.get("mystic_trial"), "rank_prova_mistica": ranks.get("mystic_rank")}
    for local, remote in (("infantaria", "infantry"), ("cavalaria", "cavalry"), ("arqueiro", "archer")):
        obj = troops.get(remote) or {}
        for suffix in ("tier", "truegold", "truegold_level"):
            row[f"{local}_{suffix}"] = obj.get(suffix)
    for local, remote in (("poder_tropas", "troop_power"), ("poder_construcao", "building_power"), ("poder_pesquisa", "research_power"), ("poder_herois", "hero_power"), ("poder_equip_herois", "hero_gear_power"), ("poder_total_herois", "hero_total_power"), ("poder_equip_governador", "governor_gear_power"), ("poder_amuleto", "governor_charm_power"), ("poder_pets", "pet_power"), ("poder_mestres", "master_power")):
        row[local] = power(stats, remote, "value")
    row.update(stages)
    row["master_power"] = row.get("poder_mestres")
    row["rank_poder_tropas"] = power(stats, "troop_power", "rank")
    return row

def read_history():
    if not HISTORY.exists(): return []
    with HISTORY.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))

def save_history(rows):
    # Preserve historical snapshots; only replace duplicate FID+date+time rows.
    unique = {}
    for row in rows:
        key = (str(row.get("fid", "")), str(row.get("data_coleta", "")), str(row.get("hora_coleta", "")))
        unique[key] = row
    temp = HISTORY.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, delimiter=";", extrasaction="ignore")
        writer.writeheader(); writer.writerows(unique.values())
    os.replace(temp, HISTORY)

def main():
    if not KEY.startswith("kss_"): raise RuntimeError("Configure MIGHTPULSE_API_KEY em GitHub Secrets")
    old = read_history()
    ids = historical_ids() | roster_ids()
    if not ids: raise RuntimeError("Nenhum FID disponível")
    success = 0; failures = []
    # Keep existing members even if they have moved: the site shows their current alliance.
    for i, fid in enumerate(sorted(ids, key=int), 1):
        try:
            row = collect(fid)
            if row["alianca"] not in ALLIANCES:
                print(f"[{i}/{len(ids)}] {fid}: fora das alianças monitoradas, ignorado")
                continue
            old.append(row); success += 1
            print(f"[{i}/{len(ids)}] OK {fid} ({row['alianca']})")
        except Exception as e:
            failures.append((datetime.now(TZ).isoformat(), fid, str(e)))
            print(f"[{i}/{len(ids)}] ERRO {fid}: {e}")
        time.sleep(1.5)
    if failures:
        exists = ERRORS.exists()
        with ERRORS.open("a", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            if not exists: w.writerow(["data_hora", "fid", "erro"])
            w.writerows(failures)
    if success == 0: raise RuntimeError("Nenhum jogador atualizado; histórico e site preservados")
    save_history(old)
    print(f"Coleta concluída: {success} sucesso(s), {len(failures)} erro(s), {len(ids)} IDs")

if __name__ == "__main__": main()
