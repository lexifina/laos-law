"""Second duplicate check for FAOLEX acts filed as new: the act number written in any form in the FAOLEX title
("No. 07/NA", "Law 07/NA", "07/PM") against acts on record from other sources in the same folder within a year.
usage: faolex_dupscan2.py <root>"""
import json, os, re, sys, datetime
ROOT = sys.argv[1]
acts = []
for f in ['corpus.json', 'wipo_corpus.json', 'ws_corpus.json']:
    acts += json.load(open(os.path.join(ROOT, f), encoding='utf8'))
paths = {a['path'] for a in acts}
fx = [a for a in json.load(open(os.path.join(ROOT, 'faolex_corpus.json'), encoding='utf8')) if a['path'] not in paths]


def nn(n):
    return re.sub(r'^0+(?=\d)', '', (n or '').split('/')[0].split('-')[0].split('.')[0]).lower()


def nums(t):
    out = set(m.group(1) for m in re.finditer(r'\b(\d{1,5})\s*/\s*[A-Za-z]', t))
    out |= set(m.group(1) for m in re.finditer(r'\bNo\.?\s*(\d{1,5})', t))
    return {nn(x) for x in out}


for a in fx:
    ns_ = nums(a['faolex_title'])
    if a.get('number'):
        ns_.add(nn(a['number']))
    da = datetime.date.fromisoformat(a['date'])
    for b in acts:
        if b['path'].split('/')[0] != a['path'].split('/')[0]:
            continue
        bn = nn(b.get('number')) or nn(re.match(r'[^/]+/\d{4}/(\d+)', b['path']).group(1) if re.match(r'[^/]+/\d{4}/(\d+)-', b['path']) and not re.match(r'[^/]+/\d{4}/\d{2}-\d{2}-', b['path']) else '')
        if not bn or bn not in ns_:
            continue
        dd = abs((da - datetime.date.fromisoformat(b['date'])).days)
        if dd <= 366:
            print(f"{a['path']} [{a['date']} {list(a['langs'])}] '{a['faolex_title'][:60]}'\n    ~ {b['path']} [{b['date']} {list(b['langs'])}] '{(b.get('title_en') or b.get('title_lo') or '')[:60]}' dd={dd}")
