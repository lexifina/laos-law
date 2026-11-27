"""Two small official publishers -> raw/moic/ and raw/lsc/ (list.json + PDFs). 1 request in flight, ~1 s apart.
- Ministry of Industry and Commerce legal repository (moic.gov.la/api/laws, the JSON its laws page reads)
- Lao Securities Commission Office legislation lists (lsc.gov.la/legislation/*.php)
usage: python misc_fetch.py <root>"""
import requests, re, html, json, os, sys, time, urllib.parse
ROOT = sys.argv[1]
LOG = os.path.join(ROOT, 'progress.log')
S = requests.Session(); S.headers['User-Agent'] = 'Mozilla/5.0 (compatible; law-archive-research)'


def log(m):
    with open(LOG, 'a', encoding='utf8') as f:
        f.write(time.strftime('%H:%M:%S ') + '[misc] ' + m + '\n')


def get(url):
    for a in range(5):
        if os.path.exists(os.path.join(ROOT, 'STOP')):
            raise SystemExit('STOP')
        try:
            r = S.get(url, timeout=(30, 300))
            if r.status_code in (403, 429):
                log(f'{r.status_code} on {url}: stopping'); return None
            if r.status_code < 500:
                return r
        except requests.RequestException as e:
            log(f'{type(e).__name__} on {url}')
        time.sleep(10 * (a + 1))
    return None


def save(url, out):
    if os.path.exists(out):
        return
    r = get(url)
    if r is not None and r.status_code == 200 and r.content[:4] == b'%PDF':
        open(out + '.part', 'wb').write(r.content); os.replace(out + '.part', out)
    else:
        log(f'pdf {url}: {r.status_code if r is not None else "failed"}')
    time.sleep(1)


# MOIC
D = os.path.join(ROOT, 'raw', 'moic'); os.makedirs(os.path.join(D, 'files'), exist_ok=True)
r = get('https://www.moic.gov.la/api/laws?page=1&limit=500')
items = r.json()['data']
json.dump(items, open(os.path.join(D, 'list.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
for it in items:
    if it.get('file_url'):
        save('https://www.moic.gov.la' + it['file_url'], os.path.join(D, 'files', it['file_url'].rsplit('/', 1)[-1]))
log(f'moic: {len(items)} rows')

# LSC
D = os.path.join(ROOT, 'raw', 'lsc'); os.makedirs(os.path.join(D, 'files'), exist_ok=True)
items = []
for kind in ['laws', 'resolutions', 'ordinance', 'decree', 'order', 'agreement', 'guideline', 'regulation']:
    seen = set()
    for page in range(1, 50):
        r = get(f'https://www.lsc.gov.la/legislation/{kind}.php?page={page}')
        if r is None:
            break
        n = 0
        for row in re.findall(r'<tr>(.*?)</tr>', r.text, re.S):
            m = re.search(r'readpdf\.php\?id=(\d+)&(?:amp;)?pdf=([^"]+)"', row)
            if not m or m.group(1) in seen:
                continue
            seen.add(m.group(1)); n += 1
            tds = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', c))).strip()
                   for c in re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)]
            items.append(dict(kind=kind, id=int(m.group(1)), number=tds[0], title=re.sub(r'\s*\(\d+\)\s*$', '', tds[1]),
                              date=tds[2], pdf=urllib.parse.unquote(html.unescape(m.group(2)))))
        time.sleep(1)
        if not n or f'page={page + 1}' not in r.text:
            break
json.dump(items, open(os.path.join(D, 'list.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
for it in items:
    save('https://www.lsc.gov.la/Doc_legal/' + urllib.parse.quote(it['pdf']),
         os.path.join(D, 'files', f"{it['id']}_" + re.sub(r'[\\/:*?"<>|]', '_', it['pdf'])))
log(f'lsc: {len(items)} rows; FINISHED')
