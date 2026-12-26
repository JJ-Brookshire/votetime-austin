#!/usr/bin/env python3
"""Verify index.json metadata, party mapping, and zero-collision guarantees."""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
idx = json.load(open(os.path.join(ROOT, "index.json"), encoding="utf-8"))
roster = json.load(open(os.path.join(ROOT, "data", "members_90r.json"), encoding="utf-8"))

assert re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", idx.get("generated_at", "")), "Invalid generated_at"
bills = idx["bills"]
assert idx["count"] == len(bills) and len(bills) > 0
assert len(roster["House"]) == 150 and len(roster["Senate"]) == 31

matched = sum(1 for b in bills if b.get("party") in ("R", "D"))
print(f"Total bills: {len(bills)}, party matched: {matched} ({matched/len(bills)*100:.2f}%)")
assert matched == len(bills), f"Unmatched bills: {[b['id'] for b in bills if b.get('party') not in ('R', 'D')][:10]}"

# Zero-collision checks on live bills
def check_author_party(chamber, primary, expected_party):
    hits = [b for b in bills if b["chamber"] == chamber and b["authors"] and b["authors"][0] == primary]
    assert hits, f"No bills found for {chamber} / {primary}"
    for b in hits:
        assert b["party"] == expected_party, f"{b['id']} ({chamber}/{primary}) got {b['party']}, expected {expected_party}"
    print(f"  OK {chamber:6s} | {primary:14s} -> {expected_party} ({len(hits)} primary bills)")

check_author_party("House",  "Harrison",    "R")
check_author_party("Senate", "Hall",        "R")
check_author_party("Senate", "Cook, David", "R")
check_author_party("Senate", "Cook, Molly", "D")
check_author_party("House",  "Flores",      "D")
check_author_party("Senate", "Flores",      "R")
check_author_party("House",  "King",        "R")

# Roster cross-chamber & coauthor checks
assert roster["Senate"]["King"]["party"] == "R" and roster["Senate"]["King"]["district"] == 10
assert roster["House"]["King"]["party"] == "R" and roster["House"]["King"]["district"] == 88
scr5 = next(b for b in bills if b["id"] == "SCR 5")
assert scr5["authors"] == ["Hall", "Cook, David", "Hagenbuch", "Hinojosa, Adam", "King"]
assert scr5.get("et_al") is True and scr5["party"] == "R"

# Authors array & et_al checks
et_al_bills = [b for b in bills if b.get("et_al")]
assert len(et_al_bills) == 4, f"Expected 4 et_al bills, got {len(et_al_bills)}"
for b in bills:
    assert isinstance(b["authors"], list) and len(b["authors"]) >= 1
    assert all(a.lower() != "et al." for a in b["authors"]), f"et al. leaked into authors on {b['id']}"
    assert isinstance(b["author"], str) and len(b["author"]) > 0

print("ALL TESTS PASSED")
