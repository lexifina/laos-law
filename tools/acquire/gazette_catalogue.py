"""Catalogue of the acts published in the Lao Official Gazette (facts only, no law text) -> gazette-index/ in <repo>.

One file per act: gazette-index/<kind>/<year>/gazette-<id>.md with the Lao title, kind, responsible body, the date of the
act, the Gazette publication day and the links to the Gazette's record and PDFs (most are scans, so their text is not
taken). Orders (ຄໍາສັ່ງ) are left out: many are individual measures. One commit per day of acts, dated noon
Asia/Vientiane on the date of the act as the Gazette lists it, appended to main with git fast-import; entries already
on record are skipped. usage: python gazette_catalogue.py <root> <repo>"""
import json, os, re, sys, subprocess, calendar, datetime, collections, urllib.parse
ROOT, REPO = sys.argv[1], sys.argv[2]
REF = os.environ.get('REF', 'refs/heads/main')
B = 'https://laoofficialgazette.gov.la'
FOLDER = {'ກົດໝາຍ': ('laws', 'law'), 'ດໍາລັດ': ('decrees', 'decree'), 'ຂໍ້ຕົກລົງ': ('decisions', 'decision'),
          'ຄໍາແນະນໍາ': ('instructions', 'instruction'), 'ລັດຖະບັນຍັດ': ('presidential-edicts', 'presidential edict'),
          'ມະຕິຕົກລົງ': ('resolutions', 'resolution'), 'ລັດຖະທໍາມະນູນ': ('constitution', 'constitution'),
          'ປະມວນກົດໝາຍ ແພ່ງ': ('codes', 'code'), 'ປະມວນກົດໝາຍ ອາຍາ': ('codes', 'code')}
idx = json.load(open(os.path.join(ROOT, 'raw', 'gazette_index.json'), encoding='utf8'))
existing = set(subprocess.run(['git', '-C', REPO, '-c', 'core.quotepath=off', 'ls-tree', '-r', '--name-only', 'HEAD', 'gazette-index/'],
                              capture_output=True, text=True, encoding='utf8').stdout.split('\n'))


def iso(s):
    m = re.match(r'(\d{1,2})-(\d{1,2})-(\d{4})$', (s or '').strip())
    return f'{int(m.group(3)):04d}-{int(m.group(2)):02d}-{int(m.group(1)):02d}' if m else None


def url(u):
    return B + urllib.parse.quote(urllib.parse.unquote(u))


acts = {}
for o in idx:
    if o['id'] in acts or o['type'] not in FOLDER:
        continue
    d = iso(o['date'])
    if not d:
        continue
    acts[o['id']] = dict(o, iso=d, gz=iso(o.get('gazette')))
byday = collections.defaultdict(list)
for a in acts.values():
    folder, kind = FOLDER[a['type']]
    path = f"gazette-index/{folder}/{a['iso'][:4]}/gazette-{a['id']}.md"
    if path in existing:
        continue
    title = re.sub(r'\s+', ' ', a['title']).strip()
    body = [f'# {title}', '', f"Kind: {a['type']} ({kind})", f"Date of the act: {a['iso']}"]
    if a['gz']:
        body.append(f"Published in the Lao Official Gazette: {a['gz']}")
    if a.get('agency'):
        body.append(f"Responsible body: {re.sub(r'[ ]+', ' ', a['agency']).strip()}")
    body.append(f"Record: {B}/index.php?r=site/display&id={a['id']}")
    for u in a['pdf_lo']:
        body.append(f'PDF (Lao): {url(u)}')
    for u in a['pdf_en']:
        body.append(f'PDF (English): {url(u)}')
    byday[a['iso']].append((path, title, kind, '\n'.join(body) + '\n'))


def ts(date):
    y, m, d = map(int, date.split('-'))
    return calendar.timegm(datetime.datetime(y, m, d, 5, 0, 0).timetuple())


p = subprocess.Popen(['git', '-C', REPO, 'fast-import', '--quiet', '--done'], stdin=subprocess.PIPE)
w = p.stdin
first = True
n = 0
for day in sorted(byday):
    ents = sorted(byday[day])
    kinds = collections.Counter(k for _, _, k, _ in ents)
    subj = f"gazette-index: {len(ents)} {'entry' if len(ents) == 1 else 'entries'} of {day} (" + \
           ', '.join(f'{v} {k}{"s" if v > 1 else ""}' for k, v in sorted(kinds.items())) + ')'
    lines = [subj, '', f'Acts dated {day} as listed by the Lao Official Gazette; catalogue facts only (title, kind, '
             'responsible body, dates, links), no law text.', '']
    lines += [f'- {t}' for _, t, _, _ in ents[:40]]
    if len(ents) > 40:
        lines.append(f'- ... and {len(ents) - 40} more')
    lines += ['', f'Law: Gazette index entries of {day}', 'Kind: catalogue', f'Enacted: {day}', f'In-force: {day}',
              'In-force-basis: date of the act as the Lao Official Gazette lists it (catalogue facts; not the day the act took effect)',
              f'Source: {B}/', 'Text-source: catalogue facts, no law text', 'Language: lo']
    msg = ('\n'.join(lines) + '\n').encode('utf8')
    t = ts(day)
    w.write(f'commit {REF}\n'.encode())
    w.write(f'author Gazette index entries of {day} <gazette-index-{day}@laos-law.invalid> {t} +0700\n'.encode('utf8'))
    w.write(f'committer Lexifina <laos-law@lexifina.com> {t} +0700\n'.encode('utf8'))
    w.write(b'data %d\n' % len(msg) + msg + b'\n')
    if first:
        w.write(b'from refs/heads/main^0\n'); first = False
    for path, _, _, content in ents:
        data = content.encode('utf8')
        w.write(f'M 100644 inline {path}\n'.encode('utf8'))
        w.write(b'data %d\n' % len(data) + data + b'\n')
    n += 1
w.write(b'done\n'); w.close()
print('fast-import rc', p.wait(), 'commits', n, 'entries', sum(len(v) for v in byday.values()))
