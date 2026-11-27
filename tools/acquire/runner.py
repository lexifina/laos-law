"""laos-law rotation runner (2026-11-27): waits for bol_fetch.py, commits the Bank of the Lao PDR texts and pushes every
<=20 minutes; at the end (BOL finished, or the deadline) regenerates tables and docs, makes one documentation commit,
pushes and exits. Deadline built in: 2026-11-27 13:40 local. <root>/STOP ends it.
usage: python spawn.py runner.py   (start detached; set Idle priority)"""
import os, sys, time, subprocess, json, glob, shutil, csv, datetime
ROOT = r'C:\Users\alany\Documents\laos-law-src'
REPO = r'C:\Users\alany\Documents\laos-law-2026'
T = os.path.join(ROOT, 'tools')
W = os.path.join(ROOT, 'docs_work')
DEADLINE = datetime.datetime(2026, 11, 27, 13, 40)
PY = [sys.executable, '-X', 'utf8']


def log(m):
    with open(os.path.join(ROOT, 'progress.log'), 'a', encoding='utf8') as f:
        f.write(time.strftime('%H:%M:%S ') + '[runner] ' + m + '\n')


def run(args, **kw):
    r = subprocess.run(args, capture_output=True, text=True, encoding='utf8', errors='replace', **kw)
    return r.stdout + r.stderr


def push():
    for a in range(4):
        out = run(['git', '-C', REPO, 'push', 'origin', 'main'])
        remote = run(['git', '-C', REPO, 'ls-remote', 'origin', 'main']).split()[:1]
        head = run(['git', '-C', REPO, 'rev-parse', 'HEAD']).strip()
        if remote and remote[0] == head:
            log(f'pushed {head[:8]}, {run(["git", "-C", REPO, "rev-list", "--count", "HEAD"]).strip()} commits'); return
        log('push retry: ' + out.strip()[-200:]); time.sleep(60)


def bol_round():
    run(PY + [os.path.join(T, 'bol_corpus.py'), ROOT, REPO], cwd=T)
    log('bol commit: ' + run(PY + [os.path.join(T, 'commit_acts.py'), ROOT, REPO, 'bol_corpus.json'], cwd=T).strip()[-80:])


def finalize():
    run(PY + [os.path.join(T, 'tables.py'), ROOT, REPO], cwd=T)
    rows = list(csv.DictReader(open(os.path.join(REPO, 'data', 'acts.csv'), encoding='utf8')))
    held = sum(1 for _ in open(os.path.join(REPO, 'data', 'held.csv'), encoding='utf8')) - 1
    top = lambda k: sum(1 for r in rows if r['path'].split('/')[0] == k)
    langs = lambda l: sum(1 for r in rows if l in r['languages'].split('+'))
    nfiles = len([l for l in run(['git', '-C', REPO, 'ls-tree', '-r', '--name-only', 'HEAD']).split('\n')
                  if l and l.split('/')[0] not in ('gazette-index', 'catalogue-gazette', 'catalogue', 'treaties', 'wipo-treaties',
                                                   'legal-system', 'data', 'tools', 'visualisations', 'vulnerabilities')
                  and '/' in l])
    years = sorted(r['date'][:4] for r in rows)
    pre = sum(1 for l in run(['git', '-C', REPO, 'log', '--format=%ad', '--date=short']).split('\n') if l == '1970-01-01')
    L = lambda f: len(json.load(open(os.path.join(ROOT, f), encoding='utf8'))) if os.path.exists(os.path.join(ROOT, f)) else 0
    S = dict(acts=len(rows), files=f'{nfiles:,}', y0=years[0], y1=years[-1], laws=top('laws'), decrees=top('decrees'),
             edicts=top('presidential-edicts'), decisions=top('decisions'), instructions=top('instructions'),
             orders=top('orders'), regulations=top('regulations'), resolutions=top('resolutions'), lo=langs('lo'),
             en=langs('en'), fr=langs('fr'), sec=sum(1 for r in rows if 'secondary' in r['text_source']),
             conv=sum(1 for r in rows if 'legacy-font' in r['text_source']), gz_entries='1,552', gz_days='1,054',
             held=held, pre1970=pre, fx_records=441, fx_acts=L('faolex_corpus.json'), bol_rows=464,
             bol_acts=L('bol_corpus.json'), simple_acts=L('simple_corpus.json'))
    arg = [f'{k}={v}' for k, v in S.items()]
    log('docs: ' + run(PY + [os.path.join(W, 'edit_readme.py'), W] + arg).strip() + ' '
        + run(PY + [os.path.join(W, 'edit_license_repro.py'), W] + arg).strip())
    files = {f: os.path.join(W, f) for f in ('README.md', 'LICENSE', 'REPRODUCE.md', 'STRUCTURE.md')}
    files['data/acts.csv'] = os.path.join(REPO, 'data', 'acts.csv')
    files['data/held.csv'] = os.path.join(REPO, 'data', 'held.csv')
    for f in ['faolex_fetch.py', 'faolex_corpus.py', 'faolex_overrides.py', 'faolex_promul_fix.py', 'faolex_dupscan.py',
              'faolex_dupscan2.py', 'ocr_quality.py', 'correct_paths.py', 'bol_list.py', 'bol_fetch.py', 'bol_corpus.py',
              'misc_fetch.py', 'fdd_fetch.py', 'customs_fetch.py', 'simple_corpus.py', 'lao_slug.py', 'gazette_catalogue.py',
              'commit_acts.py', 'tables.py', 'ws_corpus.py', 'doc_commit.py', 'gz_probe.py', 'spawn.py', 'runner.py']:
        files['tools/acquire/' + f] = os.path.join(T, f)
    for f in glob.glob(os.path.join(ROOT, 'raw', 'faolex', 'corrections*.json')) + [os.path.join(ROOT, 'raw', 'faolex', 'overrides.json')]:
        files['tools/acquire/faolex/' + os.path.basename(f)] = f
    msg = os.path.join(W, 'msg.txt')
    open(msg, 'w', encoding='utf8').write(
        f"README, LICENSE, REPRODUCE, STRUCTURE and tables: FAOLEX, Bank of the Lao PDR, Securities Commission and Gazette catalogue added\n\n"
        f"No law text changes. {S['acts']} acts with text; gazette-index/ catalogues {S['gz_entries']} Gazette acts. "
        f"The tools that added them are in tools/acquire/.\n\nIn-force: {datetime.date.today()}\nKind: documentation\n")
    log('doc commit: ' + run(PY + [os.path.join(T, 'doc_commit.py'), REPO, msg] + [f'{k}={v}' for k, v in files.items()]).strip())


def main():
    last = 0
    while True:
        if os.path.exists(os.path.join(ROOT, 'STOP')):
            log('STOP'); break
        done = '[bol] FINISHED' in open(os.path.join(ROOT, 'progress.log'), encoding='utf8').read()
        late = datetime.datetime.now() >= DEADLINE
        if done or late or time.time() - last > 20 * 60:
            bol_round(); push(); last = time.time()
        if done or late:
            break
        time.sleep(60)
    try:  # the fetcher this lane started, if still running at the deadline
        pid = int(open(os.path.join(T, 'bol_fetch.py.pid')).read())
        subprocess.run(['taskkill', '/PID', str(pid), '/F'], capture_output=True)
    except Exception:
        pass
    finalize(); push()
    log('runner finished')


main()
