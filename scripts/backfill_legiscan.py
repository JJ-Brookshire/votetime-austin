#!/usr/bin/env python3
"""Backfill Texas bills from LegiScan (free key, 10k queries/mo). Needs env LEGISCAN_KEY. Skips cleanly without it.
Pulls getMasterList per session (1 query), writes data/bills/backfill-<session>.json. Filed date = first history date (needs getBill, 1 query/bill -> use --details, capped)."""
import os,sys,json,urllib.request,urllib.parse
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K=os.environ.get("LEGISCAN_KEY")
if not K: print("LEGISCAN_KEY not set; skipping backfill"); sys.exit(0)
def api(**q):
    q["key"]=K; return json.load(urllib.request.urlopen("https://api.legiscan.com/?"+urllib.parse.urlencode(q),timeout=60))
sessions=[s for s in api(op="getSessionList",state="TX")["sessions"] if s["year_start"]>=2025]
cap=int(os.environ.get("MAX_DETAIL_QUERIES","1500"))
for s in sessions:
    ml=api(op="getMasterList",id=s["session_id"])["masterlist"]; out=[]; n=0
    for k,b in ml.items():
        if k=="session": continue
        filed=(b.get("status_date") or "")
        if n<cap:
            try: bb=api(op="getBill",id=b["bill_id"])["bill"]; filed=(bb["history"][0]["date"] if bb.get("history") else filed); n+=1
            except Exception: pass
        num=b["number"]; 
        out.append({"id":" ".join([num[:len(num.rstrip("0123456789"))],num[len(num.rstrip("0123456789")):]]),"chamber":"Senate" if num.startswith("S") else "House","caption":b.get("title",""),"author":"","filed":filed,"link":b.get("url",""),"session":s["session_name"],"status":b.get("last_action",""),"source":"legiscan"})
    json.dump(out,open(f"{ROOT}/data/bills/backfill-{s['session_id']}.json","w"),separators=(",",":")); print(s["session_name"],len(out))
