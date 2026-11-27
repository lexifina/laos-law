"""Start a tool detached (no console window, below-normal priority). usage: python spawn.py <script.py> [args...]
Writes <script>.out and <script>.pid next to the script. Set SPAWN_TRACE=<seconds> to dump stacks periodically."""
import subprocess, sys, os
here = os.path.dirname(os.path.abspath(__file__))
script = os.path.join(here, sys.argv[1])
cmd = [sys.executable, '-X', 'utf8']
if os.environ.get('SPAWN_TRACE'):
    cmd += ['-c', 'import faulthandler,sys,runpy;faulthandler.dump_traceback_later(%s,repeat=True);'
                  'sys.argv=sys.argv[1:];runpy.run_path(sys.argv[0],run_name="__main__")' % os.environ['SPAWN_TRACE'], script]
else:
    cmd += [script]
cmd += sys.argv[2:]
p = subprocess.Popen(cmd, cwd=here, creationflags=0x08000000 | 0x00000008 | 0x4000,
                     stdout=open(script + '.out', 'a'), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, close_fds=True)
open(script + '.pid', 'w').write(str(p.pid))
print(p.pid)
