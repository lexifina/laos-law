import subprocess,sys,os
CREATE_NO_WINDOW=0x08000000; DETACHED=0x00000008
args=sys.argv[1:]
p=subprocess.Popen([sys.executable]+args,creationflags=CREATE_NO_WINDOW|DETACHED,stdout=open(args[0]+'.out','a'),stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True)
print(p.pid)
