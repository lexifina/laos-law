import requests,json,time,sys
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
allm=[];p=1
while True:
    for a in range(6):
        try:
            r=requests.get(f"https://na.gov.la/wp-json/wp/v2/media?mime_type=application/pdf&per_page=50&page={p}&_fields=id,date,source_url,title,post,media_details",headers=UA,timeout=120)
            break
        except Exception as e: print(p,e,flush=True); time.sleep(10*(a+1))
    if r.status_code!=200: print('stop',p,r.status_code); break
    j=r.json()
    if not j: break
    allm+=[dict(id=m['id'],date=m['date'],url=m['source_url'],title=m['title']['rendered'],post=m.get('post'),size=(m.get('media_details') or {}).get('filesize')) for m in j]
    print(p,len(allm),flush=True); p+=1
    if p>int(r.headers.get('X-WP-TotalPages','99')): break
json.dump(allm,open(sys.argv[1],'w',encoding='utf8'),ensure_ascii=False,indent=0)
