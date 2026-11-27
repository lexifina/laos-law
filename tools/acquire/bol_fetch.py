"""Bank of the Lao PDR: the PDFs listed in raw/bol/list.json -> raw/bol/files/. 1 request in flight, ~1 s apart;
<root>/STOP ends it; 403/429 stops the run. usage: python bol_fetch.py <root>"""
import json, os, sys, time, urllib.parse
import requests, urllib3
urllib3.disable_warnings()
ROOT = sys.argv[1]
D = os.path.join(ROOT, 'raw', 'bol')
LOG = os.path.join(ROOT, 'progress.log')
S = requests.Session(); S.verify = False  # the host sends an incomplete certificate chain
S.headers['User-Agent'] = 'Mozilla/5.0 (compatible; law-archive-research)'


def log(m):
    with open(LOG, 'a', encoding='utf8') as f:
        f.write(time.strftime('%H:%M:%S ') + '[bol] ' + m + '\n')


items = json.load(open(os.path.join(D, 'list.json'), encoding='utf8'))
os.makedirs(os.path.join(D, 'files'), exist_ok=True)
# probe: the first 128 KB and last 64 KB of each PDF (HTTP Range); a PDF with no font object there is a scan
PROBE = os.path.join(D, 'probe.json')
probe = json.load(open(PROBE, encoding='utf8')) if os.path.exists(PROBE) else {}
for it in items:
    for u in it['pdfs']:
        if u in probe:
            continue
        url = 'https://www.bol.gov.la/' + ('' if it['lang'] == 'lo' else 'en/') + urllib.parse.quote(u.lstrip('/'))
        if os.path.exists(os.path.join(ROOT, 'STOP')):
            raise SystemExit('STOP')
        try:
            a = S.get(url, headers={'Range': 'bytes=0-131071'}, timeout=(30, 120))
            if a.status_code in (403, 429):
                log(f'{a.status_code} on {url}: stopping'); raise SystemExit(1)
            b = S.get(url, headers={'Range': 'bytes=-65536'}, timeout=(30, 120))
            blob = a.content + b.content
            probe[u] = dict(status=a.status_code, size=(a.headers.get('Content-Range') or '/').rsplit('/', 1)[-1],
                            font=b'/Font' in blob or b'/ToUnicode' in blob, image=b'/Image' in blob)
        except requests.RequestException as e:
            log(f'probe {type(e).__name__} on {url}')
        json.dump(probe, open(PROBE, 'w', encoding='utf8'), indent=0)
        time.sleep(0.5)
log(f"probe done: {sum(1 for v in probe.values() if v.get('font'))} of {len(probe)} with fonts")
n = 0
for it in items:
    for u in it['pdfs']:
        out = os.path.join(D, 'files', u.rsplit('/', 1)[-1])
        if os.path.exists(out) or not probe.get(u, {}).get('font'):
            continue
        url = 'https://www.bol.gov.la/' + ('' if it['lang'] == 'lo' else 'en/') + urllib.parse.quote(u.lstrip('/'))
        for a in range(5):
            if os.path.exists(os.path.join(ROOT, 'STOP')):
                raise SystemExit('STOP')
            try:
                r = S.get(url, timeout=(30, 300))
                if r.status_code in (403, 429):
                    log(f'{r.status_code} on {url}: stopping'); raise SystemExit(1)
                if r.status_code >= 500:
                    time.sleep(15 * (a + 1)); continue
                if r.status_code == 200 and r.content[:4] == b'%PDF':
                    open(out + '.part', 'wb').write(r.content); os.replace(out + '.part', out); n += 1
                else:
                    log(f'pdf {u}: {r.status_code}')
                break
            except requests.RequestException as e:
                log(f'{type(e).__name__} on {url}'); time.sleep(10 * (a + 1))
        if n % 50 == 0 and n:
            log(f'{n} PDFs')
        time.sleep(1)
log(f'FINISHED: {n} PDFs')
