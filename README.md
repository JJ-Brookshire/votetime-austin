# VoteTime Austin bill archive
Ready-to-push repo. Daily GitHub Action (.github/workflows/daily.yml) runs scripts/snapshot.py (raw RSS -> data/bills/YYYY-MM-DD/<feed>.xml, parsed -> data/bills/YYYY-MM-DD.json), optional scripts/backfill_legiscan.py (needs repo secret LEGISCAN_KEY, free), then scripts/build_index.py -> index.json.
Serve via GitHub Pages (or raw/jsDelivr); the page fetches index.json cross-origin.
Note: the box cannot reach capitol.texas.gov (TLS reset), so fetching must run on GitHub Actions. The 2026-12-02 seed was fetched via a web-fetch tool, house feed only.
Austin embed notes: README-austin-embed-notes.md

## Update (TLO-only backfill, no keys)
- `scripts/backfill_tlo.py`: official TLO "Filed House/Senate Bills" reports -> `data/filed/YYYY-MM-DD.json`, raw reports `data/raw/`. Workflow `backfill.yml` (manual) and `daily.yml` (nightly 11:30pm CST + 5:30pm CST weekdays) both run it; LegiScan step only does anything if secret LEGISCAN_KEY exists.
- Outputs: `index.json` (search index), `days.json` (date -> count). Pages: https://jj-brookshire.github.io/votetime-austin/
- Embed: `embed/austin-archive-embed.html`
