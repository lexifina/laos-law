"""Record path corrections made with correct_paths.py as FAOLEX overrides (record URL -> act path, or null for a
duplicate), so faolex_corpus.py files the records where the corrections put them. usage: faolex_overrides.py <root> <plan.json>"""
import json, os, sys
ROOT, PLAN = sys.argv[1], sys.argv[2]
fx = json.load(open(os.path.join(ROOT, 'faolex_corpus.json'), encoding='utf8'))
ov_p = os.path.join(ROOT, 'raw', 'faolex', 'overrides.json')
ov = json.load(open(ov_p, encoding='utf8')) if os.path.exists(ov_p) else {}
for c in json.load(open(PLAN, encoding='utf8')):
    a = next((a for a in fx if a['path'] == c['src']), None)
    if a:
        ov[a['page']] = c.get('dst')
        print(a['page'], '->', c.get('dst'))
json.dump(ov, open(ov_p, 'w', encoding='utf8'), indent=1)
