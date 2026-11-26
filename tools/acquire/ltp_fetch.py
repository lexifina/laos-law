"""Lao Trade Portal: list -> display pages -> PDFs. Resumable. Usage: python ltp_fetch.py <root>"""
import requests,re,html,json,os,sys,time,threading,urllib.parse
from concurrent.futures import ThreadPoolExecutor
ROOT=sys.argv[1]; RAW=os.path.join(ROOT,'raw'); B="https://www.laotradeportal.gov.la"
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
LOG=open(os.path.join(ROOT,'progress.log'),'a',encoding='utf8'); L=threading.Lock()
def log(*a):
    with L: LOG.write(time.strftime('%H:%M:%S ')+' '.join(map(str,a))+'\n'); LOG.flush()
S=requests.Session(); S.headers.update(UA)
backoff=[0]
def get(u,binary=False):
    for a in range(6):
        if backoff[0]>time.time(): time.sleep(backoff[0]-time.time())
        try:
            r=S.get(u,timeout=180)
            if r.status_code in (429,500,502,503,504):
                log('HTTP',r.status_code,u); backoff[0]=time.time()+30*(a+1); continue
            return r
        except Exception as e:
            log('ERR',u,e); time.sleep(10*(a+1))
    return None
SKIP={'ແຈ້ງການ','ນະໂຍບາຍ'}
def parse_list(fn):
    s=open(fn,encoding='utf8').read(); out=[]
    for r in re.findall(r'<tr[^>]*>(.*?)</tr>',s,re.S):
        m=re.search(r'/site/display/(\d+)',r)
        cells=[re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',c))).strip() for c in re.findall(r'<td[^>]*>(.*?)</td>',r,re.S)]
        if m and len(cells)>=7: out.append(dict(id=int(m.group(1)),title=cells[1],type=cells[2],agency=cells[3],issuer=cells[4],date=cells[5],created=cells[6]))
    return out
def main():
    en_fn=os.path.join(RAW,'ltp_list_en.html')
    if not os.path.exists(en_fn):
        r=get(B+'/en-gb/legal-document/index'); open(en_fn,'w',encoding='utf8').write(r.text)
    lo=parse_list(os.path.join(RAW,'ltp_list_lo.html')); en={d['id']:d for d in parse_list(en_fn)}
    for d in lo:
        e=en.get(d['id']); d['title_en']=e['title'] if e else None; d['type_en']=e['type'] if e else None
    keep=[d for d in lo if d['type'] not in SKIP]
    json.dump(lo,open(os.path.join(RAW,'ltp_list.json'),'w',encoding='utf8'),ensure_ascii=False,indent=1)
    log('list',len(lo),'keep',len(keep))
    os.makedirs(os.path.join(RAW,'ltp_display'),exist_ok=True); os.makedirs(os.path.join(RAW,'ltp_files'),exist_ok=True)
    done=[0]
    def one(d):
        fn=os.path.join(RAW,'ltp_display',f"{d['id']}.html")
        if not os.path.exists(fn):
            r=get(f"{B}/lo-la/site/display/{d['id']}")
            if r is None or r.status_code!=200: log('display fail',d['id'],r and r.status_code); return
            open(fn,'w',encoding='utf8').write(r.text)
        s=open(fn,encoding='utf8').read()
        files=sorted(set(re.findall(r'href="(/upload/files/[^"]+)"',s)))
        d['files']=files
        for f in files:
            name=html.unescape(f.split('/upload/files/',1)[1])
            out=os.path.join(RAW,'ltp_files',str(d['id']),re.sub(r'[\/:*?"<>|]','_',name))
            if os.path.exists(out): continue
            os.makedirs(os.path.dirname(out),exist_ok=True)
            r=get(B+'/upload/files/'+urllib.parse.quote(name))
            if r is None or r.status_code!=200: log('file fail',d['id'],name,r and r.status_code); continue
            open(out+'.part','wb').write(r.content); os.replace(out+'.part',out)
        done[0]+=1
        if done[0]%25==0: log('done',done[0],'/',len(keep))
    with ThreadPoolExecutor(4) as ex: list(ex.map(one,keep))
    json.dump(keep,open(os.path.join(RAW,'ltp_keep.json'),'w',encoding='utf8'),ensure_ascii=False,indent=1)
    log('FINISHED',done[0])
main()
