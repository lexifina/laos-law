"""Fetch the wikitext of Lao law pages on (multilingual) Wikisource -> raw/wikisource/<pageid>.json
usage: python ws_fetch.py <root>   (needs raw/wikisource/pages.json: title -> pageid)"""
import requests, json, os, sys, time
ROOT = sys.argv[1]
D = os.path.join(ROOT, 'raw', 'wikisource')
pages = json.load(open(os.path.join(D, 'pages.json'), encoding='utf8'))
S = requests.Session(); S.headers['User-Agent'] = 'law-archive-research/1.0 (generic client)'
API = 'https://wikisource.org/w/api.php'
for title, pid in pages.items():
    out = os.path.join(D, f'{pid}.json')
    if os.path.exists(out):
        continue
    for a in range(4):
        try:
            r = S.get(API, params=dict(action='query', pageids=pid, prop='revisions|info', rvprop='content|ids|timestamp',
                                       rvslots='main', inprop='url', format='json', formatversion=2), timeout=90)
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(30 * (a + 1)); continue
            p = r.json()['query']['pages'][0]
            rev = p['revisions'][0]
            json.dump(dict(title=p['title'], pageid=pid, url=p.get('fullurl'), revid=rev['revid'], timestamp=rev['timestamp'],
                           text=rev['slots']['main']['content']), open(out, 'w', encoding='utf8'), ensure_ascii=False)
            break
        except Exception as e:
            print('ERR', pid, e, flush=True); time.sleep(20 * (a + 1))
    time.sleep(1)
print('FINISHED')
