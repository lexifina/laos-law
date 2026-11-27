"""Bank of the Lao PDR legal-text lists (bol.gov.la, Lao and English menus) -> raw/bol/list.json
usage: python bol_list.py <root>"""
import requests, re, html, json, os, sys, time
ROOT = sys.argv[1]
D = os.path.join(ROOT, 'raw', 'bol'); os.makedirs(D, exist_ok=True)
import urllib3; urllib3.disable_warnings()
S = requests.Session(); S.verify = False  # the host sends an incomplete certificate chain
S.headers['User-Agent'] = 'Mozilla/5.0 (compatible; law-archive-research)'
PAGES = ['law', 'ordinances', 'edict', 'decrees', 'decisions', 'decisionsLimit', 'Rule', 'PR_CB', 'order', 'Instruction',
         'Legislation']
out = []
for lang in ['', 'en/']:
    for p in PAGES:
     seen = set()
     for start in range(0, 2000, 10):
        url = 'https://www.bol.gov.la/' + lang + p + ('?start=%d' % start if start else '')
        r = S.get(url, timeout=60)
        open(os.path.join(D, (lang.strip('/') or 'lo') + '_' + p + '_' + str(start) + '.html'), 'w', encoding='utf8').write(r.text)
        s = r.text
        s = s[s.find('main-content-left') if 'main-content-left' in s else 0:]
        n = 0
        for row in re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.S):
            pdf = re.findall(r'href="([^"]+\.pdf)"', row)
            cells = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', c))).strip()
                     for c in re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)]
            if pdf and pdf[0] not in seen:
                seen.add(pdf[0])
                out.append(dict(lang=lang.strip('/') or 'lo', page=p, cells=cells, pdfs=pdf)); n += 1
        print(lang or 'lo', p, start, r.status_code, n, flush=True)
        time.sleep(1)
        if not n or ('start=%d' % (start + 10)) not in s:
            break
json.dump(out, open(os.path.join(D, 'list.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
print(len(out))
