"""Fetch WIPO Lex national legislation of Laos: detail pages and their PDFs (every language).
usage: python wipo_fetch.py <root>   -> raw/wipo/<id>.html, raw/wipo/<id>/<file>.pdf, raw/wipo/index.json"""
import requests, re, os, sys, json, time, html
ROOT = sys.argv[1]
OUT = os.path.join(ROOT, 'raw', 'wipo')
os.makedirs(OUT, exist_ok=True)
S = requests.Session()
S.headers['User-Agent'] = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'


def get(u):
    for a in range(4):
        r = S.get(u, timeout=120)
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(20 * (a + 1))
            continue
        return r
    return r


prof = get('https://www.wipo.int/wipolex/en/members/profile/LA').text
ids = sorted(set(re.findall(r'/wipolex/en/legislation/details/(\d+)', prof)), key=int)
index = []
for i in ids:
    p = os.path.join(OUT, f'{i}.html')
    if not os.path.exists(p):
        r = get(f'https://www.wipo.int/wipolex/en/legislation/details/{i}')
        open(p, 'w', encoding='utf8').write(r.text)
        time.sleep(1)
    t = open(p, encoding='utf8').read()
    title = html.unescape(re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S).group(1)).strip() if re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S) else ''
    title = re.sub(r'<[^>]+>|\s+', ' ', title).strip()
    facts = {}
    for k, v in re.findall(r'<h3[^>]*>\s*(.*?)\s*</h3>\s*(?:<[^>]+>\s*)*(.*?)<', t, re.S):
        k = re.sub(r'<[^>]+>', '', k).strip()
        if k and v.strip():
            facts[k] = html.unescape(v.strip())
    pdfs = []
    for u in dict.fromkeys(html.unescape(m) for m in re.findall(r'(https://wipolex-res\.wipo\.int/edocs/lexdocs/laws/[^"\']+Signature[^"\']+)', t)):
        fn = u.split('?')[0].rstrip('/').split('/')[-1]
        if not fn.lower().endswith(('.pdf', '.html', '.htm', '.doc', '.docx')):
            continue
        fp = os.path.join(OUT, i, fn)
        if not os.path.exists(fp):
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            r = get(u)
            if r.status_code == 200 and r.content[:5] == b'%PDF-':
                open(fp, 'wb').write(r.content)
            time.sleep(1)
        pdfs.append(dict(file=fn, url=u.split('?')[0]))
    index.append(dict(id=i, title=title, facts=facts, pdfs=pdfs))
    print(i, title[:80], [x['file'] for x in pdfs], flush=True)
json.dump(index, open(os.path.join(OUT, 'index.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
print('FINISHED', len(index))
