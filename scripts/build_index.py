#!/usr/bin/env python3
"""Concatenate data/bills/*.json (filed-bill feeds) into index.json. Backfill files (source=legiscan) use data/bills/backfill-*.json."""
import os,re,json,glob
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bills={}
def add(b):
    k=(b["session"],b["id"]); old=bills.get(k)
    if not old or b["filed"]<old["filed"] : bills[k]=b
for p in sorted(glob.glob(ROOT+"/data/bills/20??-??-??.json")):
    d=json.load(open(p))
    for feed,chamber in (("todaysfiledhouse","House"),("todaysfiledsenate","Senate")):
        for it in d["feeds"].get(feed,{}).get("items",[]):
            m=re.match(r"([A-Z]+)\s*(\d+)",it["title"]); 
            if not m: continue
            s=re.search(r"/tlodocs/(\w+)/",it["link"])
            add({"id":f"{m[1]} {m[2]}","chamber":chamber,"caption":it["description"],"author":it["creator"],"filed":d["date"],"link":it["link"],"session":s[1] if s else "","status":re.sub(r"^[A-Z]+\s*\d+\s*","",it["title"]),"source":"rss"})
for p in sorted(glob.glob(ROOT+"/data/bills/backfill-*.json")):
    for b in json.load(open(p)): add(b)
out=sorted(bills.values(),key=lambda b:(b["filed"],b["session"],b["id"]),reverse=True)
json.dump({"count":len(out),"bills":out},open(ROOT+"/index.json","w"),separators=(",",":"))
print("index.json",len(out),"bills")
