#!/usr/bin/env python3
"""Fetch the TLO RSS feeds, save raw XML + parsed JSON under data/bills/YYYY-MM-DD/, then rebuild index.json.
Stdlib only. Date is America/Chicago. Usage: snapshot.py [--from-dir DIR] (seed from pre-fetched xml files named <feed>.xml)"""
import sys, os, re, json, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime
from zoneinfo import ZoneInfo
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import fetch_retry
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEEDS=["todaysfiledhouse","todaysfiledsenate","todaysbilltext","todaysbillanalyses","todaysfiscalnotes","todaysbillspassed","upcomingmeetingshouse","upcomingmeetingssenate","upcomingcalendarshouse","upcomingcalendarssenate"]
URL="https://capitol.texas.gov/MyTLO/RSS/RSS.aspx?Type="
DC="{http://purl.org/dc/elements/1.1/}"
def parse(xml):
    ch=ET.fromstring(xml).find("channel"); items=[]
    for it in ch.findall("item"):
        g=lambda t:(it.findtext(t) or "").strip()
        items.append({"title":re.sub(r"\s+"," ",g("title")),"link":g("link"),"pubDate":g("pubDate"),"description":g("description"),"creator":(it.findtext(DC+"creator") or "").strip()})
    return {"channelDescription":(ch.findtext("description") or "").strip(),"items":items}
def main():
    day=datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d")
    seed=sys.argv[sys.argv.index("--from-dir")+1] if "--from-dir" in sys.argv else None
    d=os.path.join(ROOT,"data","bills",day); os.makedirs(d,exist_ok=True)
    out={"date":day,"fetchedAt":datetime.now(ZoneInfo("America/Chicago")).isoformat(timespec="seconds"),"feeds":{}}
    for f in FEEDS:
        try:
            if seed:
                p=os.path.join(seed,f+".xml")
                if not os.path.exists(p): continue
                raw=open(p,"rb").read()
            else:
                raw=fetch_retry.fetch(URL+f,{"User-Agent":"Mozilla/5.0 VoteTime-archive"},timeout=60,label=f)
            open(os.path.join(d,f+".xml"),"wb").write(raw)   # raw saved BEFORE parsing
            out["feeds"][f]=parse(raw); print(f,len(out["feeds"][f]["items"]))
        except Exception as e: print("FAIL",f,e,file=sys.stderr)
    json.dump(out,open(os.path.join(ROOT,"data","bills",day+".json"),"w"),indent=1)
    import subprocess; subprocess.check_call([sys.executable,os.path.join(ROOT,"scripts","build_index.py")])
if __name__=="__main__": main()
