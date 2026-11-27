"""Append one commit per act version to <repo>'s main with git fast-import.
usage: python commit_acts.py <root> <repo>   (skips acts whose path already exists at HEAD)"""
import json, os, sys, subprocess, re, calendar, datetime

ROOT, REPO = sys.argv[1], sys.argv[2]
corpus = json.load(open(os.path.join(ROOT, sys.argv[3] if len(sys.argv) > 3 else 'corpus.json'), encoding='utf8'))
existing_files = set(subprocess.run(['git', '-C', REPO, '-c', 'core.quotepath=off', 'ls-tree', '-r', '--name-only', 'HEAD'],
                                    capture_output=True, text=True, encoding='utf8').stdout.split('\n'))
LANG_NAME = {'lo': 'Lao', 'en': 'English', 'fr': 'French'}


def ts(date):
    y, m, d = map(int, date.split('-'))
    return calendar.timegm(datetime.datetime(y, m, d, 5, 0, 0).timetuple())  # 12:00 +0700


def author(a):
    name = (a.get('title_lo') or a.get('title_en') or a['path']).replace('<', '(').replace('>', ')').replace('\n', ' ')
    name = re.sub(r'\s+', ' ', name).strip()[:140]
    em = re.sub(r'[^a-z0-9]+', '-', a['path'].lower()).strip('-')
    return f'{name} <{em}@laos-law.invalid>'


def message(a):
    title = a.get('title_en') if a.get('title_en') and 'lo' not in a['langs'] else (a.get('title_lo') or a.get('title_en'))
    parts = []
    for l, v in sorted(a['langs'].items()):
        parts.append(f"{v['articles']} articles ({LANG_NAME[l]})" if v['articles'] else f"whole text ({LANG_NAME[l]})")
    subj = f"{a['path']}: {', '.join(parts)}"
    if a.get('stamp'):
        subj += f" (in force {a.get('in_force') or a['date']}; stamped {a['stamp']})"
    body = [subj, '']
    if a.get('title_lo'):
        body.append(a['title_lo'])
    if a.get('title_en'):
        body.append(a['title_en'])
    body.append('')
    for l, v in sorted(a['langs'].items()):
        what = {'lo': 'Lao text', 'en': 'English translation', 'fr': 'French text'}[l]
        if v.get('body'):
            body.append(v['body'])
        elif v.get('conv'):
            body.append(f"{what} from the PDF published by the {v['source_name']}, whose text layer maps the letters of its "
                        "legacy-encoded Lao font wrongly: the letters are read again through the cmap of the font embedded in "
                        "the same PDF (tools/lao_font_fix.py; a deterministic glyph-to-Unicode mapping, not OCR).")
        elif v.get('secondary'):
            body.append(f"{what} from the text layer of the PDF published by {v['source_name']} (a secondary copy: "
                        "no official copy of this text with a text layer was found).")
        else:
            body.append(f"{what} from the text layer of the PDF published by the {v['source_name']}.")
    body.append('')
    tr = [f"Law: {a.get('title_lo') or a.get('title_en')}", f"Kind: {a['kind']}", f"Enacted: {a['date']}"]
    if a.get('gazette_date'):
        tr.append(f"Published: {a['gazette_date']}")
    tr += [f"In-force: {a.get('in_force') or a['date']}",
           'In-force-basis: ' + (a.get('in_force_basis') or 'date of the act as the source lists it; the source records no separate commencement day')]
    if a.get('number'):
        tr.append(f"Number: {a['number']}")
    if a.get('issuer'):
        tr.append(f"Issued-by: {a['issuer']}")
    if a.get('page'):
        tr.append(f"Source: {a['page']}")
    for l, v in sorted(a['langs'].items()):
        tr.append(f"Source-{l}: {v['source']}")
        if v.get('text_source'):
            tr.append(f"Text-source-{l}: {v['text_source']}")
        elif v.get('conv'):
            tr.append(f"Text-source-{l}: legacy-font conversion of the publisher PDF text layer")
        else:
            tr.append(f"Text-source-{l}: publisher PDF text layer" + (' (English translation)' if l == 'en' else ' (French text)' if l == 'fr' else ''))
    if any(v.get('conv') for v in a['langs'].values()):
        tr.append('Text-source: legacy-font conversion')
    elif any((v.get('text_source') or '').startswith('publisher OCR') for v in a['langs'].values()):
        tr.append('Text-source: publisher OCR')
    for l, v in sorted(a['langs'].items()):
        if v.get('secondary'):
            tr.append(f"Source-status: secondary copy ({v['source_name']}, {v['source']})")
    tr.append('Language: ' + ', '.join(sorted(a['langs'])))
    return '\n'.join(body + tr) + '\n'


def main():
    todo = []
    for a in corpus:
        new = {k: v for k, v in a['files'].items() if k not in existing_files}
        if not new:
            continue
        if len(new) < len(a['files']):
            # an act already on record gains a text in another language: commit only the new files
            langs = {l for l in a['langs'] if any(k.startswith(a['path'] + ('/' + l + '/' if l != 'lo' else '/')) and (l != 'lo' or not re.search(r'/(en|fr)/', k)) for k in new)}
            a = dict(a, files=new, langs={l: v for l, v in a['langs'].items() if l in langs} or a['langs'])
        todo.append(a)
    todo.sort(key=lambda a: (a.get('stamp') or a.get('in_force') or a['date'], a['path']))
    if not todo:
        print('nothing to do')
        return
    p = subprocess.Popen(['git', '-C', REPO, 'fast-import', '--quiet', '--done'], stdin=subprocess.PIPE)
    w = p.stdin
    first = True
    for a in todo:
        t = ts(a.get('stamp') or a.get('in_force') or a['date'])
        msg = message(a).encode('utf8')
        w.write(b'commit refs/heads/main\n')
        w.write(f"author {author(a)} {t} +0700\n".encode('utf8'))
        w.write(f"committer Lexifina <laos-law@lexifina.com> {t} +0700\n".encode('utf8'))
        w.write(b'data %d\n' % len(msg) + msg + b'\n')
        if first:
            w.write(b'from refs/heads/main^0\n')
            first = False
        for path, content in sorted(a['files'].items()):
            data = content.encode('utf8')
            w.write(f'M 100644 inline {path}\n'.encode('utf8'))
            w.write(b'data %d\n' % len(data) + data + b'\n')
    w.write(b'done\n')
    w.close()
    rc = p.wait()
    print('fast-import rc', rc, 'commits', len(todo))


main()
