#!/usr/bin/env python3
"""
Update citation counts on sazzadulislam352.github.io from Google Scholar.

Source of truth: https://scholar.google.com/citations?user=74bANiAAAAAJ
- Fetches the Scholar profile (stdlib only, no API key needed).
- Parses the 8 papers, their years and citation counts, plus the
  profile totals (citations, h-index, i10-index).
- SAFETY: if the fetch fails, if any of the 8 papers is missing, or if
  the per-paper sum does not match the profile total, the script exits
  WITHOUT touching index.html. A blocked / changed Scholar page must
  never overwrite the site with wrong numbers.
- Updates index.html in place (totals, per-paper counts in the
  summaries, bibliography and the JS data, theme totals, chart data,
  and the "November 2026" date stamps) and prints a summary.
Run:  python3 scripts/update_citations.py
"""
import datetime
import html
import pathlib
import re
import sys
import time
import urllib.request

SCHOLAR_URL = (
    "https://scholar.google.com/citations?user=74bANiAAAAAJ"
    "&hl=en&cstart=0&pagesize=100"
)
ROOT = pathlib.Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"

# The 8 papers, in J1..J8 order. Title prefixes are enough to match
# Scholar's (sometimes truncated / differently punctuated) titles.
PAPERS = [
    ("J1", "VaR and CVaR-Based Stress Testing Using Deep Learning"),
    ("J2", "Explainable Data Analytics in Financial Decision Systems"),
    ("J3", "Advanced Financial Data Analytics for Anomaly Detection"),
    ("J4", "Machine Learning-Based AML/KYC Transaction Monitoring"),
    ("J5", "Designing a Real-Time Human-AI decision support framework"),
    ("J6", "From Compliance to Code: An NLP-Based QA Automation"),
    ("J7", "AI-Driven Credit Scoring and Default Probability Modeling"),
    ("J8", "AI-AND ML-DRIVEN PREDICTIVE QUALITY ORCHESTRATION"),
]
# Theme groupings (same as the website): [J1, J2, J7], [J3, J4], [J5, J6, J8]
THEMES = [("J1", "J2", "J7"), ("J3", "J4"), ("J5", "J6", "J8")]

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}


def norm(text):
    text = html.unescape(text)
    text = text.replace("\u2013", "-").replace("\u2014", "-").replace("\u2019", "'")
    return re.sub(r"\s+", " ", text).strip().lower()


def fetch_scholar():
    last_err = None
    for attempt in range(1, 4):
        try:
            req = urllib.request.Request(SCHOLAR_URL, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as resp:
                if resp.status != 200:
                    raise RuntimeError(f"HTTP {resp.status}")
                return resp.read().decode("utf-8", errors="ignore")
        except Exception as exc:  # noqa: BLE001 - retry, then fail safe
            last_err = exc
            print(f"Attempt {attempt}: Scholar fetch failed: {exc}", file=sys.stderr)
            time.sleep(10 * attempt)
    raise RuntimeError(f"Could not fetch Google Scholar: {last_err}")


def parse_scholar(page):
    rows = re.findall(r'<tr class="gsc_a_tr".*?</tr>', page, re.S)
    found = {}
    for row in rows:
        title_m = re.search(r'class="gsc_a_at"[^>]*>(.*?)</a>', row, re.S)
        cit_m = re.search(r'class="gsc_a_c"[^>]*><a[^>]*>(\d+)</a>', row)
        if not title_m or not cit_m:
            continue
        title = norm(re.sub(r"<[^>]+>", "", title_m.group(1)))
        for key, prefix in PAPERS:
            if title.startswith(norm(prefix)):
                found[key] = int(cit_m.group(1))
                break
    missing = [k for k, _ in PAPERS if k not in found]
    if missing:
        raise RuntimeError(f"Scholar page is missing papers: {missing} (page may have changed)")
    total = sum(found.values())
    # Profile totals: gsc_rsb_std cells are
    # citations-all, citations-since2021, h-index-all, h-index-since,
    # i10-all, i10-since.
    std = re.findall(r"gsc_rsb_std[^>]*>(\d+)<", page)
    profile_total = int(std[0]) if std else None
    h_index = int(std[2]) if len(std) > 2 else None
    i10 = int(std[4]) if len(std) > 4 else None
    if profile_total is not None and profile_total != total:
        raise RuntimeError(
            f"Scholar total ({profile_total}) != sum of papers ({total}); refusing to update"
        )
    return found, total, h_index, i10


def replace_once(text, pattern, repl, label):
    new, n = re.subn(pattern, repl, text, count=1)
    if n != 1:
        raise RuntimeError(f"Expected 1 match for {label}, found {n}")
    return new


def replace_in_order(text, pattern, values, label):
    """Replace successive matches of pattern with values, in order."""
    it = iter(values)

    def _repl(_m):
        return next(it)

    new, n = re.subn(pattern, _repl, text)
    if n != len(values):
        raise RuntimeError(f"Expected {len(values)} matches for {label}, found {n}")
    return new


def update_index(counts, total, h_index, i10):
    s = INDEX.read_text(encoding="utf-8")
    orig = s
    order = [k for k, _ in PAPERS]
    vals = [counts[k] for k in order]
    month_year = datetime.datetime.now(datetime.timezone.utc).strftime("%B %Y")

    # Totals in meta / social descriptions
    s = re.sub(r"8 peer-reviewed publications, \d+ citations", f"8 peer-reviewed publications, {total} citations", s)
    s = re.sub(r"8 peer-reviewed articles · \d+ citations", f"8 peer-reviewed articles · {total} citations", s)
    # Metrics bar + impact table
    s = replace_once(s, r"<b>\d+</b><span>Citations</span>", f"<b>{total}</b><span>Citations</span>", "metrics citations")
    s = replace_once(s, r"<tr><td>Citations</td><td><b>\d+</b></td></tr>", f"<tr><td>Citations</td><td><b>{total}</b></td></tr>", "impact table")
    s = re.sub(r"which together have been cited \d+ times", f"which together have been cited {total} times", s)
    # h-index / i10-index, if Scholar gave them
    if h_index is not None:
        s = replace_once(s, r"<b>\d+</b><span>h-index</span>", f"<b>{h_index}</b><span>h-index</span>", "metrics h-index")
        s = replace_once(s, r"<tr><td>h-index</td><td><b>\d+</b></td></tr>", f"<tr><td>h-index</td><td><b>{h_index}</b></td></tr>", "impact h-index")
    if i10 is not None:
        s = replace_once(s, r"<b>\d+</b><span>i10-index</span>", f"<b>{i10}</b><span>i10-index</span>", "metrics i10")
        s = replace_once(s, r"<tr><td>i10-index</td><td><b>\d+</b></td></tr>", f"<tr><td>i10-index</td><td><b>{i10}</b></td></tr>", "impact i10")
    # Per-paper counts, in J1..J8 order of appearance:
    # 1) the expandable summaries: <span>NN citations</span>
    # Note: J8 has "1 citation" (singular) in its summary; the others use "citations".
    s = replace_in_order(s, r"<span>\d+ citations?</span>",
                         [f"<span>{v} citation{'s' if v != 1 else ''}</span>" for v in vals], "summaries")
    # 2) the bibliography: <div class="cc"><b>NN</b>
    s = replace_in_order(s, r'<div class="cc"><b>\d+</b>', [f'<div class="cc"><b>{v}</b>' for v in vals], "bibliography")
    # 3) the JS data: {id:"J1",y:2024,c:NN, ...
    # JS entries carry different years, so replace only the c: value, in order.
    js_vals = iter(vals)
    s, n = re.subn(r'(\{id:"J\d",y:\d+,c:)\d+(,)', lambda m: m.group(1) + str(next(js_vals)) + m.group(2), s)
    if n != 8:
        raise RuntimeError(f"Expected 8 JS PUBS entries, found {n}")
    # Theme totals
    theme_vals = [sum(counts[k] for k in group) for group in THEMES]
    s = replace_once(s, r"articles \[J1\], \[J2\], \[J7\] · \d+ citations", f"articles [J1], [J2], [J7] · {theme_vals[0]} citations", "theme I")
    s = replace_once(s, r"articles \[J3\], \[J4\] · \d+ citations", f"articles [J3], [J4] · {theme_vals[1]} citations", "theme II")
    s = replace_once(s, r"articles \[J5\], \[J6\], \[J8\] · \d+ citations", f"articles [J5], [J6], [J8] · {theme_vals[2]} citations", "theme III")
    # Chart data: theme values + total + bar width denominator (largest theme)
    s = replace_once(s, r'\["Banking stability and credit risk",\d+\]', f'["Banking stability and credit risk",{theme_vals[0]}]', "chart theme I")
    s = replace_once(s, r'\["Financial-crime detection",\d+\]', f'["Financial-crime detection",{theme_vals[1]}]', "chart theme II")
    s = replace_once(s, r'\["Healthcare decision support",\d+\]', f'["Healthcare decision support",{theme_vals[2]}]', "chart theme III")
    s = replace_once(s, r",tot=\d+;", f",tot={total};", "chart total")
    s = re.sub(r"width:\$\{v/\d+\*100\}%", f"width:${{v/{max(theme_vals)}*100}}%", s)
    # Date stamps (current month/year)
    s = re.sub(r"Citation data from Google Scholar, [A-Za-z]+ \d{4}\.", f"Citation data from Google Scholar, {month_year}.", s)
    s = re.sub(r"Source: Google Scholar profile, [A-Za-z]+ \d{4}\.", f"Source: Google Scholar profile, {month_year}.", s)
    s = re.sub(r"Last updated [A-Za-z]+ \d{4}", f"Last updated {month_year}", s)
    return s, (s != orig)


def main():
    page = fetch_scholar()
    counts, total, h_index, i10 = parse_scholar(page)
    print(f"Scholar: total={total} h-index={h_index} i10={i10} counts={counts}")
    new_text, changed = update_index(counts, total, h_index, i10)
    if not changed:
        print("No change — index.html is already up to date.")
        return 0
    INDEX.write_text(new_text, encoding="utf-8")
    print(f"Updated index.html: total {total}, themes "
          f"{[sum(counts[k] for k in g) for g in THEMES]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
