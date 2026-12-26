#!/usr/bin/env python3
"""Build index.json (search index) + days.json (date -> count) from data/filed/*.json (official TLO reports),
data/bills/YYYY-MM-DD.json (daily RSS snapshots) and optional data/bills/backfill-*.json (LegiScan).
Enriches each bill with parsed authors[], primary author party (R/D/null, matched strictly by chamber + TLO author string
against data/members_90r.json), and top-level generated_at ISO-8601 UTC timestamp."""
import os, re, json, glob, unicodedata
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _norm(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().strip().lower()


def load_roster():
    path = os.path.join(ROOT, "data", "members_90r.json")
    if not os.path.exists(path):
        return {"House": {}, "Senate": {}}, {"House": {}, "Senate": {}}
    raw = json.load(open(path, encoding="utf-8"))
    exact = {ch: raw.get(ch, {}) for ch in ("House", "Senate")}
    # Accent-folded fallback index, strictly within the same chamber and only when unambiguous
    folded = {"House": {}, "Senate": {}}
    for ch in ("House", "Senate"):
        buckets = {}
        for k, v in exact[ch].items():
            buckets.setdefault(_norm(k), []).append(v)
        for nk, vals in buckets.items():
            if len(vals) == 1:
                folded[ch][nk] = vals[0]
    return exact, folded


def parse_authors(raw_author):
    if not raw_author:
        return [], False
    parts = [p.strip() for p in str(raw_author).split("|") if p.strip()]
    has_et_al = any(p.lower() == "et al." for p in parts)
    clean = [p for p in parts if p.lower() != "et al."]
    return clean, has_et_al


def lookup_party(chamber, primary_author, exact, folded):
    if not primary_author or chamber not in exact:
        return None
    hit = exact[chamber].get(primary_author)
    if hit is None:
        hit = folded[chamber].get(_norm(primary_author))
    return hit.get("party") if hit else None


bills = {}


def add(b):
    k = (b["session"], b["id"])
    old = bills.get(k)
    if not old:
        bills[k] = dict(b)
        return
    base, other = (
        (old, b)
        if old.get("source") == "tlo-report"
        or (b["filed"] > old["filed"] and old.get("source") != "legiscan")
        else (b, old)
    )
    if b.get("source") == "tlo-report":
        base, other = b, old
    m = dict(base)
    for f, v in other.items():
        if not m.get(f):
            m[f] = v
    if other["filed"] and other["filed"] < m["filed"] and other.get("source") != "legiscan":
        m["filed"] = other["filed"]
    bills[k] = m


for p in sorted(glob.glob(ROOT + "/data/bills/20??-??-??.json")):
    d = json.load(open(p, encoding="utf-8"))
    for feed, chamber in (("todaysfiledhouse", "House"), ("todaysfiledsenate", "Senate")):
        for it in d["feeds"].get(feed, {}).get("items", []):
            m = re.match(r"([A-Z]+)\s*(\d+)", it["title"])
            if not m:
                continue
            s = re.search(r"/tlodocs/(\w+)/", it["link"])
            add({
                "id": f"{m[1]} {m[2]}",
                "chamber": chamber,
                "caption": it["description"],
                "author": it["creator"],
                "filed": d["date"],
                "link": it["link"],
                "session": s[1] if s else "90R",
                "status": re.sub(r"^[A-Z]+\s*\d+\s*", "", it["title"]),
                "source": "rss",
            })

for p in sorted(glob.glob(ROOT + "/data/filed/20??-??-??.json")):
    for b in json.load(open(p, encoding="utf-8"))["bills"]:
        add(b)

for p in sorted(glob.glob(ROOT + "/data/bills/backfill-*.json")):
    for b in json.load(open(p, encoding="utf-8")):
        add(b)

exact_roster, folded_roster = load_roster()
out = sorted(
    bills.values(),
    key=lambda b: (b["filed"], b["session"], int(re.sub(r"\D", "", b["id"]) or 0)),
    reverse=True,
)
matched = 0
for b in out:
    if isinstance(b.get("subjects"), list):
        b["subjects"] = "; ".join(b["subjects"])
    authors, has_et_al = parse_authors(b.get("author", ""))
    b["authors"] = authors
    if has_et_al:
        b["et_al"] = True
    else:
        b.pop("et_al", None)
    primary = authors[0] if authors else ""
    party = lookup_party(b.get("chamber", ""), primary, exact_roster, folded_roster)
    b["party"] = party
    if party in ("R", "D"):
        matched += 1

generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
json.dump(
    {"generated_at": generated_at, "count": len(out), "bills": out},
    open(ROOT + "/index.json", "w", encoding="utf-8"),
    separators=(",", ":"),
    ensure_ascii=False,
)

days = {}
for b in out:
    days[b["filed"]] = days.get(b["filed"], 0) + 1
json.dump(
    {"days": dict(sorted(days.items(), reverse=True))},
    open(ROOT + "/days.json", "w", encoding="utf-8"),
    separators=(",", ":"),
)
pct = (matched / len(out) * 100.0) if out else 0.0
print(f"index.json {len(out)} bills; {len(days)} days; party matched {matched}/{len(out)} ({pct:.2f}%)")
