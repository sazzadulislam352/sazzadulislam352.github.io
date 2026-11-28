# Automatic citation updates

`update_citations.py` keeps the citation numbers on this site in sync
with Google Scholar — no API key needed.

**How it works**
- It fetches https://scholar.google.com/citations?user=74bANiAAAAAJ
  (the profile page, with a normal browser User-Agent) and reads the
  8 papers, their citation counts, and the profile totals
  (citations, h-index, i10-index).
- It updates `index.html`: the total (173 as of 28 Nov 2026), each
  paper's count, the three theme totals, the chart data, and the
  "November 2026" date stamps.

**Safety**
- If Scholar blocks the request, if any of the 8 papers is missing,
  or if the per-paper sum does not match Scholar's own total, the
  script exits WITHOUT changing `index.html`. Wrong numbers are
  never published.
- It only commits when something actually changed.

**When it runs**
- GitHub Actions, every Monday at 09:00 UTC
  (`.github/workflows/update-citations.yml`), plus manually from
  the Actions tab ("Run workflow").
- Run it by hand: `python3 scripts/update_citations.py`
