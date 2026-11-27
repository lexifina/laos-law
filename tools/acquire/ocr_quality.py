"""Junk measure of the text taken from a corpus file: share of non-empty lines of 3 characters or fewer, and share of
Lao 'words' (space-separated runs) that hold a non-Lao, non-digit, non-punctuation symbol. usage: ocr_quality.py <corpus.json>"""
import json, re, sys
rows = []
for a in json.load(open(sys.argv[1], encoding='utf8')):
    for l, v in a['langs'].items():
        pre = a['path'] + '/' + ('' if l == 'lo' else l + '/')
        txt = '\n'.join(c for k, c in a['files'].items() if k.startswith(pre) and (l != 'lo' or not re.search(r'/(en|fr)/', k)))
        lines = [x for x in txt.split('\n') if x.strip()]
        short = sum(1 for x in lines if len(x.strip()) <= 3) / max(1, len(lines))
        odd = len(re.findall(r'[&@\[\]~“”?|{}<>«»^_=*#%$]', txt)) / max(1, len(txt)) * 1000
        rows.append((short, odd, l, (v.get('text_source') or '')[:14], a['path']))
for r in sorted(rows, reverse=True):
    print(f'{r[0]:.2f} {r[1]:5.1f} {r[2]} {r[3]:14} {r[4]}')
