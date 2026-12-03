#!/usr/bin/env python3
"""Build index.json (search index) + days.json (date -> count) from data/filed/*.json (official TLO reports),
data/bills/YYYY-MM-DD.json (daily RSS snapshots) and optional data/bills/backfill-*.json (LegiScan)."""
import os,re,json,glob
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bills={}
def add(b):
    k=(b["session"],b["id"]); old=bills.get(k)
    if not old: bills[k]=dict(b); return
    base,other=(old,b) if old.get("source")=="tlo-report" or (b["filed"]>old["filed"] and old.get("source")!="legiscan") else (b,old)
    if b.get("source")=="tlo-report": base,other=b,old
    m=dict(base)
    for f,v in other.items():
        if not m.get(f): m[f]=v
    if other["filed"] and other["filed"]<m["filed"] and other.get("source")!="legiscan": m["filed"]=other["filed"]
    bills[k]=m
for p in sorted(glob.glob(ROOT+"/data/bills/20??-??-??.json")):
    d=json.load(open(p))
    for feed,chamber in (("todaysfiledhouse","House"),("todaysfiledsenate","Senate")):
        for it in d["feeds"].get(feed,{}).get("items",[]):
            m=re.match(r"([A-Z]+)\s*(\d+)",it["title"])
            if not m: continue
            s=re.search(r"/tlodocs/(\w+)/",it["link"])
            add({"id":f"{m[1]} {m[2]}","chamber":chamber,"caption":it["description"],"author":it["creator"],"filed":d["date"],"link":it["link"],"session":s[1] if s else "90R","status":re.sub(r"^[A-Z]+\s*\d+\s*","",it["title"]),"source":"rss"})
for p in sorted(glob.glob(ROOT+"/data/filed/20??-??-??.json")):
    for b in json.load(open(p))["bills"]: add(b)
for p in sorted(glob.glob(ROOT+"/data/bills/backfill-*.json")):
    for b in json.load(open(p)): add(b)
out=sorted(bills.values(),key=lambda b:(b["filed"],b["session"],int(re.sub(r"\D","",b["id"]) or 0)),reverse=True)
for b in out:
    if isinstance(b.get("subjects"),list): b["subjects"]="; ".join(b["subjects"])
json.dump({"count":len(out),"bills":out},open(ROOT+"/index.json","w"),separators=(",",":"),ensure_ascii=False)
days={}
for b in out: days[b["filed"]]=days.get(b["filed"],0)+1
json.dump({"days":dict(sorted(days.items(),reverse=True))},open(ROOT+"/days.json","w"),separators=(",",":"))
print("index.json",len(out),"bills;",len(days),"days")
