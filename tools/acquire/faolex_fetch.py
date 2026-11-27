"""Secondary source: FAOLEX (FAO) records for the Lao PDR and their full-text PDFs.

    python -X utf8 faolex_fetch.py <root>     # records then PDFs, 1 in flight, ~1 s apart; <root>/STOP ends it

Record URLs come from FAOLEX's public sitemaps (raw/faolex/lao_urls.json, the 501 records whose slug ends in -lao).
Policies, strategies and plans are skipped (not law). 403/429 stops the run (no way round a block).
"""
import json, os, re, sys, time
import requests

ROOT = sys.argv[1]
C = os.path.join(ROOT, 'raw', 'faolex')
LOG = os.path.join(ROOT, 'progress.log')
UA = {'User-Agent': 'Mozilla/5.0 (compatible; law-archive-research)'}
NOT_LAW = re.compile(r'polic|strateg|-plan-|-plan$|programme|program-|guideline|vision|framework-for|action-plan'
                     r'|roadmap|master-plan|manual|white-paper|report', re.I)


def log(msg):
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(time.strftime('%H:%M:%S ') + '[faolex] ' + msg + '\n')


def get(s, url, gap):
    for attempt in range(5):
        if os.path.exists(os.path.join(ROOT, 'STOP')):
            raise SystemExit('STOP')
        try:
            r = s.get(url, timeout=(30, 180))
            if r.status_code in (403, 429):
                log(f'{r.status_code} on {url}: stopping')
                raise SystemExit(1)
            if r.status_code < 500:
                return r, max(1.0, gap / 2)
        except requests.RequestException as e:
            log(f'{type(e).__name__} on {url}')
        gap = min(30.0, gap * 2)
        time.sleep(gap)
    return None, gap


def main():
    os.makedirs(os.path.join(C, 'rec'), exist_ok=True)
    os.makedirs(os.path.join(C, 'pdf'), exist_ok=True)
    urls = [u for u in json.load(open(os.path.join(C, 'lao_urls.json'))) if not NOT_LAW.search(u.rsplit('/', 1)[-1])]
    log(f'{len(urls)} records (policies etc. skipped)')
    s = requests.Session(); s.headers.update(UA)
    gap = 1.0
    for i, u in enumerate(urls if 'pdf' not in sys.argv[2:] else []):
        fid = re.search(r'LEX-FAOC(\d+)', u).group(1)
        p = os.path.join(C, 'rec', fid + '.json')
        if os.path.exists(p):
            continue
        r, gap = get(s, u, gap)
        m = r is not None and re.search(r'id="prerendered-document">(.*?)</script>', r.text, re.S)
        if not m:
            log(f'record {fid}: {r.status_code if r is not None else "failed"}')
            time.sleep(gap); continue
        d = json.loads(m.group(1))['doc']
        d['_url'] = u
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        if i % 50 == 0:
            log(f'records {i}/{len(urls)}')
        time.sleep(gap)
    log('records done')
    n = 0
    for fn in sorted(os.listdir(os.path.join(C, 'rec'))):
        d = json.load(open(os.path.join(C, 'rec', fn), encoding='utf-8'))
        for f in d.get('links_to_full_text') or []:
            out = os.path.join(C, 'pdf', f)
            if not f.lower().endswith('.pdf') or os.path.exists(out):
                continue
            r, gap = get(s, 'https://faolex.fao.org/docs/pdf/' + f, gap)
            if r is not None and r.status_code == 200 and r.content[:4] == b'%PDF':
                open(out + '.part', 'wb').write(r.content); os.replace(out + '.part', out)
                n += 1
                if n % 25 == 0:
                    log(f'{n} PDFs')
            else:
                log(f'pdf {f}: {r.status_code if r is not None else "failed"}')
            time.sleep(gap)
    log(f'FINISHED: {n} PDFs')


if __name__ == '__main__':
    main()
