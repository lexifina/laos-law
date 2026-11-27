"""Append one documentation commit to <repo>'s main (git fast-import), dated now, replacing the given files.
usage: python doc_commit.py <repo> <message-file> <repo-path>=<local-file> ..."""
import subprocess, sys, time
REPO, MSG = sys.argv[1], sys.argv[2]
msg = open(MSG, encoding='utf8').read().encode('utf8')
t = int(time.time())
p = subprocess.Popen(['git', '-C', REPO, 'fast-import', '--quiet', '--done'], stdin=subprocess.PIPE)
w = p.stdin
w.write(b'commit refs/heads/main\n')
w.write(f'author Lexifina <laos-law@lexifina.com> {t} +0000\n'.encode())
w.write(f'committer Lexifina <laos-law@lexifina.com> {t} +0000\n'.encode())
w.write(b'data %d\n' % len(msg) + msg + b'\n')
w.write(b'from refs/heads/main^0\n')
for arg in sys.argv[3:]:
    path, local = arg.split('=', 1)
    data = open(local, 'rb').read()
    w.write(f'M 100644 inline {path}\n'.encode('utf8'))
    w.write(b'data %d\n' % len(data) + data + b'\n')
w.write(b'done\n'); w.close()
print('fast-import rc', p.wait())
