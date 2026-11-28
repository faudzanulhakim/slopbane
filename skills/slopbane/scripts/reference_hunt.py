#!/usr/bin/env python3
"""Print the reference-research plan for a surface kind.

The agent runs the searches itself (browser.search / browser.open);
this script emits the query angles, the extraction checklist, and a
DESIGN.md section scaffold so the research is recorded, not vibes.
"""
import argparse
import sys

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


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("surface", choices=sorted(PLANS))
    ap.add_argument("--project", default="this project")
    ap.add_argument("--year", default="2026")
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
