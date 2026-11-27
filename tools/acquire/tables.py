"""Write data/acts.csv and data/held.csv of <repo> from corpus.json, wipo_corpus.json, held.json and wipo_held.json,
and print the counts the README quotes. usage: python tables.py <root> <repo>"""
import json, csv, os, sys, subprocess, collections
sys.stdout.reconfigure(encoding='utf-8')
ROOT, REPO = sys.argv[1], sys.argv[2]
acts = json.load(open(os.path.join(ROOT, 'corpus.json'), encoding='utf8'))
acts += json.load(open(os.path.join(ROOT, 'wipo_corpus.json'), encoding='utf8'))
acts += json.load(open(os.path.join(ROOT, 'ws_corpus.json'), encoding='utf8'))
for extra in ('faolex_corpus.json', 'bol_corpus.json', 'simple_corpus.json'):
    if os.path.exists(os.path.join(ROOT, extra)):
        acts += json.load(open(os.path.join(ROOT, extra), encoding='utf8'))
# one row per act folder: languages from several sources are merged
_m = {}
for a in acts:
    if a['path'] in _m:
        b = _m[a['path']]
        b['langs'] = {**a['langs'], **b['langs']}
        b['files'] = {**a['files'], **b['files']}
    else:
        _m[a['path']] = dict(a, langs=dict(a['langs']), files=dict(a['files']))
acts = list(_m.values())
held = json.load(open(os.path.join(ROOT, 'held.json'), encoding='utf8'))
for extra, src in (('faolex_held.json', 'faolex'), ('bol_held.json', 'bol'), ('simple_held.json', 'other')):
    if os.path.exists(os.path.join(ROOT, extra)):
        for h in json.load(open(os.path.join(ROOT, extra), encoding='utf8')):
            if any(k in h[-1] for k in ('already held', 'already on record', 'path correction', 'not a kind', 'promulgating decree', 'second FAOLEX')):
                continue
            held.append(dict(source=src, id=h[0], title=h[1], reason=h[2]))
files = set(subprocess.run(['git', '-C', REPO, '-c', 'core.quotepath=off', 'ls-tree', '-r', '--name-only', 'HEAD'],
                           capture_output=True, text=True, encoding='utf8').stdout.split('\n'))
acts = [a for a in acts if any(f in files for f in a['files'])]
acts.sort(key=lambda a: (a['date'], a['path']))
with open(os.path.join(REPO, 'data', 'acts.csv'), 'w', encoding='utf8', newline='') as fh:
    w = csv.writer(fh, lineterminator='\n')
    w.writerow(['path', 'kind', 'date', 'number', 'title_lo', 'title_en', 'languages', 'articles_lo', 'articles_en',
                'source_page', 'source_lo', 'source_en', 'text_source'])
    for a in acts:
        L = a['langs']
        ts = []
        if any(v.get('conv') for v in L.values()):
            ts.append('legacy-font conversion (Lao)')
        if any(v.get('secondary') for v in L.values()):
            ts.append('secondary copy: ' + '; '.join(v['source_name'] for v in L.values() if v.get('secondary')))
        w.writerow([a['path'], a['kind'], a.get('in_force') or a['date'], a.get('number') or '', a.get('title_lo') or '',
                    a.get('title_en') or '', '+'.join(sorted(L, key=lambda x: (x != 'en', x))),
                    L.get('lo', {}).get('articles', ''), L.get('en', {}).get('articles', ''), a.get('page') or '',
                    L.get('lo', {}).get('source', ''), L.get('en', {}).get('source', ''), ', '.join(ts)])
with open(os.path.join(REPO, 'data', 'held.csv'), 'w', encoding='utf8', newline='') as fh:
    w = csv.writer(fh, lineterminator='\n')
    w.writerow(['source', 'id', 'type', 'date', 'title', 'reason'])
    for h in held:
        w.writerow([h['source'], h['id'], h.get('type', ''), h.get('date', ''), h['title'], h['reason']])
nf = sum(len([f for f in a['files'] if f in files]) for a in acts)
top = collections.Counter(a['path'].split('/')[0] for a in acts)
lo = sum(1 for a in acts if 'lo' in a['langs'])
en = sum(1 for a in acts if 'en' in a['langs'])
conv = sum(1 for a in acts if any(v.get('conv') for v in a['langs'].values()))
sec = sum(1 for a in acts if any(v.get('secondary') for v in a['langs'].values()))
print('acts', len(acts), 'files', nf, 'years', acts[0]['date'][:4], acts[-1]['date'][:4], dict(top))
print('lo', lo, 'en', en, 'converted', conv, 'secondary', sec, 'held', len(held))
print('record_from', min(a.get('in_force') or a['date'] for a in acts), 'record_to', max(a.get('in_force') or a['date'] for a in acts))
