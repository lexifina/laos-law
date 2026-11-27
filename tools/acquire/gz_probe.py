"""Sample Lao Gazette PDFs to measure how many have a text layer. usage: gz_probe.py <root> <n>"""
import json, os, sys, random, re, time, urllib.parse
import requests, pymupdf
ROOT, N = sys.argv[1], int(sys.argv[2]); B = "https://laoofficialgazette.gov.la"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
idx = json.load(open(os.path.join(ROOT, 'raw/gazette_index.json'), encoding='utf8'))
random.seed(7)
ORDER = 'ຄໍາສັ່ງ'
pool = [o for o in idx if o['pdf_lo'] and o['type'] != ORDER]
S = requests.Session(); S.headers.update(UA)
for o in random.sample(pool, N):
    u = o['pdf_lo'][0]
    dst = os.path.join(ROOT, 'raw/gz_files', str(o['id']), 'lo__' + re.sub(r'[\\/:*?"<>|]', '_', u.rsplit('/', 1)[-1]))
    if not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        r = None
        for a in range(4):
            try:
                r = S.get(B + urllib.parse.quote(urllib.parse.unquote(u)), timeout=300); break
            except Exception as e:
                print('ERR', e.__class__.__name__, flush=True); time.sleep(5 * (a + 1))
        if r is None: continue
        if r.status_code != 200:
            print(o['id'], 'HTTP', r.status_code, flush=True); continue
        open(dst, 'wb').write(r.content)
        time.sleep(1)
    d = pymupdf.open(dst)
    t = ''.join(p.get_text() for p in d)
    lao = sum(1 for ch in t if '຀' <= ch <= '໿')
    fonts = sorted({f[3].split('+')[-1] for p in d for f in p.get_fonts()})
    print(o['id'], o['date'], d.page_count, len(t.strip()), lao, os.path.getsize(dst) // 1024, 'KB', fonts[:5], flush=True)
