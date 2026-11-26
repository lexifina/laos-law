"""English translations from WIPO Lex (secondary copies) -> wipo_corpus.json, in the corpus format of make_corpus.py.
Only acts with a WIPO Lex date that is a real day, a PDF text layer in English, and no English text of the same act
already in corpus.json (official publishers win). usage: python wipo_corpus.py <root> <repo>"""
import json, os, re, sys, datetime, io, contextlib
import pymupdf
pymupdf.TOOLS.mupdf_display_errors(False)
ROOT, REPO = sys.argv[1], sys.argv[2]
src = open(os.path.join(ROOT, 'tools', 'make_corpus.py'), encoding='utf8').read().replace('\nmain()', '\n')
ns = {'__name__': 'mc', '__file__': os.path.join(ROOT, 'tools', 'make_corpus.py')}
sys.argv = ['x', ROOT]
exec(compile(src, 'make_corpus', 'exec'), ns)
corpus = json.load(open(os.path.join(ROOT, 'corpus.json'), encoding='utf8'))
ix = {x['id']: x for x in json.load(open(os.path.join(ROOT, 'raw', 'wipo', 'index.json'), encoding='utf8'))}

# act key, folder, kind, number, slug, WIPO dates (from the repository's own catalogue/), held reason
PLAN = {
    '22043': ('constitution', 'constitution', None, None),
    '5788': ('decrees', 'decree', '15', 'trade-competition'),
    '5789': ('laws', 'law', None, 'property'),
    '5794': ('laws', 'law', None, 'customs-amended'),
    '5796': ('laws', 'law', None, 'criminal-procedure'),
    '5902': ('laws', 'law', None, 'civil-procedure'),
    '5904': ('laws', 'law', None, 'promotion-foreign-investment'),
    '5926': ('regulations', 'regulation', '22', 'implementation-decree-patent-petty-patent-industrial-designs'),
    '5930': ('regulations', 'regulation', '466', 'registration-trademarks'),
    '5953': ('laws', 'law', '02', 'telecommunications'),
    '5963': ('laws', 'law', None, 'tax'),
    '6028': ('decrees', 'decree', '205', 'import-export-management'),
    '13483': ('laws', 'law', '01-98', 'agriculture'),
    '20368': ('decisions', 'decision', '0307', 'management-inspection-quality-certification-construction-material'),
    '22624': ('laws', 'law', '50', 'intellectual-property-amended'),
}
MONTHS = {m: i for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
                                      'September', 'October', 'November', 'December'], 1)}


def wdate(s):
    m = re.match(r'(\w+) (\d{1,2}), (\d{4})', s.strip())
    return f'{int(m.group(3)):04d}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}' if m else None


out, held = [], []
for wid, (folder, kind, num, slug) in PLAN.items():
    cat = open(os.path.join(REPO, 'catalogue', f'law-{int(wid):05d}.md'), encoding='utf8').read()
    dl = re.search(r'^Dates recorded by WIPO Lex: (.*)$', cat, re.M).group(1)
    dates = {k.strip(): wdate(v) for k, v in re.findall(r'(Amended up to|Entry into force|Promulgated|Issued|Adopted) : (\w+ \d{1,2}, \d{4})', dl)}
    x = ix[wid]
    pdf = next((p['file'] for p in x['pdfs'] if re.search(r'en(_\d)?\.pdf$', p['file'])), None)
    url = next(p['url'] for p in x['pdfs'] if p['file'] == pdf)
    with contextlib.redirect_stderr(io.StringIO()):
        d = pymupdf.open(os.path.join(ROOT, 'raw', 'wipo', wid, pdf))
        t = '\n'.join(pg.get_text() for pg in d)
    k, _ = ns['classify_text'](t, d.page_count)
    if k != 'en':
        held.append((wid, 'English PDF has no usable text layer'))
        continue
    if folder == 'constitution':
        enacted = in_force = dates['Amended up to']
        basis = ('the day to which WIPO Lex records this text as amended (the 2015 revision of the Constitution, '
                 'dated 15 December 2015 on the Lao Official Gazette list)')
        # Constitute layout: the text runs in the right-hand column; topic labels sit in the left margin and a
        # header/footer on every page. Keep the text column only, from the Preamble heading to the topic index.
        lines = []
        for pg in d:
            for b in pg.get_text('dict')['blocks']:
                for ln in b.get('lines', []):
                    sp = [s for s in ln['spans'] if s['bbox'][0] >= 170 and 30 < s['bbox'][1] < 750]
                    if sp:
                        lines.append(''.join(s['text'] for s in sp))
        t = '\n'.join(lines)
        t = t[t.index('\nPreamble\n') + 1:] if '\nPreamble\n' in t else t
        t = re.split(r'\n\s*Topic index\s*\n', t)[0]
        last = t.rfind('\nArticle 119')
        m = re.compile(r'\n(?:[^\n]*(?:\. ){5,}|\d+(?:, \d+)*\s*\n)').search(t, last)
        if m:
            t = t[:m.start()]
        base = 'constitution/2015'
        title = "Constitution of the Lao People's Democratic Republic (as amended in 2015)"
        source_name = 'Constitute Project text, as published by WIPO Lex'
    else:
        enacted = dates.get('Promulgated') or dates.get('Issued')
        in_force = enacted
        basis = 'date of the act as WIPO Lex records it (the same day stands in the text)'
        if dates.get('Entry into force') and dates['Entry into force'] != enacted:
            basis += f"; WIPO Lex records entry into force on {dates['Entry into force']}, which the text does not confirm"
        base = f"{folder}/{enacted[:4]}/{(num + '-') if num else (enacted[5:] + '-')}{slug}"
        title = x['title'].split(',  Lao People')[0]
        source_name = 'WIPO Lex'
    # an English text of the same act already held from an official publisher wins
    dup = [a['path'] for a in corpus if a['path'].split('/')[0] == folder and 'en' in a['langs']
           and ((num and (a.get('number') or '').lstrip('0') == num.lstrip('0') and a['date'][:4] == enacted[:4])
                or (not num and a['date'] == enacted))]
    similar = [a['path'] for a in corpus if slug and folder != 'constitution' and slug.split('-')[0] in a['path'] and 'en' in a['langs']]
    if similar:
        print('   similar titles held:', base if folder != 'constitution' else '', similar[:6])
    if dup:
        held.append((wid, 'English text already held from an official publisher: ' + ', '.join(dup)))
        continue
    text = ns['clean_lines'](t)
    sp = ns['split_articles'](text, 'en')
    files = {}
    if sp is None:
        files[f'{base}/en/text.md'] = text + '\n'
        n = 0
    else:
        pre, arts = sp
        if pre:
            files[f'{base}/en/preamble.md'] = pre + '\n'
        for n_, body in arts:
            files[f'{base}/en/article-{n_:03d}.md'] = body + '\n'
        n = len(arts)
    out.append(dict(path=base, kind=kind, type_lo='', date=enacted, in_force=in_force, in_force_basis=basis, number=num,
                    title_lo=None, title_en=title, issuer=None, gazette_date=None, page=x and f'https://www.wipo.int/wipolex/en/legislation/details/{wid}',
                    langs={'en': dict(articles=n, source=url, source_name=source_name, secondary=True)}, files=files))
    print(base, enacted, in_force, n, 'articles', len(files), 'files')
for h in held:
    print('held', h)
json.dump(out, open(os.path.join(ROOT, 'wipo_corpus.json'), 'w', encoding='utf8'), ensure_ascii=False)
json.dump(held, open(os.path.join(ROOT, 'wipo_held.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
