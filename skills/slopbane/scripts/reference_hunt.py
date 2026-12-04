#!/usr/bin/env python3
"""Print the reference-research plan for a surface kind, and with
--search actually run the searches and record the results.

The plan alone was a checklist the agent could skip: it printed query
angles and the agent was expected to run them itself (browser.search /
browser.open). With --search this script runs each query through the
`web-search` CLI (found on PATH, or --search-bin) and writes the
results to <project>/.slopbane/refs/hunt-<surface>.md, so the research
exists on disk whether or not the agent follows up. Default (no
--search) still prints the plan only, for a quick look at the angles.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import date

PLANS = {
    "commerce": {
        "alternatives": "market leaders the audience already buys from (marketplaces + modern DTC stores)",
        "queries": [
            "best ecommerce website design {year}",
            "Baymard product list and filtering UX research",
            "Awwwards ecommerce website winners {year}",
            "{project} competitor online store product page design",
        ],
        "demos": ["https://baymard.com/blog (PLP/filter research with screenshots)",
                  "https://devault.design (published DESIGN.md + token sets, incl. commerce designs; extract grammar, never adopt wholesale)",
                  "live storefronts of the named alternatives (open 2-3, screenshot product list + product page)"],
        "extract": ["grid density and card anatomy (image ratio, price treatment, badges)",
                    "filter and sort placement", "cart pattern (drawer vs page)",
                    "promo mechanics", "checkout steps", "imagery role (photo-led?)",
                    "type class and scale", "motion budget"],
    },
    "dashboard": {
        "alternatives": "the leading tools in this category (docs + engineering blogs)",
        "queries": [
            "{project} dashboard design best practices",
            "leading {project} tools UI screenshots",
            "design system dashboard density and chart guidelines",
        ],
        "extract": ["shell anatomy", "density dial", "chart type per data shape",
                    "status semantics", "table anatomy", "refresh behavior"],
        "demos": ["https://play.grafana.org (Grafana live demo dashboards)",
                  "https://www.netdata.cloud (Netdata demo space)",
                  "product screenshots via image search: '<tool> dashboard screenshot'"],
    },
    "landing": {
        "alternatives": "award-winning sites in this industry",
        "queries": [
            "Awwwards {project} website winners {year}",
            "best {project} landing page examples {year}",
            "{project} landing page teardown conversion",
        ],
        "demos": ["https://www.saaspo.com (SaaS page gallery: filter by page type + industry + stack; screenshots only, Cloudflare may challenge automated fetch - browse it, do not scrape)",
                  "https://inspora.design (curated recent visual design feed; Websites section filters by category/theme/color - visual range for Persuade surfaces)",
                  "https://devault.design (published DESIGN.md + token sets per design; extract grammar and token candidates, never adopt one wholesale)"],
        "extract": ["hero mechanism", "proof placement", "CTA rhythm",
                    "imagery role", "type voice", "motion budget"],
    },
    "tool": {
        "alternatives": "apps that do this exact task",
        "queries": [
            "{project} app UI design",
            "component.gallery {project} components",
            "{project} app empty state and onboarding patterns",
        ],
        "extract": ["core task flow", "empty/loading/error states",
                    "keyboard model", "component anatomy", "microcopy voice"],
    },
    "docs": {
        "alternatives": "leading documentation sites (Stripe, MDN, framework docs)",
        "queries": [
            "best documentation website design {year}",
            "docs navigation and search UX patterns",
        ],
        "extract": ["nav skeleton", "search behavior", "code block anatomy",
                    "type scale", "versioning pattern"],
    },
}


def find_search_bin(explicit):
    if explicit:
        return explicit
    return shutil.which("web-search")


def run_search(search_bin, query):
    """Run one query through the web-search CLI. Returns (results, error):
    results is a list of {title, url, domain, excerpt} (possibly empty),
    error is '' on success or a one-line failure reason."""
    try:
        r = subprocess.run([search_bin, query], capture_output=True,
                           text=True, timeout=90)
    except (OSError, subprocess.SubprocessError) as e:
        return [], f"cannot run {search_bin} ({e})"
    if r.returncode != 0:
        return [], f"web-search exit {r.returncode}: {(r.stderr or r.stdout).strip()[:200]}"
    try:
        data = json.loads(r.stdout)
    except ValueError:
        return [], "web-search returned non-JSON output"
    items = data.get("top") or data.get("results") or []
    results = []
    for it in items:
        if not isinstance(it, dict) or not it.get("url"):
            continue
        results.append({"title": it.get("title") or it["url"],
                        "url": it["url"],
                        "domain": it.get("domain") or "",
                        "excerpt": it.get("excerpt") or ""})
    return results, ""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("surface", choices=sorted(PLANS))
    ap.add_argument("--project", default="this project")
    ap.add_argument("--year", default="2026")
    ap.add_argument("--search", action="store_true",
                    help="actually run the queries via the web-search CLI and "
                         "record results to <out>/.slopbane/refs/hunt-<surface>.md")
    ap.add_argument("--search-bin", default="",
                    help="web-search binary to run (default: web-search on PATH)")
    ap.add_argument("--out", default=".",
                    help="project dir the hunt record is written under (default: .)")
    args = ap.parse_args()
    plan = PLANS[args.surface]
    print(f"# Reference research plan: {args.project} ({args.surface})")
    print(f"\nAudience alternatives to name first: {plan['alternatives']}.")
    print("\nRun these searches, open the actual pages (snippets are not research):")
    for q in plan["queries"]:
        print(f"- {q.format(project=args.project, year=args.year)}")
    print("\nExtract per reference, in writing:")
    for e in plan["extract"]:
        print(f"- {e}")
    demos = plan.get("demos") or []
    if demos:
        print("\nLive demos to open and screenshot into .slopbane/refs/ (view the product, not articles about it):")
        for d in demos:
            print(f"- {d}")
    print("\nSave reference screenshots to <project>/.slopbane/refs/, then run scripts/reference_analyze.py <project> for palette/density/token numbers.")
    print("\nThen record in DESIGN.md under 'Reference grammar':")
    print("## Reference grammar")
    print("- References (3-5, with URLs): ...")
    print("- Shared grammar (the floor): ...")
    print("- Taken (grammar): ...")
    print("- Developed (your push beyond the references): ...")
    print("- Refused (their brand clothes, their cliches): ...")
    print("\nGate: no URLs in DESIGN.md = research not done = direction incomplete. scripts/design_gate.py enforces the record.")
    print("Verify: screenshot must not be mistakable for one reference, must not read as a material costume, and must do one thing better than every reference.")
    if not args.search:
        return 0
    search_bin = find_search_bin(args.search_bin)
    if not search_bin:
        print("error: --search needs the web-search CLI on PATH "
              "(or pass --search-bin <path>); plan printed above, nothing recorded",
              file=sys.stderr)
        return 1
    queries = [q.format(project=args.project, year=args.year) for q in plan["queries"]]
    refs_dir = os.path.join(args.out, ".slopbane", "refs")
    os.makedirs(refs_dir, exist_ok=True)
    record_path = os.path.join(refs_dir, f"hunt-{args.surface}.md")
    lines = [f"# Reference hunt: {args.project} ({args.surface})",
             "",
             f"Searched {date.today().isoformat()} via `{search_bin}`; "
             "snippets are not research - open the pages and screenshot "
             "the real product into this same refs/ dir.",
             ""]
    total = 0
    for q in queries:
        results, err = run_search(search_bin, q)
        lines.append(f"## Query: {q}")
        if err:
            lines.append(f"- search failed: {err}")
            print(f"warning: search failed for {q!r}: {err}")
        elif not results:
            lines.append("- no results")
            print(f"warning: no results for {q!r}")
        else:
            total += len(results)
            for it in results:
                lines.append(f"- [{it['title']}]({it['url']})"
                             + (f" - {it['domain']}" if it["domain"] else ""))
                if it["excerpt"]:
                    lines.append(f"  > {it['excerpt']}")
        lines.append("")
    with open(record_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"\nsearch: {total} results across {len(queries)} queries -> {record_path}")
    if total == 0:
        print("error: no search returned results; record lists the failures",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
