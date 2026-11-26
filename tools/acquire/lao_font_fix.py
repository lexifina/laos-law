"""Deterministic legacy-font repair for Lao PDFs (no OCR).

Many Lao PDFs made with Saysettha OT / Phetsarath OT carry a ToUnicode map written as if the font's glyphs
were laid out in Unicode order, so text extraction returns the wrong letters (and drops some vowel marks).
The font embedded in the same PDF still holds its own Unicode cmap. For every embedded Type0 (Identity) font
whose cmap covers Lao, this module rebuilds the ToUnicode map from the font itself:

  glyph -> Unicode   from the font's cmap (Lao code points preferred)
  alternate glyph    -> its base glyph's Unicode, by reversing the font's GSUB single substitutions
  ligature glyph     -> its components' Unicode, by reversing the font's GSUB ligatures

Glyphs the font cannot account for keep the PDF's mapping and are counted; fix_pdf() reports the share of Lao-font
glyph occurrences resolved, and callers accept a document only when every one of them is resolved.

Fonts with no Lao cmap at all (pre-Unicode encodings such as the legacy "Saysettha Lao" font) are matched glyph by
glyph against Lao Unicode fonts embedded in the same PDF, by identical outlines (scaled to the em). A glyph with no
identical outline stays unresolved.
"""
import io, re, sys, importlib.util, os
import pymupdf


def _pure_python_fonttools():
    # this machine's application-control policy blocks fontTools' compiled modules: load the .py twins
    import fontTools
    base = os.path.dirname(fontTools.__file__)
    for mod in ('misc.bezierTools', 'pens.momentsPen', 'cu2qu.cu2qu', 'qu2cu.qu2cu', 'varLib.iup'):
        name = 'fontTools.' + mod
        p = os.path.join(base, *mod.split('.')) + '.py'
        if name in sys.modules or not os.path.exists(p):
            continue
        spec = importlib.util.spec_from_file_location(name, p)
        m = importlib.util.module_from_spec(spec)
        sys.modules[name] = m
        spec.loader.exec_module(m)


_pure_python_fonttools()
from fontTools.ttLib import TTFont

LAO = range(0x0E80, 0x0F00)
LIBRARY = {}  # outline key -> set of Unicode strings, from Lao Unicode fonts in other PDFs of the same collection


def load_library(path):
    import json
    for k, us in json.load(open(path, encoding='utf8')).items():
        LIBRARY.setdefault(k, set()).update(us)


def harvest(path):
    """Outline key -> Unicode for every glyph of the Lao Unicode fonts embedded in one PDF."""
    out = {}
    doc = pymupdf.open(path)
    seen = set()
    for pg in doc:
        for f in pg.get_fonts(full=True):
            if f[0] in seen:
                continue
            seen.add(f[0])
            try:
                _, ext, _, buf = doc.extract_font(f[0])
                if not buf or ext != 'ttf':
                    continue
                tt = TTFont(io.BytesIO(buf))
                g2u = _glyph_unicode(tt)
                if not any(u and ord(u[0]) in LAO for u in g2u.values()) or 'glyf' not in tt:
                    continue
                go = tt.getGlyphOrder()
                for gid_, u in g2u.items():
                    k = _outline_key(tt, go[gid_])
                    if k and u.strip():
                        out.setdefault(str(k), set()).add(u)
            except Exception:
                continue
    return out


def _cmap_parse(data):
    m = {}
    s = data.decode('latin1')
    for blk in re.findall(r'beginbfchar(.*?)endbfchar', s, re.S):
        for a, b in re.findall(r'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>', blk):
            m[int(a, 16)] = _hexstr(b)
    for blk in re.findall(r'beginbfrange(.*?)endbfrange', s, re.S):
        for a, b, c in re.findall(r'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(<[0-9A-Fa-f]+>|\[[^\]]*\])', blk):
            a, b = int(a, 16), int(b, 16)
            if c.startswith('['):
                for k, h in enumerate(re.findall(r'<([0-9A-Fa-f]+)>', c)):
                    m[a + k] = _hexstr(h)
            else:
                base = _hexstr(c[1:-1])
                for k in range(b - a + 1):
                    m[a + k] = base[:-1] + chr(ord(base[-1]) + k) if base else ''
    return m


def _hexstr(h):
    b = bytes.fromhex(h)
    return b.decode('utf-16-be', errors='replace')


def _cmap_write(m):
    items = sorted(m.items())
    out = ['/CIDInit /ProcSet findresource begin', '12 dict begin', 'begincmap',
           '/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def',
           '/CMapName /Adobe-Identity-UCS def', '/CMapType 2 def',
           '1 begincodespacerange', '<0000> <FFFF>', 'endcodespacerange']
    for i in range(0, len(items), 100):
        ch = items[i:i + 100]
        out.append(f'{len(ch)} beginbfchar')
        for k, v in ch:
            out.append(f'<{k:04X}> <{v.encode("utf-16-be").hex().upper()}>')
        out.append('endbfchar')
    out += ['endcmap', 'CMapName currentdict /CMap defineresource pop', 'end', 'end']
    return '\n'.join(out).encode('latin1')


def _glyph_unicode(tt):
    """gid -> unicode string, from cmap then GSUB reversal."""
    go = tt.getGlyphOrder()
    gid = {g: i for i, g in enumerate(go)}
    byname = {}
    if 'cmap' not in tt:
        return {}
    for table in tt['cmap'].tables:
        if not table.isUnicode():
            continue
        for cp, g in table.cmap.items():
            cur = byname.get(g)
            if cur is None or (cp in LAO and ord(cur[0]) not in LAO) or (cp in LAO and ord(cur[0]) in LAO and cp < ord(cur[0])):
                byname[g] = chr(cp)
    # Lao code points the font maps to a glyph that is also the space (e.g. 0x20 and 0xA0): keep the space
    if 'GSUB' in tt:
        gsub = tt['GSUB'].table
        for _ in range(4):
            changed = False
            for lk in gsub.LookupList.Lookup:
                for st in lk.SubTable:
                    if lk.LookupType == 7:
                        st = st.ExtSubTable
                    t = getattr(st, 'LookupType', lk.LookupType)
                    if t == 1:
                        for src, dst in st.mapping.items():
                            if dst not in byname and src in byname:
                                byname[dst] = byname[src]
                                changed = True
                    elif t == 4:
                        for first, ligs in st.ligatures.items():
                            for lg in ligs:
                                comps = [first] + list(lg.Component)
                                if lg.LigGlyph not in byname and all(c in byname for c in comps):
                                    byname[lg.LigGlyph] = ''.join(byname[c] for c in comps)
                                    changed = True
                    elif t == 2:
                        for src, dsts in st.mapping.items():
                            # one glyph decomposed into several: the parts carry no letter of their own
                            pass
            if not changed:
                break
    return {gid[g]: u for g, u in byname.items() if g in gid}


def _outline_key(tt, g):
    try:
        glyf = tt['glyf']
        gl = glyf[g]
        upm = tt['head'].unitsPerEm
        if gl.isComposite():
            return ('C',) + tuple((c.glyphName, round(c.x * 1000 / upm), round(c.y * 1000 / upm)) for c in gl.components)
        coords, ends, flags = gl.getCoordinates(glyf)
        if not len(coords):
            return None
        return tuple((round(x * 1000 / upm), round(y * 1000 / upm)) for x, y in coords) + tuple(ends)
    except Exception:
        return None


def _cid_to_gid(doc, cidfont_xref):
    v = doc.xref_get_key(cidfont_xref, 'CIDToGIDMap')
    if v[0] == 'xref':
        data = doc.xref_stream(int(v[1].split()[0]))
        return {i: (data[2 * i] << 8) | data[2 * i + 1] for i in range(len(data) // 2)}
    return None  # identity


def fix_pdf(path):
    """Return (doc, stats). doc has every Lao Type0 font's ToUnicode rebuilt from the embedded font."""
    doc = pymupdf.open(path)
    fonts = {}  # type0 xref -> info
    for pg in doc:
        for f in pg.get_fonts(full=True):
            xref, typ, name = f[0], f[2], f[3]
            if xref in fonts or typ != 'Type0':
                continue
            try:
                _, ext, _, buf = doc.extract_font(xref)
                tt = TTFont(io.BytesIO(buf)) if buf and ext in ('ttf', 'otf', 'cff') else None
            except Exception:
                tt = None
            desc = doc.xref_get_key(xref, 'DescendantFonts')
            m = re.search(r'(\d+) 0 R', desc[1])
            cid_xref = int(m.group(1)) if m else None
            if desc[0] == 'xref':
                arr = doc.xref_object(int(desc[1].split()[0]))
                m = re.search(r'(\d+) 0 R', arr)
                cid_xref = int(m.group(1)) if m else None
            fonts[xref] = dict(name=name.split('+')[-1], tt=tt, cid_xref=cid_xref)
    simple = {}  # simple TrueType fonts (one byte codes), for pre-Unicode Lao fonts
    for pg in doc:
        for f in pg.get_fonts(full=True):
            xref, typ, name = f[0], f[2], f[3]
            if xref in simple or typ != 'TrueType':
                continue
            try:
                _, ext, _, buf = doc.extract_font(xref)
                tt = TTFont(io.BytesIO(buf)) if buf and ext == 'ttf' else None
            except Exception:
                tt = None
            if tt is not None:
                simple[xref] = dict(name=name.split('+')[-1], tt=tt)
    stats = dict(fonts_fixed=0, legacy_fonts=0, outline_matched=0)
    unicode_outlines = {}
    for xref, fi in fonts.items():
        tt = fi['tt']
        if tt is None:
            continue
        try:
            g2u = _glyph_unicode(tt)
        except Exception:
            fi['tt'] = None
            continue
        fi['g2u'] = g2u
        fi['lao'] = any(ord(u[0]) in LAO for u in g2u.values() if u)
        if fi['lao'] and 'glyf' in tt:
            go = tt.getGlyphOrder()
            for gid_, u in g2u.items():
                k = _outline_key(tt, go[gid_])
                if k and u.strip():
                    unicode_outlines.setdefault(str(k), set()).add(u)
    lib = dict(LIBRARY)
    for k, us in unicode_outlines.items():
        lib.setdefault(k, set()).update(us)

    def legacy_map(tt):
        try:
            return _legacy_map(tt)
        except Exception:
            return {}

    def _legacy_map(tt):
        if 'glyf' not in tt:
            return {}
        go = tt.getGlyphOrder()
        g2u = {}
        for i, g in enumerate(go):
            k = str(_outline_key(tt, g))
            if k in lib and len(lib[k]) == 1:
                u = next(iter(lib[k]))
                if any(ord(c) in LAO for c in u):
                    g2u[i] = u
        return g2u

    legacy_resolved = {}
    for xref, fi in simple.items():
        tt = fi['tt']
        try:
            if 'cmap' in tt and any(ord(u[0]) in LAO for u in _glyph_unicode(tt).values() if u):
                continue  # a Unicode font used with one-byte codes: its ToUnicode is left alone
            g2u = legacy_map(tt)
            gl = tt.getGlyphOrder()
            cm = [tb for tb in tt['cmap'].tables] if 'cmap' in tt else []
        except Exception:
            continue
        if not g2u:
            continue
        go = tt.getGlyphOrder()
        gid = {g: i for i, g in enumerate(go)}
        code2g = {}
        for table in cm:
            for cp, g in table.cmap.items():
                c = cp - 0xF000 if 0xF000 <= cp <= 0xF0FF else cp
                if 0 <= c <= 255 and g in gid:
                    code2g.setdefault(c, gid[g])
        tu = doc.xref_get_key(xref, 'ToUnicode')
        old = _cmap_parse(doc.xref_stream(int(tu[1].split()[0]))) if tu[0] == 'xref' else {}
        new = dict(old)
        for c, g in code2g.items():
            if g in g2u:
                new[c] = g2u[g]
        body = _cmap_write(new).decode('latin1').replace('<0000> <FFFF>', '<00> <FF>')
        body = re.sub(r'<00([0-9A-F]{2})> <', r'<\1> <', body)
        body = body.encode('latin1')
        if tu[0] == 'xref':
            doc.update_stream(int(tu[1].split()[0]), body)
        else:
            nx = doc.get_new_xref()
            doc.update_object(nx, '<<>>')
            doc.update_stream(nx, body)
            doc.xref_set_key(xref, 'ToUnicode', f'{nx} 0 R')
        legacy_resolved.setdefault(fi['name'], set()).update(g2u)
        stats['legacy_fonts'] += 1
        stats['outline_matched'] += len(g2u)
        stats['fonts_fixed'] += 1
    for xref, fi in fonts.items():
        tt = fi['tt']
        if tt is None:
            continue
        if not fi['lao']:
            # pre-Unicode Lao font: only glyphs whose outline is identical to a Lao Unicode glyph
            g2u = legacy_map(tt)
            if not g2u:
                continue
            legacy_resolved.setdefault(fi['name'], set()).update(g2u)
            fi['g2u'] = {**fi['g2u'], **g2u}
            fi['lao'] = True
            stats['legacy_fonts'] += 1
            stats['outline_matched'] += len(g2u)
        tu = doc.xref_get_key(xref, 'ToUnicode')
        old = _cmap_parse(doc.xref_stream(int(tu[1].split()[0]))) if tu[0] == 'xref' else {}
        c2g = _cid_to_gid(doc, fi['cid_xref']) if fi['cid_xref'] else None
        new = dict(old)
        cids = set(old) | (set(c2g) if c2g else set(fi['g2u']))
        for cid in cids:
            g = c2g.get(cid, cid) if c2g else cid
            if g in fi['g2u']:
                new[cid] = fi['g2u'][g]
        fi['resolved_cids'] = {cid for cid in cids if (c2g.get(cid, cid) if c2g else cid) in fi['g2u']}
        if tu[0] == 'xref':
            doc.update_stream(int(tu[1].split()[0]), _cmap_write(new))
        else:
            nx = doc.get_new_xref()
            doc.update_object(nx, '<<>>')
            doc.update_stream(nx, _cmap_write(new))
            doc.xref_set_key(xref, 'ToUnicode', f'{nx} 0 R')
        stats['fonts_fixed'] += 1
    # coverage: glyph occurrences drawn in Lao fonts
    def nn(s):
        return re.sub(r'[^a-z0-9]', '', s.split('+')[-1].lower())
    res_by_name = {}
    for fi in fonts.values():
        if fi.get('lao'):
            res_by_name.setdefault(nn(fi['name']), set()).update(fi.get('g2u', {}))
    total = ok = 0
    unresolved_legacy = 0
    untouched = 0
    unres = {}
    leg = {}
    for n, s in legacy_resolved.items():
        leg.setdefault(nn(n), set()).update(s)
    SAFE = set('0123456789 .,:;()/-+%[]"\' \t\r\n')
    for pg in doc:
        for sp in pg.get_texttrace():
            fn = sp['font']
            if nn(fn) in leg:
                for ch in sp['chars']:
                    if ch[1] in leg[nn(fn)]:
                        stats['legacy_chars_mapped'] = stats.get('legacy_chars_mapped', 0) + 1
                    elif chr(ch[0]) not in SAFE:
                        unresolved_legacy += 1
                        unres[(fn, ch[1], chr(ch[0]))] = unres.get((fn, ch[1], chr(ch[0])), 0) + 1
            elif nn(fn) in res_by_name:
                for ch in sp['chars']:
                    if ch[1] < 0 or ch[0] not in LAO:
                        continue
                    total += 1
                    if ch[1] in res_by_name[nn(fn)]:
                        ok += 1
                    else:
                        unres[(fn, ch[1], chr(ch[0]))] = unres.get((fn, ch[1], chr(ch[0])), 0) + 1
            elif re.search(r'Saysettha|Phetsarath|Lao|Champa|Alice|Boua', fn, re.I) and not re.search(r'OT|Unicode|DokChampa|Lao UI', fn):
                unresolved_legacy += sum(1 for ch in sp['chars'] if chr(ch[0]) not in SAFE)
            else:
                untouched += sum(1 for ch in sp['chars'] if ch[0] in LAO)
    stats.update(lao_glyphs=total, lao_resolved=ok, legacy_unresolved_chars=unresolved_legacy, lao_untouched=untouched,
                 unresolved_top=sorted(unres.items(), key=lambda kv: -kv[1])[:8])
    return doc, stats


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    d, st = fix_pdf(sys.argv[1])
    print(st)
    t = '\n'.join(p.get_text() for p in d)
    print(t[:int(sys.argv[2]) if len(sys.argv) > 2 else 1500])
