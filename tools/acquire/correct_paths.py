"""Append Kind: correction commits to <repo>'s main that move (or remove, when the target already holds the same
language) act folders filed under the wrong path. Each correction is dated like the commit that added the folder.
usage: python correct_paths.py <repo> <plan.json>     plan: [{"src": path, "dst": path or null, "why": text}]"""
import json, subprocess, sys
REPO, PLAN = sys.argv[1], sys.argv[2]
plan = json.load(open(PLAN, encoding='utf8'))


def git(*a):
    return subprocess.run(['git', '-C', REPO, '-c', 'core.quotepath=off'] + list(a), capture_output=True, text=True,
                          encoding='utf8').stdout


p = subprocess.Popen(['git', '-C', REPO, 'fast-import', '--quiet', '--done'], stdin=subprocess.PIPE)
w = p.stdin
first = True
for c in plan:
    src, dst = c['src'], c.get('dst')
    tree = [l.split('\t') for l in git('ls-tree', '-r', 'HEAD', '--', src + '/').splitlines() if l]
    if c.get('lao_only'):  # only the Lao text: the files at the act folder's top level, not en/ or fr/
        tree = [t for t in tree if '/' not in t[1][len(src) + 1:]]
    if not tree:
        print('nothing at', src); continue
    added = git('log', '-1', '--format=%at %ai', '--diff-filter=A', 'HEAD', '--', tree[0][1]).split()
    ts, tz = added[0], added[3]
    if dst:
        what = f'moved to {dst}'
    elif c.get('what'):
        what = c['what']
    else:
        what = 'removed (the same text is already on record)'
    msg = (f"{src}: {what}\n\n{c['why']}\n\nKind: correction\n" + (f"Moved-to: {dst}\n" if dst else '')).encode('utf8')
    w.write(b'commit refs/heads/main\n')
    w.write(f'author Lexifina <laos-law@lexifina.com> {ts} {tz}\n'.encode())
    w.write(f'committer Lexifina <laos-law@lexifina.com> {ts} {tz}\n'.encode())
    w.write(b'data %d\n' % len(msg) + msg + b'\n')
    if first:
        w.write(b'from refs/heads/main^0\n'); first = False
    for meta, path in tree:
        mode, typ, sha = meta.split()
        if dst:
            w.write(f'M {mode} {sha} {dst + path[len(src):]}\n'.encode('utf8'))
        w.write(f'D {path}\n'.encode('utf8'))
    print(src, '->', dst, len(tree), 'files')
w.write(b'done\n'); w.close()
print('fast-import rc', p.wait())
