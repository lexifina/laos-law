import requests,re,html,json,time,sys,os
from concurrent.futures import ThreadPoolExecutor
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
OUT=sys.argv[1]
def get(p):
    fn=os.path.join(OUT,f'p{p:04d}.html')
    if os.path.exists(fn): return
    for a in range(5):
        try:
            r=requests.get(f"https://laoofficialgazette.gov.la/index.php?r=site/index&Document_page={p}",headers=UA,timeout=60)
            if r.status_code==200:
                open(fn,'w',encoding='utf8').write(r.text); return
            print(p,r.status_code,flush=True)
        except Exception as e: print(p,e,flush=True)
        time.sleep(5*(a+1))
with ThreadPoolExecutor(3) as ex: list(ex.map(get,range(1,int(sys.argv[2])+1)))
