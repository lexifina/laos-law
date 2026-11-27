"""Lao law texts from Lao Wikisource (secondary copies) -> ws_corpus.json, ws_held.json.

Wikisource's Lao law pages are typed transcriptions: spaces between phrases are dropped and numbers (article numbers,
dates) are mostly written out in words. Before each heading the page repeats it on a line starting with dots (the
page's outline); those outline lines are dropped, nothing else is changed except removing wiki markup.

A page is taken only when
  1. the text itself states the date in the page title (in digits or in words), and the act is dated by that day;
  2. the act is identified: by its Lao title on the Lao Official Gazette's list of laws (same date), or, failing that,
     no held act of the same kind shares the date;
  3. no official Lao text of that act is already held (an act held only in English gains the Lao text).
usage: python ws_corpus.py <root>"""
import json, os, re, sys, glob, html, urllib.parse, unicodedata
sys.stdout.reconfigure(encoding='utf-8')
ROOT = sys.argv[1]
src = open(os.path.join(ROOT, 'tools', 'make_corpus.py'), encoding='utf8').read().replace('\nmain()', '\n')
ns = {'__name__': 'mc', '__file__': os.path.join(ROOT, 'tools', 'make_corpus.py')}
sys.argv = ['x', ROOT]
exec(compile(src, 'make_corpus', 'exec'), ns)
corpus = json.load(open(os.path.join(ROOT, 'corpus.json'), encoding='utf8'))
corpus += json.load(open(os.path.join(ROOT, 'wipo_corpus.json'), encoding='utf8'))
gz = json.load(open(os.path.join(ROOT, 'raw', 'gazette_index.json'), encoding='utf8'))


def nfc(s):
    return unicodedata.normalize('NFC', s.replace('ຳ', 'ໍາ'))


MONTHS = {nfc(k): v for k, v in {'ມັງກອນ': 1, 'ກຸມພາ': 2, 'ມີນາ': 3, 'ເມສາ': 4, 'ພຶດສະພາ': 5, 'ມິຖຸນາ': 6, 'ກໍລະກົດ': 7,
                                 'ສິງຫາ': 8, 'ກັນຍາ': 9, 'ຕຸລາ': 10, 'ພະຈິກ': 11, 'ທັນວາ': 12}.items()}
MRX = '|'.join(sorted(MONTHS, key=len, reverse=True))
DIG = {nfc(k): v for k, v in {'ສູນ': 0, 'ໜຶ່ງ': 1, 'ຫນຶ່ງ': 1, 'ເອັດ': 1, 'ສອງ': 2, 'ສາມ': 3, 'ສີ່': 4, 'ຫ້າ': 5,
                              'ຫົກ': 6, 'ເຈັດ': 7, 'ແປດ': 8, 'ເກົ້າ': 9}.items()}
MUL = {nfc(k): v for k, v in {'ສິບ': 10, 'ຊາວ': 20, 'ຮ້ອຍ': 100, 'ລ້ອຍ': 100, 'ພັນ': 1000}.items()}
TOK = sorted(list(DIG) + list(MUL), key=len, reverse=True)
NUMRX = '(?:' + '|'.join(TOK) + ')+'


def tokens(s):
    out, i = [], 0
    while i < len(s):
        for t in TOK:
            if s.startswith(t, i):
                out.append(t); i += len(t); break
        else:
            break
    return out


def value(toks):
    total = cur = 0
    for t in toks:
        if t in DIG:
            cur += DIG[t]
        elif MUL[t] == 20:
            total += 20 + cur * 0; cur = 0
        else:
            total += (cur or 1) * MUL[t]; cur = 0
    return total + cur


def prefixes(s):
    """every reading of a number-word prefix of s: [(value, length)]"""
    toks = tokens(s)
    out, n = [], 0
    for k in range(1, len(toks) + 1):
        n += len(toks[k - 1])
        out.append((value(toks[:k]), n))
    return out


def stated_dates(t):
    out = set()
    for d, m, y in re.findall(r'(\d{1,2})\s*(' + MRX + r')\s*(\d{4})', t):
        out.add(f'{int(y):04d}-{MONTHS[m]:02d}-{int(d):02d}')
    for d, m, y in re.findall(r'\b(\d{1,2})\s*[/.\-]\s*(\d{1,2})\s*[/.\-]\s*(\d{4})\b', t):
        if 1 <= int(m) <= 12:
            out.add(f'{int(y):04d}-{int(m):02d}-{int(d):02d}')
    for dw, m, yw in re.findall(r'(' + NUMRX + r')\s*(' + MRX + r')\s*(' + NUMRX + r')', t):
        dt = tokens(dw)
        days = [value(dt[k:]) for k in range(len(dt)) if 1 <= value(dt[k:]) <= 31]
        years = [v for v, _ in prefixes(yw) if 1900 <= v <= 2100]
        if days and years:
            out.add(f'{years[-1]:04d}-{MONTHS[m]:02d}-{days[0]:02d}')
    return out


def clean_wiki(t):
    t = re.sub(r'\[\[(?:Category|ໝວດ)[^\]]*\]\]', '', t)
    t = re.sub(r'\{\{[^{}]*\}\}', '', t)
    t = re.sub(r'<br\s*/?>', '\n', t)
    t = re.sub(r'<[^>]+>', '', t)
    t = re.sub(r"'{2,}", '', t)
    t = re.sub(r'^=+\s*(.*?)\s*=+\s*$', r'\1', t, flags=re.M)
    t = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', t)
    t = html.unescape(t)
    t = '\n'.join(ln for ln in t.split('\n') if not re.match(r'^\.+\S', ln))  # the page's outline lines
    return ns['clean_lines'](nfc(t))


ARTRX = re.compile(r'^\s*ມາດຕາ\s*(\d{1,4}|' + NUMRX + ')')


def split_lao(text):
    """Articles headed 'ມາດຕາ' + number in digits or words; the reading that continues the count is taken."""
    lines = text.split('\n')
    heads, prev = [], 0
    for i, ln in enumerate(lines):
        m = ARTRX.match(ln)
        if not m:
            continue
        g = m.group(1)
        if g.isdigit():
            vals = [int(g)]
        else:
            vals = [v for v, _ in prefixes(ln[m.start(1):])]
        if prev + 1 in vals:
            n = prev + 1
        elif not heads and 1 in vals:
            n = 1
        else:
            continue  # a cross-reference ('ມາດຕາ ... ຂອງກົດໝາຍ') or a number the count cannot place
        heads.append((i, n)); prev = n
    if len(heads) < 2:
        return None
    pre = '\n'.join(lines[:heads[0][0]]).strip()
    starts = [h[0] for h in heads]
    HEAD = re.compile(r'^(ພາກທີ|ພາກ\s|ໝວດທີ|ໝວດ\s|ຂະແໜງ|ປຶ້ມ)')
    for k in range(1, len(starts)):
        j = starts[k] - 1
        while j > starts[k - 1] and j >= starts[k] - 4 and (HEAD.match(lines[j]) or not lines[j].strip()):
            if HEAD.match(lines[j]):
                starts[k] = j
            j -= 1
    arts = []
    for k, (li, n) in enumerate(heads):
        b = starts[k + 1] if k + 1 < len(heads) else len(lines)
        arts.append((n, re.sub(r'\n{3,}', '\n\n', '\n'.join(lines[starts[k]:b]).strip())))
    return pre, arts


def key(s):
    s = nfc(html.unescape(s or ''))
    s = re.sub(r'\(.*?\)', '', s)
    s = re.sub(r'[^຀-໿]', '', s)
    for w in ('ກົດໝາຍວ່າດ້ວຍ', 'ກົດໝາຍ', 'ວ່າດ້ວຍ', 'ສະບັບປັບປຸງ', 'ສະບັບເລກທີ', 'ເລກທີ', 'ສພຊ', 'ລົງວັນທີ', 'ວັນທີ'):
        s = s.replace(nfc(w), '')
    for m in MONTHS:
        s = s.replace(m, '')
    return s


def kind_of(title):
    if title.startswith((nfc('ລັດຖະທຳມະນູນ'),)):
        return 'constitution', 'constitution'
    if title.startswith((nfc('ດຳລັດ'),)):
        return 'decrees', 'decree'
    if title.startswith(nfc('ລັດຖະບັນຍັດ')):
        return 'presidential-edicts', 'presidential edict'
    if title.startswith(nfc('ກົດໝາຍ')):
        return 'laws', 'law'
    return None, None


# acts held only from WIPO Lex (English title only): the Lao title words that name each, checked by hand
MANUAL = {
    'laws/2004/05-17-civil-procedure': 'ການດໍາເນີນຄະດີແພ່ງ',
    'laws/2004/05-15-criminal-procedure': 'ການດໍາເນີນຄະດີອາຍາ',
    'laws/2001/02-telecommunications': 'ໂທລະຄົມມະນາຄົມ',
    'laws/2005/05-19-tax': 'ສ່ວຍສາອາກອນ',
    'laws/2005/05-20-customs-amended': 'ພາສີ',
    'laws/2004/10-22-promotion-foreign-investment': 'ການສົ່ງເສີມການລົງທຶນຕ່າງປະເທດ',
    'laws/1990/03-27-property': 'ກໍາມະສິດ',
    'laws/2023/50-intellectual-property-amended': 'ຊັບສິນທາງປັນຍາ',
}
def similar(a, b):
    import difflib
    def k2(s):
        s = key(s)
        for w in ('ການ', 'ແລະ', 'ລາວ', 'ແຫ່ງຊາດ'):
            s = s.replace(nfc(w), '')
        return s.replace('ຣ', 'ຼ').replace('ຫລ', 'ຫຼ')
    x, y = k2(a), k2(b)
    return bool(x and y) and (x in y or y in x or difflib.SequenceMatcher(None, x, y).ratio() >= 0.75)


gz_by_date = {}
for o in gz:
    d = ns['dmy'](o['date'])
    if d:
        gz_by_date.setdefault(d, []).append(o)

used = {a['path'] for a in corpus}
taken_keys = set()
out, held = [], []
for f in sorted(glob.glob(os.path.join(ROOT, 'raw', 'wikisource', '*.json'))):
    if f.endswith('pages.json'):
        continue
    p = json.load(open(f, encoding='utf8'))
    title = nfc(p['title'])
    url = f"https://wikisource.org/w/index.php?title={urllib.parse.quote(p['title'].replace(' ', '_'))}&oldid={p['revid']}"

    def hold(reason, **kw):
        held.append(dict(title=title, url=url, reason=reason, **kw))

    m = re.search(r'(\d{2})-(\d{2})-(\d{4})\s*$', title)
    if not m:
        hold('no date in the page title'); continue
    date = f'{m.group(3)}-{m.group(2)}-{m.group(1)}'
    name = title[:m.start()].strip()
    folder, kind = kind_of(name)
    const_gz = [o for o in gz if folder == 'constitution' and ns['TYPE_FOLDER'].get(o['type'], ('',))[0] == 'constitution'
                and ns['dmy'](o['date']) == date]
    if folder is None or (folder == 'constitution' and not const_gz):
        hold('not a law, decree or edict' if folder is None else 'Constitution: dated revisions need a check by hand', date=date); continue
    text = clean_wiki(p['text'])
    if folder == 'constitution':
        # checked 2026-11-27: the page title's day is the day the Lao Official Gazette lists for this revision
        base = f'constitution/{date[:4]}'
        sp = split_lao(text)
        files = {}
        if sp is None:
            files[f'{base}/text.md'] = text + '\n'; n = 0
        else:
            pre, arts = sp
            if pre:
                files[f'{base}/preamble.md'] = pre + '\n'
            for k2, body in arts:
                files[f'{base}/article-{k2:03d}.md'] = body + '\n'
            n = len(arts)
        g0 = const_gz[0]
        out.append(dict(path=base, kind='constitution', type_lo='', date=date, number=ns['lao_number'](g0['title']),
                        title_lo=g0['title'], title_en=None, issuer=None, gazette_date=ns['dmy'](g0['gazette']),
                        page=f"https://laoofficialgazette.gov.la/index.php?r=site/display&id={g0['id']}",
                        in_force_basis=('the day the Lao Official Gazette lists for this revision of the Constitution, '
                                        'which the Lao Wikisource page title also gives'),
                        langs={'lo': dict(articles=n, source=url, source_name='Lao Wikisource', secondary=True,
                                          text_source='Lao Wikisource transcription (wiki markup and the page outline removed; text otherwise unchanged)',
                                          body='Lao text from the Lao Wikisource transcription of the Constitution, a secondary copy: '
                                               'the official copies (Lao Official Gazette, National Assembly) are scans with no text '
                                               'layer. The transcription may differ from the official text.')},
                        files=files))
        print(base, date, n, 'articles (Constitution)')
        continue
    # the page's own heading line repeats the title with its date: it is Wikisource's, not the law's
    body_only = '\n'.join(ln for ln in text.split('\n') if not ln.rstrip().endswith(m.group(0).strip()))
    basis = 'the date of the act as its own text states it; the source records no separate commencement day'
    if date not in stated_dates(body_only):
        # approved 2026-11-26: date by the page heading when the law text states no date, provided the
        # heading's date agrees with the page title and nothing (the text's own dates, the Gazette list) conflicts
        heads = [f'{int(c):04d}-{int(b):02d}-{int(a):02d}' for a, b, c in
                 re.findall(r'(?m)^[.\s]*\S[^\n]*?(\d{1,2})-(\d{1,2})-(\d{4})\s*$', nfc(p['text'])[:600])]
        if not heads:
            hold('no page heading with a date', date=date); continue
        if any(h != date for h in heads):
            hold('the page heading date conflicts with the page title: ' + ', '.join(heads), date=date); continue
        own = stated_dates(body_only)
        signed = [d for d in own if d[:4] == date[:4] and d != date]
        if signed:
            hold('the text states another date of the same year: ' + ', '.join(sorted(signed)), date=date); continue
        amended = 'ປັບປຸງ' in name
        # the Gazette list holds current laws only: an entry of the same title in another year is another version;
        # one within a year of the heading date but on another day is a conflict
        clash = [o for o in gz if ns['TYPE_FOLDER'].get(o['type'], ('',))[0] == folder and key(o['title']) == key(name)
                 and (('ປັບປຸງ' in nfc(o['title'])) == amended) and ns['dmy'](o['date']) != date
                 and abs(int(ns['dmy'](o['date'])[:4]) - int(date[:4])) <= 1]
        if clash:
            hold('the Gazette list gives this law another date: ' + ', '.join(f"{ns['dmy'](o['date'])} ({o['title'][:40]})" for o in clash), date=date); continue
        basis = 'Lao Wikisource page heading (law text states no date)'
    # identify the act on the Gazette list: same date, same Lao title
    g = [o for o in gz_by_date.get(date, []) if ns['TYPE_FOLDER'].get(o['type'], ('',))[0] == folder
         and key(o['title']) and (key(o['title']).startswith(key(name)) or key(name).startswith(key(o['title'])))]
    number = ns['lao_number'](g[0]['title']) if len(g) == 1 else None
    # an act held under the same Lao title within a year: official Lao text held, or a date conflict
    near = [a for a in corpus if a['path'].split('/')[0] == folder and a.get('title_lo') and key(a['title_lo']) == key(name)
            and abs(int(a['date'][:4]) - int(date[:4])) <= 1]
    if any('lo' in a['langs'] for a in near):
        hold('official Lao text already held: ' + ', '.join(a['path'] for a in near if 'lo' in a['langs']), date=date); continue
    if any(a['date'] != date for a in near):
        hold('a held act of the same title has another date: ' + ', '.join(f"{a['path']} {a['date']}" for a in near), date=date); continue
    on_day = [a for a in corpus if a['path'].split('/')[0] == folder and a['date'] == date]
    manual = [a for a in on_day if MANUAL.get(a['path']) and nfc(MANUAL[a['path']]) in key(name)]
    if number:
        same = [a for a in on_day if (a.get('number') or '').lstrip('0') == number.lstrip('0')]
    elif manual:
        same = manual
    else:
        same = [a for a in on_day if a.get('title_lo') and similar(a['title_lo'], name)]
        unknown = [a for a in on_day if not a.get('title_lo') and a['path'] not in MANUAL]
        if not same and unknown:
            on_day = unknown
            hold('not identified: held acts share its date (' + ', '.join(a['path'] for a in on_day) + ') and the Gazette list does not name it', date=date)
            continue
    if len(same) > 1:
        hold('matches more than one held act: ' + ', '.join(a['path'] for a in same), date=date); continue
    if same and 'lo' in same[0]['langs']:
        hold('official Lao text already held: ' + same[0]['path'], date=date); continue
    k_ = (folder, date, number or key(name))
    if k_ in taken_keys:
        hold('a second Wikisource page of the same act', date=date); continue
    taken_keys.add(k_)
    sp = split_lao(text)
    if same:
        base = same[0]['path']
    else:
        stem = f'{number}-act' if number else f'{date[5:]}-act'
        base = f'{folder}/{date[:4]}/{stem}'
        k = 2
        while base in used:
            base = f'{folder}/{date[:4]}/{stem}-{k}'; k += 1
    used.add(base)
    files = {}
    if sp is None:
        files[f'{base}/text.md'] = text + '\n'; n = 0
    else:
        pre, arts = sp
        if pre:
            files[f'{base}/preamble.md'] = pre + '\n'
        for k2, body in arts:
            files[f'{base}/article-{k2:03d}.md'] = body + '\n'
        n = len(arts)
    out.append(dict(path=base, kind=kind, type_lo='', date=date, number=number, title_lo=(g[0]['title'] if len(g) == 1 else name),
                    title_en=(same[0].get('title_en') if same else None), issuer=None,
                    gazette_date=ns['dmy'](g[0]['gazette']) if len(g) == 1 else None,
                    page=(f"https://laoofficialgazette.gov.la/index.php?r=site/display&id={g[0]['id']}" if len(g) == 1 else None),
                    in_force_basis=basis,
                    langs={'lo': dict(articles=n, source=url, source_name='Lao Wikisource', secondary=True,
                                      text_source='Lao Wikisource transcription (wiki markup and the page outline removed; text otherwise unchanged)',
                                      body='Lao text from the Lao Wikisource transcription of the law, a secondary copy: no official '
                                           'copy with a usable text layer was found. The transcription drops the spaces between '
                                           'phrases and writes most numbers out in words; it may differ from the official text.')},
                    files=files))
    print(base, date, number, n, 'articles', '(adds Lao to an act held in English)' if same else '')
for h in held:
    print('held', h['title'][:55], '|', h['reason'][:110])
print('taken', len(out), 'held', len(held))
json.dump(out, open(os.path.join(ROOT, 'ws_corpus.json'), 'w', encoding='utf8'), ensure_ascii=False)
json.dump(held, open(os.path.join(ROOT, 'ws_held.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
