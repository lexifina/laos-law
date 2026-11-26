"""Gazette PDFs. usage: gz_fetch.py <root> <mode: en|lo-core|lo-all>"""
import requests,json,os,sys,time,threading,urllib.parse,re
from concurrent.futures import ThreadPoolExecutor
ROOT,MODE=sys.argv[1],sys.argv[2]; B="https://laoofficialgazette.gov.la"
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
LOG=open(os.path.join(ROOT,'progress.log'),'a',encoding='utf8'); L=threading.Lock()
def log(*a):
    with L: LOG.write(time.strftime('%H:%M:%S ')+'[gz-'+MODE+'] '+' '.join(map(str,a))+'\n'); LOG.flush()
idx=json.load(open(os.path.join(ROOT,'raw/gazette_index.json'),encoding='utf8'))
seen={}; 
for o in idx: seen.setdefault(o['id'],o)
jobs=[]
CORE={'ລັດຖະທໍາມະນູນ','ປະມວນກົດໝາຍ ແພ່ງ','ປະມວນກົດໝາຍ ອາຍາ'}
for o in seen.values():
    if MODE=='en': jobs+= [(o['id'],'en',u) for u in o['pdf_en']]
    if MODE=='lo-core' and o['type'] in CORE: jobs+= [(o['id'],'lo',u) for u in o['pdf_lo']]
    if MODE=='lo-all' and o['type'] not in ('ຄໍາສັ່ງ',): jobs+= [(o['id'],'lo',u) for u in o['pdf_lo']]
S=requests.Session(); S.headers.update(UA)
def one(j):
    i,lang,u=j
    name=u.rsplit('/',1)[-1]
    out=os.path.join(ROOT,'raw/gz_files',str(i),lang+'__'+re.sub(r'[\/:*?"<>|]','_',name))
    if os.path.exists(out): return
    os.makedirs(os.path.dirname(out),exist_ok=True)
    url=B+urllib.parse.quote(urllib.parse.unquote(u))
    for a in range(5):
        try:
            r=S.get(url,timeout=300)
            if r.status_code in (429,500,502,503,504): log('HTTP',r.status_code,url); time.sleep(30*(a+1)); continue
            if r.status_code!=200: log('fail',r.status_code,i,u); return
            open(out+'.part','wb').write(r.content); os.replace(out+'.part',out); return
        except Exception as e: log('ERR',i,e); time.sleep(10*(a+1))
log('jobs',len(jobs))
with ThreadPoolExecutor(3) as ex: list(ex.map(one,jobs))
log('FINISHED')
