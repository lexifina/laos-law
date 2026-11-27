"""FAOLEX records for the Lao PDR (secondary copies) -> faolex_corpus.json, in the corpus format of make_corpus.py.

An act is taken when FAOLEX records a full day for it (has_partial_date_of_text false), its title names a kind of
legal act (law, decree, decision, instruction, order, regulation, ...; notices, contracts, plans and policies are not
law), and its PDF has a text layer that reads as clean English, French or Lao. An act already held from an official
publisher (or an earlier secondary copy) in the same language is not taken again; an act held only in another language
gains the FAOLEX language beside it. Dates: the date of the text FAOLEX records; where FAOLEX's entry-into-force note
gives a calendar day, that day. Pre-1970 acts are stamped 1970-01-01 with the real day in the subject and trailers.
usage: python faolex_corpus.py <root> <repo>"""
import json, os, re, sys, glob, io, contextlib, subprocess, datetime
import pymupdf
pymupdf.TOOLS.mupdf_display_errors(False)
ROOT, REPO = sys.argv[1], sys.argv[2]
src = open(os.path.join(ROOT, 'tools', 'make_corpus.py'), encoding='utf8').read().replace('\nmain()', '\n')
ns = {'__name__': 'mc', '__file__': os.path.join(ROOT, 'tools', 'make_corpus.py')}
sys.argv = ['x', ROOT]
exec(compile(src, 'make_corpus', 'exec'), ns)
ns['ART']['fr'] = re.compile(r'^\s*Art(?:icle|\.)\s*(\d{1,4})\s*(?:er|e|ème)?\b\s*(?:\.|:|-|\(|[A-ZÉ]|$)', re.M)
ns['HEAD']['fr'] = re.compile(r'^(Titre|TITRE|Chapitre|CHAPITRE|Section|SECTION|Livre|LIVRE)\b')

held_paths = set(subprocess.run(['git', '-C', REPO, '-c', 'core.quotepath=off', 'ls-tree', '-r', '--name-only', 'HEAD'],
                                capture_output=True, text=True, encoding='utf8').stdout.split('\n'))
# files this script put on record in earlier runs (after any path corrections) are its own, not another source's
OWN = set(l for l in subprocess.run(['git', '-C', REPO, '-c', 'core.quotepath=off', 'log', '--format=', '--name-only',
                                     '--grep=Source-status: secondary copy (FAOLEX', 'HEAD'],
                                    capture_output=True, text=True, encoding='utf8').stdout.split('\n') if l)
_moves = {}
for _c in glob.glob(os.path.join(ROOT, 'raw', 'faolex', 'corrections*.json')):
    _moves.update({c['src']: c.get('dst') for c in json.load(open(_c, encoding='utf8'))})
for _f in list(OWN):
    for s, d in _moves.items():
        if d and _f.startswith(s + '/'):
            OWN.add(d + _f[len(s):])
held_paths -= OWN
acts = []
for f in ['corpus.json', 'wipo_corpus.json', 'ws_corpus.json']:
    p = os.path.join(ROOT, f)
    if os.path.exists(p):
        acts += json.load(open(p, encoding='utf8'))

KINDS = [  # (regex on the title, folder, kind)
    (r'\bconstitution\b', 'constitution', 'constitution'),
    (r'\bpresidential (?:decree|edict|ordinance)\b|\bedict\b', 'presidential-edicts', 'presidential edict'),
    (r'^(?:the )?(?:amended |revised )?(?:\w+ ){0,6}code\b|\bcode (?:on|of)\b', 'codes', 'code'),
    (r'\bordonnance\b|\bordinance\b', 'ordinances', 'ordinance'),
    (r'\bresolution\b|\brésolution\b', 'resolutions', 'resolution'),
    (r'\bdecree\b|\bdécret\b', 'decrees', 'decree'),
    (r'\blaw\b|\bloi\b|\bact\b', 'laws', 'law'),
    (r'\bdecision\b|\bagreement of the (?:minister|governor|prime)|\bministerial agreement\b|^agreement no\b|\barr[êeé]t[ée]\b',
     'decisions', 'decision'),
    (r'^guidance\b|\binstruction|\bguide(?:s|line)? (?:on|for) the implementation\b|\bimplementing guidelines?\b', 'instructions',
     'instruction'),
    (r'\border\b', 'orders', 'order'),
    (r'\bregulations?\b|\brèglement\b|\bréglement\b|\brules?\b|\bprovisions? on\b', 'regulations', 'regulation'),
]
NOT_LAW = re.compile(r'\b(notice|notification|contract|plan|policy|strategy|programme|report|agreement of \w+ (?:quarter|village)'
                     r'|memorandum|convention between|treaty|protocol|minutes|speech|guidebook|handbook|manual)\b', re.I)
FR_WORDS = re.compile(r'\b(le|la|les|des|du|et|est|sont|dans|pour|par|aux|sur|article)\b', re.I)
MONTHS = {m: i for i, m in enumerate(['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august',
                                      'september', 'october', 'november', 'december'], 1)}


PROMULGATION = re.compile(r'\bon the promulgation of (?:the )?(.*)$', re.I)


def kind_hits(t):
    hits = []
    for rx, folder, kind in KINDS:
        for m in re.finditer(rx, t):
            hits.append((m.start(), folder, kind, m.end()))
    out = []
    for h in sorted(hits, key=lambda h: (h[0], -h[3])):
        if not out or h[0] >= out[-1][3]:
            out.append(h)
    return out


def kind_of(title):
    """the kind named first in the title (a regulation implementing a decree is a regulation)"""
    t = title.lower()
    first = kind_hits(t)
    if NOT_LAW.search(t) and not (first and first[0][0] <= 12):  # a title that opens with its kind is an act
        return None
    m = PROMULGATION.search(t)
    if m:  # a promulgating decree that carries the act it promulgates
        t = m.group(1)
    hits = kind_hits(t)
    return (hits[0][1], hits[0][2]) if hits else None


def number_of(title):
    m = re.search(r'\b(?:No\.?|Nº|N°|nº|n°|number)\s*([0-9][0-9A-Za-z\-\.]*)', title)
    if not m:
        return None
    hits = kind_hits(title.lower())
    if len(hits) > 1 and m.start() > hits[1][0] and hits[1][1] != hits[0][1]:
        return None  # the number of another act the title refers to
    n = m.group(1).rstrip('.-')
    return n if re.match(r'^\d', n) else None


def nnorm(n):
    return re.sub(r'^0+(?=\d)', '', (n or '').split('/')[0]).lower()


def words(s):
    stop = {'law', 'decree', 'decision', 'on', 'the', 'of', 'and', 'lao', 'pdr', 'no', 'regulation', 'regulations',
            'instruction', 'order', 'amended', 'revised', 'a', 'an', 'to', 'in', 'for', 'prime', 'minister', 'ministry'}
    return {w for w in re.findall(r'[a-z]{3,}', (s or '').lower()) if w not in stop}


def find_dup(folder, date, num, title):
    """the act already on record that this FAOLEX record is a copy of, or None"""
    best = None
    tw = words(title)
    for a in acts:
        af = a['path'].split('/')[0]
        an = nnorm(a.get('number'))
        same_num = num and an and nnorm(num) == an
        if same_num and (a['date'] == date or (af == folder and a['date'][:4] == date[:4])):
            return a
        if a['date'] == date and af == folder:
            aw = words(a.get('title_en')) | words(a['path'].split('/')[-1].replace('-', ' '))
            if tw and aw and len(tw & aw) / len(tw | aw) >= 0.6:
                best = a
    return best


def eif_day(note, date):
    m = re.search(r'\b(\d{1,2})(?:st|nd|rd|th)? (January|February|March|April|May|June|July|August|September|October|'
                  r'November|December),? (\d{4})', note or '')
    if m:
        d = f'{int(m.group(3)):04d}-{MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}'
        if d >= date:
            return d
    return None


def scanned(doc):
    """True when the pages are page-sized images (the text layer is then the publisher's OCR)"""
    n = 0
    for pg in doc:
        area = pg.rect.width * pg.rect.height
        for im in pg.get_image_info():
            b = im['bbox']
            if (b[2] - b[0]) * (b[3] - b[1]) > 0.6 * area:
                n += 1
                break
    return n >= max(1, doc.page_count // 2)


def text_of(path):
    with contextlib.redirect_stderr(io.StringIO()):
        d = pymupdf.open(path)
        t = '\n'.join(pg.get_text() for pg in d)
    k, q = ns['classify_text'](t, d.page_count)
    if k == 'other':
        s = t.strip()
        w = len(re.findall(r'[A-Za-zÀ-ÿ]+', t))
        if len(s) >= max(300, 150 * d.page_count) and w > 150 and len(FR_WORDS.findall(t)) / max(1, w) > 0.15:
            k = 'fr'
    return k, t, d


def slug_of(title):
    m = PROMULGATION.search(title)
    if m:
        title = m.group(1)
    title = re.sub(r"['’]s\b", '', title)
    s = re.sub(r'\b(décret|decree|loi|law|arrêté|arrete|ordonnance|order|decision|instruction|regulation|règlement|'
               r'réglement|royale?|sur|le|la|les|des|du|de|d|l|et|au|aux|relatif|relative|portant|fixant|concernant|'
               r'of|the|prime|minister|ministers|council|on|regarding|relating|concerning|dated)\b', ' ', title, flags=re.I)
    s = s.replace('é', 'e').replace('è', 'e').replace('ê', 'e').replace('à', 'a').replace('ô', 'o').replace('ç', 'c')
    return ns['slugify'](s, 50)


_ov = os.path.join(ROOT, 'raw', 'faolex', 'overrides.json')
OVERRIDES = json.load(open(_ov, encoding='utf8')) if os.path.exists(_ov) else {}
recs = [json.load(open(p, encoding='utf8')) for p in sorted(glob.glob(os.path.join(ROOT, 'raw', 'faolex', 'rec', '*.json')))]
out, held, seen = [], [], set()
for r in recs:
    fid = r['faolex_id']
    title = re.sub(r'\s+', ' ', r['title_of_text']).strip().rstrip('.')
    k = kind_of(title)
    if not k:
        held.append((fid, title, 'not a kind of legal act (or a notice, contract, plan or policy)')); continue
    folder, kind = k
    date = r.get('date_of_text')
    if not date or r.get('has_partial_date_of_text'):
        held.append((fid, title, 'FAOLEX records no full day')); continue
    num = number_of(title)
    langs, files = {}, {}
    dup = find_dup(folder, date, num, title)
    if r.get('_url') in OVERRIDES:  # a path corrected after the first build (tools/correct_paths.py)
        dst = OVERRIDES[r['_url']]
        if dst is None:
            held.append((fid, title, 'the same text is already on record (path correction)')); continue
        dup = next((a for a in acts if a['path'] == dst), None)
        if dup is None:
            base, have = dst, set()
            m = re.match(r'[^/]+/\d{4}/(\d+)-', dst)
            num = m.group(1) if m else num
    if r.get('_url') in OVERRIDES and dup is None:
        pass
    elif dup:
        base = dup['path']
        have = set(dup['langs'])
    else:
        if folder == 'constitution':
            base = f'constitution/{date[:4]}'
        elif folder == 'codes':
            base = f'codes/{slug_of(title)}'
        else:
            base = f"{folder}/{date[:4]}/{(num.replace('/', '-') + '-') if num else (date[5:] + '-')}{slug_of(title)}"
        have = set()
    if base in seen:
        held.append((fid, title, f'second FAOLEX record for {base}')); continue
    for fn in r.get('links_to_full_text') or []:
        p = os.path.join(ROOT, 'raw', 'faolex', 'pdf', fn)
        if not fn.lower().endswith('.pdf') or not os.path.exists(p):
            continue
        try:
            lk, t, d = text_of(p)
        except Exception as e:
            held.append((fid, title, f'{fn}: unreadable PDF ({e.__class__.__name__})')); continue
        if lk == 'lo-broken':
            held.append((fid, title, f'{fn}: Lao text layer broken (legacy font)')); continue
        if lk not in ('en', 'fr', 'lo'):
            held.append((fid, title, f'{fn}: no usable text layer ({lk})')); continue
        if lk in have or lk in langs:
            continue
        if any(x.startswith(base + '/' + ('' if lk == 'lo' else lk + '/')) and (lk != 'lo' or x.count('/') == base.count('/') + 1)
               for x in held_paths):
            continue
        text = ns['clean_lines'](t)
        _ls = [x for x in text.split('\n') if x.strip()]
        if sum(1 for x in _ls if len(x.strip()) <= 3) / max(1, len(_ls)) > 0.30:
            held.append((fid, title, f'{fn}: the text layer (FAOLEX OCR) is too garbled to use')); continue
        sp = ns['split_articles'](text, lk)
        pre = '' if lk == 'lo' else lk + '/'
        fl = {}
        if sp is None:
            fl[f'{base}/{pre}text.md'] = text + '\n'; n = 0
        else:
            p0, arts = sp
            if p0:
                fl[f'{base}/{pre}preamble.md'] = p0 + '\n'
            for n_, body in arts:
                fl[f'{base}/{pre}article-{n_:03d}.md'] = body + '\n'
            n = len(arts)
        files.update(fl)
        langs[lk] = dict(articles=n, source='https://faolex.fao.org/docs/pdf/' + fn, source_name='FAOLEX (FAO)',
                         secondary=True, text_source=('publisher OCR (text layer of the scanned PDF published by FAOLEX)'
                                                      if scanned(d) else 'publisher PDF text layer'))
    if not langs:
        if not held or held[-1][0] != fid:
            held.append((fid, title, ('already held in the same language: ' + dup['path']) if dup
                         else 'no PDF on FAOLEX'))
        continue
    seen.add(base)
    in_force = eif_day(r.get('entry_into_force'), date) or date
    if in_force != date:
        basis = f"entry into force as FAOLEX records it: \"{r['entry_into_force'].strip()}\""
    elif r.get('entry_into_force'):
        basis = (f"date of the text as FAOLEX records it; FAOLEX's note on entry into force: "
                 f"\"{r['entry_into_force'].strip()[:200]}\"")
    else:
        basis = 'date of the text as FAOLEX records it; FAOLEX records no separate commencement day'
    a = dict(path=base, kind=kind, type_lo=(dup or {}).get('type_lo', ''), date=(dup or {}).get('date', date),
             in_force=(dup or {}).get('in_force') or in_force, in_force_basis=(dup or {}).get('in_force_basis') or basis,
             number=(dup or {}).get('number') or num, title_lo=(dup or {}).get('title_lo'),
             title_en=(dup or {}).get('title_en') or title, issuer=(dup or {}).get('issuer'),
             gazette_date=(dup or {}).get('gazette_date'), page=r.get('_url'), langs=langs, files=files,
             faolex_title=title)
    if a['in_force'] < '1970-01-01':
        a['stamp'] = '1970-01-01'
    out.append(a)
# a promulgating decree whose act FAOLEX also records on its own: keep the act's own record only
for a in [a for a in out if PROMULGATION.search(a['faolex_title'])]:
    tail = a['path'].rsplit('/', 1)[-1].split('-', 2)[-1]
    twin = [b for b in out if b is not a and b['path'].split('/')[:2] == a['path'].split('/')[:2]
            and b['path'].endswith(tail)]
    if twin:
        out.remove(a)
        held.append(('', a['faolex_title'], 'promulgating decree of an act FAOLEX records on its own: ' + twin[0]['path']))
for h in held:
    print('held', *h)
print('taken', len(out), 'new acts', sum(1 for a in out if not any(x['path'] == a['path'] for x in acts)),
      'languages added to acts on record', sum(1 for a in out if any(x['path'] == a['path'] for x in acts)))
json.dump(out, open(os.path.join(ROOT, 'faolex_corpus.json'), 'w', encoding='utf8'), ensure_ascii=False)
json.dump(held, open(os.path.join(ROOT, 'faolex_held.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
