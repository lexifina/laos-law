"""Food and Drug Department (Ministry of Health) legal documents page (fdd.gov.la/content.php?id=30) -> raw/fdd/
list.json + PDFs. 1 request in flight, ~1 s apart. usage: python fdd_fetch.py <root>"""
import requests, re, html, json, os, sys, time, urllib.parse
ROOT = sys.argv[1]
D = os.path.join(ROOT, 'raw', 'fdd'); os.makedirs(os.path.join(D, 'files'), exist_ok=True)
S = requests.Session(); S.headers['User-Agent'] = 'Mozilla/5.0 (compatible; law-archive-research)'
r = S.get('https://www.fdd.gov.la/content.php?id=30', timeout=120)
open(os.path.join(D, 'page.html'), 'w', encoding='utf8').write(r.text)
items, seen = [], set()
for row in re.findall(r'<tr[^>]*>(.*?)</tr>', r.text, re.S):
    m = re.search(r'href="(download/contentfiles/[^"]+)"', row)
    if not m or m.group(1) in seen:
        continue
    seen.add(m.group(1))
    tds = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', c))).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)]
    items.append(dict(cells=tds, pdf=html.unescape(m.group(1))))
json.dump(items, open(os.path.join(D, 'list.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
for it in items:
    out = os.path.join(D, 'files', re.sub(r'[\\/:*?"<>|]', '_', it['pdf'].rsplit('/', 1)[-1]))
    if os.path.exists(out):
        continue
    try:
        x = S.get('https://www.fdd.gov.la/' + urllib.parse.quote(it['pdf']), timeout=(30, 300))
        if x.status_code == 200 and x.content[:4] == b'%PDF':
            open(out, 'wb').write(x.content)
        else:
            print('pdf', it['pdf'], x.status_code, flush=True)
    except requests.RequestException as e:
        print('ERR', it['pdf'], e, flush=True)
    time.sleep(1)
print(len(items), 'rows')
