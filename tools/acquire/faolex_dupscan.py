"""List FAOLEX acts filed as new that look like an act already on record from another source (same folder, dates
within 60 days and similar title words, or same number within a year). usage: faolex_dupscan.py <root>"""
import json, os, re, sys, datetime
ROOT = sys.argv[1]
acts = []
for f in ['corpus.json', 'wipo_corpus.json', 'ws_corpus.json']:
    acts += json.load(open(os.path.join(ROOT, f), encoding='utf8'))
paths = {a['path'] for a in acts}
fx = [a for a in json.load(open(os.path.join(ROOT, 'faolex_corpus.json'), encoding='utf8')) if a['path'] not in paths]
STOP = {'law', 'decree', 'decision', 'the', 'and', 'lao', 'pdr', 'amended', 'dated', 'date', 'no', 'on', 'of', 'regulation',
        'instruction', 'order', 'prime', 'minister', 'ministerial', 'january', 'february', 'march', 'april', 'may', 'june',
        'july', 'august', 'september', 'october', 'november', 'december', 'revised', 'version', 'code'}


def W(a):
    s = a['path'].split('/')[-1] + ' ' + (a.get('title_en') or '')
    return {w for w in re.findall(r'[a-z]{3,}', s.lower()) if w not in STOP}


def d(s):
    return datetime.date.fromisoformat(s)


def nn(n):
    return re.sub(r'^0+(?=\d)', '', (n or '').split('/')[0].split('-')[0]).lower()


for a in fx:
    wa = W(a)
    for b in acts:
        if b['path'].split('/')[0] != a['path'].split('/')[0]:
            continue
        dd = abs((d(a['date']) - d(b['date'])).days)
        wb = W(b)
        j = len(wa & wb) / max(1, len(wa | wb))
        same_num = a.get('number') and nn(a['number']) == nn(b.get('number')) and dd < 400
        if (dd <= 60 and j >= 0.4) or (same_num and j >= 0.2) or (a['path'].startswith('codes/') and j >= 0.3):
            print(f"{a['path']} [{a['date']} {list(a['langs'])}]  ~  {b['path']} [{b['date']} {list(b['langs'])}] j={j:.2f} dd={dd}")
