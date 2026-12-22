#!/usr/bin/env python3
"""Backfill/refresh bills filed in a Texas legislative session from the official TLO
"Filed House/Senate Bills" reports (https://capitol.texas.gov/Reports/General.aspx). No API key needed.
Filed date = date of the 'Filed' action. The report's Last Action is that date while a bill is still in 'Filed' status;
for bills that have moved on (or lack an author) we read the bill's History page. Known bills are cached in
data/filed/<date>.json so history pages are only fetched once.
Writes data/filed/YYYY-MM-DD.json (one file per filing day) + data/raw/<session>-<report>.html.gz.
Usage: backfill_tlo.py [SESSION ...]   (default 90R)"""
import os,re,sys,json,gzip,html,glob,time,urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import fetch_retry
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA={"User-Agent":"Mozilla/5.0 VoteTime-archive"}
def get(u,tries=2):
    # History pages: unchanged behavior (2 tries, 1 s apart, any error retried).
    return fetch_retry.fetch(u,UA,timeout=25,tries=tries,delays=(1,),retry_all=True).decode("utf-8","replace")
def get_report(u):
    # Filed-bill reports: retry transient failures (connection refused, timeouts, 5xx) with backoff.
    return fetch_retry.fetch(u,UA,timeout=25).decode("utf-8","replace")
T=lambda s:html.unescape(re.sub(r"<[^>]+>","",s)).replace("\xa0"," ").strip()
def iso(d): m,dd,y=d.split("/"); return f"{y}-{m}-{dd}"
def parse_report(h,sess):
    out=[]
    for row in re.findall(r'<div class="row">(.*?)\n        </div>',h,re.S):
        m=re.search(r'Bill=([A-Z]+\d+)">\s*([A-Z]+)\s*(\d+)',row)
        if not m: continue
        vals=[T(x) for x in re.findall(r'<div class="bill-search-result-data">(.*?)</div>',row,re.S)]
        vals=[v for v in vals if v]
        la=next((v for v in vals if re.match(r"\d\d/\d\d/\d{4} ",v)),"")
        i=vals.index(la) if la else len(vals)
        author=vals[i-1] if i>0 and not vals[i-1].rstrip(":").lower()=="author" else ""
        cap=vals[-1] if vals and vals[-1].rstrip(":").lower() not in ("caption",) and vals[-1]!=la else ""
        out.append({"id":f"{m[2]} {m[3]}","key":m[1],"author":author,"lastAction":la,"caption":cap})
    return out
def history(sess,key):
    h=get(f"https://capitol.texas.gov/BillLookup/History.aspx?LegSess={sess}&Bill={key}")
    g=lambda i:T((re.search(r'id="%s">(.*?)</span>'%i,h,re.S) or [0,""])[1])
    acts=re.findall(r'Action Chamber">(.*?)</td>\s*<td data-label="Action Description">(.*?)</td>.*?Action Date">(.*?)</td>',h,re.S)
    filed=[iso(T(d)) for c,desc,d in acts if T(desc).lower().startswith("filed") and re.match(r"\d\d/\d\d/\d{4}",T(d))]
    subj=[T(s) for s in (re.search(r'id="lblSubjects">(.*?)</span>',h,re.S) or [0,""])[1].split("<br/>") if T(s)]
    return {"author":g("lblAuthor"),"filed":min(filed) if filed else "","subjects":subj,"status":g("lblLastAction"),"caption":g("lblCaptionText")}
def main():
    sessions=sys.argv[1:] or ["90R"]
    known={}
    for p in glob.glob(ROOT+"/data/filed/*.json"):
        for b in json.load(open(p))["bills"]: known[(b["session"],b["id"])]=b
    os.makedirs(ROOT+"/data/raw",exist_ok=True)
    for sess in sessions:
        rows=[]
        for rep in ("housefiled","senatefiled"):
            h=get_report(f"https://capitol.texas.gov/Reports/Report.aspx?LegSess={sess}&ID={rep}")
            gzip.open(f"{ROOT}/data/raw/{sess}-{rep}.html.gz","wt",encoding="utf-8").write(h)
            r=parse_report(h,sess); print(sess,rep,len(r),"bills parsed",flush=True)
            for x in r: x["chamber"]="House" if rep=="housefiled" else "Senate"
            rows+=r
        need=[]
        for x in rows:
            k=known.get((sess,x["id"]))
            if k and k.get("filed") and "subjects" in k and (k.get("author") or not x["author"]): continue
            need.append(x)
        need=need[:int(os.environ.get("MAX_HIST","80"))]   # TLO throttles after ~100 history pages; subjects accrue run by run
        print("history pages to fetch (capped):",len(need),flush=True)
        budget=float(os.environ.get("HIST_BUDGET","420")); t0=time.time(); done=[0]
        need.sort(key=lambda x: x["lastAction"].endswith(" Filed"))   # bills that moved past Filed first
        def job(x):
            if time.time()-t0>budget: return
            try: x["hist"]=history(sess,x["key"]); done[0]+=1
            except Exception as e: print("FAIL history",x["key"],e,flush=True)
            if done[0]%100==0: print("history fetched",done[0],round(time.time()-t0),"s",flush=True)
        with ThreadPoolExecutor(3) as ex: list(ex.map(job,need))
        for x in rows:
            hs=x.get("hist") or {}; old=known.get((sess,x["id"]),{})
            filed=old.get("filed") or hs.get("filed") or (iso(x["lastAction"][:10]) if x["lastAction"].endswith(" Filed") else "")
            if not hs and not old: hs={}
            if not filed: print("no filed date",x["id"],file=sys.stderr); continue
            num=re.sub(r"\D","",x["id"]); pre=x["key"][:len(x["key"])-len(num)]
            text=f"https://capitol.texas.gov/tlodocs/{sess}/billtext/html/{pre}{int(num):05d}I.htm"
            known[(sess,x["id"])]={"id":x["id"],"chamber":x["chamber"],"caption":x["caption"] or hs.get("caption",""),"author":x["author"] or hs.get("author","") or old.get("author",""),
              "filed":filed,"session":sess,"status":(hs.get("status") or x["lastAction"]),**({"subjects":hs["subjects"]} if "subjects" in hs else ({"subjects":old["subjects"]} if "subjects" in old else {})),
              "link":f"https://capitol.texas.gov/BillLookup/History.aspx?LegSess={sess}&Bill={x['key']}","text":text,"source":"tlo-report"}
    byday={}
    for b in known.values(): byday.setdefault(b["filed"],[]).append(b)
    os.makedirs(ROOT+"/data/filed",exist_ok=True)
    for d,bs in byday.items():
        bs.sort(key=lambda b:(b["session"],b["chamber"],int(re.sub(r"\D","",b["id"]))))
        json.dump({"date":d,"count":len(bs),"bills":bs},open(f"{ROOT}/data/filed/{d}.json","w"),separators=(",",":"),ensure_ascii=False)
    print("days:",len(byday),"range",min(byday),max(byday),"bills",sum(map(len,byday.values())))
if __name__=="__main__": main()
