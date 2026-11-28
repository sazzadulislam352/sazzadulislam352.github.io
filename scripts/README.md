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

**SerpApi (recommended, because Scholar blocks GitHub's servers)**
- SerpApi fetches Scholar on its own servers. Create a free account
  at serpapi.com (free plan: 100 searches a month; this workflow uses
  about 4 a month), copy your API key, and add it to the repo as a
  secret named `SERPAPI_API_KEY`:
  repo > Settings > Secrets and variables > Actions > New repository secret.
- The workflow passes that secret to the script as an environment
  variable. The key is never printed in logs and never committed.
- Without the key, the script tries a direct Scholar fetch instead.
  That works from some networks, but GitHub's runners got HTTP 403
  on 28 Nov 2026, so the direct path alone is unreliable there.

**When it runs**
- GitHub Actions, every Monday at 09:00 UTC
  (`.github/workflows/update-citations.yml`), plus manually from
  the Actions tab ("Run workflow").
- Run it by hand: `python3 scripts/update_citations.py`
