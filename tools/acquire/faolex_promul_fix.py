"""Find FAOLEX acts filed under a promulgating presidential decree's number instead of the law it promulgates, and
the act on record they belong to. Prints a plan; with --apply writes faolex_moves.json (src base -> dst base).
usage: python faolex_promul_fix.py <root> <repo> [--apply]"""
import json, os, re, sys, subprocess
ROOT, REPO = sys.argv[1], sys.argv[2]
files = set(subprocess.run(['git', '-C', REPO, '-c', 'core.quotepath=off', 'ls-tree', '-r', '--name-only', 'HEAD'],
                           capture_output=True, text=True, encoding='utf8').stdout.split('\n'))
acts = []
for f in ['corpus.json', 'wipo_corpus.json', 'ws_corpus.json']:
    acts += json.load(open(os.path.join(ROOT, f), encoding='utf8'))
fx = json.load(open(os.path.join(ROOT, 'faolex_corpus.json'), encoding='utf8'))


def nn(n):
    return re.sub(r'^0+(?=\d)', '', (n or '').split('/')[0].split('-')[0]).lower()


moves = {}
for a in fx:
    t = a['faolex_title']
    m = re.search(r'promulgation of (?:the )?law(?: no\.?\s*(\d+))?', t, re.I)
    if not m:
        continue
    lawno = m.group(1)
    y = int(a['date'][:4])
    words = set(re.findall(r'[a-z]{4,}', a['path'].split('/')[-1]))
    cands = []
    for b in acts:
        if not b['path'].startswith('laws/') or abs(int(b['date'][:4]) - y) > 1:
            continue
        bw = set(re.findall(r'[a-z]{4,}', b['path'].split('/')[-1] + ' ' + (b.get('title_en') or '').lower()))
        if lawno and nn(b.get('number')) == nn(lawno):
            cands.append((3, b))
        elif lawno and re.match(r'laws/\d{4}/0*' + lawno + r'-', b['path']):
            cands.append((3, b))
        elif words and len(words & bw) >= max(1, len(words) - 1):
            cands.append((1, b))
    cands.sort(key=lambda c: -c[0])
    print(a['path'], '| law no', lawno, '|', t[:90])
    for s, b in cands[:3]:
        print('    ', s, b['path'], b['date'], list(b['langs']))
    if cands and cands[0][0] == 3:
        moves[a['path']] = cands[0][1]['path']
if '--apply' in sys.argv:
    json.dump(moves, open(os.path.join(ROOT, 'faolex_moves.json'), 'w', encoding='utf8'), indent=1)
print(len(moves), 'moves')
