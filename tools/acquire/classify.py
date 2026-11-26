import pymupdf,os,sys,json,re
def classify(path):
    try: d=pymupdf.open(path)
    except Exception as e: return dict(kind='bad',err=str(e))
    t=''.join(p.get_text() for p in d)
    fonts=sorted(set(x[3] for p in d for x in p.get_fonts()))
    lao=len(re.findall(r'[຀-໿]',t)); lat=len(re.findall(r'[A-Za-z]',t)); hi=len(re.findall(r'[ -ÿ]',t))
    if len(t.strip())<200*max(1,d.page_count)//4 and len(t.strip())<500: k='scan'
    elif lao>lat*0.5: k='lao-unicode'
    elif hi>lat*0.3: k='lao-legacy'
    else: k='latin'
    return dict(kind=k,pages=d.page_count,chars=len(t),fonts=fonts[:8])
if __name__=='__main__':
    from collections import Counter
    c=Counter(); res={}
    for root,_,fs in os.walk(sys.argv[1]):
        for f in fs:
            if f.lower().endswith('.pdf'):
                p=os.path.join(root,f); r=classify(p); res[p]=r; c[r['kind']]+=1
    print(c)
    json.dump(res,open(sys.argv[2],'w',encoding='utf8'),ensure_ascii=False,indent=0)
