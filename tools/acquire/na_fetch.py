import requests,json,os,sys,time,threading,urllib.parse,re
from concurrent.futures import ThreadPoolExecutor
ROOT=sys.argv[1]
LOG=open(os.path.join(ROOT,'progress.log'),'a',encoding='utf8'); L=threading.Lock()
def log(*a):
    with L: LOG.write(time.strftime('%H:%M:%S ')+'[na] '+' '.join(map(str,a))+'\n'); LOG.flush()
m=json.load(open(os.path.join(ROOT,'raw/na_media.json'),encoding='utf8'))
jobs=[x for x in m if 'ກົດໝາຍ' in urllib.parse.unquote(x['url']) or 'ກົດໝາຍ' in x['title'] or 'ລັດຖະທຳມະນູນ' in x['title'] or 'onstitution' in x['title'] or 'Law' in x['title'] or 'ປະມວນ' in x['title'] or 'Code' in x['title']]
S=requests.Session(); S.headers['User-Agent']="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
def one(x):
    out=os.path.join(ROOT,'raw/na_files',f"{x['id']}.pdf")
    if os.path.exists(out): return
    os.makedirs(os.path.dirname(out),exist_ok=True)
    u=urllib.parse.quote(urllib.parse.unquote(x['url']),safe=':/')
    for a in range(5):
        try:
            r=S.get(u,timeout=300)
            if r.status_code in (429,500,502,503,504): log('HTTP',r.status_code,x['id']); time.sleep(30*(a+1)); continue
            if r.status_code!=200: log('fail',r.status_code,x['id']); return
            open(out+'.part','wb').write(r.content); os.replace(out+'.part',out); return
        except Exception as e: log('ERR',x['id'],e); time.sleep(15*(a+1))
log('jobs',len(jobs))
with ThreadPoolExecutor(3) as ex: list(ex.map(one,jobs))
log('FINISHED')
