"""Public Kingshot.net data collector, independent of MightPulse."""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'Kingshot_Extra_148.json'
BASE = 'https://kingshot.net/api'
SESSION = requests.Session()
SESSION.headers.update({'Accept':'application/json','User-Agent':'Kingshot148Dashboard/1.0'})

def get(path, params=None):
    for attempt in range(4):
        try:
            r = SESSION.get(BASE + path, params=params, timeout=35)
            if r.status_code in (429, 500, 502, 503, 504):
                delay = r.headers.get('Retry-After', '')
                try: wait = min(120, max(2, float(delay)))
                except ValueError: wait = 5 * (attempt + 1)
                time.sleep(wait)
                continue
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError):
            if attempt == 3: raise
            time.sleep(4 * (attempt + 1))
    raise RuntimeError('Kingshot.net API unavailable')

def main():
    previous = {}
    if OUT.exists():
        try: previous = json.loads(OUT.read_text(encoding='utf-8'))
        except (OSError, ValueError): pass
    data = dict(previous)
    successful = 0
    try:
        payload = get('/gift-codes')
        gift = payload.get('data', {})
        if not isinstance(gift.get('giftCodes'), list): raise ValueError('Invalid gift codes response')
        data['gifts'] = gift
        successful += 1
    except Exception as e: print('Gift codes unavailable:', e)
    try:
        matches = []
        seen = set()
        # Query both kingdom positions, then filter locally.
        for field in ('kingdom_a','kingdom_b'):
            for page in range(1, 21):
                payload = get('/kvk/matches', {field:148,'season':'all','limit':100,'page':page})
                batch = payload.get('data', [])
                if not isinstance(batch,list): raise ValueError('Invalid KvK response')
                for match in batch:
                    if 148 not in (match.get('kingdom_a'),match.get('kingdom_b')): continue
                    key = match.get('kvk_id') or (match.get('season_id'),match.get('kingdom_a'),match.get('kingdom_b'))
                    if key not in seen: matches.append(match); seen.add(key)
                if not payload.get('pagination', {}).get('hasMore') or not batch: break
        if matches:
            data['kvk'] = sorted(matches,key=lambda m:(m.get('season_date') or ''),reverse=True)
            successful += 1
        else: print('KvK API returned no matches for 148; retaining prior data')
    except Exception as e: print('KvK unavailable:', e)
    try:
        payload = get('/events', {'kingdom':148})
        if not isinstance(payload.get('calendar',{}).get('events'),list): raise ValueError('Invalid event response')
        data['events'] = payload
        successful += 1
    except Exception as e: print('Events unavailable:', e)
    if successful == 0: raise RuntimeError('All Kingshot.net requests failed; preserving previous data')
    data['updated_at'] = datetime.now(timezone.utc).isoformat()
    temp = OUT.with_suffix('.tmp')
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    os.replace(temp,OUT)
    print('Kingshot.net sections updated:',successful)

if __name__ == '__main__': main()
