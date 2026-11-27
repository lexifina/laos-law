"""Small official publishers -> simple_corpus.json, in the corpus format of make_corpus.py:
- Ministry of Industry and Commerce legal repository (raw/moic: dated by the effective date the Ministry lists)
- Lao Securities Commission Office legislation lists (raw/lsc: dated by the date the list gives)
- Lao Customs Department legal list (raw/customs)
Same text check (and legacy-font repair) as make_corpus.py; notices are left out; acts already held in the same
language are not taken again. usage: python simple_corpus.py <root> <repo>"""
import json, os, re, sys, io, contextlib, subprocess, unicodedata, glob
import pymupdf
pymupdf.TOOLS.mupdf_display_errors(False)
ROOT, REPO = sys.argv[1], sys.argv[2]
src = open(os.path.join(ROOT, 'tools', 'make_corpus.py'), encoding='utf8').read().replace('\nmain()', '\n')
ns = {'__name__': 'mc', '__file__': os.path.join(ROOT, 'tools', 'make_corpus.py')}
sys.argv = ['x', ROOT]
sys.path.insert(0, os.path.join(ROOT, 'tools'))
exec(compile(src, 'make_corpus', 'exec'), ns)
import lao_slug
held_paths = set(subprocess.run(['git', '-C', REPO, '-c', 'core.quotepath=off', 'ls-tree', '-r', '--name-only', 'HEAD'],
                                capture_output=True, text=True, encoding='utf8').stdout.split('\n'))
acts = []
for f in ['corpus.json', 'wipo_corpus.json', 'ws_corpus.json', 'faolex_corpus.json', 'bol_corpus.json']:
    p = os.path.join(ROOT, f)
    if os.path.exists(p):
        acts += json.load(open(p, encoding='utf8'))


def norm(s):
    return unicodedata.normalize('NFC', s or '').replace('ໍາ', 'ຳ').replace('​', '')


LO_KIND = [('ກົດໝາຍ', 'laws', 'law'), ('ລັດຖະບັນຍັດ', 'presidential-edicts', 'presidential edict'),
           ('ດຳລັດ', 'decrees', 'decree'), ('ຂໍ້ຕົກລົງ', 'decisions', 'decision'), ('ຄຳແນະນຳ', 'instructions', 'instruction'),
           ('ບົດແນະນຳ', 'instructions', 'instruction'), ('ຄຳສັ່ງ', 'orders', 'order'), ('ຂໍ້ກຳນົດ', 'regulations', 'regulation'),
           ('ກົດລະບຽບ', 'regulations', 'regulation'), ('ລະບຽບ', 'regulations', 'regulation'), ('ມະຕິ', 'resolutions', 'resolution')]
EN_KIND = [(r'^(?:the )?(?:\w+ ){0,4}law\b|^law\b', 'laws', 'law'), (r'^decree\b|\bdecree\b', 'decrees', 'decree'),
           (r'^decision\b', 'decisions', 'decision'), (r'^(?:guideline|instruction)', 'instructions', 'instruction'),
           (r'^(?:regulation|rules?|lao electric power technical standards)', 'regulations', 'regulation'),
           (r'^(?:order|term of reference)', 'decisions', 'decision')]
LSC_KIND = {'laws': ('laws', 'law'), 'resolutions': ('resolutions', 'resolution'), 'ordinance': ('presidential-edicts', 'presidential edict'),
            'decree': ('decrees', 'decree'), 'order': ('orders', 'order'), 'agreement': ('decisions', 'decision'),
            'guideline': ('instructions', 'instruction'), 'regulation': ('regulations', 'regulation')}


def lo_kind(t):
    t0 = norm(t).replace(' ', '')
    if re.match(r'ແຈ້ງການ|ແຈ່ງການ|ປະກາດ', t0):
        return None
    return next(((f, k) for pre, f, k in LO_KIND if t0.startswith(norm(pre))), None)


def nnorm(n):
    return re.sub(r'^0+(?=\d)', '', (n or '').split('/')[0]).lower()


def dup_of(folder, date, num):
    for a in acts:
        if num and nnorm(a.get('number')) == nnorm(num) and (a['date'] == date or (a['path'].split('/')[0] == folder and a['date'][:4] == date[:4])):
            return a
    return None


rows = []  # (publisher, page, folder, kind, date, number, title_lo, title_en, [(lang, path, url)], basis)
for it in json.load(open(os.path.join(ROOT, 'raw', 'moic', 'list.json'), encoding='utf8')) if os.path.exists(os.path.join(ROOT, 'raw', 'moic', 'list.json')) else []:
    if not it.get('file_url') or it['type'] == 'notification':
        continue
    tl, te = norm(it['title'].get('lo')), it['title'].get('en') or ''
    k = lo_kind(tl) or next(((f, kd) for rx, f, kd in EN_KIND if re.search(rx, te.lower())), None)
    if not k:
        continue
    rows.append(('Ministry of Industry and Commerce', 'https://www.moic.gov.la/lo/laws', k[0], k[1], it['effective_date'],
                 (it.get('decree_number') or '').split('/')[0].strip() or None, tl, te,
                 [(None, os.path.join(ROOT, 'raw', 'moic', 'files', it['file_url'].rsplit('/', 1)[-1]), 'https://www.moic.gov.la' + it['file_url'])],
                 'effective date as the Ministry of Industry and Commerce lists it'))
for it in json.load(open(os.path.join(ROOT, 'raw', 'lsc', 'list.json'), encoding='utf8')) if os.path.exists(os.path.join(ROOT, 'raw', 'lsc', 'list.json')) else []:
    tl = norm(it['title'])
    k = lo_kind(tl) or LSC_KIND.get(it['kind'])
    if not k or not re.match(r'\d{4}-\d{2}-\d{2}$', it['date']):
        continue
    num = re.match(r'\s*(\d+)', it['number'])
    rows.append(('Lao Securities Commission Office', f"https://www.lsc.gov.la/legislation/{it['kind']}.php", k[0], k[1], it['date'],
                 num.group(1) if num else None, tl, None,
                 [(None, glob.glob(os.path.join(ROOT, 'raw', 'lsc', 'files', f"{it['id']}_*"))[0] if glob.glob(os.path.join(ROOT, 'raw', 'lsc', 'files', f"{it['id']}_*")) else '',
                   'https://www.lsc.gov.la/Doc_legal/' + it['pdf'])],
                 'date of the act as the Lao Securities Commission Office lists it; the list records no separate commencement day'))
for it in json.load(open(os.path.join(ROOT, 'raw', 'customs', 'list.json'), encoding='utf8')) if os.path.exists(os.path.join(ROOT, 'raw', 'customs', 'list.json')) else []:
    tl = norm(it['title'])
    k = lo_kind(tl)
    m = re.match(r'(\d{2})-(\d{2})-(\d{4})$', it['date'])
    if not k or not m:
        continue
    num = re.search(r'ເລກທີ\s*(\d+)', tl)
    fl = []
    for lang, f in (('lo', it.get('pdf_lo')), ('en', it.get('pdf_en'))):
        if f:
            fl.append((lang, os.path.join(ROOT, 'raw', 'customs', 'files', re.sub(r'[\\/:*?"<>|]', '_', f)),
                       'https://www.customs.gov.la/index.php?r=site%2Fdownloadfile1&file=' + f))
    rows.append(('Lao Customs Department', f"https://www.customs.gov.la/index.php?r=site%2Fdisplaylegal&id={it['id']}", k[0], k[1],
                 f'{m.group(3)}-{m.group(2)}-{m.group(1)}', num.group(1) if num else None, tl, None, fl,
                 'date of the act as the Lao Customs Department lists it; the list records no separate commencement day'))

LAO_MONTH = {'ມັງກອນ': 1, 'ກຸມພາ': 2, 'ມີນາ': 3, 'ເມສາ': 4, 'ພຶດສະພາ': 5, 'ມິຖຸນາ': 6, 'ກໍລະກົດ': 7, 'ສິງຫາ': 8,
             'ກັນຍາ': 9, 'ຕຸລາ': 10, 'ພະຈິກ': 11, 'ທັນວາ': 12}


def lao_date(t):
    t = norm(t)
    for name, mo in LAO_MONTH.items():
        m = re.search(r'(\d{1,2})\s*' + norm(name) + r'\s*(\d{4})', t)
        if m:
            return f'{int(m.group(2)):04d}-{mo:02d}-{int(m.group(1)):02d}'
    m = re.search(r'(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})', t)
    return f'{int(m.group(3)):04d}-{int(m.group(2)):02d}-{int(m.group(1)):02d}' if m else None


_fdd = os.path.join(ROOT, 'raw', 'fdd', 'list.json')
for it in json.load(open(_fdd, encoding='utf8')) if os.path.exists(_fdd) else []:
    tl = norm(it['cells'][1] if len(it['cells']) > 1 else '')
    if tl.startswith('ລັດຖະດຳລັດ'):
        continue  # a promulgating decree: its number and date are the decree's, not the law's
    k = lo_kind(tl)
    date = lao_date(tl)
    num = re.search(r'ເລກທີ\s*(\d+)', tl)
    if not k or not date:
        continue
    rows.append(('Food and Drug Department, Ministry of Health', 'https://www.fdd.gov.la/content.php?id=30', k[0], k[1], date,
                 num.group(1) if num else None, tl, None,
                 [(None, os.path.join(ROOT, 'raw', 'fdd', 'files', re.sub(r'[\\/:*?"<>|]', '_', it['pdf'].rsplit('/', 1)[-1])),
                   'https://www.fdd.gov.la/' + it['pdf'])],
                 'date of the act as its title on the Food and Drug Department list gives it; no separate commencement day is listed'))

out, held, seen = [], [], set()
for pub, page, folder, kind, date, num, tl, te, files_, basis in rows:
    dup = dup_of(folder, date, num)
    for lang_hint, path, url in files_:
        if not path or not os.path.exists(path):
            held.append((pub, tl or te, 'PDF not fetched')); continue
        with contextlib.redirect_stderr(io.StringIO()):
            try:
                d = pymupdf.open(path); t = '\n'.join(pg.get_text() for pg in d); pages = d.page_count
            except Exception:
                held.append((pub, tl or te, 'unreadable PDF')); continue
        lk, q, t2, conv = ns['classify_fix'](path, t, pages)
        if lk not in ('lo', 'en'):
            held.append((pub, tl or te, f'no usable text layer ({lk})')); continue
        if dup:
            base = dup['path']
        else:
            sl = ns['slugify'](te, 50) if te else lao_slug.slug_lo(tl, kind.replace(' ', '-'))
            base = f"{folder}/{date[:4]}/{num + '-' if num else date[5:] + '-'}{sl}"
        pre = '' if lk == 'lo' else 'en/'
        if (dup and lk in dup['langs']) or (base, lk) in seen or any(
                x.startswith(f'{base}/{pre}') and (lk != 'lo' or x.count('/') == base.count('/') + 1) for x in held_paths):
            held.append((pub, tl or te, 'already held in the same language: ' + base)); continue
        seen.add((base, lk))
        text = ns['clean_lines'](t2)
        sp = ns['split_articles'](text, lk)
        files = {}
        if sp is None:
            files[f'{base}/{pre}text.md'] = text + '\n'; n = 0
        else:
            p0, arts = sp
            if p0:
                files[f'{base}/{pre}preamble.md'] = p0 + '\n'
            for n_, body in arts:
                files[f'{base}/{pre}article-{n_:03d}.md'] = body + '\n'
            n = len(arts)
        out.append(dict(path=base, kind=kind, type_lo='', date=(dup or {}).get('date', date),
                        in_force=(dup or {}).get('in_force') or date, in_force_basis=(dup or {}).get('in_force_basis') or basis,
                        number=(dup or {}).get('number') or num, title_lo=(dup or {}).get('title_lo') or tl or None,
                        title_en=(dup or {}).get('title_en') or te or None, issuer=(dup or {}).get('issuer'),
                        gazette_date=(dup or {}).get('gazette_date'), page=page,
                        langs={lk: dict(articles=n, source=url, source_name=pub, conv=conv)}, files=files))
for h in held:
    print('held', *h)
print('taken', len(out))
json.dump(out, open(os.path.join(ROOT, 'simple_corpus.json'), 'w', encoding='utf8'), ensure_ascii=False)
json.dump(held, open(os.path.join(ROOT, 'simple_held.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
