"""Lao Customs Department legal texts (customs.gov.la, "ລະບຽບການທາງພາສີ") -> raw/customs/list.json + PDFs.
1 request in flight, ~1 s apart; <root>/STOP ends it; 403/429 stops the run. usage: python customs_fetch.py <root>"""
import requests, re, html, json, os, sys, time, urllib.parse
ROOT = sys.argv[1]
D = os.path.join(ROOT, 'raw', 'customs'); os.makedirs(os.path.join(D, 'files'), exist_ok=True)
B = 'https://www.customs.gov.la'
LOG = os.path.join(ROOT, 'progress.log')
S = requests.Session(); S.headers['User-Agent'] = 'Mozilla/5.0 (compatible; law-archive-research)'


def log(m):
    with open(LOG, 'a', encoding='utf8') as f:
        f.write(time.strftime('%H:%M:%S ') + '[customs] ' + m + '\n')


def get(url):
    for a in range(5):
        if os.path.exists(os.path.join(ROOT, 'STOP')):
            raise SystemExit('STOP')
        try:
            r = S.get(url, timeout=(30, 300))
            if r.status_code in (403, 429):
                log(f'{r.status_code} on {url}: stopping'); raise SystemExit(1)
            if r.status_code < 500:
                return r
        except requests.RequestException as e:
            log(f'{type(e).__name__} on {url}')
        time.sleep(10 * (a + 1))
    return None


items, seen = [], set()
for page in range(1, 200):
    r = get(f'{B}/index.php?r=site%2Fsearchlegal&page={page}')
    if r is None:
        break
    open(os.path.join(D, f'list_{page}.html'), 'w', encoding='utf8').write(r.text)
    n = 0
    for key, row in re.findall(r'<tr data-key="(\d+)">(.*?)</tr>', r.text, re.S):
        if key in seen:
            continue
        seen.add(key); n += 1
        tds = re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)
        txt = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', c))).strip() for c in tds]
        files = [html.unescape(re.search(r'file=([^"&]+)', c).group(1)) if re.search(r'file=([^"&]+)', c) else None
                 for c in tds[4:6]]
        items.append(dict(id=int(key), title=txt[0].replace('[ ຫຼ້າ​ສ​ຸດ ]', '').strip(), date=txt[1], type=txt[2],
                          agency=txt[3], pdf_lo=files[0] if files else None, pdf_en=files[1] if len(files) > 1 else None))
    log(f'list page {page}: {n} rows')
    time.sleep(1)
    if not n or f'page={page + 1}' not in r.text:
        break
json.dump(items, open(os.path.join(D, 'list.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
log(f'{len(items)} rows')
n = 0
for it in items:
    for f in (it['pdf_lo'], it['pdf_en']):
        if not f:
            continue
        out = os.path.join(D, 'files', re.sub(r'[\\/:*?"<>|]', '_', f))
        if os.path.exists(out):
            continue
        r = get(f'{B}/index.php?r=site%2Fdownloadfile1&file=' + urllib.parse.quote(f))
        if r is not None and r.status_code == 200 and r.content[:4] == b'%PDF':
            open(out + '.part', 'wb').write(r.content); os.replace(out + '.part', out); n += 1
        else:
            log(f'pdf {f}: {r.status_code if r is not None else "failed"}')
        time.sleep(1)
log(f'FINISHED: {n} PDFs')
