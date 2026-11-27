"""Bank of the Lao PDR legal texts (bol.gov.la) -> bol_corpus.json, in the corpus format of make_corpus.py.

Each listed act is taken when its PDF has a text layer that passes the Lao (or English) text check of make_corpus.py
(with the same legacy-font repair), its list row gives a full date, and its title names a kind of legal act
(notices are left out). The date is the date of the act as the Bank lists it. Acts already held (same number and
date, or same kind, year and number) gain only a language they lack. usage: python bol_corpus.py <root> <repo>"""
import json, os, re, sys, io, contextlib, subprocess, unicodedata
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
for f in ['corpus.json', 'wipo_corpus.json', 'ws_corpus.json', 'faolex_corpus.json']:
    p = os.path.join(ROOT, f)
    if os.path.exists(p):
        acts += json.load(open(p, encoding='utf8'))


def norm(s):
    return unicodedata.normalize('NFC', s).replace('ໍາ', 'ຳ').replace('​', '')


KIND = [  # Lao title prefix -> folder, kind, English name
    ('ກົດໝາຍ', 'laws', 'law', 'law'), ('ລັດຖະບັນຍັດ', 'presidential-edicts', 'presidential edict', 'edict'),
    ('ລັດຖະດຳລັດ', 'presidential-edicts', 'presidential edict', 'presidential-decree'),
    ('ດຳລັດ', 'decrees', 'decree', 'decree'), ('ຂໍ້ຕົກລົງ', 'decisions', 'decision', 'decision'),
    ('ຄຳແນະນຳ', 'instructions', 'instruction', 'instruction'), ('ບົດແນະນຳ', 'instructions', 'instruction', 'guideline'),
    ('ຄຳສັ່ງ', 'orders', 'order', 'order'), ('ຂໍ້ກຳນົດ', 'regulations', 'regulation', 'provision'),
    ('ກົດລະບຽບ', 'regulations', 'regulation', 'rules'), ('ລະບຽບການ', 'regulations', 'regulation', 'regulation'),
    ('ລະບຽບ', 'regulations', 'regulation', 'regulation'), ('ມະຕິ', 'resolutions', 'resolution', 'resolution'),
]
PAGE_KIND = {'law': ('laws', 'law', 'law'), 'decrees': ('decrees', 'decree', 'decree'),
             'decisions': ('decisions', 'decision', 'decision'), 'decisionsLimit': ('regulations', 'regulation', 'provision'),
             'Rule': ('regulations', 'regulation', 'rules'), 'order': ('orders', 'order', 'order')}
EN_KIND = [(r'^law\b', 'laws', 'law'), (r'^decree\b', 'decrees', 'decree'), (r'^decision\b', 'decisions', 'decision'),
           (r'^(regulation|rule|provision)', 'regulations', 'regulation'), (r'^instruction', 'instructions', 'instruction'),
           (r'^order\b', 'orders', 'order')]
GLOSS = [  # Lao words -> English slug words (banking vocabulary), in title order
    ('ທະນາຄານທຸລະກິດ', 'commercial-banks'), ('ທະນາຄານແຫ່ງ', 'bank-of-lao-pdr'), ('ທະນາຄານ', 'bank'),
    ('ເງິນຕາຕ່າງປະເທດ', 'foreign-exchange'), ('ການຟອກເງິນ', 'money-laundering'), ('ກໍ່ການຮ້າຍ', 'terrorism'),
    ('ການຊຳລະ', 'payment'), ('ສິນເຊື່ອ', 'credit'), ('ເງິນຝາກ', 'deposits'), ('ດອກເບ້ຍ', 'interest'),
    ('ເງິນກູ້', 'loans'), ('ຈຸລະພາກ', 'microfinance'), ('ປະກັນໄພ', 'insurance'), ('ຫຼັກຊັບ', 'securities'),
    ('ບັນຊີ', 'accounts'), ('ກວດສອບ', 'audit'), ('ຄຸ້ມຄອງ', 'management'), ('ອະນຸຍາດ', 'licensing'),
    ('ສາຂາ', 'branches'), ('ທຶນສຳຮອງ', 'reserves'), ('ທຶນ', 'capital'), ('ຄວາມສ່ຽງ', 'risk'), ('ສະພາບຄ່ອງ', 'liquidity'),
    ('ຄຳ', 'gold'), ('ເງິນສົດ', 'cash'), ('ທະນະບັດ', 'banknotes'), ('ແລກປ່ຽນ', 'exchange'), ('ໂອນ', 'transfer'),
    ('ອີເລັກໂຕຣນິກ', 'electronic'), ('ບັດ', 'cards'), ('ພັດທະນາຊົນນະບົດ', 'rural-development'), ('ສະຖາບັນການເງິນ', 'financial-institutions'),
    ('ການເງິນ', 'finance'), ('ລາຍງານ', 'reporting'), ('ລົງໂທດ', 'penalties'), ('ມາດຕະການ', 'measures'), ('ວິກິດ', 'crisis'),
    ('ໜີ້', 'debts'), ('ຫຼັກຊັບຄ້ຳປະກັນ', 'collateral'), ('ຄ້ຳປະກັນ', 'guarantees'), ('ສະກຸນເງິນ', 'currency'),
    ('ນຳເຂົ້າ', 'import'), ('ສົ່ງອອກ', 'export'), ('ໂຮງຊວດຈຳ', 'pawnshops'), ('ເຊົ່າສິນເຊື່ອ', 'leasing'),
    ('ບໍລິສັດ', 'companies'), ('ຜູ້ບໍລິໂພກ', 'consumers'), ('ປົກປ້ອງ', 'protection'), ('ຍົກເລີກ', 'repeal'),
    ('ສ້າງນິຕິກຳ', 'legislation-making'), ('ປັບປຸງ', 'amended'), ('ເພີ່ມເຕີມ', 'additional'), ('ໂຄວິດ', 'covid'),
    ('COVID', 'covid'), ('ນະໂຍບາຍ', 'policy'), ('ອັດຕາ', 'rates'), ('ຄ່າທຳນຽມ', 'fees'), ('ຂໍ້ມູນ', 'information'),
]


def slug_lo(title, eng):
    t = norm(title)
    words, pos = [], []
    for lo, en in GLOSS:
        i = t.find(norm(lo))
        if i >= 0 and not any(i >= p0 and i < p1 for p0, p1 in pos):
            words.append((i, en)); pos.append((i, i + len(norm(lo))))
    out = [eng] + [w for _, w in sorted(words)]
    s = '-'.join(dict.fromkeys('-'.join(out).split('-')))
    return s[:60].rstrip('-')


def nnorm(n):
    return re.sub(r'^0+(?=\d)', '', (n or '').split('/')[0]).lower()


items = json.load(open(os.path.join(ROOT, 'raw', 'bol', 'list.json'), encoding='utf8'))
out, held, seen = [], [], set()
for it in items:
    cells = it['cells']
    title = re.sub(r'\s+', ' ', norm(cells[1])).strip().rstrip('.')
    rest = ' '.join(cells[2:])
    dm = re.search(r'\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})\b', rest)
    nm = re.search(r'(\d+)\s*/\s*([^\s,]+)', rest)
    fn = it['pdfs'][0].rsplit('/', 1)[-1]
    path = os.path.join(ROOT, 'raw', 'bol', 'files', fn)
    if not dm:
        held.append((fn, title, 'no date on the list')); continue
    date = f'{int(dm.group(3)):04d}-{int(dm.group(2)):02d}-{int(dm.group(1)):02d}'
    num = nm.group(1) if nm else None
    if it['lang'] == 'lo':
        t0 = re.sub(r'^[^ກ-ຮເ-ໄ]+', '', re.sub(r'^\s*ເລື່ອງ\s*:?\s*', '', title)).replace(' ', '')
        t0 = t0.replace('ຂໍ້ຕົກກ່ຽວ', 'ຂໍ້ຕົກລົງກ່ຽວ').replace('ຄຳແນະວ່າ', 'ຄຳແນະນຳວ່າ')
        k = next(((f, kd, en) for pre, f, kd, en in KIND if t0.startswith(norm(pre))), None)
        if not k and not re.match(r'ແຈ້ງການ|ແຈ່ງການ', t0) and t0.startswith('ວ່າດ້ວຍ'):
            k = PAGE_KIND.get(it['page'])  # "On ..." under a list of one kind of act
    else:
        k = next(((f, kd, kd) for rx, f, kd in EN_KIND if re.search(rx, title.lower())), None)
    if not k:
        held.append((fn, title, 'not a kind of legal act (notice or unnamed)')); continue
    folder, kind, eng = k
    if not os.path.exists(path):
        held.append((fn, title, 'PDF not fetched')); continue
    with contextlib.redirect_stderr(io.StringIO()):
        try:
            d = pymupdf.open(path)
            t = '\n'.join(pg.get_text() for pg in d)
            pages = d.page_count
        except Exception:
            held.append((fn, title, 'unreadable PDF')); continue
    lk, q, t2, conv = ns['classify_fix'](path, t, pages)
    if lk not in ('lo', 'en'):
        held.append((fn, title, f'no usable text layer ({lk})')); continue
    dup = None
    for a in acts:
        an = nnorm(a.get('number'))
        if num and an == nnorm(num) and (a['date'] == date or (a['path'].split('/')[0] == folder and a['date'][:4] == date[:4])):
            dup = a; break
    if dup:
        base = dup['path']
        if lk in dup['langs']:
            held.append((fn, title, 'already held in the same language: ' + base)); continue
    else:
        sl = lao_slug.slug_lo(title, eng) if it['lang'] == 'lo' else ns['slugify'](title, 50)
        base = f"{folder}/{date[:4]}/{num + '-' if num else date[5:] + '-'}{sl}"
    pre = '' if lk == 'lo' else 'en/'
    if (base, lk) in seen or any(x.startswith(f'{base}/{pre}') and (lk != 'lo' or x.count('/') == base.count('/') + 1)
                                 for x in held_paths):
        held.append((fn, title, 'already on record: ' + base)); continue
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
    url = 'https://www.bol.gov.la/' + ('' if it['lang'] == 'lo' else 'en/') + it['pdfs'][0].lstrip('/')
    out.append(dict(path=base, kind=kind, type_lo='', date=(dup or {}).get('date', date),
                    in_force=(dup or {}).get('in_force') or date,
                    in_force_basis=(dup or {}).get('in_force_basis') or
                    'date of the act as the Bank of the Lao PDR lists it; the list records no separate commencement day',
                    number=(dup or {}).get('number') or num, title_lo=(dup or {}).get('title_lo') or (title if it['lang'] == 'lo' else None),
                    title_en=(dup or {}).get('title_en') or (title if it['lang'] == 'en' else None),
                    issuer=(dup or {}).get('issuer'), gazette_date=(dup or {}).get('gazette_date'),
                    page='https://www.bol.gov.la/' + ('' if it['lang'] == 'lo' else 'en/') + it['page'],
                    langs={lk: dict(articles=n, source=url, source_name='Bank of the Lao PDR', conv=conv)}, files=files))
for h in held:
    print('held', *h)
print('taken', len(out), 'new', sum(1 for a in out if not any(x['path'] == a['path'] for x in acts)))
json.dump(out, open(os.path.join(ROOT, 'bol_corpus.json'), 'w', encoding='utf8'), ensure_ascii=False)
json.dump(held, open(os.path.join(ROOT, 'bol_held.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
