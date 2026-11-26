"""Build corpus.json (acts split into articles) from the fetched Lao Trade Portal and Lao Official Gazette PDFs.
Text layers only: no OCR. usage: python make_corpus.py <root>"""
import json, os, re, sys, glob, html, unicodedata
import pymupdf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = sys.argv[1]
RAW = os.path.join(ROOT, 'raw')

TYPE_FOLDER = {
    'ກົດໝາຍ': ('laws', 'law'), 'ດໍາລັດ': ('decrees', 'decree'), 'ດຳລັດ': ('decrees', 'decree'),
    'ລັດຖະບັນຍັດ': ('presidential-edicts', 'presidential edict'),
    'ຂໍ້ຕົກລົງ': ('decisions', 'decision'), 'ຄໍາແນະນໍາ': ('instructions', 'instruction'),
    'ຄໍາສັ່ງ': ('orders', 'order'), 'ຂໍ້ກໍານົດ': ('regulations', 'regulation'),
    'ຂໍ້ບັງຄັບ': ('regulations', 'regulation'), 'ມະຕິຕົກລົງ': ('resolutions', 'resolution'),
    'ລັດຖະທໍາມະນູນ': ('constitution', 'constitution'),
    'ປະມວນກົດໝາຍ ແພ່ງ': ('codes', 'code'), 'ປະມວນກົດໝາຍ ອາຍາ': ('codes', 'code'),
}
CODE_SLUG = {'ປະມວນກົດໝາຍ ແພ່ງ': 'civil-code', 'ປະມວນກົດໝາຍ ອາຍາ': 'penal-code'}

MARK = set('ັິີຶືຸູົຼ່້໊໋໌ໍ')
PALI = set(chr(c) for c in [0x0E86, 0x0E89, 0x0E8B, 0x0E8C, 0x0E8E, 0x0E8F, 0x0E90, 0x0E91, 0x0E92, 0x0E93,
                            0x0E98, 0x0EA0, 0x0EA8, 0x0EA9, 0x0EAC, 0x0EBA])
EN_WORDS = re.compile(r'\b(the|of|and|shall|to|in|or|for|Article)\b')


CACHE = os.path.join(RAW, 'text_cache')


def pdf_text(path):
    import hashlib
    os.makedirs(CACHE, exist_ok=True)
    h = os.path.join(CACHE, hashlib.sha1(path.encode('utf8')).hexdigest() + '.json')
    if os.path.exists(h):
        return tuple(json.load(open(h, encoding='utf8')))
    r = _pdf_text(path)
    json.dump(list(r), open(h, 'w', encoding='utf8'), ensure_ascii=False)
    return r


def _pdf_text(path):
    try:
        d = pymupdf.open(path)
    except Exception:
        return None, 0
    return '\n'.join(p.get_text() for p in d), d.page_count


def classify_fix(path, t, pages):
    """classify_text, and for a Lao PDF whose text layer is broken by a legacy font map, the deterministic repair of
    lao_font_fix (the embedded fonts' own cmaps); accepted only when every Lao glyph of the repaired fonts is accounted
    for, no pre-Unicode font text is left, and the repaired text classifies as clean Lao."""
    kind, q = classify_text(t, pages)
    if kind != 'lo-broken':
        return kind, q, t, False
    import hashlib, contextlib, io
    h = os.path.join(CACHE, hashlib.sha1((path + '#fontfix2').encode('utf8')).hexdigest() + '.json')
    if os.path.exists(h):
        r = json.load(open(h, encoding='utf8'))
    else:
        import lao_font_fix as LFF
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                d, st = LFF.fix_pdf(path)
                t2 = '\n'.join(pg.get_text() for pg in d)
            k2, q2 = classify_text(t2, pages)
            ok = (k2 == 'lo' and st['fonts_fixed'] > 0 and st['lao_glyphs'] == st['lao_resolved']
                  and st['legacy_unresolved_chars'] == 0)
            r = dict(ok=ok, text=t2 if ok else '', q=q2, stats={k: v for k, v in st.items() if k != 'unresolved_top'})
        except Exception as e:
            r = dict(ok=False, text='', q={}, stats=dict(error=str(e)))
        json.dump(r, open(h, 'w', encoding='utf8'), ensure_ascii=False)
    FIXLOG[path] = dict(ok=r['ok'], **r['stats'])
    if r['ok']:
        return 'lo', r['q'], r['text'], True
    return kind, q, t, False


FIXLOG = {}


def classify_text(t, pages):
    s = t.strip()
    if len(s) < 300 or len(s) < 150 * pages:
        return 'scan', {}
    lao = sum(1 for ch in t if '຀' <= ch <= '໿')
    words = len(re.findall(r'[A-Za-z]+', t))
    en = len(EN_WORDS.findall(t))
    if lao > 500 and lao > len(s) * 0.3:
        orphan = sum(1 for i, ch in enumerate(t) if ch in MARK and (i == 0 or not ('຀' <= t[i - 1] <= '໿')))
        pali = sum(1 for ch in t if ch in PALI)
        uu = sum(1 for ch in t if ch in 'ຸູ')
        q = dict(orphan_per_mille=round(orphan / lao * 1000, 2), pali_per_mille=round(pali / lao * 1000, 2),
                 u_per_mille=round(uu / lao * 1000, 2))
        if orphan / lao < 0.0005 and pali / lao < 0.0005 and uu / lao > 0.006:
            return 'lo', q
        return 'lo-broken', q
    if words > 200 and en / max(words, 1) > 0.12:
        return 'en', {}
    return 'other', {}


PAGE_NO = re.compile(r'^\s*(?:-\s*)?(?:Page\s+)?\d{1,3}(?:\s*/\s*\d{1,3})?(?:\s*-)?\s*$', re.I)


def clean_lines(t):
    out = []
    for ln in t.replace('\r', '').split('\n'):
        ln = unicodedata.normalize('NFC', ln).rstrip().replace(' ', ' ')
        ln = re.sub(r'[ \t]+', ' ', ln)
        if PAGE_NO.match(ln):
            continue
        out.append(ln.strip())
    s = '\n'.join(out)
    s = re.sub(r'\n{3,}', '\n\n', s)
    return s.strip()


ART = {
    'en': re.compile(r'^\s*Article\s+(\d{1,4})\b\s*(?:\.|:|-|\(|[A-Z(຀-໿]|$)', re.M),
    'lo': re.compile(r'^\s*ມາດຕາ\s*(\d{1,4})\b', re.M),
}
HEAD = {
    'en': re.compile(r'^(Part|PART|Chapter|CHAPTER|Section|SECTION|Title|TITLE|Book|BOOK)\b'),
    'lo': re.compile(r'^(ພາກທີ|ພາກ\s|ໝວດທີ|ໝວດ\s|ຂະແໜງ|ປຶ້ມ)'),
}
TOC = re.compile(r'\.{5,}|…{3,}')


def split_articles(text, lang):
    """Return (preamble, [(num, body)]) using the longest increasing run starting at Article 1."""
    rx = ART[lang]
    lines = text.split('\n')
    cands = []
    pos = 0
    offs = []
    for ln in lines:
        offs.append(pos)
        pos += len(ln) + 1
    for i, ln in enumerate(lines):
        m = rx.match(ln)
        if m and not TOC.search(ln):
            cands.append((i, int(m.group(1))))
    # longest chain of increasing article numbers (gaps of at most 5), starting at article 1-3;
    # ties go to the later chain, so a table of contents is passed over for the body
    n_c = len(cands)
    dp = [0] * n_c
    prev = [-1] * n_c
    for i in range(n_c):
        ni = cands[i][1]
        if ni <= 3:
            dp[i] = 1
        for j in range(max(0, i - 400), i):
            if dp[j] and 0 < ni - cands[j][1] <= 5 and dp[j] + 1 >= dp[i]:
                dp[i] = dp[j] + 1
                prev[i] = j
    best = []
    if n_c and max(dp) > 0:
        m = max(dp)
        i = max(k for k in range(n_c) if dp[k] == m)
        while i != -1:
            best.append(cands[i])
            i = prev[i]
        best.reverse()
    if len(best) < 2:
        return None
    pre = '\n'.join(lines[:best[0][0]]).strip()
    arts = []
    bounds = [b[0] for b in best] + [len(lines)]
    starts = list(bounds[:-1])
    # move heading lines (Part/Chapter ...) that sit just before an article into that article
    for k in range(1, len(starts)):
        s = starts[k]
        j = s - 1
        moved = s
        lim = max(starts[k - 1] + 1, s - 6)
        while j >= lim:
            if HEAD[lang].match(lines[j].strip()):
                moved = j
            j -= 1
        starts[k] = moved
    for k, (li, n) in enumerate(best):
        a = starts[k]
        b = starts[k + 1] if k + 1 < len(best) else len(lines)
        body = '\n'.join(lines[a:b]).strip()
        body = re.sub(r'\n{3,}', '\n\n', body)
        arts.append((n, body))
    return pre, arts


def slugify(s, maxlen=60):
    s = html.unescape(s or '')
    s = re.sub(r'\(.*?\)', ' ', s)
    s = s.lower()
    s = re.sub(r"['’]", '', s)
    s = re.sub(r'[^a-z0-9]+', '-', s).strip('-')
    stop = {'the', 'of', 'on', 'and', 'lao', 'pdr', 'no', 'eng', 'english', 'final', 'version', 'pdf', 'translation',
            'na', 'gov', 'pm', 'a', 'an', 'for', 'in', 'to', 'edit', 'updated', 'unofficial', 'promulgated', 'approved'}
    words = [w for w in s.split('-') if w and w not in stop and not w.isdigit()]
    out = ''
    for w in words:
        if len(out) + len(w) + 1 > maxlen:
            break
        out = (out + '-' + w) if out else w
    return out or 'act'


def lao_number(title):
    m = re.search(r'ເລກທີ\s*([0-9]{1,5}(?:\s*[-/]\s*[0-9]{2})?)', title or '')
    if m:
        return re.sub(r'\s+', '', m.group(1)).split('/')[0]
    return None


def en_number(text):
    m = re.search(r'\bNo\.?\s*([0-9]{1,5})\s*/\s*([A-Z][A-Za-z.]{0,10})', text[:4000])
    return m.group(1) if m else None


def dmy(s):
    m = re.match(r'(\d{1,2})-(\d{1,2})-(\d{4})$', s or '')
    if m:
        return f'{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}'
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', s or '')
    return m.group(0) if m else None


def main():
    acts = {}
    held = []
    cls_log = {}

    def add(key, meta, lang, text, src_url, src_name, conv=False):
        a = acts.setdefault(key, dict(meta, texts={}))
        for k, v in meta.items():
            if not a.get(k) and v:
                a[k] = v
        if lang not in a['texts']:
            a['texts'][lang] = dict(text=text, source=src_url, source_name=src_name, conv=conv)

    # --- Trade Portal
    ltp = json.load(open(os.path.join(RAW, 'ltp_list.json'), encoding='utf8'))
    for d in ltp:
        if d['type'] not in TYPE_FOLDER:
            continue
        fdir = os.path.join(RAW, 'ltp_files', str(d['id']))
        if not os.path.isdir(fdir):
            continue
        date = dmy(d['date'])
        if not date:
            held.append(dict(source='ltp', id=d['id'], title=d['title'], reason='no date'))
            continue
        meta = dict(type=d['type'], date=date, title_lo=d['title'], title_en=d.get('title_en'),
                    number=lao_number(d['title']), issuer=d['issuer'], agency=d['agency'],
                    page=f"https://www.laotradeportal.gov.la/lo-la/site/display/{d['id']}")
        got = set()
        for f in sorted(os.listdir(fdir)):
            if not f.lower().endswith('.pdf'):
                continue
            t, pages = pdf_text(os.path.join(fdir, f))
            if t is None:
                continue
            kind, q, t, conv = classify_fix(os.path.join(fdir, f), t, pages)
            cls_log[f'ltp/{d["id"]}/{f}'] = dict(kind=kind, **q)
            if kind in ('en', 'lo') and kind not in got:
                got.add(kind)
                if kind == 'en' and not meta['number']:
                    meta['number'] = en_number(t)
                key = (TYPE_FOLDER[d['type']][0], date, meta['number'] or '')
                add(key, meta, kind, clean_lines(t), 'https://www.laotradeportal.gov.la/upload/files/' + f, 'Lao Trade Portal', conv)
        if not got:
            held.append(dict(source='ltp', id=d['id'], title=d['title'], type=d['type'], date=date,
                             reason='no usable text layer (scan, legacy-font or broken Lao glyph map)'))

    # --- Gazette
    gz = json.load(open(os.path.join(RAW, 'gazette_index.json'), encoding='utf8'))
    seen = set()
    for o in gz:
        if o['id'] in seen:
            continue
        seen.add(o['id'])
        fdir = os.path.join(RAW, 'gz_files', str(o['id']))
        if not os.path.isdir(fdir) or o['type'] not in TYPE_FOLDER:
            continue
        date = dmy(o['date'])
        meta = dict(type=o['type'], date=date, title_lo=o['title'], number=lao_number(o['title']),
                    agency=o['agency'], gazette_date=dmy(o['gazette']),
                    page=f"https://laoofficialgazette.gov.la/index.php?r=site/display&id={o['id']}")
        got = set()
        for f in sorted(os.listdir(fdir)):
            if not f.lower().endswith('.pdf'):
                continue
            t, pages = pdf_text(os.path.join(fdir, f))
            if t is None:
                continue
            kind, q, t, conv = classify_fix(os.path.join(fdir, f), t, pages)
            cls_log[f'gz/{o["id"]}/{f}'] = dict(kind=kind, **q)
            if kind in ('en', 'lo') and kind not in got:
                got.add(kind)
                if kind == 'en' and not meta['number']:
                    meta['number'] = en_number(t)
                if not meta.get('title_en'):
                    meta['title_en'] = re.sub(r'^(en|lo)__', '', f)[:-4]
                folder = TYPE_FOLDER[o['type']][0]
                key = (folder, date, meta['number'] or '') if folder != 'codes' else (folder, CODE_SLUG[o['type']], '')
                add(key, meta, kind, clean_lines(t), 'https://laoofficialgazette.gov.la/kcfinder/upload/files/' + re.sub(r'^(en|lo)__', '', f), 'Lao Official Gazette', conv)
        if not got and o['type'] in ('ລັດຖະທໍາມະນູນ', 'ປະມວນກົດໝາຍ ແພ່ງ', 'ປະມວນກົດໝາຍ ອາຍາ'):
            held.append(dict(source='gazette', id=o['id'], title=o['title'], type=o['type'], date=date,
                             reason='scan without a text layer'))

    # --- National Assembly law PDFs: dated by matching the Lao title against the Gazette's list
    def norm(t):
        t = re.sub(r'[​\s\-–()]+', '', html.unescape(t or ''))
        t = re.sub(r'^[0-9.]+', '', t)
        return t
    gz_laws = {}
    for o in gz:
        if o['type'] == 'ກົດໝາຍ':
            gz_laws.setdefault(norm(re.sub(r'\(ສະບັບປັບປຸງ.*?\)', '', o['title'])), []).append(o)
    na_meta = {str(x['id']): x for x in json.load(open(os.path.join(RAW, 'na_media.json'), encoding='utf8'))}
    for f in sorted(glob.glob(os.path.join(RAW, 'na_files', '*.pdf'))):
        x = na_meta.get(os.path.basename(f)[:-4])
        if not x:
            continue
        t, pages = pdf_text(f)
        if t is None:
            continue
        kind, q, t, conv = classify_fix(f, t, pages)
        cls_log[f'na/{x["id"]}'] = dict(kind=kind, **q)
        if kind not in ('lo', 'en'):
            continue
        title = html.unescape(x['title'])
        tn = norm(re.sub(r'\b(19|20)\d\d\b.*$', '', title))
        cands = [o for k, v in gz_laws.items() for o in v if k and tn and (k.startswith(tn) or tn.startswith(k))]
        m = re.search(r'\b(19|20)\d\d\b', title)
        if m:
            cands = [o for o in cands if dmy(o['date'])[:4] == m.group(0)] or cands
        if len(cands) != 1:
            held.append(dict(source='na', id=x['id'], title=title, type='ກົດໝາຍ', date='',
                             reason='text layer usable but no single dated match on the Gazette list'))
            continue
        o = cands[0]
        date = dmy(o['date'])
        meta = dict(type='ກົດໝາຍ', date=date, title_lo=o['title'], number=lao_number(o['title']) or lao_number(t[:3000]),
                    agency='ສະພາແຫ່ງຊາດ', gazette_date=dmy(o['gazette']),
                    page=f"https://laoofficialgazette.gov.la/index.php?r=site/display&id={o['id']}")
        if not meta['number'] and kind == 'en':
            meta['number'] = en_number(t)
        match = [k for k, a in acts.items() if k[0] == 'laws' and k[1] == date]
        key = match[0] if len(match) == 1 else ('laws', date, meta['number'] or '')
        add(key, meta, kind, clean_lines(t), x['url'], 'National Assembly', conv)

    # --- split, assign paths
    out = []
    used = set()
    for key, a in sorted(acts.items(), key=lambda kv: (kv[1]['date'] or '', kv[0])):
        folder, kind = TYPE_FOLDER[a['type']]
        year = a['date'][:4]
        if folder == 'codes':
            base = f"codes/{CODE_SLUG[a['type']]}"
        elif folder == 'constitution':
            base = f"constitution/{year}"
        else:
            slug = slugify(a.get('title_en'))
            num = re.sub(r'[^0-9-]', '', a.get('number') or '')
            stem = f"{num}-{slug}" if num else f"{a['date'][5:]}-{slug}"
            base = f"{folder}/{year}/{stem}"
        b0, k = base, 2
        while base in used:
            base = f'{b0}-{k}'
            k += 1
        used.add(base)
        files = {}
        langs = {}
        for lang, tx in sorted(a['texts'].items()):
            sp = split_articles(tx['text'], lang)
            sub = '' if lang == 'lo' or 'lo' not in a['texts'] else 'en/'
            if lang == 'en' and 'lo' not in a['texts']:
                sub = 'en/'
            if sp is None:
                files[f'{base}/{sub}text.md'] = tx['text'] + '\n'
                langs[lang] = dict(articles=0, source=tx['source'], source_name=tx['source_name'], conv=tx.get('conv', False))
                continue
            pre, arts = sp
            if pre:
                files[f'{base}/{sub}preamble.md'] = pre + '\n'
            for n, body in arts:
                files[f'{base}/{sub}article-{n:03d}.md'] = body + '\n'
            langs[lang] = dict(articles=len(arts), source=tx['source'], source_name=tx['source_name'], conv=tx.get('conv', False))
        out.append(dict(path=base, kind=kind, type_lo=a['type'], date=a['date'], number=a.get('number'),
                        title_lo=a.get('title_lo'), title_en=a.get('title_en'), issuer=a.get('issuer') or a.get('agency'),
                        gazette_date=a.get('gazette_date'), page=a.get('page'), langs=langs, files=files))
    json.dump(out, open(os.path.join(ROOT, 'corpus.json'), 'w', encoding='utf8'), ensure_ascii=False)
    json.dump(held, open(os.path.join(ROOT, 'held.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    json.dump(cls_log, open(os.path.join(ROOT, 'classify_text.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    json.dump(FIXLOG, open(os.path.join(ROOT, 'fontfix.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    print('legacy-font conversions accepted', sum(1 for v in FIXLOG.values() if v['ok']), 'of', len(FIXLOG))
    from collections import Counter
    print('acts', len(out), 'held', len(held))
    print(Counter(a['path'].split('/')[0] for a in out))
    print(Counter('+'.join(sorted(a['langs'])) for a in out))
    print(Counter(v['kind'] for v in cls_log.values()))
    print('no-articles', sum(1 for a in out for l in a['langs'].values() if l['articles'] == 0))


main()
