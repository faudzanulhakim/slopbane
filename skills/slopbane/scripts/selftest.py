#!/usr/bin/env python3
# slopbane-disable lorem: probe fixtures below ship lorem on purpose
# slopbane-disable placeholder-identity: probe fixtures below ship fake identities on purpose
# slopbane-disable ai-comment: probe fixtures below contain narration comments on purpose
# slopbane-disable emoji-comment: probe fixtures below contain an emoji comment on purpose
# slopbane-disable secret-in-client: probe fixtures below contain a fake live key on purpose
# slopbane-disable numbered-name: probe fixtures below contain numbered names on purpose
# slopbane-disable empty-test: probe fixtures below contain an empty test on purpose
# slopbane-disable console-log: the WASM parity probe prints via console.log on purpose
# slopbane-disable buzzword-comment: probe fixtures below contain a buzzword comment on purpose
# slopbane-disable patch-script: .replace calls here are test scaffolding (temp render/motion paths and in-memory DESIGN.md mutation for gate probes), not file or CSS patching
# slopbane-disable long-file: 3816-line test harness holding the whole probe suite, not a template monolith
# slopbane-disable print-banner: probe fixtures below contain a print banner on purpose
# slopbane-disable stub-implementation: probe fixtures below contain a stub on purpose
# slopbane-disable empty-catch: probe fixtures below contain an authored empty catch on purpose
"""selftest.py - verify a slopbane install end to end (stdlib only).

Checks: detector binary present and versioned, Go/Python finding parity on
the shipped examples, deep_scan discrimination (vibe sample high, fixed
sample low, clean sample zero), mode.py session lifecycle in a temp dir,
concept_seed determinism, project_audit runs. Prints PASS/FAIL per check
and exits 0 only when every check passes.

Usage: python3 scripts/selftest.py [--skill-dir <path>]
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile


# Harness timeout 180s (raised from 120s on 2026-12-05, ADE-approved):
# a full ship_gate run measures 124.9-132s on this machine under restore
# load, so 120s killed the §4g dial probe with TimeoutExpired. Fast
# single-page probes keep their own timeouts below.
def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=180, **kw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill-dir", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    args = ap.parse_args()
    skill = args.skill_dir
    scripts = os.path.join(skill, "scripts")
    examples = os.path.join(skill, "examples")
    binary = os.path.join(skill, "scripts-go", "bin", "slopbane")
    if os.name == "nt":
        binary += ".exe"
    py = sys.executable
    results = []

    def check(name, ok, detail=""):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))

    # Layout-dependent probes SKIP (never fake-pass, never crash) when
    # the piece they need is absent from this install: the plugin Stop
    # hook lives in <repo>/hooks/, which an installed skill copy
    # (e.g. ~/.agents/skills/) does not have, and the showcase
    # reference lives in <repo>/docs/, likewise absent. Skips do not
    # count as checks, so they can never turn a run green by
    # themselves; the count is printed in the summary line.
    skipped = []

    def skip(name, reason):
        skipped.append(name)
        print(f"SKIP  {name}  ({reason})")

    # 1. binary present + version
    if os.path.isfile(binary):
        r = run([binary, "--version"])
        check("detector binary runs", r.returncode == 0 and "slopbane" in r.stdout, r.stdout.strip())
    else:
        check("detector binary runs", False, f"missing {binary} (Python fallback still usable)")

    # 1b. Rust binary parity on the slop sample (when built)
    rust_bin = os.path.join(skill, "scripts-rust", "bin", "slopbane")
    if os.name == "nt":
        rust_bin += ".exe"
    if os.path.isfile(rust_bin) and os.path.isfile(binary):
        sample = os.path.join(examples, "slop-sample.html")
        rg = run([binary, "--json", sample])
        rr = run([rust_bin, "--json", sample])
        try:
            gj = json.loads(rg.stdout)
            rj = json.loads(rr.stdout)
            # Finding identity includes severity: a rule that fires with a
            # different severity in one implementation (e.g. centered-hero
            # file-level: quality in Rust vs advisory elsewhere) must fail
            # here even when rule/line/snippet and the capped score agree.
            gf = sorted((f["rule"], f["line"], f["severity"], f["snippet"]) for res in gj["results"] for f in res["findings"])
            rf = sorted((f["rule"], f["line"], f["severity"], f["snippet"]) for res in rj["results"] for f in res["findings"])
            check("rust detector parity (slop-sample)", gf == rf and gj["score"] == rj["score"],
                  f"go {len(gf)} findings, rust {len(rf)}")
        except Exception as e:
            check("rust detector parity (slop-sample)", False, str(e))

    # 2. parity Go vs Python on examples (finding identity + full score,
    # not just the set of rule ids: severity and snippet are part of the
    # finding, and the score must agree uncapped as well as capped)
    def findings(cmd):
        r = run(cmd + ["--json", examples])
        try:
            data = json.loads(r.stdout)
        except (json.JSONDecodeError, ValueError):
            return None, -1
        out = set()
        for fr in data["results"]:
            for f in fr["findings"]:
                out.add((os.path.basename(fr["path"]), f["rule"], f["line"],
                         f["severity"], f["snippet"]))
        return out, data.get("score", -1)

    py_set, py_score = findings([py, os.path.join(scripts, "slopbane.py")])
    check("python detector runs on examples", py_set is not None)
    if os.path.isfile(binary) and py_set is not None:
        go_set, go_score = findings([binary])
        check("go/python parity on examples (severity + score)", go_set == py_set and go_score == py_score,
              f"go {len(go_set) if go_set else 0} findings score {go_score} vs py {len(py_set)} score {py_score}")
    if os.path.isfile(rust_bin) and py_set is not None:
        rs_set, rs_score = findings([rust_bin])
        check("rust/python parity on examples (severity + score)", rs_set == py_set and rs_score == py_score,
              f"rust {len(rs_set) if rs_set else 0} findings score {rs_score} vs py {len(py_set)} score {py_score}")

    # 3. known scores
    def score(cmd, path):
        r = run(cmd + ["--score-only", path])
        try:
            return int(r.stdout.strip())
        except ValueError:
            return -1

    det = [py, os.path.join(scripts, "slopbane.py")]
    check("slop-sample scores 100", score(det, os.path.join(examples, "slop-sample.html")) == 100)
    check("clean-sample scores 0", score(det, os.path.join(examples, "clean-sample.html")) == 0)
    check("clean-modern scores 0", score(det, os.path.join(examples, "clean-modern.html")) == 0)
    check("vibe-fixed scores 0", score(det, os.path.join(examples, "vibe-fixed.html")) == 0)

    # 4. deep_scan discrimination
    deep = [py, os.path.join(scripts, "deep_scan.py")]
    v = score(deep, os.path.join(examples, "vibe-sample.html"))
    f = score(deep, os.path.join(examples, "vibe-fixed.html"))
    c = score(deep, os.path.join(examples, "clean-sample.html"))
    check("deep_scan: vibe sample over threshold", v > 40, f"vibe {v}")
    check("deep_scan: fixed sample under threshold", 0 <= f <= 40, f"fixed {f}")
    check("deep_scan: clean sample zero", c == 0, f"clean {c}")

    # 4b. stock pairing + familiar palette detection (detector and deep_scan)
    with tempfile.TemporaryDirectory() as td:
        probe = os.path.join(td, "probe.html")
        with open(probe, "w", encoding="utf-8") as fh:
            fh.write("<style>body{background:#f7f5ef;color:#1a1a18;"
                     "font-family:'Archivo',sans-serif}"
                     ".m{font-family:'IBM Plex Mono',monospace}"
                     ".b{background:#c1271b}</style><p>x</p>")
        r = run(det + [probe])
        check("detector flags stock-font-pair + familiar-palette",
              "stock-font-pair" in r.stdout and "familiar-palette" in r.stdout)
        r = run(deep + [probe])
        check("deep_scan flags stock pairing + familiar palette",
              "stock font pairing" in r.stdout and "familiar palette" in r.stdout)

    # 4c. dark-instrument 3-signal control probe: a deliberate dark page
    # with only 3 of the 5 cluster signals (dark ground, mono, amber;
    # no hairline panels, no letterspaced caps) must NOT fire the rule.
    with tempfile.TemporaryDirectory() as td:
        probe = os.path.join(td, "dark-3signal.html")
        with open(probe, "w", encoding="utf-8") as fh:
            fh.write("<style>body{background:#101418;color:#d7dee6;"
                     "font-family:'IBM Plex Sans',sans-serif}"
                     ".a{font-family:'IBM Plex Mono',monospace}"
                     ".b{font-family:'IBM Plex Mono',monospace}"
                     ".c{font-family:'IBM Plex Mono',monospace}"
                     ".d{font-family:'IBM Plex Mono',monospace}"
                     ".accent{color:#f5a524}</style><p>x</p>")

        def dark_ids(cmd):
            r = run(cmd + ["--json", probe])
            try:
                data = json.loads(r.stdout)
                return {f["rule"] for res in data["results"] for f in res["findings"]}
            except Exception:
                return {"parse-error"}

        py_dark = dark_ids(det)
        check("dark-instrument stays silent on 3-signal control (python)",
              "dark-instrument" not in py_dark, ",".join(sorted(py_dark)))
        if os.path.isfile(binary):
            check("dark-instrument stays silent on 3-signal control (go parity)",
                  "dark-instrument" not in dark_ids([binary]))
        if os.path.isfile(rust_bin):
            check("dark-instrument stays silent on 3-signal control (rust parity)",
                  "dark-instrument" not in dark_ids([rust_bin]))
        # Positive case: the repo fixture carries all 5 signals and must
        # fire in every implementation, with the same score.
        fixture = os.path.join(examples, "dark-instrument-sample.html")

        def fixture_ids(cmd):
            r = run(cmd + ["--json", fixture])
            try:
                data = json.loads(r.stdout)
                return {f["rule"] for res in data["results"] for f in res["findings"]}
            except Exception:
                return {"parse-error"}

        check("dark-instrument fires on repo fixture (python)",
              "dark-instrument" in fixture_ids(det) and score(det, fixture) == 5)
        if os.path.isfile(binary):
            check("dark-instrument fires on repo fixture (go parity)",
                  "dark-instrument" in fixture_ids([binary]) and score([binary], fixture) == 5)
        if os.path.isfile(rust_bin):
            check("dark-instrument fires on repo fixture (rust parity)",
                  "dark-instrument" in fixture_ids([rust_bin]) and score([rust_bin], fixture) == 5)

    # 4d. parity-divergence probes: fixtures that used to disagree across
    # implementations (centered-hero severity, nested-cards prerequisite,
    # tag-scoped lookaheads) must now agree on finding identity + score.
    # Python is canonical; the expected score pins its behaviour too.
    def ident(cmd, path):
        r = run(cmd + ["--json", path])
        try:
            data = json.loads(r.stdout)
            return (data.get("score", -1),
                    tuple(sorted((f["rule"], f["line"], f["severity"], f["snippet"])
                                 for res in data["results"] for f in res["findings"])))
        except Exception:
            return (-1, ("parse-error",))

    def check_parity(name, path, want_score):
        impls = [("python", ident(det, path))]
        if os.path.isfile(binary):
            impls.append(("go", ident([binary], path)))
        if os.path.isfile(rust_bin):
            impls.append(("rust", ident([rust_bin], path)))
        vals = {v for _, v in impls}
        ok = len(vals) == 1 and impls[0][1][0] == want_score
        check(name, ok, "; ".join(f"{n} score {v[0]}" for n, v in impls))

    with tempfile.TemporaryDirectory() as td:
        # centered-hero file-level: advisory (weight 1) in every impl.
        ch = os.path.join(td, "centered-hero.html")
        open(ch, "w").write('<html><body><div class="text-center justify-center">'
                            '<h1>Hi</h1></div></body></html>')
        check_parity("parity: centered-hero file-level advisory + score 1", ch, 1)
        # nested-cards: 8x "card" + nesting tag pair, but no two "card"
        # hits on one line, so the (card...){2,} prerequisite fails and
        # no implementation may fire.
        nc_neg = os.path.join(td, "nested-cards-neg.html")
        open(nc_neg, "w").write(
            "<html><body>\n<div class=\"card\">\n<div class=\"card\">x</div>\n</div>\n"
            "<p>card one</p>\n<p>card two</p>\n<p>card three</p>\n"
            "<p>card four</p>\n<p>card five</p>\n<p>card six</p>\n</body></html>\n")
        check_parity("parity: nested-cards silent without pair prerequisite", nc_neg, 0)
        # Positive control: both card tags on one line, all three
        # prerequisites hold, so every implementation must fire.
        nc_pos = os.path.join(td, "nested-cards-pos.html")
        open(nc_pos, "w").write(
            "<html><body>\n<div class=\"card\"><div class=\"card\">x</div></div>\n"
            "<p>card one</p>\n<p>card two</p>\n<p>card three</p>\n"
            "<p>card four</p>\n<p>card five</p>\n<p>card six</p>\n</body></html>\n")
        check_parity("parity: nested-cards fires with all prerequisites", nc_pos, 5)
        # Lookaheads are tag-scoped (img) / after-declaration (font,
        # outline) in Python: an attribute or keyword elsewhere on the
        # same line must not suppress the finding.
        la = os.path.join(td, "lookahead.html")
        open(la, "w").write(
            '<html><body><img src="a.png"> <div style="width:100px">x</div></body></html>\n'
            "<style>/* brand */ .a{font-family:Inter,sans-serif}</style>\n"
            "<style>:focus{color:red} .a{outline:none}</style>\n")
        check_parity("parity: tag-scoped lookahead (img-no-alt/img-no-size/overused-font/outline-none)",
                     la, 24)
        la_alt = os.path.join(td, "lookahead-alt.html")
        open(la_alt, "w").write(
            '<html><body><img src="a.png"> <a href="/x" alt="pic">y</a></body></html>\n')
        check_parity("parity: img-no-alt ignores alt on another element", la_alt, 13)

    # 4e. FP-fix probes (benchmark 2026-12-04): empty-catch must stay
    # silent on deliberate-ignore `catch (_)` (feature detection in
    # shipped/built JS) but still fire on an authored empty catch with
    # a named parameter; identical-cards must stay silent on repeated
    # cards that carry distinct content, but still fire on copied cards.
    with tempfile.TemporaryDirectory() as td:
        # Authored empty catch: named param, still a swallow.
        ec_pos = os.path.join(td, "catch-authored.html")
        open(ec_pos, "w").write(
            "<html><body><script>try{ risky() }catch(e){}</script></body></html>\n")
        check_parity("parity: empty-catch fires on authored empty catch", ec_pos, 10)
        # Deliberate-ignore catch: the tailwindcss.com theme script
        # (feature detection over localStorage / navigator.platform).
        ec_neg = os.path.join(td, "catch-feature-detect.html")
        open(ec_neg, "w").write(
            "<html><head><script>\n"
            "    function _updateTheme(t){ document.documentElement.setAttribute('data-theme', t) }\n"
            "    try {\n"
            "      _updateTheme(localStorage.currentTheme)\n"
            "    } catch (_) {}\n"
            "\n"
            "    try {\n"
            "      if (/(Mac|iPhone|iPod|iPad)/i.test(navigator.platform)) {\n"
            "        document.documentElement.classList.add('os-macos')\n"
            "      }\n"
            "    } catch (_) {}\n"
            "  </script></head><body><p>x</p></body></html>\n")
        check_parity("parity: empty-catch silent on catch(_) feature detection", ec_neg, 0)
        # Same code inside one minified line (tailwindcss.com line 49):
        # the exemption is the deliberate-ignore idiom, not line length.
        ec_min = os.path.join(td, "catch-minified.html")
        open(ec_min, "w").write(
            "<html><body><script>var _pad=\"" + "x" * 1400 + "\";"
            " try{ _updateTheme(localStorage.currentTheme) }catch(_){} </script>"
            "<p>x</p></body></html>\n")
        check_parity("parity: empty-catch silent on minified catch(_)", ec_min, 0)
        # Copied cards: same heading/text, only the icon differs.
        ic_pos = os.path.join(td, "cards-identical.html")
        open(ic_pos, "w").write(
            "<html><body>\n"
            "<div class=\"card\"><Sparkles size={20}/><h3>Feature</h3><p>Text</p></div>\n"
            "<div class=\"card\"><Zap size={20}/><h3>Feature</h3><p>Text</p></div>\n"
            "<div class=\"card\"><Rocket size={20}/><h3>Feature</h3><p>Text</p></div>\n"
            "<div class=\"card\"><Bot size={20}/><h3>Feature</h3><p>Text</p></div>\n"
            "</body></html>\n")
        check_parity("parity: identical-cards fires on copied cards", ic_pos, 26)
        # Distinct cards: one component rendered with different content
        # (stripe.com case-study cards: distinct link, image, title,
        # description each). identical-cards must stay silent here.
        # (2026-12-06 looseness slice: expected score was 17 = nested-cards
        # purpose 5 + img-no-size quality 3 x 4 imgs; both are now silent
        # on this fixture by design -- the cards are siblings, not nested
        # (M1 nested-cards), and the imgs carry alt="" (D-B decorative
        # marker for img-no-size). Both were false positives on
        # distinct-content sibling cards; the probe's purpose --
        # identical-cards silent -- is unchanged, score is now 0.)
        ic_neg = os.path.join(td, "cards-distinct.html")
        open(ic_neg, "w").write(
            "<html><body>\n"
            "<a class=\"case-study-card\" href=\"/customers/lovable\"><div class=\"case-study-card__media\"><picture><img class=\"case-study-card__image\" src=\"https://images.stripeassets.com/lovable.png\" alt=\"\"></picture></div><div class=\"case-study-card__title\"><h3>Lovable grows into a vibe-coding juggernaut with Stripe</h3><p>Read Lovable's story</p></div></a>\n"
            "<a class=\"case-study-card\" href=\"/customers/gamma\"><div class=\"case-study-card__media\"><picture><img class=\"case-study-card__image\" src=\"https://images.stripeassets.com/gamma.png\" alt=\"\"></picture></div><div class=\"case-study-card__title\"><h3>Gamma expands to $100M ARR and 70 million users with Stripe</h3><p>Read Gamma's story</p></div></a>\n"
            "<a class=\"case-study-card\" href=\"/customers/runway\"><div class=\"case-study-card__media\"><picture><img class=\"case-study-card__image\" src=\"https://images.stripeassets.com/runway.png\" alt=\"\"></picture></div><div class=\"case-study-card__title\"><h3>Runway protects developer time with no-code solutions from Stripe</h3><p>Read Runway's story</p></div></a>\n"
            "<a class=\"case-study-card\" href=\"/customers/ramp\"><div class=\"case-study-card__media\"><picture><img class=\"case-study-card__image\" src=\"https://images.stripeassets.com/ramp.png\" alt=\"\"></picture></div><div class=\"case-study-card__title\"><h3>Ramp scales finance automation for thousands of businesses</h3><p>Read Ramp's story</p></div></a>\n"
            "</body></html>\n")
        check_parity("parity: identical-cards silent on distinct-content cards", ic_neg, 0)

    # 4f. 2026 SaaS cluster + severity layers (slice 2026-12-04): the
    # cluster rule needs the full palette core (cream + terracotta +
    # serif) AND >= 2 stock support signals. A deliberate cream page
    # (vibe-fixed: cream + serif, no terracotta, no support) and a
    # stock SaaS page (support signals, no core) must stay silent; the
    # repo fixture carries the core + 3 support signals and must fire
    # in every implementation with the same score and snippet.
    # Layers: hard/purpose findings are "delivery", quality/advisory
    # are "style"; --list-rules shows the layer column.
    with tempfile.TemporaryDirectory() as td:
        def rule_ids(cmd, path):
            r = run(cmd + ["--json", path])
            try:
                data = json.loads(r.stdout)
                return {f["rule"] for res in data["results"] for f in res["findings"]}
            except Exception:
                return {"parse-error"}

        def triples(cmd, path):
            r = run(cmd + ["--json", path])
            try:
                data = json.loads(r.stdout)
                return {(f["rule"], f["severity"], f.get("layer"))
                        for res in data["results"] for f in res["findings"]}
            except Exception:
                return {("parse-error", "", "")}

        fixture = os.path.join(examples, "saas-2026-sample.html")
        check_parity("parity: saas-2026-cluster fires on repo fixture, score 14", fixture, 14)
        check("saas-2026-cluster fires on repo fixture (python)",
              "saas-2026-cluster" in rule_ids(det, fixture)
              and score(det, fixture) == 14,
              ",".join(sorted(rule_ids(det, fixture))))
        check("saas-2026-cluster is a delivery finding (python)",
              ("saas-2026-cluster", "purpose", "delivery") in triples(det, fixture))
        check("layer mapping holds on slop-sample (python)",
              all(l == ("delivery" if s in ("hard", "purpose") else "style")
                  for (_, s, l) in triples(det, os.path.join(examples, "slop-sample.html"))))
        check("saas-2026-cluster stays silent on vibe-fixed (python)",
              "saas-2026-cluster" not in rule_ids(det, os.path.join(examples, "vibe-fixed.html")))
        check("saas-2026-cluster stays silent on zero-tell-midband (python)",
              "saas-2026-cluster" not in rule_ids(det, os.path.join(examples, "zero-tell-midband.html")))
        # Negative control A: full palette core, zero support signals
        # (plain left-aligned copy, one font family, no bento/blob/
        # count-up/eyebrow). serif-terracotta must fire; the cluster
        # must not - a deliberate cream page is not slop.
        core_only = os.path.join(td, "core-only.html")
        open(core_only, "w").write(
            "<html><head><style>body{background:#f7f5ef;color:#1a1a18;"
            "font-family:Arial,sans-serif}h1{font-family:'Playfair Display',"
            "Georgia,serif;color:#c2410c}</style></head><body>"
            "<h1>Crumb and Craft</h1><p>Sourdough baked at dawn, sold "
            "until the rack is empty. Rye on Tuesdays, olive loaf on "
            "Fridays, whole grain every day.</p></body></html>")
        check("saas-2026-cluster silent on core-only page (python)",
              "saas-2026-cluster" not in rule_ids(det, core_only)
              and "serif-terracotta" in rule_ids(det, core_only))
        if os.path.isfile(binary):
            check("saas-2026-cluster silent on core-only page (go parity)",
                  "saas-2026-cluster" not in rule_ids([binary], core_only))
        if os.path.isfile(rust_bin):
            check("saas-2026-cluster silent on core-only page (rust parity)",
                  "saas-2026-cluster" not in rule_ids([rust_bin], core_only))
        # Negative control B: support signals, no palette core
        # (stock font pair + centered hero + buzzword + bento +
        # count-up, on a white ground with a blue accent). The support
        # rules must fire; the cluster must not - a stock SaaS layout
        # without the 2026 palette core is not this cluster.
        support_only = os.path.join(td, "support-only.html")
        open(support_only, "w").write(
            "<html><head><style>body{background:#ffffff;color:#111111;"
            "font-family:'Inter',sans-serif}h1{font-family:'Space Grotesk',"
            "sans-serif;color:#2563eb}</style></head><body>"
            "<div class=\"text-center justify-center\"><h1>Seamless team "
            "work, finally simple</h1></div>"
            "<section class=\"bento\"><div class=\"bento-card\">"
            "<span data-count=\"120\">120</span> teams onboard"
            "</div></section></body></html>")
        check("saas-2026-cluster silent on support-only page (python)",
              "saas-2026-cluster" not in rule_ids(det, support_only)
              and "stock-font-pair" in rule_ids(det, support_only)
              and "bento-grid" in rule_ids(det, support_only))
        if os.path.isfile(binary):
            check("saas-2026-cluster silent on support-only page (go parity)",
                  "saas-2026-cluster" not in rule_ids([binary], support_only))
        if os.path.isfile(rust_bin):
            check("saas-2026-cluster silent on support-only page (rust parity)",
                  "saas-2026-cluster" not in rule_ids([rust_bin], support_only))
        r = run(det + ["--list-rules"])
        check("list-rules shows layers and 157 rules",
              r.returncode == 0 and "\nsaas-2026-cluster\tui\tpurpose\tdelivery\t" in r.stdout
              and "\nem-dash\tcopy\tadvisory\tstyle\t" in r.stdout
              and r.stdout.strip().endswith("157 rules."), r.stdout[-80:])

    # 4g. liveliness dials (slice 2026-12-05): DESIGN.md declares
    # Dial: ENERGY n / RHYTHM n / MOTION n (1-3 each); dial_check
    # measures the build against the declaration. RHYTHM reuses
    # deep_scan structure signals on source or rendered HTML; MOTION
    # needs the dial_motion.mjs probe; ENERGY needs the rendered
    # styles inventory. Undeclared dials are skipped per-dial, never
    # defaulted; no Dial line skips the whole step.
    dc = [py, os.path.join(scripts, "dial_check.py")]
    with tempfile.TemporaryDirectory() as td:
        counter = [0]

        def dial_proj(dial_line):
            counter[0] += 1
            proj = os.path.join(td, f"dp{counter[0]}")
            os.makedirs(proj, exist_ok=True)
            with open(os.path.join(proj, "DESIGN.md"), "w") as fh:
                fh.write("# P\n\n" + (dial_line + "\n" if dial_line else ""))
            return proj

        def dial_run(proj, *extra):
            return run(dc + [proj] + list(extra))

        # Parse: any order/case; out-of-range and non-numeric rejected.
        p = dial_proj("Dial: motion 2 / energy 1 / RHYTHM 3")
        r = dial_run(p, "--html", os.path.join(examples, "dial-rhythm-varied.html"))
        check("dial parse accepts Dial line in any order/case",
              r.returncode == 0 and "malformed" not in r.stdout, r.stdout[:160])
        p = dial_proj("Dial: ENERGY 4")
        r = dial_run(p)
        check("dial parse rejects out-of-range value",
              r.returncode == 2 and "malformed Dial line" in r.stdout, r.stdout[:120])
        p = dial_proj("Dial: MOTION high")
        r = dial_run(p)
        check("dial parse rejects non-numeric value",
              r.returncode == 2 and "malformed Dial line" in r.stdout, r.stdout[:120])
        # Partial declaration: only the declared dial is checked.
        p = dial_proj("Dial: MOTION 2")
        r = dial_run(p, "--html", os.path.join(examples, "dial-motion-static.html"))
        check("dial parse partial declaration skips undeclared dials",
              r.returncode == 0
              and "SKIP  RHYTHM - not declared" in r.stdout
              and "SKIP  ENERGY - not declared" in r.stdout
              and "SKIP  MOTION 2 - no motion probe" in r.stdout, r.stdout[:200])
        # No Dial line at all: the whole step skips, exit 0.
        p = dial_proj("")
        r = dial_run(p, "--html", os.path.join(examples, "clean-sample.html"))
        check("dial check skips cleanly with no Dial line",
              r.returncode == 0 and "no dials declared in DESIGN.md" in r.stdout, r.stdout[:120])
        # RHYTHM on source HTML (no render needed).
        p = dial_proj("Dial: RHYTHM 3")
        r = dial_run(p, "--html", os.path.join(examples, "dial-rhythm-uniform.html"))
        check("dial RHYTHM 3 fails uniform sections",
              r.returncode == 2 and "FAIL  RHYTHM 3" in r.stdout, r.stdout[:160])
        r = dial_run(p, "--html", os.path.join(examples, "dial-rhythm-varied.html"))
        # Source-only (no --rendered): the new display/full-bleed
        # WARN needs the motion section summary, so varied still
        # PASSes here. The rendered WARN is pinned in §4k probe 21.
        check("dial RHYTHM 3 passes varied sections",
              r.returncode == 0 and "PASS  RHYTHM 3" in r.stdout, r.stdout[:160])
        p = dial_proj("Dial: RHYTHM 1")
        r = dial_run(p, "--html", os.path.join(examples, "dial-rhythm-uniform.html"))
        check("dial RHYTHM 1 passes uniform sections",
              r.returncode == 0 and "PASS  RHYTHM 1" in r.stdout, r.stdout[:160])
        # MOTION via the probe (rendered page).
        motion_files = {}
        for fname in ("dial-motion-static.html", "dial-motion-rich.html"):
            mp = os.path.join(td, fname.replace(".html", ".motion.json"))
            rr = run(["node", os.path.join(scripts, "dial_motion.mjs"),
                      os.path.join(examples, fname), "--out", mp])
            motion_files[fname] = mp if rr.returncode == 0 else ""
        p = dial_proj("Dial: MOTION 3")
        r = dial_run(p, "--html", os.path.join(examples, "dial-motion-static.html"),
                     "--motion", motion_files["dial-motion-static.html"])
        check("dial MOTION 3 fails static page",
              r.returncode == 2 and "FAIL  MOTION 3" in r.stdout, r.stdout[:160])
        r = dial_run(p, "--html", os.path.join(examples, "dial-motion-rich.html"),
                     "--motion", motion_files["dial-motion-rich.html"])
        # 2026-12-06 (dials as counterweight): rich now WARNs at
        # MOTION 3 — 7 animations but one @keyframes name
        # (animationNames 1; measured on the calibration corpus).
        # WARN, not FAIL, so the run still exits 0.
        check("dial MOTION 3 warns rich motion (one choreography repeated)",
              r.returncode == 0 and "WARN  MOTION 3" in r.stdout, r.stdout[:160])
        p = dial_proj("Dial: MOTION 1")
        r = dial_run(p, "--html", os.path.join(examples, "dial-motion-rich.html"),
                     "--motion", motion_files["dial-motion-rich.html"])
        check("dial MOTION 1 fails scroll-driven page",
              r.returncode == 2 and "FAIL  MOTION 1" in r.stdout, r.stdout[:160])
        # ENERGY via the rendered styles inventory.
        styles_files = {}
        for fname in ("dial-energy-flat.html", "dial-energy-bold.html"):
            rd = os.path.join(td, fname.replace(".html", ".render"))
            os.makedirs(rd, exist_ok=True)
            rr = run(["node", os.path.join(scripts, "render_dump.mjs"),
                      os.path.join(examples, fname),
                      "--out", os.path.join(rd, "rendered.html"),
                      "--styles-out", os.path.join(rd, "rendered-styles.txt")])
            styles_files[fname] = (os.path.join(rd, "rendered-styles.txt")
                                   if rr.returncode == 0 else "")
        p = dial_proj("Dial: ENERGY 3")
        r = dial_run(p, "--html", os.path.join(examples, "dial-energy-flat.html"),
                     "--styles", styles_files["dial-energy-flat.html"])
        check("dial ENERGY 3 fails flat hierarchy",
              r.returncode == 2 and "FAIL  ENERGY 3" in r.stdout, r.stdout[:160])
        p = dial_proj("Dial: ENERGY 1")
        r = dial_run(p, "--html", os.path.join(examples, "dial-energy-bold.html"),
                     "--styles", styles_files["dial-energy-bold.html"])
        check("dial ENERGY 1 warns on bold build",
              r.returncode == 0 and "WARN  ENERGY 1" in r.stdout, r.stdout[:160])
        # ship_gate integration: consistent dials PASS, mismatched
        # dials FAIL (full gate runs; only the dial line is asserted).
        dial_proj_dir = os.path.join(td, "dialproj")
        os.makedirs(dial_proj_dir, exist_ok=True)
        shutil.copy(os.path.join(examples, "dial-rhythm-uniform.html"),
                    os.path.join(dial_proj_dir, "index.html"))
        with open(os.path.join(dial_proj_dir, "DESIGN.md"), "w") as fh:
            fh.write("# P\n\nDial: RHYTHM 1\n")
        r = run([sys.executable, os.path.join(scripts, "ship_gate.py"), dial_proj_dir])
        check("ship_gate dial step passes consistent dials",
              "PASS  liveliness dials" in r.stdout, r.stdout[:300])
        with open(os.path.join(dial_proj_dir, "DESIGN.md"), "w") as fh:
            fh.write("# P\n\nDial: ENERGY 3 / RHYTHM 3 / MOTION 3\n")
        r = run([sys.executable, os.path.join(scripts, "ship_gate.py"), dial_proj_dir])
        check("ship_gate dial step fails mismatched dials",
              "FAIL  liveliness dials" in r.stdout, r.stdout[:300])

    # 4h. stop hook gate (slice 2026-12-05): the ship gate runs as
    # a tripwire when the agent stops. The plugin Stop hook runs
    # the fast gate and blocks with {"decision": "block"}; in Muse
    # mode.py stop runs the full gate and refuses to stop on FAIL.
    # Rounds are counted from changes (round_key = project +
    # waivers + options); max 3; the 4th closes the build OPEN.
    # Waivers live in .slopbane/waivers.json (one per finding,
    # max 5, reason 12+ chars). The one held warning is dial
    # MOTION 1 WARN (declared hover-only, nothing transitions).
    from datetime import datetime as _dt, timedelta as _td, timezone as _tz

    def find_hook():
        # Layout-independent hook lookup: walk up from the skill dir
        # looking for hooks/hook_stop_gate.py. Repo layout has it at
        # <repo>/hooks/; an installed skill copy (e.g. ~/.agents/skills/)
        # has no sibling hooks/ dir, so the hook is absent there and
        # hook-calling probes SKIP (see hook_missing). Never hardcode
        # a repo path: this must work on any machine.
        cur = os.path.normpath(scripts)
        for _ in range(6):
            cand = os.path.join(cur, "hooks", "hook_stop_gate.py")
            if os.path.isfile(cand):
                return cand
            parent = os.path.dirname(cur)
            if parent == cur:
                break
            cur = parent
        return None

    hook_path = find_hook()
    hook = [py, hook_path] if hook_path else None
    hook_missing = ("hook not installed in this layout "
                    "(no hooks/hook_stop_gate.py above the skill dir)")
    repo_root = os.path.normpath(os.path.join(scripts, "..", "..", ".."))
    mode = [py, os.path.join(scripts, "mode.py")]
    MIN_DESIGN = ("---\n"
                  "colors:\n"
                  "  ground: { value: \"#ffffff\", job: \"page ground\" }\n"
                  "  ink: { value: \"#111111\", job: \"text\" }\n"
                  "  accent: { value: \"#2563eb\", job: \"single accent\" }\n"
                  "typography:\n"
                  "  display: { value: \"system-ui\", substitute: \"system-ui\", job: \"display type, system stack\" }\n"
                  "  body: { value: \"system-ui\", substitute: \"system-ui\", job: \"body type, system stack\" }\n"
                  "spacing:\n"
                  "  section: { value: \"24px\", job: \"section padding\" }\n"
                  "rounded:\n"
                  "  card: { value: \"4px\", job: \"card radius\" }\n"
                  "---\n\n# P\n\n## Product direction\n\n- Audience: test\n"
                  "- Primary action: test\n\n## Visual traits\n\n"
                  "- Trait one\n- Trait two\n- Trait three\n\n"
                  "## Material system\n\n- Type voice: system-ui\n\n"
                  "## Signature decisions\n\n- Specific decision one.\n\n"
                  "## Known gaps\n\n- Minimal probe record: states beyond the happy path are not covered.\n\n"
                  "## References\n\n- https://example.com/\n")
    # Anti-stiffness record (v1.9.0) shared by the design_gate probe
    # fixtures: provenance classes, taste profile, identity lines.
    ANTI_STIFFNESS_RECORD = (
        "## Reference provenance\n"
        "- https://a.example shipped, visual-system reference: split hero composition, product photo imagery, cart interaction, price content.\n"
        "- https://b.example shipped, visual-system reference: split hero composition, product photo imagery, cart interaction, price content.\n"
        "- https://c.example shipped, visual-system reference: split hero composition, product photo imagery, cart interaction, price content.\n"
        "Taste profile: synthetic probe fixture; no owner profile, direction delegated.\n"
        "Product ritual: the owner checks the price chip, then pays from saldo.\n"
        "Not copied from reference: the reference card grid composition; the split hero leads instead.\n"
        "Empty state: the crate shows three starter records and one add action.\n"
        "Loading state: skeleton rows hold the list height while records load.\n"
        "Error state: the failed sync names the record and offers retry.\n"
        "Success state: the saved record lands at the top of the crate.\n"
        "Signature interaction: the record disc spins on hover of the player bar, 300ms ease-out.\n"
        "Hero imagery: product object, the record shown whole on the platter.\n"
        "## Synthesis matrix\n"
        "- Ref A: taken object composition; developed ritual surface; refused storefront grid.\n"
        "- Ref B: taken proof order; developed beside object; refused promo march.\n"
        "- Ref C: taken booking interaction; developed counter transaction; refused account wall.\n"
        "Upgrade thesis: combined version does the ritual better than each reference because object proof and transaction share one surface.\n"
        "Physical structure: the counter transaction ritual is the layout.\n"
        "Palette source: the counter wood, painted wall and metal rail of the place itself.\n"
        "Physical continuity: the same counter surface carries every section throughout scroll, objects rest on it beside the transaction.\n"
        "Real evidence assets: screenshot counter-booking.png from live build; photo etalase-pagi.jpg of the place.\n"
        "Section rhythm variation: full-bleed object opening, dense editorial list proof, calm single object booking, asymmetric overlap close.\n"
        "Screenshot critique: pending first render; hero and full page vs benchmarks, stiff points named, rebuild decision.\n"
        "Owner eye loop: first render is a draft; screenshot hero and full page compared against references and benchmarks; owner verdict pending.\n")
    MINI_SLOP = (
        "<!doctype html><html><head><title>Slop</title>"
        "<style>.hero{background:linear-gradient(135deg,#7c3aed,#ec4899);"
        "color:#fff;padding:80px;text-align:center}</style></head><body>"
        "<div class=\"hero\"><h1>\U0001F680 Welcome to the Future \U00002728</h1>"
        "<p>The best platform ever. Amazing features. Incredible results.</p>"
        "<button>Get Started Free</button></div>"
        "<section><h2>Why Choose Us?</h2>"
        "<div class=\"card\"><h3>\U0001F680 Fast</h3><p>Blazing fast performance.</p></div>"
        "<div class=\"card\"><h3>\U00002728 Beautiful</h3><p>Stunning design.</p></div>"
        "<div class=\"card\"><h3>\U0001F512 Secure</h3><p>Enterprise-grade security.</p></div>"
        "</section></body></html>\n")
    SCAFFOLD_DESIGN = """---
colors:
  ground: { value: "#f6f7fb", job: "page ground" }
  ink: { value: "#131722", job: "text" }
  muted: { value: "#5b6577", job: "secondary text" }
  accent: { value: "#2563eb", job: "primary accent" }
  accent-2: { value: "#7c3aed", job: "gradient end" }
  accent-3: { value: "#38bdf8", job: "secondary accent" }
  tint: { value: "#dbe7fb", job: "pale blue tint" }
  warning: { value: "#f59e0b", job: "warning chip" }
  error: { value: "#ef4444", job: "alert chip" }
  success: { value: "#059669", job: "ok chip" }
  info: { value: "#84cc16", job: "trail condition chip" }
  card: { value: "#ffffff", job: "card surface" }
typography:
  display: { value: "Plus Jakarta Sans", substitute: "Plus Jakarta Sans", job: "display type, open font" }
  body: { value: "Plus Jakarta Sans", substitute: "Plus Jakarta Sans", job: "body type, open font" }
  h1: { value: "34px", job: "hero heading size" }
  base: { value: "15px", job: "body size" }
  small: { value: "13px", job: "caption size" }
spacing:
  section: { value: "24px", job: "section padding" }
  card: { value: "20px", job: "card padding" }
  grid-gap: { value: "24px", job: "grid gap" }
rounded:
  card: { value: "16px", job: "card radius" }
  pill: { value: "99px", job: "pill radius" }
---

# Trailhead Supply \u2014 clean-modern (kit-list spec-sheet store)

Direction decision: delegated \u2014 kit-list spec-sheet store, not a hero-led storefront. The store sells the kit list, not the lifestyle.

## Product direction

- Audience: hikers buying rain gear for Indonesian volcano routes (Rinjani via Sembalun).
- Primary action: pick a kit from the list and check the spec sheet, then order.
- States: kit list, route profile, spec table, order.

## Visual traits

- Sticky translucent header with blur over a light ground (#f6f7fb).
- Gradient lede (brand blue #2563eb to violet #7c3aed) with a white route card carrying an elevation chart.
- Spec table as the product: rows of kit items with weight, price and rating, not cards.
- Status chips in amber #f59e0b, red #ef4444, green #059669 and lime #84cc16 for stock and trail conditions.
- Sky #38bdf8 and pale blue #dbe7fb as secondary accents on the route card.

## Material system

- Type voice: Plus Jakarta Sans, system-ui.
- Ground #f6f7fb, ink #131722, muted #5b6577; brand #2563eb, violet #7c3aed.
- Cards: white #ffffff, radius 16px, shadow 0 10px 24px rgba ink at 20%.
- Buttons: radius 99px pills, padding 12px 24px.


## Signature decisions

- Kit-list layout: the store is a 1080px 2-column grid (1fr + 320px rail); the spec table is the product, not a 3-card grid.
- Gradient lede 120deg from #2563eb to #7c3aed with a white 16px-radius route card overlapping the gradient edge.
- Elevation chart as an inline SVG inside the route card, captioned in 13px bold ink.
- Sticky header with rgba(255,255,255,.72) blur 10px and a 2px ink 6% bottom border.
- Status chips in 4 hues (#f59e0b, #ef4444, #059669, #84cc16) for stock and trail conditions.

## Seed layout consequence

- The kit-list seed moved the nav to a sticky top bar and put the spec table first: the hero is a 24px lede band, not a full viewport, and the 320px rail carries the route card.

## Reference skeletons

- saas-landing: hero section card section card section
- ticketing: nav hero section table footer

## References

- https://www.rei.com/
- https://www.patagonia.com/
- https://www.backcountry.com/

## Reference provenance

- https://www.rei.com/ shipped, visual-system reference: live outdoor retailer.
- https://www.patagonia.com/ shipped, visual-system reference: live outdoor retailer.
- https://www.backcountry.com/ shipped, visual-system reference: live outdoor retailer.

Taste profile: clean modern retail, spec-led pages the owner accepted before; no experiment declared.
Product ritual: a hiker writes the kit list on paper, then checks each item against its spec sheet before ordering.
Not copied from reference: the hero-led storefront composition of the reference retailers; the kit list leads instead.

## States
Empty state: not applicable (static fixture; the kit list is fixed content, no data load)
Loading state: not applicable (static fixture; nothing fetches)
Error state: not applicable (static fixture; the order action is not wired here)
Success state: not applicable (static fixture; no order completes here)
Signature interaction: not applicable (static fixture with no script; the route card overlap is the visual peak)

Note: the reference screenshots in .slopbane/refs/ are stand-ins, renders of the repo's own docs/showcase/ticketing.html, labelled as such. Live reference screenshots cannot be captured in this sandbox (Chrome here cannot reach the internet).

## Taken / developed / refused

- Taken: spec-table-as-product from the reference retailers; sticky translucent header.
- Developed: gradient lede with overlapping white route card; elevation-chart SVG caption.
- Refused: hero-led 3-card storefront grid; dark ground.

## Anti-stack composition

Composition arc: see the kit list -> check the spec table -> read the route card -> order.
Dominant object: the route card carrying the elevation chart, overlapping the gradient lede edge.
Wow moment: none - static fixture, no script; the peak is the gradient lede with the overlapping route card.
Thread: none - the gradient lede and the route card are separate elements, not one continuous element; the spec table carries the page.

## Known gaps

- Reference screenshots are stand-ins rendered from repo example pages; live retailer pages were not captured in this sandbox.
- Static fixture with no script: the order flow and stock states beyond the chips are not built or tested.
"""
    with tempfile.TemporaryDirectory() as td:
        def gs_run(code, proj=None):
            cmd = [py, "-c",
                   "import sys, os; sys.path.insert(0, " + repr(scripts) + "); "
                   "import gate_state\n" + code]
            if proj is not None:
                cmd.append(proj)
            return run(cmd)

        def hook_run(proj, payload=None, extra=None):
            data = json.dumps(payload if payload is not None else {"cwd": proj})
            return subprocess.run(hook + (extra or []), input=data,
                                  capture_output=True, text=True, timeout=120)

        def run_catch(cmd, **kw):
            try:
                return run(cmd, **kw)
            except subprocess.TimeoutExpired:
                return None

        def mkproj(name, design, html_file=None, html_text=None):
            proj = os.path.join(td, name)
            os.makedirs(proj, exist_ok=True)
            with open(os.path.join(proj, "DESIGN.md"), "w") as fh:
                fh.write(design)
            if html_file:
                shutil.copy(html_file, os.path.join(proj, "index.html"))
            elif html_text is not None:
                with open(os.path.join(proj, "index.html"), "w") as fh:
                    fh.write(html_text)
            return proj

        def gate_state_of(proj):
            path = os.path.join(proj, ".slopbane", "gate-state.json")
            if not os.path.isfile(path):
                return None
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)

        def session_of(proj):
            path = os.path.join(proj, ".slopbane", "session.json")
            if not os.path.isfile(path):
                return {}
            try:
                with open(path, encoding="utf-8") as fh:
                    return json.load(fh)
            except (OSError, json.JSONDecodeError, ValueError):
                return {}

        def block_reason(stdout):
            try:
                block = json.loads(stdout)
                return block if block.get("decision") == "block" else None
            except (json.JSONDecodeError, ValueError):
                return None

        # 1. gate_state hashes: stable, change on edit, change on waiver.
        p = mkproj("h1", MIN_DESIGN,
                   html_file=os.path.join(examples, "clean-sample.html"))
        r = gs_run("""
PROJ = sys.argv[1]
h1 = gate_state.project_hash(PROJ)
assert h1 == gate_state.project_hash(PROJ), "hash must be stable"
open(os.path.join(PROJ, "index.html"), "a").write("<!-- x -->\\n")
assert gate_state.project_hash(PROJ) != h1, "hash must change on edit"
opts = gate_state.options_string(10, 25, 40, fast=True)
k1 = gate_state.round_key(h1, gate_state.waivers_hash(gate_state.waivers_path(PROJ)), opts)
os.makedirs(gate_state.slopbane_dir(PROJ), exist_ok=True)
open(gate_state.waivers_path(PROJ), "w").write('[{"step": "2", "finding": "emoji-icon", "target": "index.html", "reason": "documented exception here"}]')
k2 = gate_state.round_key(h1, gate_state.waivers_hash(gate_state.waivers_path(PROJ)), opts)
assert k2 != k1, "round key must change when waivers change"
print("hashes OK")
""", p)
        check("gate_state hashes stable, change on edit and on waiver change",
              r.returncode == 0 and "hashes OK" in r.stdout,
              (r.stdout + r.stderr)[:200])
        # 2. waiver validation: short reason, 6th entry, gate-integrity
        # finding, duplicate finding+target rejected; a valid one passes.
        r = gs_run("""
PROJ = sys.argv[1]
def errs(w, proj=None):
    return gate_state.validate_waivers(w, proj)
short = [{"step": "2", "finding": "emoji-icon", "target": "index.html", "reason": "too short"}]
assert errs(short), "short reason must be rejected"
many = [{"step": "2", "finding": "f" + str(i), "target": "index.html", "reason": "documented exception here"} for i in range(6)]
assert errs(many), "sixth waiver must be rejected"
bad = [{"step": "2", "finding": "baseline-edit", "target": "index.html", "reason": "documented exception here"}]
assert errs(bad), "gate-integrity finding must be rejected"
dup = [{"step": "2", "finding": "emoji-icon", "target": "index.html", "reason": "documented exception one"},
       {"step": "2b", "finding": "EMOJI_ICON", "target": "index.html", "reason": "documented exception two"}]
assert errs(dup), "duplicate finding+target must be rejected"
good = [{"step": "2", "finding": "emoji-icon", "target": "index.html", "reason": "documented exception here"}]
assert not errs(good), "valid waiver must pass: " + str(errs(good))
missing = [{"step": "2", "finding": "emoji-icon", "target": "nope.html", "reason": "documented exception here"}]
assert errs(missing, PROJ), "missing target must be rejected"
print("waivers OK")
""", p)
        check("gate_state waiver validation (short/6th/non-waivable/duplicate/valid)",
              r.returncode == 0 and "waivers OK" in r.stdout,
              (r.stdout + r.stderr)[:200])
        # 3. round machine + valves, unit level.
        r = gs_run("""
s = gate_state.default_state(sys.argv[1])
assert gate_state.advance_round(s, "k1") == "new-round" and s["round"] == 1
assert gate_state.advance_round(s, "k1") == "free-stop" and s["round"] == 1
assert gate_state.advance_round(s, "k1") == "block-again" and s["round"] == 1
assert gate_state.advance_round(s, "k1") == "block-again" and s["round"] == 1
assert gate_state.advance_round(s, "k1") == "new-round" and s["round"] == 2
assert gate_state.advance_round(s, "k2") == "new-round" and s["round"] == 3
s["blocks"] = 7
assert gate_state.check_valves(s), "block cap must trip at rounds+4"
s["blocks"] = 0
import datetime
s["last_stop_at"] = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=25)).isoformat()
assert gate_state.check_valves(s), "idle over 24h must trip"
s["last_stop_at"] = None
s["hook_time_ms"] = 570000
assert gate_state.check_valves(s), "session budget must trip"
s["hook_time_ms"] = 0
assert not gate_state.check_valves(s), "clean state must pass valves"
print("rounds OK")
""", td)
        check("gate_state round machine + valves (block cap/idle/budget)",
              r.returncode == 0 and "rounds OK" in r.stdout,
              (r.stdout + r.stderr)[:200])
        # 4. hook allows with no build.
        empty = os.path.join(td, "empty")
        os.makedirs(empty, exist_ok=True)
        if hook is None:
            skip("hook allows with no build (no DESIGN.md)", hook_missing)
        else:
            r = hook_run(empty, {"cwd": empty})
            check("hook allows with no build (no DESIGN.md)",
                  r.returncode == 0 and r.stdout.strip() == "", r.stdout[:120])
        # 5. hook allows on crash.
        if hook is None:
            skip("hook allows on crash (bad skill dir)", hook_missing)
        else:
            r = hook_run(None, {"cwd": td}, extra=["--skill-dir", "/nonexistent"])
            check("hook allows on crash (bad skill dir)",
                  r.returncode == 0 and r.stdout.strip() == "",
                  r.stdout[:120] + r.stderr[:120])
        # 6. hook blocks a slop build (round 1).
        slop = mkproj("slop", MIN_DESIGN,
                      html_file=os.path.join(examples, "slop-sample.html"))
        if hook is None:
            skip("hook blocks a slop build (round 1)", hook_missing)
        else:
            r = hook_run(slop)
            block = block_reason(r.stdout)
            st = gate_state_of(slop)
            check("hook blocks a slop build (round 1)",
                  r.returncode == 0 and block is not None
                  and "SHIP GATE: FAIL" in block.get("reason", "")
                  and st is not None and st.get("status") == "armed"
                  and st.get("round") == 1 and st.get("blocks", 0) == 1,
                  r.stdout[:160])
        # 7. hook allows after the fix (round 2, PASS).
        if hook is None:
            skip("hook allows after the fix (round 2, PASS)", hook_missing)
        else:
            shutil.copy(os.path.join(examples, "clean-sample.html"),
                        os.path.join(slop, "index.html"))
            r = hook_run(slop)
            st = gate_state_of(slop)
            check("hook allows after the fix (round 2, PASS)",
                  r.returncode == 0 and r.stdout.strip() == ""
                  and st is not None and st.get("status") == "pass"
                  and st.get("round") == 2, r.stdout[:160])
        # 8. held warning: MOTION 1 WARN blocks, then a waiver allows.
        # clean-sample has no motion and no other finding, so the
        # held warning is the only block (fail_count 1).
        held = mkproj("held", "# P\n\nDial: MOTION 1\n" + MIN_DESIGN[4:],
                      html_file=os.path.join(examples, "clean-sample.html"))
        if hook is None:
            skip("hook holds dial MOTION 1 WARN as FAIL", hook_missing)
            skip("hook allows MOTION 1 WARN once waived", hook_missing)
        else:
            r = hook_run(held)
            block = block_reason(r.stdout)
            check("hook holds dial MOTION 1 WARN as FAIL",
                  r.returncode == 0 and block is not None
                  and "SHIP GATE: FAIL 1 " in block.get("reason", "")
                  and "MOTION-1" in block.get("reason", ""), r.stdout[:200])
            # The hook creates held/.slopbane/ on its run; makedirs
            # anyway so a hook failure can never crash this probe
            # with FileNotFoundError (installed-layout crash, 2026-12-05).
            os.makedirs(os.path.join(held, ".slopbane"), exist_ok=True)
            with open(os.path.join(held, ".slopbane", "waivers.json"), "w") as fh:
                json.dump([{"step": "2c", "finding": "MOTION-1", "target": "index.html",
                            "reason": "documented exception here"}], fh)
            r = hook_run(held)
            st = gate_state_of(held)
            check("hook allows MOTION 1 WARN once waived",
                  r.returncode == 0 and r.stdout.strip() == ""
                  and st is not None and st.get("status") == "pass", r.stdout[:160])
        # 9. fast subset only: fast PASS where the full gate cannot
        # (no reference screenshots, so design_gate --strict fails).
        sub = mkproj("sub", SCAFFOLD_DESIGN,
                     html_file=os.path.join(examples, "clean-modern.html"))
        r = run([py, os.path.join(scripts, "ship_gate.py"), "--fast", "--json", sub])
        try:
            fast = json.loads(r.stdout)
            fast_pass = fast.get("verdict") == "PASS"
        except (json.JSONDecodeError, ValueError):
            fast_pass = False
        r2 = run([py, os.path.join(scripts, "design_gate.py"), sub, "--strict"])
        check("fast gate passes where the full gate cannot (no refs)",
              r.returncode == 0 and fast_pass and r2.returncode == 2,
              r.stdout[:120])
        # 10. --done closes on user words, rejects short words.
        r = run([py, os.path.join(scripts, "ship_gate.py"), "--done", "ok", slop])
        short_ok = r.returncode == 2
        r = run([py, os.path.join(scripts, "ship_gate.py"), "--done",
                 "cukup, lanjut ke deploy", slop])
        st = gate_state_of(slop)
        check("ship_gate --done closes on user words, rejects short words",
              short_ok and r.returncode == 0 and st is not None
              and st.get("status") == "done"
              and st.get("closed_words") == "cukup, lanjut ke deploy",
              r.stdout[:120])
        # 11. mode stop refuses while the full gate FAILs.
        mini = mkproj("mini", MIN_DESIGN, html_text=MINI_SLOP)
        run(mode + ["init", mini])
        r = run_catch(mode + ["stop", mini])
        sess = session_of(mini)
        check("mode stop refuses while the full gate FAILs",
              r is not None and r.returncode == 1
              and sess.get("status") == "active"
              and sess.get("gate_verdict") == "fail",
              (r.stdout[:160] if r else "timeout"))
        # 12. mode stop with no build records off and stops.
        nb = mkproj("nb", MIN_DESIGN)
        run(mode + ["init", nb])
        r = run(mode + ["stop", nb])
        sess = session_of(nb)
        check("mode stop records off with no build and stops",
              r.returncode == 0 and sess.get("status") == "stopped"
              and sess.get("gate_verdict") == "off", r.stdout[:120])
        # 13. hook round end-to-end: 4 stops without a fix close OPEN.
        op = mkproj("open", MIN_DESIGN,
                    html_file=os.path.join(examples, "slop-sample.html"))
        if hook is None:
            skip("hook closes the build OPEN after 3 rounds without a fix",
                 hook_missing)
        else:
            opened = False
            last_out = ""
            for i in range(4):
                if i:
                    with open(os.path.join(op, "index.html"), "a") as fh:
                        fh.write("<!-- edit " + str(i) + " -->\n")
                r = hook_run(op)
                last_out = r.stdout
                if "GATE: OPEN" in r.stdout:
                    opened = True
                    break
            st = gate_state_of(op)
            r5 = hook_run(op)
            check("hook closes the build OPEN after 3 rounds without a fix",
                  opened and st is not None and st.get("status") == "open"
                  and st.get("round", 0) == 4
                  and r5.returncode == 0 and r5.stdout.strip() == "",
                  last_out[:160])
        # 14. idle valve: a build idle over 24h is allowed to stop.
        idle = mkproj("idle", MIN_DESIGN,
                      html_file=os.path.join(examples, "slop-sample.html"))
        if hook is None:
            skip("hook allows after 24h idle (valve)", hook_missing)
        else:
            hook_run(idle)
            st = gate_state_of(idle)
            assert st is not None and st.get("blocks", 0) == 1
            st["last_stop_at"] = (_dt.now(_tz.utc) - _td(hours=25)).isoformat()
            # Same makedirs guard as probe 8: the hook creates
            # idle/.slopbane/, but never crash if it did not.
            os.makedirs(os.path.join(idle, ".slopbane"), exist_ok=True)
            with open(os.path.join(idle, ".slopbane", "gate-state.json"), "w") as fh:
                json.dump(st, fh)
            r = hook_run(idle)
            check("hook allows after 24h idle (valve)",
                  r.returncode == 0 and r.stdout.strip() == "", r.stdout[:160])
        # 15. mode stop records PASS and stops after the full gate.
        # The lead reference lives in <repo>/docs/, so an installed
        # skill copy has no showcase file and this probe SKIPs there.
        ticketing = os.path.join(repo_root, "docs", "showcase", "ticketing.html")
        if not os.path.isfile(ticketing):
            skip("mode stop records PASS and stops after the full gate",
                 "no showcase reference in this layout "
                 "(docs/showcase/ticketing.html absent)")
        else:
            p15 = mkproj("p15", SCAFFOLD_DESIGN,
                         html_file=os.path.join(examples, "clean-modern.html"))
            refs = os.path.join(p15, ".slopbane", "refs")
            os.makedirs(refs, exist_ok=True)
            r = run([py, "-c",
                     "import sys; sys.path.insert(0, " + repr(scripts) + "); "
                     "import ship_gate; print(ship_gate.capture_shot("
                     + repr(ticketing) + ", "
                     + repr(os.path.join(refs, "ref1.png")) + "))"])
            ref_ok = r.returncode == 0 and "(True," in r.stdout
            run(mode + ["init", p15])
            r = run_catch(mode + ["stop", p15])
            sess = session_of(p15)
            check("mode stop records PASS and stops after the full gate",
                  ref_ok and r is not None and r.returncode == 0
                  and sess.get("status") == "stopped"
                  and sess.get("gate_verdict") == "pass",
                  (r.stdout[:160] if r else "timeout"))

    # 4i. copy-lint (slice 2026-12-05): 4 new detector rules (slop-word,
    # stock-phrase, copy-residue, copy-brand-word) + copy_lint.py budget
    # devices + gate step 5c2b. The detector caps at 5 findings per rule
    # per file, so multi-form probes split across docs of 5 forms each.
    # NOTE: probe 2 uses "intricate lace", not the design's "intricate
    # lacework": the literal exception regex is \b(lace|...)\b and
    # "lacework" has no word boundary after "lace", so the source itself
    # fires on "lacework" (verified against copy-lint.mjs 2026-12-05).
    def clint(path):
        r = run([py, os.path.join(scripts, "copy_lint.py"), path])
        return r.returncode, r.stdout

    def rule_count4i(cmd, path, rule):
        r = run(cmd + ["--json", path])
        try:
            data = json.loads(r.stdout)
            return sum(1 for res in data["results"] for f in res["findings"]
                       if f["rule"] == rule)
        except Exception:
            return -1

    def clint_levels(stdout):
        # {"FAIL": {ids}, "WARN": {ids}, "INFO": {ids}} from copy_lint output.
        out = {"FAIL": set(), "WARN": set(), "INFO": set()}
        for line in stdout.splitlines():
            parts = line.split()
            if len(parts) >= 3 and parts[0] in out and line.startswith("  "):
                out[parts[0]].add(parts[1])
        return out

    with tempfile.TemporaryDirectory() as td:
        # 1. slop-word fires on the 45 new forms (10 representative,
        # 5 per doc: the 5-per-rule cap). Count = number of forms.
        p1a = os.path.join(td, "slop-word-a.html")
        open(p1a, "w").write(
            "<html><body>\n"
            "<p>A tapestry of ideas shapes our work.</p>\n"
            "<p>We are meticulous about every detail.</p>\n"
            "<p>A holistic approach to your workflow.</p>\n"
            "<p>Bespoke software for modern teams.</p>\n"
            "<p>Unleash your potential today.</p>\n"
            "</body></html>\n")
        check_parity("parity: slop-word fires on 5 forms (tapestry..unleash)", p1a, 25)
        check("slop-word fires 5 times on 5 forms (python)",
              rule_count4i(det, p1a, "slop-word") == 5)
        p1b = os.path.join(td, "slop-word-b.html")
        open(p1b, "w").write(
            "<html><body>\n"
            "<p>A supercharged experience awaits.</p>\n"
            "<p>A world-class platform for everyone.</p>\n"
            "<p>Nestled in the hills, our studio waits.</p>\n"
            "<p>Unparalleled quality, every single day.</p>\n"
            "<p>We garner feedback from every user.</p>\n"
            "</body></html>\n")
        check_parity("parity: slop-word fires on 5 forms (supercharged..garner)", p1b, 25)
        check("slop-word fires 5 times on 5 forms, second doc (python)",
              rule_count4i(det, p1b, "slop-word") == 5)

        # 2. slop-word silent on literal trade uses (all §5.5 cases +
        # realm/beacon kind-gated by site-kind=gaming). buzzword still
        # fires on the overlapping literal words (known FPs, §2.2).
        p2 = os.path.join(td, "slop-literals.html")
        open(p2, "w").write(
            "<html><head><meta name=\"site-kind\" content=\"gaming\"></head><body>\n"
            "<p>Bring a climbing harness for the via ferrata day.</p>\n"
            "<p>We stock bespoke tailoring for studio uniforms.</p>\n"
            "<p>Wear the seamless knit top.</p>\n"
            "<p>Class meets on the elevated terrace at sunrise.</p>\n"
            "<p>The reformer has a powerful 2,000 W motor.</p>\n"
            "<p>The loan note mentions leverage up to 1:30.</p>\n"
            "<p>The intricate lace on the studio curtain.</p>\n"
            "<p>The robust steel frame holds 200 kg.</p>\n"
            "<p>A tapestry weaving workshop runs on Sundays.</p>\n"
            "<p>Please unlock the door on your way out.</p>\n"
            "<p>The realm awaits every hero.</p>\n"
            "<p>Follow the beacon to the next quest.</p>\n"
            "</body></html>\n")
        check_parity("parity: slop-word silent on literal uses (score 25 = buzzword x5)", p2, 25)
        check("slop-word silent on literal uses (python)",
              "slop-word" not in rule_ids(det, p2))

        # 3. slop-word disjoint from buzzword: the 18 buzzword forms
        # fire buzzword (capped at 5) and never slop-word.
        p3 = os.path.join(td, "buzzword-forms.html")
        forms3 = ["AI-Powered analytics", "Next-Gen platform", "Revolutionary design",
                  "Seamless workflow", "Cutting-Edge tools", "Game-Changer for teams",
                  "Supercharge your day", "Unlock your data", "Elevate your work",
                  "Empower your team", "Effortless setup", "Ultimate guide",
                  "Powerful engine", "Intelligent search", "Delve into the data",
                  "Leverage your assets", "Robust security", "Streamline your process"]
        open(p3, "w").write("<html><body>\n" +
                            "".join(f"<p>{f}.</p>\n" for f in forms3) +
                            "</body></html>\n")
        check_parity("parity: buzzword fires on its 18 forms, slop-word silent (score 25)", p3, 25)
        check("slop-word silent on buzzword forms (python)",
              "slop-word" not in rule_ids(det, p3)
              and "buzzword" in rule_ids(det, p3))

        # 4. copy-brand-word: brand "Elevate Pilates" (title + og:site_name)
        # fires once (advisory); slop-word stays silent inside the brand.
        p4 = os.path.join(td, "brand-word.html")
        open(p4, "w").write(
            "<html><head>\n"
            "<title>Elevate Pilates - Book a class</title>\n"
            "<meta property=\"og:site_name\" content=\"Elevate Pilates\">\n"
            "<meta property=\"og:image\" content=\"https://elevatepilates.studio/studio.jpg\">\n"
            "</head><body>\n<h1>Elevate Pilates</h1>\n"
            "<p>Small-group classes in a light studio.</p>\n"
            "</body></html>\n")
        check_parity("parity: copy-brand-word fires once on Elevate Pilates (score 16)", p4, 16)
        check("copy-brand-word fires once, slop-word silent on the brand (python)",
              rule_count4i(det, p4, "copy-brand-word") == 1
              and "slop-word" not in rule_ids(det, p4))

        # 5. stock-phrase fires on the 19 patterns (5/5/5/4 per doc: the
        # cap) and stays silent on the 6 patterns owned by old rules.
        s5 = ["In today's digital world, teams work differently.",
              "Unlock the potential of your team today.",
              "Harness the power of automation.",
              "The future of work is here.",
              "Join thousands of happy customers today.",
              "Trusted by teams worldwide.",
              "Ready to transform your workflow.",
              "An ever-evolving platform for modern teams.",
              "Your one-stop shop for everything.",
              "Take it to the next level.",
              "It's not just a tool, it's a revolution.",
              "Not only fast but also beautiful.",
              "Let's dive in and explore.",
              "It's worth noting that setup takes minutes.",
              "Get started in just a few clicks.",
              "We've got you covered, day and night.",
              "The possibilities are endless.",
              "Everything you need at your fingertips.",
              "Your finances made simple."]
        # 5a also fires buzzword ("Unlock") + slop-word ("harness the
        # power": "the" is a determiner, so harness is slop here).
        want5 = [35, 27, 27, 20]
        for i in range(4):
            chunk = s5[i * 5:(i + 1) * 5]
            p5 = os.path.join(td, f"stock-phrase-{chr(97 + i)}.html")
            open(p5, "w").write("<html><body>\n" +
                                "".join(f"<p>{s}</p>\n" for s in chunk) +
                                "</body></html>\n")
            check_parity(f"parity: stock-phrase fires on {len(chunk)} patterns (doc {chr(97 + i)})",
                         p5, want5[i])
            check(f"stock-phrase fires {len(chunk)} times, doc {chr(97 + i)} (python)",
                  rule_count4i(det, p5, "stock-phrase") == len(chunk))
        p5o = os.path.join(td, "stock-phrase-old.html")
        open(p5o, "w").write(
            "<html><body>\n"
            "<p>Say goodbye to manual work.</p>\n"
            "<p>Whether you're a beginner or a pro, start here.</p>\n"
            "<p>Look no further for your next tool.</p>\n"
            "<p>Imagine a world without paperwork.</p>\n"
            "<p>Here's the thing: it just works.</p>\n"
            "<p>Let that sink in for a moment.</p>\n"
            "</body></html>\n")
        check_parity("parity: stock-phrase silent on 6 old-rule patterns (score 14)", p5o, 14)
        check("stock-phrase silent on old-rule patterns (python)",
              "stock-phrase" not in rule_ids(det, p5o)
              and {"ai-opener", "imagine-opener", "throat-clearing"} <= rule_ids(det, p5o))

        # 6. copy-residue fires on chatbot residue (5 + 2 per doc: the
        # cap); lorem stays with lorem, [Company Name] with
        # placeholder-identity (copy-residue silent on both).
        r6 = ["Certainly! Here is the page you asked for.", "[NEED: hero image]",
              "Hello {{user}}, welcome back.", "Great question! Let us explain.",
              "I hope this helps you get started.", "Fill in [insert name] here.",
              "As an AI, I can help with that."]
        p6a = os.path.join(td, "residue-a.html")
        open(p6a, "w").write("<html><body>\n" +
                             "".join(f"<p>{s}</p>\n" for s in r6[:5]) +
                             "</body></html>\n")
        check_parity("parity: copy-residue fires on 5 residue patterns", p6a, 50)
        p6b = os.path.join(td, "residue-b.html")
        open(p6b, "w").write("<html><body>\n" +
                             "".join(f"<p>{s}</p>\n" for s in r6[5:]) +
                             "</body></html>\n")
        check_parity("parity: copy-residue fires on 2 residue patterns", p6b, 20)
        p6c = os.path.join(td, "residue-disjoint.html")
        open(p6c, "w").write(
            "<html><body>\n"
            "<p>Lorem ipsum dolor sit amet, consectetur adipiscing elit.</p>\n"
            "<p>Contact [Company Name] for details.</p>\n"
            "</body></html>\n")
        check_parity("parity: lorem + placeholder-identity only, residue silent (score 15)", p6c, 15)
        check("copy-residue silent on lorem and [Company Name] (python)",
              "copy-residue" not in rule_ids(det, p6c)
              and {"lorem", "placeholder-identity"} <= rule_ids(det, p6c))

        # 7. budget boundaries (copy_lint.py directly): below failAt =
        # WARN + exit 0; at failAt = FAIL + exit 2; exact device ids.
        p7low = os.path.join(td, "budget-low.html")
        open(p7low, "w").write(
            "<html><body>\n"
            "<h2>Fast. Reliable.</h2>\n<h2>Bold. Beautiful.</h2>\n"
            "<h2>Four tools, one platform</h2>\n<h2>Two screens, one flow</h2>\n"
            "<p>Warmth, not bulk. The room stays warm.</p>\n"
            "<p>It is built for speed, not show. The frame is light.</p>\n"
            "<p>We chose wood rather than plastic for the desk.</p>\n"
            "<p>Use the app instead of the paper form.</p>\n"
            "<p>No setup, no waiting. The tool opens at once.</p>\n"
            "<p>No noise, no clutter. The page stays calm.</p>\n"
            "<p>We build honestly and ship quietly every week.</p>\n"
            "<p>The work is done simply, with care and calm.</p>\n"
            "</body></html>\n")
        rc7low, out7low = clint(p7low)
        lv7low = clint_levels(out7low)
        check("copy_lint below failAt: 5 WARNs, exit 0",
              rc7low == 0 and not lv7low["FAIL"]
              and lv7low["WARN"] == {"copy-two-fragment", "copy-number-pair",
                                     "copy-contrast", "copy-negation", "copy-virtue"},
              out7low.splitlines()[0] if out7low else "")
        p7hi = os.path.join(td, "budget-hi.html")
        open(p7hi, "w").write(
            "<html><body>\n"
            "<h2>Fast. Reliable.</h2>\n<h2>Bold. Beautiful.</h2>\n<h2>Simple. Powerful.</h2>\n"
            "<h2>Four tools, one platform</h2>\n<h2>Two screens, one flow</h2>\n<h2>Three steps, one result</h2>\n"
            "<p>Warmth, not bulk. The room stays warm.</p>\n"
            "<p>It is built for speed, not show. The frame is light.</p>\n"
            "<p>We chose wood rather than plastic for the desk.</p>\n"
            "<p>Use the app instead of the paper form.</p>\n"
            "<p>The plan works without the usual fuss.</p>\n"
            "<p>No setup, no waiting. The tool opens at once.</p>\n"
            "<p>No noise, no clutter. The page stays calm.</p>\n"
            "<p>No ads, no tracking. The reader stays private.</p>\n"
            "<p>We build honestly and ship quietly every week.</p>\n"
            "<p>The work is done simply, with care and calm.</p>\n"
            "<p>It is actually ready, and the team stands by it.</p>\n"
            "</body></html>\n")
        rc7hi, out7hi = clint(p7hi)
        lv7hi = clint_levels(out7hi)
        check("copy_lint at failAt: 5 FAILs, exit 2",
              rc7hi == 2
              and lv7hi["FAIL"] == {"copy-two-fragment", "copy-number-pair",
                                    "copy-contrast", "copy-negation", "copy-virtue"},
              out7hi.splitlines()[0] if out7hi else "")

        # 8. WARN-only devices never FAIL, even at 5x (ing-rider 5,
        # since 3, response-time 3, puffery 5, reveal 5).
        p8 = os.path.join(td, "warn-only.html")
        open(p8, "w").write(
            "<html><body>\n"
            "<p>We ship daily, ensuring smooth delivery.</p>\n"
            "<p>The team works late, delivering on time.</p>\n"
            "<p>Our tools keep running, allowing fast work.</p>\n"
            "<p>The crew meets weekly, enabling shared notes.</p>\n"
            "<p>Designers sketch fast, helping new hires settle in.</p>\n"
            "<p>Our story began since 2019 and grew since 2020.</p>\n"
            "<p>We have been open since 2021.</p>\n"
            "<p>Support replies within 2 days.</p>\n"
            "<p>The page loads in under 24 hours.</p>\n"
            "<p>Help arrives within three business days.</p>\n"
            "<p>The hall serves as the town meeting point.</p>\n"
            "<p>The bridge stands as a local landmark.</p>\n"
            "<p>It was a pivotal moment for the team.</p>\n"
            "<p>A crucial step is testing the lock.</p>\n"
            "<p>The guide plays a key role in the tour.</p>\n"
            "<p>The secret? It fits in one bag.</p>\n"
            "<p>Why does this matter? Because it saves hours.</p>\n"
            "<p>One thing to know: the door locks itself.</p>\n"
            "<p>Here are 3 reasons to stay for lunch.</p>\n"
            "<p>We've added a new chapter to the guide.</p>\n"
            "</body></html>\n")
        rc8, out8 = clint(p8)
        lv8 = clint_levels(out8)
        check("copy_lint WARN-only devices: exit 0, no FAIL",
              rc8 == 0 and not lv8["FAIL"], out8.splitlines()[0] if out8 else "")
        check("copy_lint WARN-only devices: all 5 WARN ids present",
              {"copy-ing-rider", "copy-since", "copy-response-time",
               "copy-puffery", "copy-reveal"} <= lv8["WARN"],
              ",".join(sorted(lv8["WARN"])))

        # 9. stat-strip: a run of short number lines WARNs; a price,
        # a timetable and a single-unit column stay silent.
        p9 = os.path.join(td, "stat-strip.html")
        open(p9, "w").write(
            "<html><body>\n"
            "<h2>By the numbers</h2>\n"
            "<p>500</p>\n<p>10,000</p>\n<p>100,000</p>\n"
            "<p>The plan costs $49 per month, paid yearly.</p>\n"
            "<p>Doors open at 9:00 and close at 17:30.</p>\n"
            "<p>Mon 9-5</p>\n<p>Tue 9-5</p>\n<p>Wed 9-5</p>\n"
            "</body></html>\n")
        rc9, out9 = clint(p9)
        lv9 = clint_levels(out9)
        check("copy_lint stat-strip WARNs once, price/time/column silent",
              rc9 == 0 and lv9["WARN"] == {"copy-stat-strip"} and not lv9["FAIL"],
              out9.splitlines()[0] if out9 else "")

        # 10. cast + coined brand: Priya/Marcus WARN; a COINED brand
        # (Kestrel) FAILs; Fieldnote WARNs at most (design §2.4).
        p10a = os.path.join(td, "cast-kestrel.html")
        open(p10a, "w").write(
            "<html><head>\n"
            "<title>Kestrel Studio - Design that lasts</title>\n"
            "<meta property=\"og:site_name\" content=\"Kestrel Studio\">\n"
            "<meta property=\"og:image\" content=\"https://kestrel.studio/studio.jpg\">\n"
            "</head><body>\n<h1>Kestrel Studio</h1>\n"
            "<p>Priya and Marcus lead the studio team this season.</p>\n"
            "</body></html>\n")
        rc10a, out10a = clint(p10a)
        lv10a = clint_levels(out10a)
        check("copy_lint coined brand Kestrel FAILs, cast Priya/Marcus WARN",
              rc10a == 2 and lv10a["FAIL"] == {"copy-cast-company"}
              and "copy-cast" in lv10a["WARN"],
              out10a.splitlines()[0] if out10a else "")
        p10b = os.path.join(td, "cast-fieldnote.html")
        open(p10b, "w").write(
            "<html><head>\n"
            "<title>Fieldnote - A journal for the trail</title>\n"
            "<meta property=\"og:site_name\" content=\"Fieldnote\">\n"
            "<meta property=\"og:image\" content=\"https://fieldnote.journal/cover.jpg\">\n"
            "</head><body>\n<h1>Fieldnote</h1>\n"
            "<p>Priya and Marcus write the trail notes this season.</p>\n"
            "</body></html>\n")
        rc10b, out10b = clint(p10b)
        lv10b = clint_levels(out10b)
        check("copy_lint Fieldnote brand WARNs at most (never FAILs)",
              rc10b == 0 and not lv10b["FAIL"]
              and "copy-cast-company" in lv10b["WARN"]
              and "copy-cast" in lv10b["WARN"],
              out10b.splitlines()[0] if out10b else "")

        # 11. footer + year + exit codes: a sign-off line and a stale
        # copyright year WARN; a missing file exits 1; a clean page
        # exits 0 with the 0-finding summary line.
        p11 = os.path.join(td, "footer-year.html")
        open(p11, "w").write(
            "<html><body>\n"
            "<h1>About the studio</h1>\n"
            "<p>We make furniture by hand in a small workshop.</p>\n"
            "<p>Every piece is built to order and signed by its maker.</p>\n"
            "<footer><p>Made with care in Lisbon.</p><p>© 2020 The Studio.</p></footer>\n"
            "</body></html>\n")
        rc11, out11 = clint(p11)
        lv11 = clint_levels(out11)
        check("copy_lint footer sign-off + stale year WARN",
              rc11 == 0
              and lv11["WARN"] == {"copy-footer-signoff", "copy-stale-year"}
              and not lv11["FAIL"],
              out11.splitlines()[0] if out11 else "")
        p11c = os.path.join(td, "lint-clean.html")
        open(p11c, "w").write(
            "<html><body><h1>Clean page</h1>"
            "<p>Plain words, nothing borrowed.</p></body></html>\n")
        rc11c, out11c = clint(p11c)
        check("copy_lint clean page exits 0 with 0-finding summary",
              rc11c == 0 and "copy lint: 0 finding(s)" in out11c,
              out11c.splitlines()[0] if out11c else "")
        rc11m, _out11m = clint(os.path.join(td, "does-not-exist.html"))
        check("copy_lint missing file exits 1", rc11m == 1)

        # 12. gate wiring: the full ship_gate FAILs the slop fixture
        # at step 5c2b (and at 2/2b) and the copy_lint step PASSes the
        # clean fixture. Only the copy_lint step line is asserted:
        # the full gate also runs design_gate, divergence counterweight
        # and visual fingerprint, which a minimal copy-fixture project
        # cannot pass (thin DESIGN.md, simple convergent page), so a
        # whole-gate PASS assertion would test the scaffold, not the
        # copy-lint step. Full ship_gate PASS is verified separately
        # on clean-modern.html (see the slice verification log).
        # Full gates are slow (~60-130s each); the 180s harness
        # timeout applies (see run() above).
        for tag, fixture, want_fail in (
                ("sample", "copy-lint-sample.html", True),
                ("clean", "copy-lint-clean.html", False)):
            proj = os.path.join(td, f"gate-{tag}")
            os.makedirs(proj, exist_ok=True)
            with open(os.path.join(proj, "DESIGN.md"), "w") as fh:
                fh.write(MIN_DESIGN)
            shutil.copy(os.path.join(examples, fixture),
                        os.path.join(proj, "index.html"))
            try:
                rg = run([py, os.path.join(scripts, "ship_gate.py"), proj])
            except subprocess.TimeoutExpired:
                rg = None
            if want_fail:
                check("ship_gate FAILs copy-lint-sample at step 5c2b",
                      rg is not None and rg.returncode == 2
                      and "  FAIL  copy_lint (copy catalog + budgets)" in rg.stdout,
                      (rg.stdout[-160:] if rg else "timeout"))
            else:
                check("ship_gate copy_lint step passes copy-lint-clean",
                      rg is not None
                      and "  PASS  copy_lint (copy catalog + budgets)" in rg.stdout,
                      (rg.stdout[-160:] if rg else "timeout"))

    # 4j. looseness calibration (slice 2026-12-06): M1-M6. Each probe
    # pins one mechanism: the FP no longer fires AND the genuine
    # pattern still fires. check_parity pins score + finding identity
    # in Python, Go and Rust. Dose bars are the IMPLEMENTED bars
    # (buzzword purpose iff >=5 distinct visible forms OR density
    # >=10/1,000 visible words -- the design's ">=3 forms" was wrong:
    # stripe has 4 visible forms, so >=3 cannot separate; see the
    # calibration log, deviation D-1). Fuzz parity is the existing
    # probe at #20 (fuzz_parity.py, "0 mismatch"), not duplicated here.
    with tempfile.TemporaryDirectory() as td:
        def j_ids(cmd, path):
            r = run(cmd + ["--json", path])
            try:
                data = json.loads(r.stdout)
                return {f["rule"] for res in data["results"] for f in res["findings"]}
            except Exception:
                return {"parse-error"}

        def j_sev(cmd, path, rule):
            r = run(cmd + ["--json", path])
            try:
                data = json.loads(r.stdout)
                return {f["severity"] for res in data["results"]
                        for f in res["findings"] if f["rule"] == rule}
            except Exception:
                return {"parse-error"}

        def j_count(cmd, path, rule):
            r = run(cmd + ["--json", path])
            try:
                data = json.loads(r.stdout)
                return sum(1 for res in data["results"] for f in res["findings"]
                           if f["rule"] == rule)
            except Exception:
                return -1

        def j_snip(cmd, path, rule):
            r = run(cmd + ["--json", path])
            try:
                data = json.loads(r.stdout)
                return [f["snippet"] for res in data["results"] for f in res["findings"]
                        if f["rule"] == rule]
            except Exception:
                return ["parse-error"]

        def _long_clean(inject):
            # 50 varied paragraphs, ~1,500 visible words, for the M5
            # dose probes. inject maps a paragraph index to the phrase
            # that replaces "the migration report" there.
            paras = []
            for i in range(50):
                paras.append(
                    f"<p>Section {i}: the migration report lists every table that changed "
                    f"between schema version {i} and {i+1}, with row counts before and after. "
                    f"Tables that lost rows are marked and link to the archived rows for review.</p>")
            for idx, rep in inject.items():
                paras[idx] = paras[idx].replace("the migration report", rep)
            return "<html><body><h1>Manual</h1>" + "".join(paras) + "</body></html>\n"

        def _w(name, html):
            p = os.path.join(td, name)
            open(p, "w").write(html)
            return p

        # -- M1 count-up-stats: bare data-target="true" (scroll-snap)
        # is not a count-up; a real count-up still fires.
        check_parity("4j M1 count-up-stats silent on data-target scroll-snap",
                     _w("m1-countup-neg.html",
                        '<html><body><div data-target="true" class="snap">x</div>'
                        '<p>Scroll to the section you need.</p></body></html>\n'), 0)
        check_parity("4j M1 count-up-stats fires on a real count-up",
                     _w("m1-countup-pos.html",
                        '<html><body><span class="count-up" data-count="500">0</span></body></html>\n'), 1)
        # -- M1 binary-contrast: colloquial denial ("not exactly X, but
        # [instruction]") is not the "not X, but Y" formula; a determiner
        # Y still fires. (The neg fixture also fires buzzword on
        # "cutting edge" -- that is correct, the probe pins the score.)
        check_parity("4j M1 binary-contrast silent on colloquial denial",
                     _w("m1-binary-neg.html",
                        "<html><body><p>It is not exactly cutting edge, but just throw a screen "
                        "size in front of literally any utility to apply it at a specific "
                        "breakpoint.</p></body></html>\n"), 5)
        check_parity("4j M1 binary-contrast fires on not-just-X-but-Y",
                     _w("m1-binary-pos.html",
                        "<html><body><p>It is not just a tool, but a platform for the whole team.</p></body></html>\n"), 2)
        # -- M1 placeholder-identity: instructional phrases are not
        # placeholders; a standalone "Your Company" still fires.
        check_parity("4j M1 placeholder-identity silent on Start/Enter your company",
                     _w("m1-placeholder-neg.html",
                        '<html><body><p>Start your company today. Enter your company website below.</p></body></html>\n'), 0)
        check_parity("4j M1 placeholder-identity fires on standalone Your Company",
                     _w("m1-placeholder-pos.html",
                        '<html><body><label>Company <input type="text" placeholder="Your Company"></label></body></html>\n'), 5)
        # -- M1 lucide-stock: bare English words are not icon usage;
        # four component-tag icons still fire.
        check_parity("4j M1 lucide-stock silent on plain English words",
                     _w("m1-lucide-neg.html",
                        "<html><body><p>Bot abuse is blocked. Check all your details before you submit.</p></body></html>\n"), 0)
        check_parity("4j M1 lucide-stock fires on four component-tag icons",
                     _w("m1-lucide-pos.html",
                        "<html><body><Bot size={20}/><Rocket size={20}/><Sparkles size={20}/><Zap size={20}/></body></html>\n"), 6)
        # -- M1 stock-font-pair: substrings inside ordinary words are
        # not font names; a loaded stock pair still fires.
        check_parity("4j M1 stock-font-pair silent on Sorani/internationally/Internet",
                     _w("m1-font-neg.html",
                        "<html><body><p>Sorani is spoken internationally. The Internet connects us all.</p></body></html>\n"), 0)
        check_parity("4j M1 stock-font-pair fires on a loaded stock pair",
                     _w("m1-font-pos.html",
                        "<html><head><style>body{font-family:'Archivo',sans-serif}"
                        ".m{font-family:'IBM Plex Mono',monospace}</style></head>"
                        "<body><p>x</p></body></html>\n"), 1)
        # -- M1 pure-black-white: svg logo fills are not a chosen
        # surface; #000/#fff in the page's own <style> still fires
        # (a <style> block IS content-surface context -- 2026-12-06
        # fix, the absorbed-rules probe relies on it).
        check_parity("4j M1 pure-black-white silent on svg logo fills",
                     _w("m1-pbw-neg.html",
                        '<html><body><svg><path fill="var(--customerLogoColor, #000)" d="M0 0"/>'
                        '<path fill="#fff" d="M0 0"/></svg></body></html>\n'), 0)
        check_parity("4j M1 pure-black-white fires on #000/#fff in own style",
                     _w("m1-pbw-pos.html",
                        "<html><head><style>.a{color:#000;background:#fff}</style></head>"
                        "<body><p>x</p></body></html>\n"), 1)
        # -- M1 triad-copy: product/navigation lists are not adjective
        # triads; three genuine adjective triads still fire.
        check_parity("4j M1 triad-copy silent on product lists",
                     _w("m1-triad-neg.html",
                        "<html><body><p>Payments, Terminal, Connect, Radar, and Stripe Sigma.</p></body></html>\n"), 0)
        check_parity("4j M1 triad-copy fires on three adjective triads",
                     _w("m1-triad-pos.html",
                        "<html><body>"
                        "<p>Our editor is powerful, intuitive, and scalable.</p>"
                        "<p>The dashboard is fast, flexible, and reliable.</p>"
                        "<p>Support is friendly, responsive, and trusted.</p>"
                        "</body></html>\n"), 6)
        # -- M1 nested-cards: a BEM sub-element inside a card component
        # is not card-in-card nesting; real nesting still fires.
        check_parity("4j M1 nested-cards silent on BEM sub-elements",
                     _w("m1-nested-neg.html",
                        '<html><body><button class="modular-solutions-bento-card">'
                        '<div class="modular-solutions-bento-card__text">x</div></button></body></html>\n'), 1)
        check_parity("4j M1 nested-cards fires on real card-in-card nesting",
                     _w("m1-nested-pos.html",
                        '<html><body>\n<div class="card"><div class="card">x</div></div>\n'
                        "<p>card one</p>\n<p>card two</p>\n<p>card three</p>\n"
                        "<p>card four</p>\n<p>card five</p>\n<p>card six</p>\n</body></html>\n"), 5)
        # -- M1 numbered-sections: date strings are not section
        # numbering; "01/ Getting started" still fires.
        check_parity("4j M1 numbered-sections silent on date strings",
                     _w("m1-numbered-neg.html",
                        "<html><body><dl><dt>Date</dt><dd><span>03/28</span></dd></dl></body></html>\n"), 0)
        check_parity("4j M1 numbered-sections fires on section numbering",
                     _w("m1-numbered-pos.html",
                        "<html><body><h2>01/ Getting started</h2><h2>02/ Configuration</h2></body></html>\n"), 1)
        # -- M1 trusted-by: "backed by" needs a brand/number object;
        # "Trusted by 10K+ users" still fires.
        check_parity("4j M1 trusted-by silent on backed-by-a-framework",
                     _w("m1-trusted-neg.html",
                        "<html><body><p>Our service is backed by a robust compliance framework.</p></body></html>\n"), 5)
        check_parity("4j M1 trusted-by fires on Trusted by 10K+ users",
                     _w("m1-trusted-pos.html",
                        "<html><body><p>Trusted by 10K+ users</p></body></html>\n"), 2)
        # -- M1 img-no-size: CSS-class sizing counts as sized; an
        # <img> with no sizing at all still fires.
        check_parity("4j M1 img-no-size silent on CSS-class sizing",
                     _w("m1-imgsize-neg.html",
                        '<html><body><img src="a.png" alt="A chart" class="h-48 w-full"></body></html>\n'), 0)
        check_parity("4j M1 img-no-size fires on an unsized img",
                     _w("m1-imgsize-pos.html",
                        '<html><body><img src="a.png" alt="A chart"></body></html>\n'), 3)
        # -- M2 visible copy: copy rules must not fire on content that
        # exists only in <script>; file-level counts must not count it.
        check_parity("4j M2 copy rules silent on script-only copy",
                     os.path.join(examples, "script-only-copy.html"), 0)
        _sw = _w("m2-slopword-name.html",
                 '<html><body><p>Our world-class support team answers within the hour.</p>\n'
                 '<script>const t = "empowers every team";</script></body></html>\n')
        check("4j M2 slop-word names the visible form, not the script form",
              j_snip(det, _sw, "slop-word")
              and all("world-class" in s for s in j_snip(det, _sw, "slop-word"))
              and all("empowers" not in s for s in j_snip(det, _sw, "slop-word")),
              str(j_snip(det, _sw, "slop-word")))
        check_parity("4j M2 file-level counts ignore script payloads",
                     _w("m2-script-counts.html",
                        "<html><head><style>.a{color:#3b82f6}</style></head><body><p>Clean copy.</p>"
                        "<script>const c = 'bg-blue-500 text-red-500 border-green-500 ring-purple-500 "
                        "bg-amber-500 text-cyan-500 border-rose-500 ring-emerald-500';</script></body></html>\n"), 0)
        # -- M3 density: counting rules stay silent on a large clean
        # page and still fire on a small dense one.
        check_parity("4j M3 counting rules silent on large-clean",
                     os.path.join(examples, "large-clean.html"), 0)
        check("4j M3 counting rules still fire on dense vibe-sample",
              "tailwind-defaults" in j_ids(det, os.path.join(examples, "vibe-sample.html"))
              and "accent-sprawl" in j_ids(det, os.path.join(examples, "vibe-sample.html"))
              and j_sev(det, os.path.join(examples, "vibe-sample.html"), "tailwind-defaults") == {"purpose"})
        # -- M4 locality: centered-hero needs a centering ancestor of
        # the h1 itself, not classes scattered through the file.
        check_parity("4j M4 centered-hero silent when h1 is not centered",
                     _w("m4-hero-neg.html",
                        '<html><body><div class="text-center">x</div><div class="justify-center">y</div>'
                        "<h1>Title</h1><p>text</p></body></html>\n"), 0)
        check_parity("4j M4 centered-hero fires when the h1 container is centered",
                     _w("m4-hero-pos.html",
                        '<html><body><div class="text-center justify-center"><h1>Hi</h1></div></body></html>\n'), 1)
        # -- M5 dose: below the bar the copy purpose rules are advisory,
        # above it they stay purpose. Bars are the implemented ones
        # (buzzword >=5 forms or >=10/1,000 words; slop-word >=2 forms
        # or >=3/1,000; generic-cta >=2 forms).
        check_parity("4j M5 buzzword advisory on 2 forms in 1,500 words",
                     _w("m5-buzzword-low.html",
                        _long_clean({10: "the cutting edge migration report",
                                     20: "the seamless migration report"})), 1)
        check("4j M5 buzzword purpose on 5 dense forms",
              j_sev(det, _w("m5-buzzword-high.html",
                            "<html><body><p>Revolutionary, seamless, cutting edge, effortless, game-changing.</p></body></html>\n"),
                    "buzzword") == {"purpose"})
        check_parity("4j M5 slop-word advisory on 1 form in 1,500 words",
                     _w("m5-slopword-low.html",
                        _long_clean({10: "the world-class migration report"})), 1)
        check("4j M5 slop-word purpose on vibe-sample (2 forms, 8.4/1,000)",
              j_sev(det, os.path.join(examples, "vibe-sample.html"), "slop-word") == {"purpose"})
        check_parity("4j M5 generic-cta advisory on one repeated form",
                     _w("m5-cta-one.html",
                        '<html><body><a href="/a">Get Started</a><a href="/b">Get Started</a>'
                        '<a href="/c">Get Started</a></body></html>\n'), 1)
        check_parity("4j M5 generic-cta purpose on two distinct forms",
                     _w("m5-cta-two.html",
                        '<html><body><a href="/a">Get Started</a><a href="/b">Learn More</a></body></html>\n'), 5)
        check("4j M5 dose guardrail: slop-sample and vibe-sample stay 100",
              score(det, os.path.join(examples, "slop-sample.html")) == 100
              and score(det, os.path.join(examples, "vibe-sample.html")) == 100)
        # -- M6 context: hard rules scope to real content, not
        # decorative / internal / attributed / statistical cases.
        check_parity("4j M6 img-no-alt silent on a marked decorative image",
                     _w("m6-alt-deco.html",
                        '<html><body><img src="deco.png" aria-hidden="true"></body></html>\n'), 0)
        check_parity("4j M6 img-no-alt hard on a content image without alt",
                     _w("m6-alt-content.html",
                        '<html><body><img src="hero.png"></body></html>\n'), 13)
        check_parity("4j M6 input-no-label silent on a tabindex=-1 input",
                     _w("m6-input-neg.html",
                        '<html><body><input type="text" tabindex="-1"></body></html>\n'), 0)
        check_parity("4j M6 input-no-label hard on a real form input",
                     _w("m6-input-pos.html",
                        '<html><body><input type="text" placeholder="Name"></body></html>\n'), 10)
        check("4j M6 fake-proof silent on an attributed quote, hard in own voice",
              score(det, os.path.join(examples, "testimonial-quote.html")) == 10
              and j_count(det, os.path.join(examples, "testimonial-quote.html"), "fake-proof") == 1
              and j_sev(det, os.path.join(examples, "testimonial-quote.html"), "fake-proof") == {"hard"})
        check_parity("4j M6 img-no-size silent on a decorative image",
                     _w("m6-imgsize-deco.html",
                        '<html><body><img src="deco.png" alt="" aria-hidden="true"></body></html>\n'), 0)
        check_parity("4j M6 eyebrow-chip advisory on a statistics eyebrow",
                     os.path.join(examples, "eyebrow-stat.html"), 1)
        check("4j M6 eyebrow-chip purpose on a generic label",
              j_sev(det, os.path.join(examples, "eyebrow-label.html"), "eyebrow-chip") == {"purpose"})
        # -- Guardrails: the frozen corpus must not move; the new
        # fixtures must behave as designed. (Render-only-slop render
        # score 18 is pinned by the ship_gate rendered-DOM probe.)
        check("4j guardrail: clean fixtures stay 0, slop stays 100, midband 1, dark-instrument 5",
              score(det, os.path.join(examples, "clean-sample.html")) == 0
              and score(det, os.path.join(examples, "clean-modern.html")) == 0
              and score(det, os.path.join(examples, "vibe-fixed.html")) == 0
              and score(det, os.path.join(examples, "slop-sample.html")) == 100
              and score(det, os.path.join(examples, "vibe-sample.html")) == 100
              and score(det, os.path.join(examples, "zero-tell-midband.html")) == 1
              and score(det, os.path.join(examples, "dark-instrument-sample.html")) == 5
              and score(det, os.path.join(examples, "modern-popular.html")) == 1
              and score(det, os.path.join(examples, "tidiness-messy.html")) == 0
              and score(det, os.path.join(examples, "render-only-slop.html")) == 0)
        check_parity("4j guardrail: large-slop still FAILs",
                     os.path.join(examples, "large-slop.html"), 100)
        check_parity("4j guardrail: large-clean detector PASS",
                     os.path.join(examples, "large-clean.html"), 0)

    # 4k. dials as counterweight (slice 2026-12-06): the dials stop
    # being a third "no" and become the character side of the gate.
    # ENERGY is a composite (ratio + hierarchy steps + focal +
    # hue discipline); MOTION counts sticky pins, animation-name
    # scroll-snap variety; RHYTHM counts spacing variation
    # (padding buckets) and layout (display mix, full-bleed) from the
    # motion probe's section summary. Levers are self-chosen
    # strictness on the same signals: focal/accent FAIL, whitespace/
    # hierarchy WARN-only, motif never measured. New signals start
    # WARN-only; a bar is promoted only on a clean measured gap
    # (calibration 2026-12-06: RHYTHM 3 refined bar kept, kinds
    # <= 2 AND paddingBuckets <= 2, gap 2 vs 4 on the two-kinds
    # pair; accent lever FAIL kept — hues 0 / 1-2 / 4, no fixture
    # at 3; ENERGY steps and hues stay WARN-only — each WARN side
    # rests on a single fixture, too thin for a FAIL bar).
    # render_dump.mjs is UNCHANGED in this slice: adding padding
    # buckets to the styles inventory moved deep_scan scores on
    # 3/26 corpus files (SPACING_RX matches "padding-top: 24px"),
    # so the inventory change was reverted — the spacing signal
    # comes entirely from the motion section summary.
    with tempfile.TemporaryDirectory() as td:
        dc = [py, os.path.join(scripts, "dial_check.py")]
        k_cache = {}
        k_counter = [0]

        def k_assets(fname):
            if fname in k_cache:
                return k_cache[fname]
            rd = os.path.join(td, fname.replace(".html", ".render"))
            os.makedirs(rd, exist_ok=True)
            rr = run(["node", os.path.join(scripts, "render_dump.mjs"),
                      os.path.join(examples, fname),
                      "--out", os.path.join(rd, "rendered.html"),
                      "--styles-out", os.path.join(rd, "rendered-styles.txt")])
            mp = os.path.join(td, fname.replace(".html", ".motion.json"))
            rm = run(["node", os.path.join(scripts, "dial_motion.mjs"),
                      os.path.join(examples, fname), "--out", mp])
            assets = {
                "rendered": os.path.join(rd, "rendered.html") if rr.returncode == 0 else "",
                "styles": os.path.join(rd, "rendered-styles.txt") if rr.returncode == 0 else "",
                "motion": mp if rm.returncode == 0 else "",
            }
            k_cache[fname] = assets
            return assets

        def k_run(fname, design_lines):
            k_counter[0] += 1
            proj = os.path.join(td, f"kp{k_counter[0]}")
            os.makedirs(proj, exist_ok=True)
            with open(os.path.join(proj, "DESIGN.md"), "w") as fh:
                fh.write("# P\n\n" + design_lines + "\n")
            a = k_assets(fname)
            args = dc + [proj, "--html", os.path.join(examples, fname)]
            if a["rendered"]:
                args += ["--rendered", a["rendered"], "--styles", a["styles"]]
            if a["motion"]:
                args += ["--motion", a["motion"]]
            args += ["--json"]
            r = run(args)
            data = {}
            idx = r.stdout.find("{")
            if idx >= 0:
                try:
                    data = json.loads(r.stdout[idx:])
                except Exception:
                    data = {}
            return r, data

        def k_meas(data, dial):
            return ((data.get("results") or {}).get(dial) or {}).get("measured") or {}

        # 1. Lever parse: an unknown lever is recorded, never failed.
        r, _d = k_run("dial-energy-scale.html",
                      "Dial: ENERGY 3\nLever: sparkle")
        check("4k lever parse records unknown lever, never fails",
              r.returncode == 0 and "unknown lever(s) recorded, not checked: sparkle" in r.stdout, r.stdout[:160])
        # 2. Lever focal FAILs on two max-size focals (design §4.2:
        # "one focal point per screen" is literal — focal_count > 1).
        r, _d = k_run("dial-lever-focal.html",
                      "Dial: ENERGY 3\nLever: focal")
        check("4k lever focal FAILs on two max-size focals",
              r.returncode == 2 and "FAIL  LEVER-FOCAL" in r.stdout, r.stdout[:160])
        # 3/4. Lever accent: FAIL on hue sprawl (4 hue bins), PASS on
        # one hue. The sprawl fixture declares five saturated hues;
        # two fall in the same 30-degree bin, so it measures 4.
        r, d = k_run("dial-energy-sprawl.html",
                     "Dial: ENERGY 3\nLever: accent")
        check("4k lever accent FAILs on hue sprawl (4 hue bins)",
              r.returncode == 2 and "FAIL  LEVER-ACCENT" in r.stdout
              and k_meas(d, "ENERGY").get("accent_hues") == 4, r.stdout[:160])
        r, d = k_run("dial-energy-scale.html",
                     "Dial: ENERGY 3\nLever: accent")
        check("4k lever accent PASSes on one hue",
              r.returncode == 0 and "PASS  LEVER-ACCENT" in r.stdout
              and k_meas(d, "ENERGY").get("accent_hues") == 1, r.stdout[:160])
        # 5/6. Whitespace/hierarchy levers are WARN-only by design
        # (O4): a one-bucket page and a one-display page warn, exit 0.
        r, _d = k_run("copy-lint-sample.html",
                      "Dial: RHYTHM 3\nLever: whitespace")
        check("4k lever whitespace WARNs only (one padding bucket)",
              r.returncode == 0 and "WARN  LEVER-WHITESPACE" in r.stdout, r.stdout[:160])
        r, _d = k_run("dial-energy-one-step.html",
                      "Dial: ENERGY 3\nLever: hierarchy")
        # Hierarchy lever (design §4.2): the ENERGY steps signal
        # (steps >= 2). The one-step fixture has 1 step, so the lever
        # WARNs; it is WARN-only in v1, exit 0.
        check("4k lever hierarchy WARNs only (one hierarchy step)",
              r.returncode == 0 and "WARN  LEVER-HIERARCHY" in r.stdout, r.stdout[:160])
        # 7/8. ENERGY steps: one size above the modal size WARNs at
        # ENERGY 3 (ratio 4.0, steps 1); a three-step scale PASSes.
        r, d = k_run("dial-energy-one-step.html", "Dial: ENERGY 3")
        check("4k ENERGY steps: one-step WARNs at ENERGY 3",
              r.returncode == 0 and "WARN  ENERGY 3" in r.stdout
              and k_meas(d, "ENERGY").get("steps") == 1, r.stdout[:160])
        r, d = k_run("dial-energy-scale.html", "Dial: ENERGY 3")
        check("4k ENERGY steps: three-step scale PASSes ENERGY 3",
              r.returncode == 0 and "PASS  ENERGY 3" in r.stdout
              and k_meas(d, "ENERGY").get("steps") == 3, r.stdout[:160])
        # 9/10. ENERGY hue discipline: five hues (4 bins) WARN at
        # ENERGY 3; one hue PASSes. Both stay WARN-only (O3): the
        # WARN side rests on a single fixture, too thin for FAIL.
        r, d = k_run("dial-energy-sprawl.html", "Dial: ENERGY 3")
        check("4k ENERGY hues: sprawl WARNs at ENERGY 3",
              r.returncode == 0 and "WARN  ENERGY 3" in r.stdout
              and k_meas(d, "ENERGY").get("accent_hues") == 4, r.stdout[:160])
        r, d = k_run("dial-energy-scale.html", "Dial: ENERGY 3")
        check("4k ENERGY hues: one hue PASSes ENERGY 3",
              r.returncode == 0 and "PASS  ENERGY 3" in r.stdout
              and k_meas(d, "ENERGY").get("accent_hues") == 1, r.stdout[:160])
        # 11. MOTION sticky: pins are counted (2) but are NOT
        # scroll-driven (0); scroll-linked counts them (2). MOTION 3
        # still FAILs — a pinned header is not choreography.
        r, d = k_run("dial-motion-sticky.html", "Dial: MOTION 3")
        m = k_meas(d, "MOTION")
        check("4k MOTION sticky pin counted, not scroll-driven; MOTION 3 still FAILs",
              r.returncode == 2 and "FAIL  MOTION 3" in r.stdout
              and m.get("pins") == 2 and m.get("scrollDriven") == 0
              and m.get("scrollLinked") == 2, r.stdout[:160])
        # 12/13. MOTION variety: seven animations under one
        # @keyframes name WARN at MOTION 3; five distinct names PASS.
        r, d = k_run("dial-motion-rich.html", "Dial: MOTION 3")
        check("4k MOTION variety: seven same-name animations WARN",
              r.returncode == 0 and "WARN  MOTION 3" in r.stdout
              and k_meas(d, "MOTION").get("animationNames") == 1, r.stdout[:160])
        r, d = k_run("dial-motion-varied.html", "Dial: MOTION 3")
        check("4k MOTION variety: five distinct names PASS MOTION 3",
              r.returncode == 0 and "PASS  MOTION 3" in r.stdout
              and k_meas(d, "MOTION").get("animationNames") == 5, r.stdout[:160])
        # 14/15. RHYTHM refined bar (kinds <= 2 AND paddingBuckets
        # <= 2): two kinds with four padding buckets PASS; two kinds
        # with one bucket FAIL. Same kinds, different spacing — the
        # discriminating pair from the calibration.
        r, d = k_run("dial-rhythm-two-kinds.html", "Dial: RHYTHM 3")
        check("4k RHYTHM two kinds with varied spacing PASSes RHYTHM 3",
              r.returncode == 0 and "PASS  RHYTHM 3" in r.stdout
              and k_meas(d, "RHYTHM").get("padding_buckets") == 4, r.stdout[:160])
        r, d = k_run("dial-rhythm-two-kinds-flat.html", "Dial: RHYTHM 3")
        check("4k RHYTHM two kinds flat FAILs RHYTHM 3",
              r.returncode == 2 and "FAIL  RHYTHM 3" in r.stdout
              and k_meas(d, "RHYTHM").get("padding_buckets") == 1, r.stdout[:160])
        # 16. RHYTHM breakout: the full-bleed section counts toward
        # layout variety — no "one display mode, no full-bleed" WARN
        # on the two-kinds fixture (full_bleed 1).
        r, d = k_run("dial-rhythm-two-kinds.html", "Dial: RHYTHM 3")
        check("4k RHYTHM breakout counts toward layout variety",
              r.returncode == 0 and "PASS  RHYTHM 3" in r.stdout
              and k_meas(d, "RHYTHM").get("full_bleed") == 1
              and "one display mode, no full-bleed section" not in r.stdout,
              r.stdout[:160])
        # 21. The §4g varied probe is source-only and still PASSes;
        # with a render the same fixture WARNs at RHYTHM 3 — one
        # display mode, no full-bleed section (display_mix 1,
        # full_bleed 0; measured on the calibration corpus).
        r, d = k_run("dial-rhythm-varied.html", "Dial: RHYTHM 3")
        check("4k RHYTHM 3 warns varied sections on render (one-column layout)",
              r.returncode == 0 and "WARN  RHYTHM 3" in r.stdout
              and k_meas(d, "RHYTHM").get("display_mix") == 1
              and k_meas(d, "RHYTHM").get("full_bleed") == 0, r.stdout[:160])

        # 17/18/20. 5b1 dial leg: the flat trap (detector 0, distance
        # 1.00, evidence mass 0.00) passes the counterweight only
        # when its three dials are declared AND all PASS; without
        # dials the same build FAILs 5b1. Only the 5b1 line is
        # asserted: the minimal scaffold cannot pass design_gate
        # --strict or the skeleton band, so a whole-gate PASS
        # assertion would test the scaffold, not the leg. The dial
        # step detail line must print the measured values (probe
        # 20). Full gates are slow (~60-130s each); the 180s
        # harness timeout applies (see run() above).
        for tag, dials, want_pass in (
                ("dials", "Dial: ENERGY 1 / RHYTHM 1 / MOTION 1\n", True),
                ("nodials", "", False)):
            proj = os.path.join(td, f"gate-5b1-{tag}")
            os.makedirs(proj, exist_ok=True)
            with open(os.path.join(proj, "DESIGN.md"), "w") as fh:
                fh.write(MIN_DESIGN + ("\n" + dials if dials else ""))
            shutil.copy(os.path.join(examples, "dial-flat-trap.html"),
                        os.path.join(proj, "index.html"))
            try:
                rg = run([py, os.path.join(scripts, "ship_gate.py"), proj])
            except subprocess.TimeoutExpired:
                rg = None
            if want_pass:
                check("4k 5b1 dial leg grants PASS on flat trap with dials declared+PASS",
                      rg is not None and rg.returncode == 2
                      and "  PASS  zero-tell counterweight (clean score needs divergence)" in rg.stdout
                      and "(counterweight via dials: all dials PASS)" in rg.stdout,
                      (rg.stdout[-200:] if rg else "timeout"))
                check("4k ship_gate dial step prints measured values",
                      rg is not None
                      and "  PASS  liveliness dials - ENERGY 1 PASS (ratio 2.0" in rg.stdout
                      and "RHYTHM 1 PASS (0 kinds" in rg.stdout
                      and "MOTION 1 PASS (animated 1" in rg.stdout,
                      (rg.stdout[-200:] if rg else "timeout"))
            else:
                check("4k 5b1 dial leg FAILs the same trap without dials",
                      rg is not None and rg.returncode == 2
                      and "  FAIL  zero-tell counterweight (clean score needs divergence)" in rg.stdout
                      and "  SKIP  liveliness dials (no dials declared in DESIGN.md)" in rg.stdout,
                      (rg.stdout[-200:] if rg else "timeout"))

        # 19. Dials change nothing about the detector/deep_scan
        # bars: slop-sample with dials declared still FAILs the
        # detector step (score 100), and 5b1 never rescues it.
        proj = os.path.join(td, "gate-slop-dials")
        os.makedirs(proj, exist_ok=True)
        with open(os.path.join(proj, "DESIGN.md"), "w") as fh:
            fh.write(MIN_DESIGN + "\nDial: ENERGY 1 / RHYTHM 1 / MOTION 1\n")
        shutil.copy(os.path.join(examples, "slop-sample.html"),
                    os.path.join(proj, "index.html"))
        try:
            rg = run([py, os.path.join(scripts, "ship_gate.py"), proj])
        except subprocess.TimeoutExpired:
            rg = None
        check("4k dials PASS does not change detector bars (slop-sample still FAILs detector)",
              rg is not None and rg.returncode == 2
              and "  FAIL  detector" in rg.stdout,
              (rg.stdout[-200:] if rg else "timeout"))

    # 4l. starter system + sections library (slice 2026-12-07): the
    # starter frame (kickoff copies it, design_gate requires the
    # section plan), the 15-recipe library, layout_check as the ship_gate
    # layout stage (2d), and the skeleton_gate recipe fingerprint. 21 checks
    # (345 + 21 = 366): probe 7 is one loop over all 15 recipe
    # fixtures (a failure names the fixture in the detail), probe 13
    # covers both section-repeat shapes in one check, probe 21 covers
    # both design_gate directions in one check.
    with tempfile.TemporaryDirectory() as td:
        ko = [py, os.path.join(scripts, "kickoff.py")]
        lc = ["node", os.path.join(scripts, "layout_check.mjs")]
        sg = [py, os.path.join(scripts, "ship_gate.py")]
        dg = [py, os.path.join(scripts, "design_gate.py")]
        starter_dir = os.path.join(skill, "starter")
        repo_examples = os.path.join(repo_root, "examples")
        # Node's fetch honours the proxy env vars and the CDP
        # handshake can hang behind the rotating proxy (field lesson
        # 2026-12-07: a layout_check sweep hung with proxy vars set,
        # completed in seconds without them). Strip them for every
        # Chrome-backed call in this section.
        clean_env = {k: v for k, v in os.environ.items()
                     if k not in ("http_proxy", "https_proxy", "HTTP_PROXY",
                                  "HTTPS_PROXY", "ALL_PROXY", "NODE_USE_ENV_PROXY")}

        def run_catch(cmd, **kw):
            try:
                return run(cmd, **kw)
            except subprocess.TimeoutExpired:
                return None

        def lc_run(args):
            return run_catch(args, env=clean_env)

        def fail_ids(stdout):
            # FAIL lines read "[1440px] <id>: ..."; WARN lines read
            # "[1440px] WARN <id>: ..." and never match this shape
            # (the id is not followed by ":" after "WARN ").
            ids = set()
            for line in stdout.splitlines():
                m = re.match(r"\s+\[\d+px\] ([\w-]+):", line)
                if m:
                    ids.add(m.group(1))
            return ids

        def layout_fails_exact(path, expected, widths=None, project=None):
            a = lc + [path, "--starter"]
            if widths:
                a += ["--widths", widths]
            if project:
                a += ["--project", project]
            r = lc_run(a)
            return (r is not None and r.returncode == 2
                    and fail_ids(r.stdout) == set(expected))

        def layout_ok(path, widths=None, project=None):
            a = lc + [path, "--starter"]
            if widths:
                a += ["--widths", widths]
            if project:
                a += ["--project", project]
            r = lc_run(a)
            return r is not None and r.returncode == 0

        def starter_files(dst):
            shutil.copy(os.path.join(starter_dir, "starter.html"),
                        os.path.join(dst, "index.html"))
            shutil.copy(os.path.join(starter_dir, "starter.css"),
                        os.path.join(dst, "starter.css"))

        # 1. kickoff --starter copies index.html + starter.css and
        # writes the Starter marker (kickoff returns the design_gate
        # code, 2 on a fresh scaffold — the files are the assertion).
        p1 = os.path.join(td, "k1")
        r = run_catch(ko + [p1, "--surface", "landing", "--brief", "t",
                            "--seed", "selftest"])
        check("4l kickoff --starter copies starter frame + Starter marker",
              r is not None and os.path.isfile(os.path.join(p1, "index.html"))
              and os.path.isfile(os.path.join(p1, "starter.css"))
              and "Starter: slopbane-starter v1" in open(
                  os.path.join(p1, "DESIGN.md"), encoding="utf-8").read()
              and "copied slopbane-starter v1" in (r.stdout or ""),
              (r.stdout or "")[-120:] if r else "timeout")
        # 2. kickoff leaves an existing index.html untouched.
        p2 = os.path.join(td, "k2")
        os.makedirs(p2, exist_ok=True)
        with open(os.path.join(p2, "index.html"), "w") as fh:
            fh.write("KEEPME\n")
        r = run_catch(ko + [p2, "--surface", "landing", "--brief", "t",
                            "--seed", "selftest"])
        check("4l kickoff leaves existing index.html untouched",
              r is not None
              and open(os.path.join(p2, "index.html"),
                       encoding="utf-8").read() == "KEEPME\n"
              and "left untouched" in (r.stdout or ""),
              (r.stdout or "")[-120:] if r else "timeout")
        # 3. kickoff --no-starter copies nothing and writes no
        # Starter section.
        p3 = os.path.join(td, "k3")
        r = run_catch(ko + [p3, "--surface", "landing", "--brief", "t",
                            "--seed", "selftest", "--no-starter"])
        d3 = open(os.path.join(p3, "DESIGN.md"), encoding="utf-8").read() \
            if os.path.isfile(os.path.join(p3, "DESIGN.md")) else ""
        check("4l kickoff --no-starter copies nothing, no Starter section",
              r is not None and not os.path.exists(os.path.join(p3, "index.html"))
              and not os.path.exists(os.path.join(p3, "starter.css"))
              and "Starter:" not in d3
              and "skipped (--no-starter)" in (r.stdout or ""),
              (r.stdout or "")[-120:] if r else "timeout")
        # 4. kickoff --surface dashboard (outside the v1 Persuade
        # scope) copies nothing and says why.
        p4 = os.path.join(td, "k4")
        r = run_catch(ko + [p4, "--surface", "dashboard", "--brief", "t",
                            "--seed", "selftest"])
        check("4l kickoff --surface dashboard copies nothing + notes scope",
              r is not None and not os.path.exists(os.path.join(p4, "index.html"))
              and not os.path.exists(os.path.join(p4, "starter.css"))
              and "outside the v1 Persuade scope" in (r.stdout or ""),
              (r.stdout or "")[-120:] if r else "timeout")
        # 5. Starter page passes the layout check at all 7 widths.
        check("4l starter page passes layout check (all 7 widths)",
              layout_ok(os.path.join(starter_dir, "starter.html")))
        # 6. Starter page is detector-clean and deep_scan-clean.
        r = run([py, os.path.join(scripts, "slopbane.py"), "--score-only",
                 os.path.join(starter_dir, "starter.html")])
        d = run([py, os.path.join(scripts, "deep_scan.py"),
                 os.path.join(starter_dir, "starter.html")])
        check("4l starter page detector 0 + deep_scan PASS",
              r.returncode == 0 and r.stdout.strip() == "0"
              and d.returncode == 0, d.stdout[:120])
        # 7. Every recipe fixture passes the layout check (repo-only
        # fixtures; an installed skill copy has no repo examples/).
        sec_dir = os.path.join(repo_examples, "sections")
        if not os.path.isdir(sec_dir):
            skip("4l all 15 recipe fixtures pass layout check",
                 "no repo examples/ in this layout")
        else:
            bad = []
            for f in sorted(os.listdir(sec_dir)):
                if not f.endswith(".html"):
                    continue
                if not layout_ok(os.path.join(sec_dir, f)):
                    bad.append(f)
            check("4l all 15 recipe fixtures pass layout check",
                  not bad, "failing: " + ", ".join(bad) if bad else "15/15")
        # 8. Every plan fixture passes the full ship_gate (repo-only).
        # The gate writes state into the project, so each plan is
        # copied to a temp dir first; a temp skeleton registry keeps
        # the run off the user's registry.
        plans_dir = os.path.join(repo_examples, "plans")
        if not os.path.isdir(plans_dir):
            skip("4l all 3 plan fixtures pass full ship_gate",
                 "no repo examples/ in this layout")
        else:
            bad = []
            for name in sorted(os.listdir(plans_dir)):
                src = os.path.join(plans_dir, name)
                if not os.path.isdir(src):
                    continue
                dst = os.path.join(td, "plan-" + name)
                shutil.copytree(src, dst)
                reg = os.path.join(td, "skel-" + name + ".json")
                env = dict(clean_env)
                env["SLOPBANE_SKELETON_REGISTRY"] = reg
                r = run_catch(sg + [dst], env=env)
                if r is None or r.returncode != 0 or "SHIP GATE PASS" not in r.stdout:
                    bad.append(name)
            check("4l all 3 plan fixtures pass full ship_gate",
                  not bad, "failing: " + ", ".join(bad) if bad else "3/3")
        # 9-16. Broken variants fail with exactly the expected id.
        brk = os.path.join(repo_examples, "sections-broken")
        if not os.path.isdir(brk):
            for nm in ("4l broken edge-left FAILs with exactly edge-left",
                       "4l broken screen-short FAILs with exactly screen-short",
                       "4l broken screen-height FAILs with exactly screen-height",
                       "4l broken nav-overflow FAILs with exactly nav-overflow (390)",
                       "4l broken section-repeat FAILs (neighbours + card >2x)",
                       "4l broken plan-mismatch FAILs with exactly plan-mismatch",
                       "4l broken hero-fold FAILs with exactly hero-fold",
                       "4l broken hero-maxchars FAILs on stress"):
                skip(nm, "no repo examples/ in this layout")
        else:
            check("4l broken edge-left FAILs with exactly edge-left",
                  layout_fails_exact(os.path.join(brk, "edge-left.html"),
                                     {"edge-left"}))
            check("4l broken screen-short FAILs with exactly screen-short",
                  layout_fails_exact(os.path.join(brk, "screen-short.html"),
                                     {"screen-short"}))
            check("4l broken screen-height FAILs with exactly screen-height",
                  layout_fails_exact(os.path.join(brk, "screen-height.html"),
                                     {"screen-height"}))
            check("4l broken nav-overflow FAILs with exactly nav-overflow (390)",
                  layout_fails_exact(os.path.join(brk, "nav-overflow.html"),
                                     {"nav-overflow"}, widths="390"))
            # 13. Neighbours sharing a recipe, and a card layout used
            # 3x on one page (both are the section-repeat id).
            nb = layout_fails_exact(os.path.join(brk, "section-repeat.html"),
                                    {"section-repeat"})
            card_proj = os.path.join(td, "card3")
            os.makedirs(card_proj, exist_ok=True)
            starter_files(card_proj)
            with open(os.path.join(card_proj, "index.html"), "w") as fh:
                fh.write("""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>card3</title><meta name="viewport" content="width=device-width, initial-scale=1">
<meta property="og:image" content="og.png">
<link rel="stylesheet" href="starter.css"></head><body>
<header class="site-nav"><div class="wrap nav-inner">
<a class="brand" href="#hero">Card3</a></div></header><main>
<section data-section="hero-split"><div class="wrap"><h1>Card three times.</h1></div></section>
<section data-section="features-2x2"><div class="wrap"><h2>Two by two.</h2></div></section>
<section data-section="proof-strip"><div class="wrap"><h2>Numbers.</h2></div></section>
<section data-section="features-bento"><div class="wrap"><h2>Bento.</h2></div></section>
<section data-section="proof-quote"><div class="wrap"><h2>Quote.</h2></div></section>
<section data-section="features-2x2"><div class="wrap"><h2>Two by two again.</h2></div></section>
</main><footer class="closing"><div class="close" data-section="close-statement"><div class="wrap"><p>Close.</p></div></div>
<nav class="foot-links" data-section="footer-links"><div class="wrap"><p><small>Card3.</small></p></div></nav></footer>
</body></html>
""")
            # Card count is width-independent (it fires identically at
            # every width); check it at 1440 only. The full sweep
            # also fires hero-lines at 390: the raw starter h1
            # (40px) wraps a stress-lengthened 60-char headline to
            # 4 lines, which is a correct stress finding, not a
            # section-repeat signal — and design §8.1 requires a
            # broken variant to fail with exactly the expected id.
            card = layout_fails_exact(os.path.join(card_proj, "index.html"),
                                      {"section-repeat"}, widths="1440")
            check("4l broken section-repeat FAILs (neighbours + card >2x)",
                  nb and card, f"neighbours={nb} card3x={card}")
            check("4l broken plan-mismatch FAILs with exactly plan-mismatch",
                  layout_fails_exact(
                      os.path.join(brk, "plan-mismatch", "index.html"),
                      {"plan-mismatch"},
                      project=os.path.join(brk, "plan-mismatch")))
            check("4l broken hero-fold FAILs with exactly hero-fold",
                  layout_fails_exact(os.path.join(brk, "hero-fold.html"),
                                     {"hero-fold"}))
            check("4l broken hero-maxchars FAILs on stress",
                  layout_fails_exact(os.path.join(brk, "hero-maxchars.html"),
                                     {"hero-maxchars", "hero-lines"},
                                     widths="1440,390"))
        # 17. Non-starter: step 2d SKIPs with a note and the gate
        # still PASSes on clean-modern. The lead reference lives in
        # <repo>/docs/, so an installed skill copy SKIPs here.
        ticketing = os.path.join(repo_root, "docs", "showcase", "ticketing.html")
        if not os.path.isfile(ticketing):
            skip("4l non-starter: 2d SKIP with a note, ship_gate still PASS on clean-modern",
                 "no showcase reference in this layout "
                 "(docs/showcase/ticketing.html absent)")
        else:
            p17 = os.path.join(td, "p17")
            os.makedirs(p17, exist_ok=True)
            with open(os.path.join(p17, "DESIGN.md"), "w") as fh:
                fh.write(SCAFFOLD_DESIGN)
            shutil.copy(os.path.join(examples, "clean-modern.html"),
                        os.path.join(p17, "index.html"))
            refs = os.path.join(p17, ".slopbane", "refs")
            os.makedirs(refs, exist_ok=True)
            r = run([py, "-c",
                     "import sys; sys.path.insert(0, " + repr(scripts) + "); "
                     "import ship_gate; print(ship_gate.capture_shot("
                     + repr(ticketing) + ", "
                     + repr(os.path.join(refs, "ref1.png")) + "))"])
            ref_ok = r.returncode == 0 and "(True," in r.stdout
            reg = os.path.join(td, "skel-p17.json")
            env = dict(clean_env)
            env["SLOPBANE_SKELETON_REGISTRY"] = reg
            r = run_catch(sg + [p17], env=env)
            check("4l non-starter: 2d SKIP with a note, ship_gate still PASS on clean-modern",
                  ref_ok and r is not None and r.returncode == 0
                  and "SHIP GATE PASS" in r.stdout
                  and "SKIP  layout check" in r.stdout,
                  (r.stdout or "")[-200:] if r else "timeout")
        # 18. Enforced numbers in layout_check.mjs match
        # sections-library.md (drift guard, design §3.1).
        lc_text = open(os.path.join(scripts, "layout_check.mjs"),
                       encoding="utf-8").read()
        lib_text = open(os.path.join(skill, "sections", "sections-library.md"),
                        encoding="utf-8").read()

        def _num(pat, text):
            m = re.search(pat, text)
            return m.group(1) if m else None

        pairs = [
            (_num(r"WRAP_MAX\s*=\s*(\d+)", lc_text),
             _num(r"\.wrap` max-width \| (\d+)px", lib_text)),
            (_num(r"WRAP_GUTTER_DESKTOP\s*=\s*(\d+)", lc_text),
             _num(r"padding-inline \| (\d+)px at >=1024px", lib_text)),
            (_num(r"WRAP_GUTTER_PHONE\s*=\s*(\d+)", lc_text),
             _num(r"(\d+)px below 700px", lib_text)),
            (_num(r"EDGE_TOL\s*=\s*(\d+)", lc_text),
             _num(r"Edge tolerance \| (\d+)px", lib_text)),
            (_num(r"SPARSE_MIN\s*=\s*([\d.]+)", lc_text),
             "0.5" if ">=50%" in lib_text else None),
            (_num(r"FINDINGS_CAP\s*=\s*(\d+)", lc_text),
             _num(r"Findings cap per width \| (\d+)", lib_text)),
        ]
        hero_ok = True
        for rid, mc, ml in (("hero-split", "60", "3"),
                            ("hero-product", "48", "2"),
                            ("hero-statement", "40", "2")):
            m = re.search(rf'"{rid}":\s*\{{\s*maxChars:\s*(\d+),\s*maxLines:\s*(\d+)',
                          lc_text)
            if not m or m.group(1) != mc or m.group(2) != ml:
                hero_ok = False
            if f"Hero maxChars, {rid} | {mc} chars" not in lib_text:
                hero_ok = False
            if f"Hero max lines, {rid} | {ml} lines" not in lib_text:
                hero_ok = False
        check("4l enforced numbers in layout_check.mjs match sections-library.md",
              hero_ok and all(a is not None and a == b for a, b in pairs),
              f"pairs={pairs} hero_ok={hero_ok}")
        # 19. A nav-overflow waiver on one target passes only that
        # target (repo-only variant; SKIP when absent).
        if not os.path.isdir(brk):
            skip("4l waiver nav-overflow passes one target only",
                 "no repo examples/ in this layout")
        else:
            p19 = os.path.join(td, "p19")
            os.makedirs(os.path.join(p19, ".slopbane"), exist_ok=True)
            shutil.copy(os.path.join(brk, "nav-overflow.html"),
                        os.path.join(p19, "index.html"))
            shutil.copy(os.path.join(brk, "nav-overflow.html"),
                        os.path.join(p19, "other.html"))
            shutil.copy(os.path.join(brk, "starter.css"),
                        os.path.join(p19, "starter.css"))
            with open(os.path.join(p19, "DESIGN.md"), "w") as fh:
                # Plan must list the fixture's real sections in order:
                # a shorter plan trips plan-mismatch and the layout
                # step fails for a reason the waiver cannot clear.
                fh.write("# P\n\n## Starter\nStarter: slopbane-starter v1\n"
                         "Section plan:\n- hero-split: test\n"
                         "- proof-strip: test\n- features-2x2: test\n"
                         "- features-steps: test\n- close-statement: test\n"
                         "- footer-links: test\n")
            with open(os.path.join(p19, ".slopbane", "waivers.json"), "w") as fh:
                json.dump([{"finding": "nav-overflow", "target": "index.html",
                            "step": "2d",
                            "reason": "nav overflow accepted on index.html"}], fh)
            reg = os.path.join(td, "skel-p19.json")
            env = dict(clean_env)
            env["SLOPBANE_SKELETON_REGISTRY"] = reg
            r1 = run_catch(sg + [p19], env=env)
            r2 = run_catch(sg + [p19, "--html", os.path.join(p19, "other.html")],
                           env=env)
            check("4l waiver nav-overflow passes one target only",
                  r1 is not None and "PASS  layout check" in r1.stdout
                  and "waived" in r1.stdout
                  and r2 is not None and "FAIL  layout check" in r2.stdout
                  and "nav-overflow" in r2.stdout,
                  f"r1={(r1.stdout or '')[-120:] if r1 else 'timeout'} "
                  f"r2={(r2.stdout or '')[-120:] if r2 else 'timeout'}")
        # 20. The fast gate never runs the layout check: its log must
        # not mention 2d (or layout) at all.
        p20 = os.path.join(td, "p20")
        os.makedirs(p20, exist_ok=True)
        starter_files(p20)
        with open(os.path.join(p20, "DESIGN.md"), "w") as fh:
            fh.write("# P\n\n## Starter\nStarter: slopbane-starter v1\n"
                     "Section plan:\n- hero-split: test\n")
        r = run_catch(sg + ["--fast", p20], env=clean_env)
        check("4l fast gate log never mentions 2d / layout",
              r is not None and "2d" not in r.stdout
              and "layout" not in r.stdout.lower(),
              (r.stdout or "")[:200] if r else "timeout")
        # 21. design_gate --strict FAILs on a declared Starter:
        # without a section plan, and PASSes with one.
        # Assert the starter-plan line itself, not the overall rc:
        # the minimal DESIGN.md here fails other strict checks by design.
        p21a = os.path.join(td, "p21a")
        os.makedirs(p21a, exist_ok=True)
        starter_files(p21a)
        with open(os.path.join(p21a, "DESIGN.md"), "w") as fh:
            fh.write("# P\n\n## Starter\nStarter: slopbane-starter v1\n"
                     "Section plan:\n- TODO: fill the plan\n")
        p21b = os.path.join(td, "p21b")
        os.makedirs(p21b, exist_ok=True)
        starter_files(p21b)
        with open(os.path.join(p21b, "DESIGN.md"), "w") as fh:
            fh.write("# P\n\n## Starter\nStarter: slopbane-starter v1\n"
                     "Section plan:\n- hero-split: test\n")
        ra = run([py, os.path.join(scripts, "design_gate.py"), "--strict", p21a])
        rb = run([py, os.path.join(scripts, "design_gate.py"), "--strict", p21b])
        check("4l design_gate --strict FAILs Starter: without a plan, PASSes with one",
              ra is not None and rb is not None
              and "FAIL  Starter section plan" in (ra.stdout or "")
              and "PASS  Starter section plan" in (rb.stdout or ""),
              f"no-plan rc={ra.returncode if ra else '?'} "
              f"plan rc={rb.returncode if rb else '?'}")

    # 5. mode.py lifecycle
    with tempfile.TemporaryDirectory() as td:
        proj = os.path.join(td, "proj")
        os.makedirs(proj)
        mode = [py, os.path.join(scripts, "mode.py")]
        ok = run(mode + ["init", proj]).returncode == 0
        ok = ok and run(mode + ["set", proj, "--mode", "zero"]).returncode == 0
        ok = ok and run(mode + ["choose", proj, "--point", "gate-ship", "--pick", "1", "--label", "ship"]).returncode == 0
        r = run(mode + ["status", proj, "--json"])
        try:
            state = json.loads(r.stdout)
            ok = ok and state["mode"] == "zero" and len(state["choices"]) == 1
        except (json.JSONDecodeError, ValueError, KeyError):
            ok = False
        ok = ok and run(mode + ["stop", proj]).returncode == 0
        ok = ok and run(mode + ["resume", proj]).returncode == 0
        check("mode.py lifecycle (init/set/choose/status/stop/resume)", ok)

    # 6. concept_seed determinism
    seed = [py, os.path.join(scripts, "concept_seed.py"), "--mode", "Persuade", "--seed", "selftest", "--json"]
    a, b = run(seed).stdout, run(seed).stdout
    check("concept_seed deterministic", a == b and a.strip() != "")
    r = run([py, os.path.join(scripts, "concept_seed.py"), "--mode", "Operate",
             "--seed", "selftest", "--surface", "dashboard", "--json"])
    try:
        ok = json.loads(r.stdout).get("surface") == "dashboard"
    except (json.JSONDecodeError, ValueError):
        ok = False
    check("concept_seed --surface dashboard", ok)
    r = run([py, os.path.join(scripts, "concept_seed.py"), "--mode", "Persuade",
             "--seed", "selftest", "--mix", "--json"])
    try:
        ok = "mix" in json.loads(r.stdout)
    except (json.JSONDecodeError, ValueError):
        ok = False
    check("concept_seed --mix", ok)

    # 6b. palette generator: deterministic, contrast-checked, familiar flagged
    pal = [py, os.path.join(scripts, "palette.py"), "--world", "workshop",
           "--seed", "selftest", "--json"]
    a, b = run(pal).stdout, run(pal).stdout
    try:
        d = json.loads(a)
        ok = a == b and d["contrast"]["ink on surface"] >= 4.5
    except (json.JSONDecodeError, ValueError, KeyError):
        ok = False
    check("palette.py deterministic + contrast", ok)
    r = run([py, os.path.join(scripts, "palette.py"), "--world", "radio-station",
             "--seed", "selftest"])
    check("palette.py flags familiar combo", "familiar combo" in r.stdout)
    r = run([py, os.path.join(scripts, "project_profile.py"), "--name",
             "Monitoring Server", "--desc", "dashboard metrics alert", "--json"])
    try:
        ok = json.loads(r.stdout).get("surface") == "dashboard"
    except (json.JSONDecodeError, ValueError):
        ok = False
    check("project_profile surface guess", ok)
    r = run([py, os.path.join(scripts, "palette.py"), "--world", "apothecary",
             "--seed", "selftest", "--surface", "dashboard",
             "--category-first", "--json"])
    try:
        d = json.loads(r.stdout)
        ok = d["palette"]["ground"] == "#0b0e14" and "ok" in d["palette"]
    except (json.JSONDecodeError, ValueError, KeyError):
        ok = False
    check("palette.py --category-first dashboard", ok)
    with tempfile.TemporaryDirectory() as td:
        probe = os.path.join(td, "probe.html")
        panels = "".join(f'<div class="panel">x{i}</div>' for i in range(10))
        open(probe, "w").write(
            "<html><body><h1>Overview</h1><h2>Details</h2>"
            f"<style>.panel{{border:1px solid #333}}</style>{panels}</body></html>")
        r = run([py, os.path.join(scripts, "deep_scan.py"), probe])
        check("deep_scan uniform grid + generic labels",
              "uniform panel grid" in r.stdout and "generic UI labels" in r.stdout)
        probe2 = os.path.join(td, "probe2.html")
        lines = "".join(f'<svg><polyline points="0,{i} 10,{i+2}"/></svg>' for i in range(6))
        open(probe2, "w").write(f"<html><body>{lines}</body></html>")
        r = run([py, os.path.join(scripts, "deep_scan.py"), probe2])
        check("deep_scan chart monoculture", "chart monoculture" in r.stdout)
        probe3 = os.path.join(td, "probe3.html")
        open(probe3, "w").write(
            "<html><body><nav><a>🏠 Home</a><a>⚙ Settings</a></nav>"
            '<svg stroke-width="1"><path d="M0 0"/></svg>'
            '<svg stroke-width="2"><path d="M0 0"/></svg>'
            '<svg stroke-width="3"><path d="M0 0"/></svg>'
            '<svg stroke-width="1.5"><path d="M0 0"/></svg></body></html>')
        r = run([py, os.path.join(scripts, "deep_scan.py"), probe3])
        check("deep_scan emoji icons + mixed strokes",
              "emoji as icons" in r.stdout and "mixed icon stroke" in r.stdout)
        probe4 = os.path.join(td, "probe4.html")
        css = "".join(f".s{i}{{font-size:{9+i}px}}" for i in range(10))
        open(probe4, "w").write(f"<html><head><style>{css}</style></head><body>x</body></html>")
        r = run([py, os.path.join(scripts, "deep_scan.py"), probe4])
        check("deep_scan type scale sprawl", "type scale sprawl" in r.stdout)

    # 7. project_audit runs
    r = run([py, os.path.join(scripts, "project_audit.py"), examples])
    check("project_audit runs", r.returncode == 0 and "Project audit" in r.stdout)

    # 8. new detector rules probe (gradient-blob, tilted-mockup, trusted-by,
    #    count-up-stats, placeholder-avatar) across Python + Rust
    with tempfile.TemporaryDirectory() as td:
        probe = os.path.join(td, "probe.html")
        open(probe, "w").write(
            '<html><body><div class="absolute rounded-full bg-purple-500 blur-3xl"></div>'
            '<div style="perspective:1000px"><img class="rotate-[-6deg]"></div>'
            "<p>Trusted by 500+ teams</p>"
            '<span class="count-up" data-count="500">0</span>'
            '<img src="https://i.pravatar.cc/80">'
            "<p>John Doe, Acme Corp</p>"
            '<script src="https://cdn.example.com/heroicons.js"></script>'
            "</body></html>")
        want = {"gradient-blob", "tilted-mockup", "trusted-by",
                "count-up-stats", "placeholder-avatar",
                "placeholder-identity", "stock-icon-lib"}

        def probe_ids(cmd):
            r = run(cmd + ["--json", probe])
            try:
                data = json.loads(r.stdout)
                return {f["rule"] for res in data["results"] for f in res["findings"]}
            except Exception:
                return set()

        py_ids = probe_ids([py, os.path.join(scripts, "slopbane.py")])
        check("new rules probe (python)", want <= py_ids, ",".join(sorted(want - py_ids)))
        rust_bin = os.path.join(skill, "scripts-rust", "bin", "slopbane")
        if os.name == "nt":
            rust_bin += ".exe"
        if os.path.isfile(rust_bin):
            rs_ids = probe_ids([rust_bin])
            check("new rules probe (rust parity)", rs_ids == py_ids,
                  ",".join(sorted(py_ids ^ rs_ids)))
        # anti-template probe: centered hero, no imagery, stock section order
        probe2 = os.path.join(td, "probe2.html")
        open(probe2, "w").write(
            '<html><head><style>.hero{text-align:center}</style></head><body>'
            '<section class="hero"><h1>Judul</h1><button class="btn">Mulai</button></section>'
            "<h2>Fitur Unggulan</h2><h2>Testimoni</h2><h2>Harga</h2><h2>FAQ</h2>"
            "</body></html>")
        want2 = {"centered-hero", "no-imagery", "stock-section-order"}
        r2 = run([py, os.path.join(scripts, "slopbane.py"), "--json", probe2])
        try:
            d2 = json.loads(r2.stdout)
            ids2 = {f["rule"] for res in d2["results"] for f in res["findings"]}
        except Exception:
            ids2 = set()
        check("anti-template probe (python)", want2 <= ids2, ",".join(sorted(want2 - ids2)))
        # sprawl probe: radius/shadow/font-size scales
        probe3 = os.path.join(td, "probe3.html")
        open(probe3, "w").write(
            "<html><head><style>"
            ".a{border-radius:4px;font-size:11px;box-shadow:0 1px 2px #000}"
            ".b{border-radius:6px;font-size:12px;box-shadow:0 2px 4px #000}"
            ".c{border-radius:8px;font-size:13px;box-shadow:0 3px 6px #000}"
            ".d{border-radius:10px;font-size:14px;box-shadow:0 4px 8px #000}"
            ".e{border-radius:12px;font-size:15px}.f{border-radius:14px;font-size:16px}"
            ".g{font-size:17px}.h{font-size:18px}"
            "</style></head><body><h1>x</h1><svg></svg></body></html>")
        want3 = {"radius-sprawl", "shadow-sprawl", "font-size-sprawl"}
        r3 = run([py, os.path.join(scripts, "slopbane.py"), "--json", probe3])
        try:
            d3 = json.loads(r3.stdout)
            ids3 = {f["rule"] for res in d3["results"] for f in res["findings"]}
        except Exception:
            ids3 = set()
        check("sprawl probe (python)", want3 <= ids3, ",".join(sorted(want3 - ids3)))
        if os.path.isfile(rust_bin):
            rr3 = run([rust_bin, "--json", probe3])
            try:
                dr3 = json.loads(rr3.stdout)
                rids3 = {f["rule"] for res in dr3["results"] for f in res["findings"]}
            except Exception:
                rids3 = set()
            check("sprawl probe (rust parity)", rids3 == ids3, ",".join(sorted(ids3 ^ rids3)))
        if os.path.isfile(rust_bin):
            rr2 = run([rust_bin, "--json", probe2])
            try:
                dr2 = json.loads(rr2.stdout)
                rids2 = {f["rule"] for res in dr2["results"] for f in res["findings"]}
            except Exception:
                rids2 = set()
            check("anti-template probe (rust parity)", rids2 == ids2,
                  ",".join(sorted(ids2 ^ rids2)))
        # motion + platform probe: hue-range gradient, scroll listener,
        # autoplay media, layout transitions, control states, fake form
        probe4 = os.path.join(td, "probe4.html")
        open(probe4, "w").write(
            "<html><head><title>Probe title here</title><style>"
            ".hero{background:linear-gradient(135deg, oklch(0.6 0.2 270), oklch(0.7 0.15 250));"
            "font-family:Fraunces,serif;color:#c2410c;background-color:#f7f5ef}"
            ".s{background:repeating-linear-gradient(45deg,#111 0 10px,#eee 10px 20px)}"
            ".h{background:radial-gradient(circle at top, rgba(255,255,255,.4), transparent 70%)}"
            "h1{font-size:96px}p{letter-spacing:0.08em}body{text-transform:uppercase}"
            ".prose{max-width:92ch}.cursor{animation:blink 1s steps(1) infinite}"
            "@keyframes blink{50%{opacity:0}}img:hover{transform:scale(1.05)}"
            ".panel{transition:width .3s ease}.col{float:left;width:50%}"
            "section.a{padding:64px 0}section.b{padding:64px 0}"
            "section.c{padding:64px 0}section.d{padding:64px 0}"
            "button:hover{background:#eee}"
            "</style></head><body>"
            "<h1>Judul</h1><button class=\"btn\">Mulai</button><button disabled>Off</button>"
            "<a href=\"/x\">Tautan</a>"
            "<video src=\"a.mp4\"></video><video src=\"b.mp4\" autoplay></video>"
            "<audio src=\"c.mp3\" autoplay></audio>"
            "<img src=\"d.png\" alt=\"d\" width=\"10\">"
            "<form id=\"f\"><input type=\"text\" aria-label=\"Nama\">"
            "<button type=\"submit\">Kirim</button></form>"
            "<p>Thank you, message sent.</p>"
            "<script>window.addEventListener('scroll', () => {});"
            "document.getElementById('f').addEventListener('submit', (e) => { e.preventDefault(); });"
            "const gl = c.getContext('webgl2'); function loop(){ requestAnimationFrame(loop); }"
            "</script></body></html>")
        want4 = {"gradient-hue-range", "scroll-listener", "autoplay-audio",
                 "video-no-poster", "autoplay-video", "repeating-stripes",
                 "radial-halo", "oversized-h1", "wide-tracking-body",
                 "all-caps-body", "line-length", "blinking-cursor",
                 "image-hover-transform", "layout-transition", "float-layout",
                 "webgl-no-reduced-motion", "fake-form-thanks",
                 "serif-terracotta", "no-focus-visible", "no-disabled-state",
                 "monotonous-spacing"}
        r4 = run([py, os.path.join(scripts, "slopbane.py"), "--json", probe4])
        try:
            d4 = json.loads(r4.stdout)
            ids4 = {f["rule"] for res in d4["results"] for f in res["findings"]}
        except Exception:
            ids4 = set()
        check("motion+platform probe (python)", want4 <= ids4, ",".join(sorted(want4 - ids4)))
        if os.path.isfile(rust_bin):
            rr4 = run([rust_bin, "--json", probe4])
            try:
                dr4 = json.loads(rr4.stdout)
                rids4 = {f["rule"] for res in dr4["results"] for f in res["findings"]}
            except Exception:
                rids4 = set()
            check("motion+platform probe (rust parity)", rids4 == ids4,
                  ",".join(sorted(ids4 ^ rids4)))
        probe5 = os.path.join(td, "probe5.html")
        open(probe5, "w").write(
            "<html><body><script>document.addEventListener('mousemove', (e) => {"
            " dot.style.left = e.x + 'px'; });</script></body></html>")
        r5 = run([py, os.path.join(scripts, "slopbane.py"), "--json", probe5])
        try:
            d5 = json.loads(r5.stdout)
            ids5 = {f["rule"] for res in d5["results"] for f in res["findings"]}
        except Exception:
            ids5 = set()
        check("pointer-no-raf probe (python)", "pointer-no-raf" in ids5, ",".join(sorted(ids5)))
        # second-wave tell probes (v2.0.0): eyebrow density, radius
        # monotony, centered everything, middle-dot meta. Each rule
        # gets a firing fixture and a silent control, python + rust.
        sw_eye = "".join(
            f'<p class="eyebrow">Section {i}</p><h2>Heading {i}</h2>'
            for i in range(5))
        sw_rad = "".join(f".c{i}{{border-radius:12px}}" for i in range(9))
        sw_cen = "".join(f'<p class="text-center">line {i}</p>' for i in range(9))
        sw_dot = "".join(f"<p>Jakarta \u00b7 2026 \u00b7 Hall {i}</p>" for i in range(7))
        sw_pos = os.path.join(td, "second-wave.html")
        open(sw_pos, "w").write(
            "<html><head><title>Probe</title><style>" + sw_rad +
            "</style></head><body>" + sw_eye + sw_cen + sw_dot +
            "</body></html>")
        sw_neg = os.path.join(td, "second-wave-neg.html")
        open(sw_neg, "w").write(
            "<html><head><title>Probe</title><style>"
            ".a{border-radius:4px}.b{border-radius:8px}"
            ".c{border-radius:16px}.d{border-radius:24px}</style></head>"
            "<body><p class=\"eyebrow\">One</p><h2>A</h2><h2>B</h2><h2>C</h2>"
            "<p class=\"text-center\">hero</p><p class=\"text-left\">body</p>"
            "<p>Jakarta \u00b7 2026</p></body></html>")
        want_sw = {"eyebrow-density", "radius-monotony",
                   "centered-everything", "middle-dot-meta"}
        rsw = run([py, os.path.join(scripts, "slopbane.py"), "--json", sw_pos])
        try:
            dsw = json.loads(rsw.stdout)
            ids_sw = {f["rule"] for res in dsw["results"] for f in res["findings"]}
        except Exception:
            ids_sw = set()
        check("second-wave tells probe (python)", want_sw <= ids_sw,
              ",".join(sorted(want_sw - ids_sw)))
        rswn = run([py, os.path.join(scripts, "slopbane.py"), "--json", sw_neg])
        try:
            dswn = json.loads(rswn.stdout)
            ids_swn = {f["rule"] for res in dswn["results"] for f in res["findings"]}
        except Exception:
            ids_swn = set()
        check("second-wave tells silent on control (python)",
              not (want_sw & ids_swn), ",".join(sorted(want_sw & ids_swn)))
        if os.path.isfile(rust_bin):
            rrsw = run([rust_bin, "--json", sw_pos])
            try:
                drsw = json.loads(rrsw.stdout)
                rids_sw = {f["rule"] for res in drsw["results"] for f in res["findings"]}
            except Exception:
                rids_sw = set()
            check("second-wave tells probe (rust parity)", rids_sw == ids_sw,
                  ",".join(sorted(ids_sw ^ rids_sw)))
        # design_gate: signature must include a layout decision
        dproj = os.path.join(td, "dproj")
        os.makedirs(dproj)
        design = (
            "---\n"
            "colors:\n"
            "  ground: { value: \"#000000\", job: \"dark ground\" }\n"
            "  ink: { value: \"#f5f0e8\", job: \"text on dark\" }\n"
            "  accent: { value: \"#ea580c\", job: \"orange price chip accent\" }\n"
            "typography:\n"
            "  display: { value: \"Georgia\", substitute: \"Georgia\", job: \"display type, system serif\" }\n"
            "  body: { value: \"system-ui\", substitute: \"system-ui\", job: \"body type, system stack\" }\n"
            "spacing:\n"
            "  section: { value: \"24px\", job: \"section padding\" }\n"
            "rounded:\n"
            "  card: { value: \"4px\", job: \"card radius\" }\n"
            "---\n"
            "# D\n\nrefs https://a.example https://b.example https://c.example\n"
            "## Product direction\n- Audience: shop owners on phones\n- Primary action: checkout with saldo\n- States: empty cart, insufficient saldo\n"
            "## Visual traits\n- navy ink on light ground\n- hard offset shadows\n- price chips orange\n## Material system\n- y\n"
            "taken: a developed: b refused: c\n"
            "## Signature decisions\n- gold accent on CTAs\n- serif display type\n"
            "- dark ground\n## Seed layout consequence\n- x\n"
            "## Reference skeletons\n- lead: hero card grid\n"
            "Direction decision: delegated\n"
            "Composition arc: see the product -> check the orange price chip -> checkout with saldo.\n"
            "Dominant object: the product card with the orange price chip.\n"
            "Wow moment: none - synthetic probe fixture, no build.\n"
            "Thread: none - no thread in this probe fixture; the product card carries the page.\n"
            + ANTI_STIFFNESS_RECORD
            + "## Known gaps\n- Synthetic probe fixture: no build, no screenshots, states beyond checkout not covered.\n")
        open(os.path.join(dproj, "DESIGN.md"), "w").write(design)
        r = run([py, os.path.join(scripts, "design_gate.py"), dproj])
        check("design_gate rejects color-only signatures",
              r.returncode == 2 and "layout decision" in r.stdout)
        open(os.path.join(dproj, "DESIGN.md"), "w").write(
            design.replace("- dark ground", "- asymmetric split hero with overlap"))
        r = run([py, os.path.join(scripts, "design_gate.py"), dproj])
        check("design_gate accepts layout signature", r.returncode == 0)
        design_layout = design.replace("- dark ground", "- asymmetric split hero with overlap")
        open(os.path.join(dproj, "DESIGN.md"), "w").write(
            design_layout.replace("- gold accent on CTAs", "- modern clean premium look"))
        r = run([py, os.path.join(scripts, "design_gate.py"), dproj])
        check("design_gate rejects vague-only signature",
              r.returncode == 2 and "concrete" in r.stdout)
        open(os.path.join(dproj, "DESIGN.md"), "w").write(
            design_layout.replace("## Product direction\n- Audience: shop owners on phones\n- Primary action: checkout with saldo\n- States: empty cart, insufficient saldo\n", ""))
        r = run([py, os.path.join(scripts, "design_gate.py"), dproj])
        check("design_gate rejects missing product direction",
              r.returncode == 2 and "Product direction" in r.stdout)
        # skeleton band: follows lead grammar without cloning
        open(os.path.join(dproj, "index.html"), "w").write(
            '<html><body><header></header><section class="hero"></section>'
            '<div class="card"></div><div class="grid"></div>'
            '<table></table><form></form><ul class="list"></ul>'
            '<section></section><section></section><footer></footer></body></html>')
        r = run([py, os.path.join(scripts, "skeleton_gate.py"), "--band", dproj])
        check("skeleton band passes follower", r.returncode == 0 and "BAND PASS" in r.stdout, r.stdout.strip())
        open(os.path.join(dproj, "index.html"), "w").write(
            '<html><body><table></table><form></form></body></html>')
        r = run([py, os.path.join(scripts, "skeleton_gate.py"), "--band", dproj])
        check("skeleton band fails ignorer", r.returncode == 2 and "ignored" in r.stdout)
        # mode.py report smoke
        proj = os.path.join(td, "proj")
        os.makedirs(proj)
        run([py, os.path.join(scripts, "mode.py"), "init", proj])
        r = run([py, os.path.join(scripts, "mode.py"), "report", proj])
        check("mode report", r.returncode == 0 and "gate report" in r.stdout)
        # code AI-text probe + ai_text_scan worklist
        code_probe = os.path.join(td, "probe.js")
        open(code_probe, "w").write(
            "// This function handles the click event\n"
            "// const old = fetchData();\n"
            "// 🚀 launch the thing\n"
            "function go() { return 1; }\n")
        r = run([py, os.path.join(scripts, "slopbane.py"), "--json", code_probe])
        try:
            data = json.loads(r.stdout)
            code_ids = {f["rule"] for res in data["results"] for f in res["findings"]}
        except Exception:
            code_ids = set()
        check("code AI-text rules probe (python)",
              {"ai-comment", "commented-code", "emoji-comment"} <= code_ids,
              ",".join(sorted({"ai-comment", "commented-code", "emoji-comment"} - code_ids)))
        r = run([py, os.path.join(scripts, "ai_text_scan.py"), code_probe])
        check("ai_text_scan worklist",
              r.returncode == 2 and "ai-comment" in r.stdout and "commented-code" in r.stdout)
        # fingerprint rules probe + ranked report
        fp_probe = os.path.join(td, "fp.html")
        with open(fp_probe, "w") as f:
            f.write('<html><head><title>Vite + React</title>'
                    '<link rel="icon" href="/vite.svg"></head><body>'
                    '<h1>Build <span class="italic font-serif">faster</span></h1>'
                    '<div class="avatar bg-gradient-to-br from-violet-500">JD</div>'
                    '</body></html>')
        fp_code = os.path.join(td, "fp.ts")
        with open(fp_code, "w") as f:
            f.write('const key = "sk_live_51H7example";\n'
                    'function handleClick2() { return data2; }\n'
                    'test("works", () => { expect(true).toBe(true); });\n')
        r = run(det + ["--json", fp_probe, fp_code])
        try:
            fp_ids = {f["rule"] for res in json.loads(r.stdout)["results"] for f in res["findings"]}
        except (ValueError, KeyError, TypeError):
            fp_ids = set()
        prose_probe = os.path.join(td, "prose.html")
        with open(prose_probe, "w") as f:
            f.write("<html><head><style>.a{color:#00ff41}</style></head><body>"
                    "<p>Here's the thing: the deploy isn't the problem. It's the cache.</p>"
                    "</body></html>")
        r = run(det + ["--json", prose_probe])
        try:
            prose_ids = {f["rule"] for res in json.loads(r.stdout)["results"] for f in res["findings"]}
        except (ValueError, KeyError, TypeError):
            prose_ids = set()
        check("prose+neon rules probe (python)",
              {"throat-clearing", "binary-contrast", "neon-color"} <= prose_ids,
              ",".join(sorted(prose_ids)))
        hand_probe = os.path.join(td, "hand.html")
        with open(hand_probe, "w") as f:
            f.write("<html><body><ul><li>🚀 Fast</li></ul>"
                    "<a href=\"/x\">Learn more →</a></body></html>")
        r = run(det + ["--json", hand_probe])
        try:
            hand_ids = {f["rule"] for res in json.loads(r.stdout)["results"] for f in res["findings"]}
        except (ValueError, KeyError, TypeError):
            hand_ids = set()
        check("emoji-bullet + arrow-link probe (python)",
              {"emoji-bullet", "arrow-link"} <= hand_ids,
              ",".join(sorted(hand_ids)))
        code_probe = os.path.join(td, "codeprobe.py")
        with open(code_probe, "w") as f:
            f.write("# Initialize the robust parser to leverage the cache\n"
                    "def parse_invoice():\n"
                    "    print('=' * 40)\n"
                    "    pass  # TODO: implement\n")
        r = run(det + ["--json", code_probe])
        try:
            code_ids = {f["rule"] for res in json.loads(r.stdout)["results"] for f in res["findings"]}
        except (ValueError, KeyError, TypeError):
            code_ids = set()
        check("code fingerprint rules probe (python)",
              {"ai-comment", "buzzword-comment", "print-banner", "stub-implementation"} <= code_ids,
              ",".join(sorted(code_ids)))
        r = run([sys.executable, os.path.join(skill, "scripts", "character_sheet.py"),
                 "--project", "Probe", "--kind", "software", "--json"])
        try:
            sheet = json.loads(r.stdout)
            sheet_ok = all(k in sheet for k in ("temperament", "material", "motion_temperament", "signature_move", "forbidden_moves"))
        except (ValueError, KeyError, TypeError):
            sheet_ok = False
        check("character_sheet generates a full sheet", sheet_ok, r.stdout[:120])
        r = run([sys.executable, os.path.join(skill, "scripts", "icon_fetch.py"), "--help"])
        check("icon_fetch CLI loads", r.returncode == 0 and "slugs" in r.stdout, r.stdout[:80])
        r = run([sys.executable, os.path.join(skill, "scripts", "reference_hunt.py"), "commerce", "--project", "Probe Shop"])
        check("reference_hunt emits a research plan", r.returncode == 0 and "Reference grammar" in r.stdout and "Baymard" in r.stdout, r.stdout[:80])
        # --search really searches: a stub web-search binary prints
        # canned JSON in the real format; the record file must contain
        # the stub URLs/titles. A missing binary must fail loudly,
        # not pretend the search ran.
        stub = os.path.join(td, "web-search")
        with open(stub, "w") as fh:
            fh.write("#!/bin/sh\n"
                     "printf '%s\\n' '{\"top\": [{\"title\": \"Stub Result\", "
                     "\"url\": \"https://example.com/stub\", \"domain\": \"example.com\", "
                     "\"excerpt\": \"stub excerpt\"}]}'\n")
        os.chmod(stub, 0o755)
        hunt_proj = os.path.join(td, "huntproj")
        r = run([sys.executable, os.path.join(skill, "scripts", "reference_hunt.py"),
                 "landing", "--project", "Probe", "--out", hunt_proj, "--search",
                 "--search-bin", stub])
        hunt_rec = os.path.join(hunt_proj, ".slopbane", "refs", "hunt-landing.md")
        hunt_ok = (r.returncode == 0 and os.path.isfile(hunt_rec)
                   and "https://example.com/stub" in open(hunt_rec).read()
                   and "Stub Result" in open(hunt_rec).read()
                   and "3 results across 3 queries" in r.stdout)
        check("reference_hunt --search records stub results", hunt_ok, r.stdout[-120:])
        r = run([sys.executable, os.path.join(skill, "scripts", "reference_hunt.py"),
                 "landing", "--project", "Probe", "--out", hunt_proj, "--search",
                 "--search-bin", "/nonexistent/web-search"])
        check("reference_hunt --search fails loudly without a search binary",
              r.returncode == 1 and "no search returned results" in r.stderr, r.stderr[:120])
        mat_probe = os.path.join(td, "matprobe")
        os.makedirs(mat_probe, exist_ok=True)
        with open(os.path.join(mat_probe, "index.html"), "w") as f:
            f.write("<style>.a{box-shadow:3px 3px 0 #000;border:2px solid #000;border-radius:4px;font-family:ui-monospace,monospace;border-bottom:1px dashed #999}</style><p>x</p>")
        r = run([sys.executable, os.path.join(skill, "scripts", "convergence.py"), "--check", mat_probe])
        check("convergence fingerprints material traits", r.returncode in (0, 2), r.stdout[:80])
        dg = os.path.join(td, "dgprobe")
        os.makedirs(os.path.join(dg, ".slopbane", "refs"), exist_ok=True)
        with open(os.path.join(dg, "DESIGN.md"), "w") as f:
            f.write("# P\n## Product direction\n- Audience: ops leads on desktop\n- Primary action: acknowledge alert\n- States: no alerts, stale data\n"
                    "## Visual traits\n- dense rows\n- mono numerals\n- amber threshold marks\n## Material system\nx\nhttps://a.com https://b.com https://c.com\ntaken developed refused\n"
                    "Tokens: not applicable (Operate surface - category grammar leads).\n"
                    "Known gaps: not applicable (Operate surface - the five-second rule leads).\n"
                    "## Signature decisions\n- one\n- two\n- asymmetric grid layout\n"
                    "## Seed layout consequence\nthe seed moved the nav to the bottom\n"
                    "## Reference skeletons\n- refa: sidebar hero panel table\n"
                    "Direction decision: user-picked from direction cards\n"
                    "Composition: not applicable (Operate surface - the five-second rule leads).\n"
                    "## Reference provenance\n"
                    "- https://a.com shipped, visual-system reference: split hero composition, product photo imagery, cart interaction, price content.\n"
                    "- https://b.com shipped, visual-system reference: split hero composition, product photo imagery, cart interaction, price content.\n"
                    "- https://c.com shipped, visual-system reference: split hero composition, product photo imagery, cart interaction, price content.\n"
                    "Taste profile: synthetic probe fixture; direction user-picked from cards.\n"
                    "Empty state: the alert list shows the last quiet hour and the acknowledge action.\n"
                    "Loading state: skeleton rows hold the alert list height while alerts load.\n"
                    "Error state: the failed feed names the source and offers retry.\n"
                    "Success state: the acknowledged alert collapses with its timestamp shown.\n"
                    "Signature interaction: not applicable (Operate surface; the five-second rule leads).\n")
        r = run([sys.executable, os.path.join(skill, "scripts", "design_gate.py"), dg])
        check("design_gate passes a complete DESIGN.md", r.returncode == 0 and "PASS" in r.stdout, r.stdout[:80])
        sk_env = dict(os.environ, SLOPBANE_SKELETON_REGISTRY=os.path.join(td, "skel.json"))
        def run_env(cmd):
            return subprocess.run(cmd, capture_output=True, text=True, env=sk_env)
        sk1 = os.path.join(td, "skclone")
        os.makedirs(sk1, exist_ok=True)
        with open(os.path.join(sk1, "index.html"), "w") as f:
            f.write('<html><body><aside></aside><main><section class="hero"></section>'
                    '<div class="chart"></div><div class="accounts"></div><div class="actions"></div>'
                    '<section class="panel"></section><table></table></main></body></html>')
        r = run_env([sys.executable, os.path.join(skill, "scripts", "skeleton_gate.py"), "--register", sk1])
        sk2 = os.path.join(td, "skclone2")
        os.makedirs(sk2, exist_ok=True)
        with open(os.path.join(sk2, "index.html"), "w") as f:
            f.write('<html><body><aside></aside><main><section class="hero"></section>'
                    '<div class="chart"></div><div class="accounts"></div><div class="actions"></div>'
                    '<section class="panel"></section><table></table></main></body></html>')
        r = run_env([sys.executable, os.path.join(skill, "scripts", "skeleton_gate.py"), "--check", sk2])
        check("skeleton gate fails a cloned layout", r.returncode == 2 and "FAIL" in r.stdout, r.stdout[:120])
        sk3 = os.path.join(td, "skdiv")
        os.makedirs(sk3, exist_ok=True)
        with open(os.path.join(sk3, "index.html"), "w") as f:
            f.write('<html><body><header></header><main><form></form><article></article>'
                    '<ul class="list"></ul><div class="grid"></div></main><footer></footer></body></html>')
        r = run_env([sys.executable, os.path.join(skill, "scripts", "skeleton_gate.py"), "--check", sk3])
        check("skeleton gate passes a divergent layout", r.returncode == 0 and "PASS" in r.stdout, r.stdout[:120])
        with open(os.path.join(dg, "DESIGN.md"), "w") as f:
            f.write("# P\nthin record\n")
        r = run([sys.executable, os.path.join(skill, "scripts", "design_gate.py"), dg])
        check("design_gate fails a thin DESIGN.md", r.returncode == 2, r.stdout[:80])
        # token frontmatter + known gaps gate probes: closed vocabulary,
        # job per token, substitute on family roles, refs resolve,
        # strict-subset YAML failures, Operate/Read exemption.
        tok_base = (
            "---\n"
            "colors:\n"
            "  ground: { value: \"#f7f5ef\", job: \"page ground\" }\n"
            "  ink: { value: \"#1c1a15\", job: \"text\" }\n"
            "  accent: { value: \"#b3541e\", job: \"single accent\" }\n"
            "typography:\n"
            "  display: { value: \"Georgia\", substitute: \"Georgia\", job: \"display type, system serif\" }\n"
            "  body: { value: \"system-ui\", substitute: \"system-ui\", job: \"body type, system stack\" }\n"
            "spacing:\n"
            "  section: { value: \"64px\", job: \"section padding\" }\n"
            "rounded:\n"
            "  card: { value: \"4px\", job: \"card radius\" }\n"
            "---\n"
            "# D\n\nrefs https://a.example https://b.example https://c.example\n"
            "## Product direction\n- Audience: shop owners on phones\n- Primary action: checkout with saldo\n- States: empty cart, insufficient saldo\n"
            "## Visual traits\n- navy ink on light ground\n- hard offset shadows\n- price chips in {colors.accent}\n## Material system\n- y\n"
            "taken: a developed: b refused: c\n"
            "## Signature decisions\n- gold accent on CTAs\n- serif display type\n"
            "- asymmetric split hero with overlap\n## Seed layout consequence\n- x\n"
            "## Reference skeletons\n- lead: hero card grid\n"
            "Direction decision: delegated\n"
            "Composition arc: see the product -> check the chip -> checkout.\n"
            "Dominant object: the product card with the accent chip.\n"
            "Wow moment: none - synthetic probe fixture, no build.\n"
            "Thread: none - no thread in this probe fixture; the card carries the page.\n"
            + ANTI_STIFFNESS_RECORD
            + "## Known gaps\n- Synthetic probe fixture: no build, no screenshots, states beyond checkout not covered.\n")
        tok_proj = os.path.join(td, "tokgate")
        os.makedirs(tok_proj, exist_ok=True)
        def tok_gate(text):
            open(os.path.join(tok_proj, "DESIGN.md"), "w").write(text)
            return run([py, os.path.join(scripts, "design_gate.py"), tok_proj])
        r = tok_gate(tok_base)
        check("token frontmatter valid record passes design_gate",
              r.returncode == 0, r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            'accent: { value: "#b3541e", job: "single accent" }',
            'accent: { value: "#b3541e", job: accent: beam }'))
        check("token frontmatter rejects unquoted colon in plain scalar",
              r.returncode == 2 and "Token frontmatter" in r.stdout
              and "unquoted colon" in r.stdout, r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            'ground: { value: "#f7f5ef", job: "page ground" }',
            'ground: { value: #f7f5ef, job: "page ground" }'))
        check("token frontmatter rejects unquoted hex value",
              r.returncode == 2 and "Token frontmatter" in r.stdout
              and "quote hex" in r.stdout, r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            "typography:",
            '  brandish: { value: "#123456", job: "one-off hue" }\ntypography:'))
        check("token frontmatter rejects name outside closed vocabulary",
              r.returncode == 2 and "closed" in r.stdout, r.stdout[-200:])
        r = tok_gate(tok_base.replace("{colors.accent}", "{colors.nope}"))
        check("token references reject a broken reference",
              r.returncode == 2 and "Token references" in r.stdout
              and "does not resolve" in r.stdout, r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            'ink: { value: "#1c1a15", job: "text" }',
            'ink: { value: "#1c1a15" }'))
        check("token frontmatter rejects a token without job",
              r.returncode == 2 and "missing job" in r.stdout, r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            'display: { value: "Georgia", substitute: "Georgia", job: "display type, system serif" }',
            'display: { value: "Georgia", job: "display type, system serif" }'))
        check("token frontmatter rejects typography without substitute",
              r.returncode == 2 and "missing substitute" in r.stdout,
              r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            "## Known gaps\n- Synthetic probe fixture: no build, no screenshots, states beyond checkout not covered.\n",
            ""))
        check("design_gate rejects missing known gaps",
              r.returncode == 2 and "Known gaps" in r.stdout, r.stdout[-200:])
        r = tok_gate(tok_base.split("---\n", 2)[2].replace(
            "## Known gaps\n- Synthetic probe fixture: no build, no screenshots, states beyond checkout not covered.\n",
            "Tokens: not applicable (Operate surface - category grammar leads).\n"
            "Known gaps: not applicable (Operate surface - the five-second rule leads).\n"
            "Composition: not applicable (Operate surface - the five-second rule leads).\n").replace(
            "price chips in {colors.accent}", "price chips orange"))
        check("token and known gaps exemption passes on Operate surface",
              r.returncode == 0, r.stdout[-200:])
        # anti-stiffness record probes (v1.9.0): reference provenance
        # class, identity record, taste profile. tok_base carries all
        # three records, so the valid-record PASS above covers the
        # pass side; each probe below removes or breaks one record.
        r = tok_gate(tok_base)
        check("provenance, identity and taste records pass design_gate",
              r.returncode == 0
              and "PASS  Reference provenance" in r.stdout
              and "PASS  Identity record" in r.stdout
              and "PASS  Taste profile" in r.stdout, r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            "- https://b.example shipped, visual-system reference: split hero composition, product photo imagery, cart interaction, price content.\n", ""))
        check("design_gate rejects a reference without provenance class",
              r.returncode == 2 and "Reference provenance" in r.stdout
              and "without provenance class" in r.stdout, r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            "- https://a.example shipped, visual-system reference:",
            "- https://a.example concept, visual-system reference:"))
        check("design_gate rejects a concept as visual-system reference",
              r.returncode == 2 and "concept reference recorded" in r.stdout,
              r.stdout[-200:])
        r = tok_gate(tok_base.replace(" shipped, visual-system reference:",
                                      " concept, feature ideas only:"))
        check("design_gate rejects a direction with no shipped reference",
              r.returncode == 2 and "fewer than two shipped" in r.stdout,
              r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            "Product ritual: the owner checks the price chip, then pays from saldo.\n", ""))
        check("design_gate rejects a missing product ritual",
              r.returncode == 2 and "Identity record" in r.stdout,
              r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            "Not copied from reference: the reference card grid composition; the split hero leads instead.\n", ""))
        check("design_gate rejects a missing not-copied line",
              r.returncode == 2 and "Identity record" in r.stdout,
              r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            "Taste profile: synthetic probe fixture; no owner profile, direction delegated.\n", ""))
        check("design_gate rejects a missing taste profile",
              r.returncode == 2 and "Taste profile" in r.stdout,
              r.stdout[-200:])
        # pendulum lock-in probes (2026-12-23): generic calm-dark
        # template with flat vector hero must fail the imagery record.
        r = tok_gate(tok_base.replace(
            "Hero imagery: product object, the record shown whole on the platter.\n",
            "Hero imagery: flat vector mountain illustration on a calm dark ground.\n"))
        check("design_gate rejects flat generic vector hero imagery",
              r.returncode == 2 and "Hero imagery" in r.stdout,
              r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            "Hero imagery: product object, the record shown whole on the platter.\n", ""))
        check("design_gate rejects a missing hero imagery record",
              r.returncode == 2 and "Hero imagery" in r.stdout,
              r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            "split hero composition, product photo imagery, cart interaction, price content.",
            "calm dark colours and one accent."))
        check("design_gate rejects colour-only reference traits",
              r.returncode == 2 and "composition" in r.stdout
              and "imagery" in r.stdout, r.stdout[-200:])
        # research-combine-upgrade probes (2026-12-25 correction):
        # synthesis record passes, missing thesis fails, visual
        # repetition flags the bengkel section tour.
        r = tok_gate(tok_base)
        check("synthesis matrix and upgrade thesis pass design_gate",
              r.returncode == 0
              and "PASS  Research-combine-upgrade" in r.stdout,
              r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            "Upgrade thesis: combined version does the ritual better than each reference because object proof and transaction share one surface.\n", ""))
        check("design_gate rejects a missing upgrade thesis",
              r.returncode == 2 and "upgrade thesis" in r.stdout,
              r.stdout[-200:])
        tour_html = os.path.join(td, "tour-fixture.html")
        with open(tour_html, "w") as fh:
            fh.write("<html><body><h1>Bengkel</h1>"
                     + "".join(
                         f"<section class='band-{'dark' if i % 2 == 0 else 'light'}'>"
                         f"<h2>0{i + 1} Panel</h2>"
                         "<div class='panel card'>x</div>"
                         "<div class='card'>y</div>"
                         + "<span class='pill'>a</span>" * 3
                         + "<p>bukan di daftar fitur, yang menjawab, terjepit di rel</p>"
                         "</section>" for i in range(4))
                     + "</body></html>")
        r = run([py, os.path.join(scripts, "stiffness_check.py"), tour_html])
        check("stiffness flags numbered section tour dashboard costume",
              r.returncode == 2
              and "numbered-tour" in r.stdout
              and "alternating-bands" in r.stdout
              and "dashboard-costume" in r.stdout, r.stdout[-300:])
        bench_html = os.path.join(td, "bench-fixture.html")
        with open(bench_html, "w") as fh:
            fh.write("<html><body><div class='hero-object overlap'>"
                     "<h1>Dapur Pagi</h1><img src='etalase.jpg'></div>"
                     "<div class='counter'><button>Pesan</button>"
                     "<div class='receipt'>struk</div></div>"
                     "</body></html>")
        r = run([py, os.path.join(scripts, "stiffness_check.py"), bench_html])
        check("stiffness passes a benchmark-like physical place",
              r.returncode == 0, r.stdout[-300:])
        plant_html = os.path.join(td, "plant-fixture.html")
        with open(plant_html, "w") as fh:
            fh.write("<html><head><style>"
                     ".wrap{max-width:1180px}.a{max-width:1180px}.b{max-width:1180px}"
                     ".sign{background:linear-gradient(180deg,#8a5a2b,#6b421f);font-family:Caveat}"
                     ".plank{background:linear-gradient(180deg,#8a5a2b,#6b421f)}"
                     ".nota{background:linear-gradient(180deg,#8a5a2b,#6b421f);font-family:Caveat}"
                     ".price{font-family:Caveat}.zone-sign{font-family:Caveat}"
                     "body{background:#eef3e6;color:#1e4634}.x{color:#2e7d4f}.y{color:#57a773}.z{color:#14532d}"
                     "</style></head><body><h1>Toko Tanaman</h1>"
                     + "".join("<section class='wrap'><div class='zone bench'>"
                               "<div class='sign plank'>zona</div><div class='nota pin-1'>x</div>"
                               "</div></section>" for _ in range(3))
                     + "</body></html>")
        r = run([py, os.path.join(scripts, "stiffness_check.py"), plant_html])
        check("stiffness flags prop costume category palette plant shop",
              r.returncode == 2 and "prop-costume" in r.stdout
              and "category-palette" in r.stdout
              and "script-font-sprawl" in r.stdout, r.stdout[-400:])
        portfolio_html = os.path.join(td, "portfolio-fixture.html")
        with open(portfolio_html, "w") as fh:
            fh.write("<html><head><style>body{background:#0c1220;color:#5eead4}"
                     ".cta{background:#fbbf24;box-shadow:0 0 40px rgba(94,234,212,.5)}"
                     ".hero{background:radial-gradient(circle,#123,#0c1220)}</style></head><body>"
                     "<div class='hero desk'><div class='monitor'></div><div class='keyboard'></div>"
                     "<div class='mug'></div><div class='lamp'></div><h1>Portofolio proyek</h1></div>"
                     + "".join(
                         "<section><p class='eyebrow'>ditempel di papan gabus</p>"
                         f"<h2>Bagian {i}</h2><p>case study karya</p>"
                         "<div class='grid'>"
                         + "".join("<div class='card window-bar'><div class='gauge chart graph mockup'></div></div>" for _ in range(4))
                         + "</div></section>" for i in range(4))
                     + "</body></html>")
        r = run([py, os.path.join(scripts, "stiffness_check.py"), portfolio_html])
        check("stiffness flags hero-only physical section formula fake assets",
              r.returncode == 2 and "section-formula-repeat" in r.stdout
              and "physical-structure-ends" in r.stdout
              and "no-real-assets" in r.stdout
              and "repeated-window-chrome" in r.stdout
              and "ai-dark-glow" in r.stdout, r.stdout[-400:])
        for label, needle in (
                ("physical continuity", "Physical continuity:"),
                ("real evidence assets", "Real evidence assets:"),
                ("section rhythm", "Section rhythm variation:")):
            bad = "\n".join(ln for ln in tok_base.splitlines()
                            if not ln.startswith(needle)) + "\n"
            r = tok_gate(bad)
            check(f"design_gate rejects missing {label}",
                  r.returncode == 2 and label.split()[0].title() in r.stdout,
                  r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            "Palette source: the counter wood, painted wall and metal rail of the place itself.\n", ""))
        check("design_gate rejects missing palette source contract",
              r.returncode == 2 and "Palette source" in r.stdout,
              r.stdout[-200:])
        r = run([py, "-c",
                 "import importlib.util,sys;"
                 "spec=importlib.util.spec_from_file_location('inst',sys.argv[1]);"
                 "m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);"
                 "f=[v['family'] for v in m.DEFAULT_TASTE['verdicts']];"
                 "print(','.join(f));print(' | '.join(m.DEFAULT_TASTE['preferences']))",
                 os.path.join(scripts, "install.py")])
        check("taste seed leads research combine upgrade, no checklist families",
              "research shipped references, combine" in r.stdout
              and "thin-safe-build" not in r.stdout
              and "clean-saas-alternating" not in r.stdout,
              r.stdout[-200:])
        # clean-modern record probes (v2.0.0): states record and
        # signature interaction. tok_base carries both records, so the
        # valid-record PASS above covers the pass side.
        r = tok_gate(tok_base)
        check("states and signature interaction records pass design_gate",
              r.returncode == 0
              and "PASS  States recorded" in r.stdout
              and "PASS  Signature interaction" in r.stdout, r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            "Error state: the failed sync names the record and offers retry.\n", ""))
        check("design_gate rejects a missing error state",
              r.returncode == 2 and "States recorded" in r.stdout
              and "error" in r.stdout, r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            "Signature interaction: the record disc spins on hover of the player bar, 300ms ease-out.\n",
            "Signature interaction: smooth modern animations everywhere.\n"))
        check("design_gate rejects a vague signature interaction",
              r.returncode == 2 and "Signature interaction" in r.stdout,
              r.stdout[-200:])
        r = tok_gate(tok_base.replace(
            "Signature interaction: the record disc spins on hover of the player bar, 300ms ease-out.\n", ""))
        check("design_gate rejects a missing signature interaction",
              r.returncode == 2 and "Signature interaction" in r.stdout,
              r.stdout[-200:])
        # consumers read the frontmatter: export + spec compliance
        tok_out2 = os.path.join(td, "tokout2")
        open(os.path.join(tok_proj, "DESIGN.md"), "w").write(tok_base)
        r = run([py, os.path.join(scripts, "token_export.py"), tok_proj,
                 "--out", tok_out2])
        css_out = ""
        if os.path.isfile(os.path.join(tok_out2, "tokens.css")):
            css_out = open(os.path.join(tok_out2, "tokens.css")).read()
        check("token_export reads token frontmatter",
              r.returncode == 0 and "--ground: #f7f5ef" in css_out
              and "--font-display: Georgia" in css_out, r.stdout[:120])
        open(os.path.join(tok_proj, "index.html"), "w").write(
            "<style>body{background:#f7f5ef;color:#1c1a15;"
            "font-family:Georgia,serif}.a{color:#b3541e}</style>")
        r = run([py, os.path.join(scripts, "spec_compliance.py"), tok_proj])
        check("spec compliance reads token frontmatter",
              r.returncode == 0, r.stdout[-160:])
        dr = os.path.join(td, "drprobe.html")
        with open(dr, "w") as f:
            f.write("<html><body><p>Lorem ipsum dolor sit amet, John Doe, user@example.com</p></body></html>")
        r = run([sys.executable, os.path.join(skill, "scripts", "data_realism.py"), dr])
        check("data_realism flags placeholder data", r.returncode == 2 and "lorem" in r.stdout.lower(), r.stdout[:80])
        # Direction cards render research-derived directions only.
        # The tool embeds no visual families: the agent researches
        # shipped references, authors a directions JSON, and the tool
        # validates provenance, palette spread, and skeleton distance.
        def dc_direction(name, url, palette, fragment, css):
            return {"name": name, "reference_url": url,
                    "reference_name": name + " reference",
                    "taken": "one concrete trait borrowed from the reference",
                    "composition": "one dominant object with a clear arc",
                    "palette": palette,
                    "typography": "one type voice with a stated job",
                    "html": fragment, "css": css}
        dc_dirs = [
            dc_direction(
                "Ledger probe", "https://teenage.engineering/products",
                ["#f4efe4", "#141310", "#e4572e"],
                "<header><span>PROBE</span></header><h3>Real headline</h3>"
                "<table><tr><td>Alpha row</td><td>18 ms</td></tr>"
                "<tr><td>Beta row</td><td>412 W</td></tr></table>"
                "<button>Real action</button>",
                ".dir-ledger-probe{background:#f4efe4;color:#141310}"
                ".dir-ledger-probe table{width:100%}"),
            dc_direction(
                "Photo probe", "https://www.sonos.com/en-us/home",
                ["#23211d", "#f7efe0", "#f5a623"],
                "<figure><figcaption>Room at dusk</figcaption></figure>"
                "<p>Real headline</p><ul><li><b>Alpha row</b>"
                "<span>first detail</span></li></ul>"
                "<a href=\"#\">Real action</a>",
                ".dir-photo-probe{background:#23211d;color:#f7efe0}"
                ".dir-photo-probe figure{min-height:90px}"),
            dc_direction(
                "Index probe", "https://www.ikea.com/id/en/cat/smart-home/",
                ["#ffffff", "#111111", "#0058a3"],
                "<article><h3>Real headline</h3><p>Supporting line.</p>"
                "<ol><li>Alpha row</li><li>Beta row</li></ol>"
                "<aside>Terms in the small print.</aside>"
                "<button>Real action</button></article>",
                ".dir-index-probe{background:#fff;color:#111}"
                ".dir-index-probe ol{line-height:2}"),
        ]
        dc_json = os.path.join(td, "directions.json")
        with open(dc_json, "w") as fh:
            json.dump({"project": "Probe", "seed": "baggage tags",
                       "directions": dc_dirs}, fh)
        cards_out = os.path.join(td, "cards.html")
        r = run([sys.executable, os.path.join(skill, "scripts", "direction_cards.py"),
                 "--directions", dc_json, "--out", cards_out])
        cards_html = open(cards_out).read() if os.path.isfile(cards_out) else ""
        check("direction_cards renders research-derived directions",
              r.returncode == 0
              and cards_html.count('<section class="direction-card">') == 3
              and "teenage.engineering" in cards_html
              and "sonos.com" in cards_html
              and "ikea.com" in cards_html
              and "Alpha row" in cards_html, r.stdout[:120])
        r = run([sys.executable, os.path.join(skill, "scripts", "direction_cards.py"),
                 "--project", "Probe", "--out", cards_out])
        check("direction_cards refuses without research",
              r.returncode == 2 and "research" in (r.stdout + r.stderr).lower(),
              (r.stdout + r.stderr)[:120])
        dc_same = json.loads(json.dumps(dc_dirs))
        dc_same[1]["html"] = dc_same[0]["html"]
        dc_same_json = os.path.join(td, "directions-same.json")
        with open(dc_same_json, "w") as fh:
            json.dump({"project": "Probe", "directions": dc_same}, fh)
        r = run([sys.executable, os.path.join(skill, "scripts", "direction_cards.py"),
                 "--directions", dc_same_json, "--out", cards_out])
        check("direction_cards rejects twin skeletons",
              r.returncode == 2 and "skeleton" in (r.stdout + r.stderr),
              (r.stdout + r.stderr)[:120])
        dc_grad = json.loads(json.dumps(dc_dirs))
        dc_grad[0]["css"] += (".dir-ledger-probe h3{background:"
                              "linear-gradient(90deg,#2563eb,#9333ea)}")
        dc_grad_json = os.path.join(td, "directions-grad.json")
        with open(dc_grad_json, "w") as fh:
            json.dump({"project": "Probe", "directions": dc_grad}, fh)
        r = run([sys.executable, os.path.join(skill, "scripts", "direction_cards.py"),
                 "--directions", dc_grad_json, "--out", cards_out])
        check("direction_cards rejects blue purple gradient",
              r.returncode == 2 and "gradient" in (r.stdout + r.stderr),
              (r.stdout + r.stderr)[:120])
        tp_env = dict(os.environ, SLOPBANE_HOME=os.path.join(td, "tastehome"))
        r = subprocess.run([sys.executable, os.path.join(skill, "scripts", "taste_profile.py"), "record",
                            "--verdict", "rejected", "--family", "soft elevation", "--project", "Probe",
                            "--note", "probe"], capture_output=True, text=True, env=tp_env)
        r2 = subprocess.run([sys.executable, os.path.join(skill, "scripts", "taste_profile.py"), "show"],
                            capture_output=True, text=True, env=tp_env)
        check("taste_profile records and shows verdicts", r.returncode == 0 and "REJECTED-BEFORE" in r2.stdout, r2.stdout[:80])
        tp_exp = os.path.join(td, "tp-export.json")
        r = subprocess.run([sys.executable, os.path.join(skill, "scripts", "taste_profile.py"), "export", tp_exp],
                           capture_output=True, text=True, env=tp_env)
        tp_env2 = dict(os.environ, SLOPBANE_HOME=os.path.join(td, "tastehome-b"))
        r2 = subprocess.run([sys.executable, os.path.join(skill, "scripts", "taste_profile.py"), "import", tp_exp],
                            capture_output=True, text=True, env=tp_env2)
        r3 = subprocess.run([sys.executable, os.path.join(skill, "scripts", "taste_profile.py"), "import", tp_exp],
                            capture_output=True, text=True, env=tp_env2)
        check("taste_profile export/import merges and dedupes",
              r.returncode == 0 and "+1 verdicts" in r2.stdout and "+0 verdicts" in r3.stdout,
              (r2.stdout + r3.stdout)[:120])
        bb_proj = os.path.join(td, "bbproj")
        os.makedirs(bb_proj, exist_ok=True)
        with open(os.path.join(bb_proj, "DESIGN.md"), "w") as f:
            f.write("# P\nDirection decision: delegated\n## Tokens\n| --ink | #111 |\n"
                    "## Signature decisions\n- asymmetric grid layout\n- hard offset shadows\n")
        r = run([sys.executable, os.path.join(skill, "scripts", "builder_brief.py"), bb_proj])
        check("builder_brief extracts spec block",
              r.returncode == 0 and "BUILD SPEC" in r.stdout and "--ink" in r.stdout
              and "HARD CONSTRAINTS" in r.stdout, r.stdout[:100])
        sg_proj = os.path.join(td, "sgproj")
        os.makedirs(sg_proj, exist_ok=True)
        shutil.copy(os.path.join(skill, "examples", "slop-sample.html"),
                    os.path.join(sg_proj, "index.html"))
        r = run([sys.executable, os.path.join(skill, "scripts", "ship_gate.py"), sg_proj])
        check("ship_gate blocks a slop build",
              r.returncode == 2 and "SHIP GATE FAIL" in r.stdout, r.stdout[:120])
        shutil.copy(os.path.join(skill, "examples", "clean-modern.html"),
                    os.path.join(sg_proj, "index.html"))
        r = run([sys.executable, os.path.join(skill, "scripts", "ship_gate.py"), sg_proj])
        check("ship_gate passes detector+deep on clean example",
              "PASS  detector" in r.stdout and "PASS  deep_scan" in r.stdout, r.stdout[:160])
        check("ship_gate runs data realism + taste steps",
              "data_realism" in r.stdout and "taste conflict" in r.stdout, r.stdout[:200])
        check("ship_gate counterweight passes a divergent clean build",
              "PASS  zero-tell counterweight" in r.stdout, r.stdout[:200])
        shutil.copy(os.path.join(skill, "examples", "tidiness-messy.html"),
                    os.path.join(sg_proj, "index.html"))
        r = run([sys.executable, os.path.join(skill, "scripts", "ship_gate.py"), sg_proj])
        check("ship_gate counterweight fails a flat clean build",
              "FAIL  zero-tell counterweight" in r.stdout
              and "evidence mass 0.00" in r.stdout, r.stdout[:200])
        shutil.copy(os.path.join(skill, "examples", "zero-tell-midband.html"),
                    os.path.join(sg_proj, "index.html"))
        r = run([sys.executable, os.path.join(skill, "scripts", "ship_gate.py"), sg_proj])
        check("ship_gate counterweight passes midband (mass 1.00; derivative, not flat trap)",
              "PASS  divergence from slop corpus" in r.stdout
              and "PASS  zero-tell counterweight" in r.stdout, r.stdout[:200])
        # Rendered-DOM gate is mandatory now: --skip-render needs a waiver.
        r = run([sys.executable, os.path.join(skill, "scripts", "ship_gate.py"), sg_proj, "--skip-render"])
        check("ship_gate rejects --skip-render without a waiver",
              r.returncode == 2 and "--render-waiver" in r.stdout, r.stdout[:120])
        r = run([sys.executable, os.path.join(skill, "scripts", "ship_gate.py"), sg_proj,
                 "--skip-render", "--render-waiver", "selftest probe"])
        check("ship_gate records a render waiver instead of failing silently",
              "render waived: selftest probe" in r.stdout
              and "SKIP  rendered DOM check (waived: selftest probe)" in r.stdout, r.stdout[:200])
        check("ship_gate dial step skips with no dials declared",
              "SKIP  liveliness dials (no dials declared in DESIGN.md)" in r.stdout, r.stdout[:200])
        # A build clean on disk that injects slop at runtime must fail on
        # the rendered DOM while the source detector still passes.
        shutil.copy(os.path.join(skill, "examples", "render-only-slop.html"),
                    os.path.join(sg_proj, "index.html"))
        r = run([sys.executable, os.path.join(skill, "scripts", "ship_gate.py"), sg_proj])
        check("ship_gate rendered-DOM gate catches render-only slop",
              "PASS  detector" in r.stdout
              and "FAIL  rendered DOM (detector on render)" in r.stdout
              and "render-only: " in r.stdout
              and "lorem" in r.stdout, r.stdout[:300])
        # Without a browser the gate must fail explicitly, never pass a
        # build it never rendered.
        no_browser_env = dict(os.environ)
        no_browser_env["HOME"] = os.path.join(td, "empty-home")
        os.makedirs(no_browser_env["HOME"], exist_ok=True)
        no_browser_env["PATH"] = os.path.join(td, "empty-path")
        os.makedirs(no_browser_env["PATH"], exist_ok=True)
        no_browser_env.pop("CHROME_BIN", None)
        r = subprocess.run([sys.executable, os.path.join(skill, "scripts", "ship_gate.py"), sg_proj],
                           capture_output=True, text=True, env=no_browser_env)
        check("ship_gate fails explicitly with no browser",
              r.returncode == 2 and "no headless browser found" in r.stdout
              and "SHIP GATE PASS" not in r.stdout, r.stdout[:300])
        r = run([sys.executable, os.path.join(skill, "scripts", "slopbane.py"),
                 os.path.join(skill, "examples", "modern-popular.html"), "--score-only"])
        check("modern-popular example scores <= 10", r.stdout.strip().isdigit() and int(r.stdout.strip()) <= 10, r.stdout[:40])
        corpus = os.listdir(os.path.join(skill, "examples", "exemplars"))
        check("slop exemplar corpus present", len([c for c in corpus if c.endswith(".html")]) >= 6, str(corpus))
        r = run([sys.executable, os.path.join(skill, "scripts", "divergence.py"),
                 os.path.join(skill, "examples", "exemplars", "fintech-soft.html")])
        check("divergence fails a corpus exemplar", r.returncode == 2, r.stdout[:80])
        check("signature moves + glossary present",
              os.path.isfile(os.path.join(skill, "references", "signature-moves.md"))
              and os.path.isfile(os.path.join(skill, "references", "glossary.md")), "")
        # interaction effects + universal stack references are wired in
        fx_path = os.path.join(skill, "references", "interaction-effects.md")
        stack_path = os.path.join(skill, "references", "universal-stack.md")
        fx = open(fx_path).read() if os.path.isfile(fx_path) else ""
        stack = open(stack_path).read() if os.path.isfile(stack_path) else ""
        skill_md = open(os.path.join(skill, "SKILL.md")).read()
        lite_md = open(os.path.join(skill, "references", "lite.md")).read()
        effects = ["Magnetic button", "Spotlight card", "Tilt card",
                   "Scroll reveal", "Sticky header", "Hover feedback",
                   "Dropdown menu", "Custom cursor", "Smooth scrolling",
                   "Back to top"]
        stacks = ["React", "Vue", "Svelte", "Angular", "Laravel",
                  "WordPress", "Django", "Flask", "Go templates",
                  "Rails", "Blazor", "Thymeleaf"]
        check("interaction effects reference covers ten recipes",
              all(e in fx for e in effects)
              and "prefers-reduced-motion" in fx
              and "one signature" in fx, "")
        check("universal stack reference covers the matrix",
              all(s in stack for s in stacks)
              and "existing stack" in stack, "")
        check("interaction + stack references wired into routing",
              "references/interaction-effects.md" in skill_md
              and "references/universal-stack.md" in skill_md
              and "interaction-effects.md" in lite_md
              and "universal-stack.md" in lite_md, "")
        commerce_path = os.path.join(skill, "references", "commerce-patterns.md")
        commerce = open(commerce_path).read() if os.path.isfile(commerce_path) else ""
        patterns = ["Liquid glass price box", "Shimmer button",
                    "Fly to cart", "Image hover swap", "Promo marquee",
                    "Quick view", "Sticky add to cart"]
        check("commerce patterns reference covers seven recipes",
              all(p in commerce for p in patterns)
              and "prefers-reduced-motion" in commerce
              and "one signature commerce" in commerce
              and "aria-live" in commerce, "")
        check("commerce patterns wired into routing",
              "references/commerce-patterns.md" in skill_md
              and "commerce-patterns.md" in lite_md, "")
        three_path = os.path.join(skill, "references", "threejs-3d.md")
        three = open(three_path).read() if os.path.isfile(three_path) else ""
        check("threejs reference covers scene discipline",
              all(t in three for t in ["Product viewer", "Spatial data",
                                       "pixelRatio", "IntersectionObserver",
                                       "dispose", "poster",
                                       "React Three Fiber"])
              and "prefers-reduced-motion" in three
              and "One 3D scene per page" in three, "")
        charts_path = os.path.join(skill, "references", "dashboard-charts.md")
        charts = open(charts_path).read() if os.path.isfile(charts_path) else ""
        check("dashboard charts reference covers recharts discipline",
              all(c in charts for c in ["Recharts", "ResponsiveContainer",
                                        "LineChart", "BarChart", "Tooltip",
                                        "data table"])
              and "prefers-reduced-motion" in charts
              and "existing stack" in charts, "")
        check("threejs + charts references wired into routing",
              "references/threejs-3d.md" in skill_md
              and "references/dashboard-charts.md" in skill_md
              and "threejs-3d.md" in lite_md
              and "dashboard-charts.md" in lite_md, "")
        # critique loop, dataset, states, scale, motion, fresh-account refs
        def _ref(name):
            p = os.path.join(skill, "references", name)
            return open(p).read() if os.path.isfile(p) else ""
        critique = _ref("visual-critique-loop.md")
        check("visual critique loop reference covers the loop",
              all(t in critique for t in ["Two rounds maximum",
                                          "The seven axes",
                                          "rendered_probe.mjs",
                                          "owner's verdict"]), "")
        dataset = _ref("reference-dataset.md")
        check("reference dataset reference covers entry discipline",
              all(t in dataset for t in ["Entry format",
                                         "Expiry and review",
                                         "not recorded"]), "")
        states = _ref("component-states.md")
        check("component states reference covers the matrix",
              all(t in states for t in ["The matrix", "Focus-visible",
                                        "Gate checklist"]), "")
        scale = _ref("type-spacing-scale.md")
        check("type spacing scale reference covers both ladders",
              all(t in scale for t in ["ratio 1.2", "4px base",
                                       "Tokens"]), "")
        motion = _ref("motion-budget.md")
        check("motion budget reference covers the numbers",
              all(t in motion for t in ["80-120ms", "120-180ms",
                                        "180-260ms", "300-500ms",
                                        "800ms", "One signature motion",
                                        "prefers-reduced-motion"]), "")
        fresh = _ref("fresh-account-test.md")
        check("fresh account test reference covers the procedure",
              all(t in fresh for t in ["13 entries", "No coaching",
                                       "negative example",
                                       "benchmark"]), "")
        probe_path = os.path.join(skill, "scripts", "rendered_probe.mjs")
        probe = open(probe_path).read() if os.path.isfile(probe_path) else ""
        check("rendered probe present and never reads class names",
              bool(probe) and "className" not in probe
              and "classList" not in probe, "")
        readme_path = os.path.join(os.path.dirname(os.path.dirname(skill)),
                                   "README.md")
        readme_md = open(readme_path).read() if os.path.isfile(readme_path) else None
        new_refs = ["visual-critique-loop.md", "reference-dataset.md",
                    "component-states.md", "type-spacing-scale.md",
                    "motion-budget.md", "fresh-account-test.md"]
        check("critique/dataset/states/scale/motion/fresh wired into routing",
              all("references/" + r in skill_md for r in new_refs)
              and all(r in lite_md for r in new_refs)
              and "rendered_probe.mjs" in skill_md
              and (readme_md is None
                   or all(r in readme_md for r in new_refs)), "")
        r = run([sys.executable, os.path.join(skill, "scripts", "rule_miner.py"),
                 os.path.join(skill, "examples", "exemplars", "saas-landing.html"),
                 "--accepted", os.path.join(skill, "examples", "modern-popular.html")])
        check("rule miner proposes candidates", "candidate:" in r.stdout, r.stdout[:80])
        r = run([sys.executable, os.path.join(skill, "scripts", "voice_check.py"),
                 os.path.join(skill, "examples", "modern-popular.html")])
        check("voice check clean on example", r.returncode == 0, r.stdout[:60])
        r = run([sys.executable, os.path.join(skill, "scripts", "doctor.py"), "--project", td])
        check("doctor reports", "SLOPBANE DOCTOR" in r.stdout, r.stdout[:60])
        # direction-decision hard gate: complete record minus the decision line fails
        with open(os.path.join(dg, "DESIGN.md"), "w") as f:
            f.write("# P\n## Visual traits\nseen\n## Material system\nx\n## Tokens\n| a | #fff |\nhttps://a.com https://b.com https://c.com\ntaken developed refused\n"
                    "## Signature decisions\n- one\n- two\n- three\n"
                    "## Seed layout consequence\nthe seed moved the nav to the bottom\n"
                    "## Reference skeletons\n- refa: sidebar hero panel table\n")
        r = run([sys.executable, os.path.join(skill, "scripts", "design_gate.py"), dg])
        check("design_gate fails without a direction decision", r.returncode == 2 and "Direction decision" in r.stdout, r.stdout[:80])
        rust_bin_dd = os.path.join(skill, "scripts-rust", "bin", "slopbane")
        if os.path.isfile(rust_bin_dd):
            r = run([rust_bin_dd, "design-gate", dg])
            check("rust design-gate fails without a direction decision", r.returncode == 2 and "Direction decision" in r.stdout, r.stdout[:80])
        # concept_seed reads the taste profile: rejected families surface and are avoided
        taste_home = os.path.join(td, "tastehome2")
        os.makedirs(taste_home, exist_ok=True)
        with open(os.path.join(taste_home, "taste-profile.json"), "w") as f:
            json.dump({"verdicts": [{"date": "2026-11-30", "verdict": "rejected",
                                     "family": "dark instrument", "project": "Probe",
                                     "note": "probe"}], "preferences": []}, f)
        cs_env = dict(os.environ, SLOPBANE_HOME=taste_home)
        r = subprocess.run([sys.executable, os.path.join(skill, "scripts", "concept_seed.py"),
                            "--mode", "Operate", "--seed", "probe", "--avoid-used", "--json"],
                           capture_output=True, text=True, env=cs_env)
        try:
            cs = json.loads(r.stdout)
            cs_ok = ("dark instrument" in cs.get("rejected_before", [])
                     and cs["assigned"]["family"] != "instrument")
        except (ValueError, KeyError, TypeError):
            cs_ok = False
        check("concept_seed surfaces and avoids rejected families", cs_ok, r.stdout[:120])
        # Legacy alias: the misspelled SLOPANE_HOME is still honored
        # (concept_seed used to read only it), but the canonical name
        # is SLOPBANE_HOME. A run with only the legacy var set must
        # read the same profile.
        cs_legacy_env = dict(os.environ, SLOPANE_HOME=taste_home)
        cs_legacy_env.pop("SLOPBANE_HOME", None)
        r = subprocess.run([sys.executable, os.path.join(skill, "scripts", "concept_seed.py"),
                            "--mode", "Operate", "--seed", "probe", "--avoid-used", "--json"],
                           capture_output=True, text=True, env=cs_legacy_env)
        try:
            cs_legacy = json.loads(r.stdout)
            cs_legacy_ok = "dark instrument" in cs_legacy.get("rejected_before", [])
        except ValueError:
            cs_legacy_ok = False
        check("concept_seed still honors legacy SLOPANE_HOME", cs_legacy_ok, r.stdout[:120])
        # post-edit hook: reports findings on a slop file, silent on a clean one
        hook_probe = os.path.join(td, "hookprobe.html")
        with open(hook_probe, "w") as f:
            f.write("<html><head><title>Document</title></head><body><p>Lorem ipsum dolor sit amet</p></body></html>")
        r = subprocess.run([sys.executable, os.path.join(skill, "scripts", "hook_post_edit.py")],
                           input=json.dumps({"tool_input": {"file_path": hook_probe}}),
                           capture_output=True, text=True)
        check("hook_post_edit reports findings", r.returncode == 0 and "slopbane:" in r.stdout and "lorem" in r.stdout, r.stdout[:80])
        r = subprocess.run([sys.executable, os.path.join(skill, "scripts", "hook_post_edit.py")],
                           input=json.dumps({"tool_input": {"file_path": os.path.join(td, "nope.bin")}}),
                           capture_output=True, text=True)
        check("hook_post_edit stays silent on unknown files", r.returncode == 0 and r.stdout.strip() == "", r.stdout[:80])
        cmd_file = os.path.join(skill, "commands", "slopbane.md")
        cmd_ok = os.path.isfile(cmd_file) and "$ARGUMENTS" in open(cmd_file).read() and "gate" in open(cmd_file).read()
        check("slash command file routes modes", cmd_ok, cmd_file)
        r = run([sys.executable, "-c",
                 "import sys; sys.path.insert(0, sys.argv[1]); from reference_analyze import apca_lc; "
                 "print(round(apca_lc((0,0,0),(255,255,255)),1), round(apca_lc((255,255,255),(0,0,0)),1))",
                 os.path.join(skill, "scripts")])
        check("APCA Lc matches reference values (106 / -108)", "106.0 -107.9" in r.stdout, r.stdout[:80])
        tok_out = os.path.join(td, "tokout")
        tok_proj = os.path.join(td, "tokproj")
        os.makedirs(tok_proj, exist_ok=True)
        with open(os.path.join(tok_proj, "DESIGN.md"), "w") as f:
            f.write("# P\n## Tokens\n| --ground | #f4f1e8 |\n| --accent | #1f4fd6 |\n| --font-display | Archivo, sans-serif |\n")
        r = run([sys.executable, os.path.join(skill, "scripts", "token_export.py"), tok_proj, "--out", tok_out])
        check("token_export emits 4 formats", r.returncode == 0 and os.path.isfile(os.path.join(tok_out, "tokens.css")) and os.path.isfile(os.path.join(tok_out, "figma-variables.json")), r.stdout[:80])
        r = run([sys.executable, os.path.join(skill, "scripts", "motion_recipes.py"), "fade-up", "tick"])
        check("motion_recipes emits CSS with reduced-motion guard", r.returncode == 0 and "prefers-reduced-motion" in r.stdout, r.stdout[:80])
        mcp_in = ('{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}\n'
                  '{"jsonrpc":"2.0","id":2,"method":"tools/list"}\n')
        r = subprocess.run([sys.executable, os.path.join(skill, "scripts", "mcp_server.py")],
                           input=mcp_in, capture_output=True, text=True, timeout=60)
        check("mcp_server answers initialize + tools/list", '"slopbane"' in r.stdout and "slopbane_detect" in r.stdout, r.stdout[:80])
        rust_bin = os.path.join(skill, "scripts-rust", "bin", "slopbane")
        go_bin = os.path.join(skill, "scripts-go", "bin", "slopbane")
        if os.path.isfile(rust_bin):
            r = run([rust_bin, "apca", "#000000", "#ffffff"])
            check("rust apca subcommand Lc 106.0", "Lc 106.0" in r.stdout, r.stdout[:80])
            r = run([rust_bin, "design-gate", dg])
            check("rust design-gate matches python verdict", r.returncode == 2, r.stdout[:80])
            r = run([rust_bin, "design-check", dr])
            check("rust design-check runs", r.returncode in (0, 2) and "design check:" in r.stdout, r.stdout[:80])
        if os.path.isfile(go_bin):
            r = run([go_bin, "apca", "#767676", "#ffffff"])
            check("go apca subcommand Lc 71.6", "Lc 71.6" in r.stdout, r.stdout[:80])
        deep_bin = os.path.join(skill, "scripts-rust-deep", "bin", "slopbane-deep")
        if os.path.isfile(deep_bin):
            import struct as _st, zlib as _zl
            def _chunk(t, d):
                c = _st.pack(">I", len(d)) + t + d
                return c + _st.pack(">I", _zl.crc32(t + d) & 0xffffffff)
            _rows = b""
            for _y in range(60):
                _row = b""
                for _x in range(80):
                    _row += bytes([139, 92, 246]) if 20 < _x < 60 and 15 < _y < 45 else bytes([10, 10, 18])
                _rows += b"\x00" + _row
            _png = os.path.join(td, "glow.png")
            open(_png, "wb").write(b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", _st.pack(">IIBBBBB", 80, 60, 8, 2, 0, 0, 0)) + _chunk(b"IDAT", _zl.compress(_rows)) + _chunk(b"IEND", b""))
            _probe = os.path.join(td, "shotprobe")
            os.makedirs(_probe, exist_ok=True)
            open(os.path.join(_probe, "a.html"), "w").write("<html><body>x</body></html>")
            rp = run([sys.executable, os.path.join(skill, "scripts", "deep_scan.py"), _probe, "--shot", _png])
            rr = run([deep_bin, _probe, "--shot", _png])
            check("rust deep --shot parity incl. GLOW CENTROID", "GLOW CENTROID" in rr.stdout and rp.stdout.splitlines()[1] == rr.stdout.splitlines()[1], rr.stdout[:100])
            check("centroid fail exits 2 (python + rust)", rp.returncode == 2 and rr.returncode == 2 and "CENTROID FAIL" in rp.stdout and "CENTROID FAIL" in rr.stdout, f"py {rp.returncode} rs {rr.returncode}")
            _wrows = b""
            for _y in range(60):
                _wrows += b"\x00" + bytes([242, 240, 235]) * 80
            _wpng = os.path.join(td, "washed.png")
            open(_wpng, "wb").write(b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", _st.pack(">IIBBBBB", 80, 60, 8, 2, 0, 0, 0)) + _chunk(b"IDAT", _zl.compress(_wrows)) + _chunk(b"IEND", b""))
            wp = run([sys.executable, os.path.join(skill, "scripts", "deep_scan.py"), _probe, "--shot", _wpng])
            wr = run([deep_bin, _probe, "--shot", _wpng])
            check("washed centroid fails (python + rust)", wp.returncode == 2 and wr.returncode == 2 and "WASHED CENTROID" in wp.stdout and "WASHED CENTROID" in wr.stdout, f"py {wp.returncode} rs {wr.returncode}")
            # promise check: DESIGN.md promises dark ground, washed shot is light
            _pproj = os.path.join(td, "promiseproj")
            os.makedirs(_pproj, exist_ok=True)
            open(os.path.join(_pproj, "DESIGN.md"), "w").write(
                "# D\n## Tokens\n| --ground | #101418 |\n| --accent | #c2410c |\n")
            r = run([sys.executable, os.path.join(skill, "scripts", "promise_check.py"), _pproj, "--shot", _wpng])
            check("promise check catches dark-promise light-render", r.returncode == 2 and "promised dark" in r.stdout, r.stdout[:100])
            open(os.path.join(_pproj, "DESIGN.md"), "w").write(
                "# D\n## Tokens\n| --ground | #f2f0eb |\n")
            r = run([sys.executable, os.path.join(skill, "scripts", "promise_check.py"), _pproj, "--shot", _wpng])
            check("promise check passes kept promise", r.returncode == 0, r.stdout[:100])
        r = run([sys.executable, os.path.join(skill, "scripts", "fuzz_parity.py"), "--n", "6", "--seed", "1"])
        check("fuzz parity harness: 4 implementations agree", r.returncode == 0 and "0 mismatch" in r.stdout, r.stdout[-100:])
        _node = shutil.which("node")
        if _node:
            _syntax_ok = True
            for _mjs in ("motion_qa.mjs", "liveness_check.mjs", "tidiness_check.mjs"):
                _r = run([_node, "--check", os.path.join(skill, "scripts", _mjs)])
                _syntax_ok = _syntax_ok and _r.returncode == 0
            check("motion_qa + liveness + tidiness syntax", _syntax_ok)
        r = run([sys.executable, os.path.join(skill, "scripts", "reference_analyze.py"), "--png", os.path.join(skill, "examples", "shot.png")]) if os.path.isfile(os.path.join(skill, "examples", "shot.png")) else run([sys.executable, os.path.join(skill, "scripts", "reference_analyze.py")])
        check("reference_analyze runs", r.returncode in (0, 1), r.stdout[:80])
        # JPG/WebP support: build the same image in three formats with
        # Pillow; all three must analyze (exit 0, palette numbers), and
        # --distance must work with JPG refs (same image = clone-close).
        try:
            from PIL import Image as _PILImage
            _pil_ok = True
        except ImportError:
            _pil_ok = False
        if _pil_ok:
            _img = _PILImage.new("RGB", (120, 80))
            _px = _img.load()
            for _y in range(80):
                for _x in range(120):
                    _px[_x, _y] = (_x * 2 % 256, 120 + _y, 200 - _x)
            _img.save(os.path.join(td, "shot.png"))
            _img.save(os.path.join(td, "shot.jpg"), quality=90)
            _img.save(os.path.join(td, "shot.webp"), quality=90)
            _ra_ok = True
            for _fmt in ("shot.png", "shot.jpg", "shot.webp"):
                _r = run([sys.executable, os.path.join(skill, "scripts", "reference_analyze.py"),
                          "--png", os.path.join(td, _fmt)])
                _ra_ok = _ra_ok and _r.returncode == 0 and "color buckets" in _r.stdout
            check("reference_analyze reads PNG + JPG + WebP", _ra_ok)
            _refs = os.path.join(td, "raproj", ".slopbane", "refs")
            os.makedirs(_refs, exist_ok=True)
            shutil.copy(os.path.join(td, "shot.jpg"), os.path.join(_refs, "shot.jpg"))
            _r = run([sys.executable, os.path.join(skill, "scripts", "reference_analyze.py"),
                      os.path.join(td, "raproj"), "--distance", os.path.join(td, "shot.png")])
            check("reference_analyze --distance works on JPG refs",
                  _r.returncode == 2 and "CLONE WARNING" in _r.stdout and "shot.jpg" in _r.stdout,
                  _r.stdout[-120:])
        else:
            check("reference_analyze reads PNG + JPG + WebP", False, "PIL missing in test env")
        bounce_probe = os.path.join(td, "bounce.html")
        with open(bounce_probe, "w") as f:
            f.write('<div class="debounce-handler">x</div>')
        r = run(det + ["--json", bounce_probe])
        try:
            bounce_ids = {f["rule"] for res in json.loads(r.stdout)["results"] for f in res["findings"]}
        except (ValueError, KeyError, TypeError):
            bounce_ids = {"parse-error"}
        check("bounce-easing ignores debounce", "bounce-easing" not in bounce_ids, ",".join(sorted(bounce_ids)))
        fix_probe = os.path.join(td, "fixme.html")
        with open(fix_probe, "w") as f:
            f.write("<p>Here's the thing: it works — mostly.</p><a href=\"/x\">Go →</a>")
        r = run([sys.executable, os.path.join(skill, "scripts", "autofix.py"), "--write", fix_probe])
        fixed_text = open(fix_probe).read()
        check("autofix applies mechanical fixes",
              "Here's the thing" not in fixed_text and "—" not in fixed_text and "→" not in fixed_text,
              fixed_text[:100])
        comp_probe = os.path.join(td, "comp.html")
        with open(comp_probe, "w") as f:
            f.write('<div role="dialog"><button><svg></svg></button><input type="text"></div>')
        r = run([sys.executable, os.path.join(skill, "scripts", "component_lint.py"), comp_probe])
        check("component lint flags behavior gaps", r.returncode == 2 and "modal-no-esc" in r.stdout, r.stdout[:120])
        r = run([sys.executable, os.path.join(skill, "scripts", "convergence.py"), "--check", td])
        check("convergence check runs", r.returncode in (0, 2), r.stdout[:120])
        mode_proj = os.path.join(td, "modeproj")
        os.makedirs(mode_proj)
        r = run([sys.executable, os.path.join(skill, "scripts", "mode.py"), "init", mode_proj])
        check("mode init scaffolds DESIGN.md", os.path.isfile(os.path.join(mode_proj, "DESIGN.md")), r.stdout[:120])
        audit_probe = os.path.join(td, "audit.html")
        with open(audit_probe, "w") as f:
            f.write('<style>@keyframes f{to{top:1px}}.x{animation:f 1s infinite;transition:width .3s}</style>'
                    '<svg viewBox="0 0 24 24" stroke-width="2" fill="none"></svg>'
                    '<svg viewBox="0 0 32 32" stroke-width="1" fill="red"></svg>'
                    '<script>await fetch("/x")</script>')
        r = run([sys.executable, os.path.join(skill, "scripts", "motion_audit.py"), audit_probe])
        check("motion audit flags layout animation", "layout-animation" in r.stdout, r.stdout[:120])
        r = run([sys.executable, os.path.join(skill, "scripts", "icon_check.py"), audit_probe])
        check("icon check flags family drift", "icon-grid-drift" in r.stdout, r.stdout[:120])
        r = run([sys.executable, os.path.join(skill, "scripts", "state_check.py"), audit_probe])
        check("state check flags missing states", r.returncode == 2, r.stdout[:120])
        design_probe = os.path.join(td, "design.html")
        with open(design_probe, "w") as f:
            f.write('<style>.a{line-height:1.2;text-transform:uppercase;color:#bbbbbb;background:#ffffff}</style><h1>a</h1><h1>b</h1>')
        r = run([sys.executable, os.path.join(skill, "scripts", "design_check.py"), design_probe])
        check("design check flags rule breaks", "contrast-pair" in r.stdout and "heading-order" in r.stdout, r.stdout[:120])
        rigid_probe = os.path.join(td, "rigid.html")
        with open(rigid_probe, "w") as f:
            f.write('<html><head><style>section{padding:16px;margin:16px}'
                    '.btn{padding:16px;margin:16px}input{padding:16px;margin:16px}'
                    '.card{padding:16px;margin:16px}</style></head><body>'
                    '<section><button class="btn">A</button><button class="btn">B</button>'
                    '<button class="btn">C</button></section><section><div class="card">x</div>'
                    '<input type="text"></section><section><div class="card">y</div></section>'
                    '<section><p>z</p></section>'
                    "<script>document.querySelectorAll('.btn').forEach(b=>b.addEventListener('click',()=>{}))</script>"
                    '</body></html>')
        r = run([sys.executable, os.path.join(skill, "scripts", "slopbane.py"), "--json", rigid_probe])
        try:
            rigid_ids = {f["rule"] for res in json.loads(r.stdout)["results"] for f in res["findings"]}
        except (ValueError, KeyError, TypeError):
            rigid_ids = set()
        check("rigidity detector probe (python)",
              {"no-hover-feedback", "no-motion"} <= rigid_ids, ",".join(sorted(rigid_ids)))
        rust_bin_r = os.path.join(skill, "scripts-rust", "bin", "slopbane")
        if os.path.isfile(rust_bin_r):
            r = run([rust_bin_r, "--json", rigid_probe])
            try:
                rigid_rs = {f["rule"] for res in json.loads(r.stdout)["results"] for f in res["findings"]}
            except (ValueError, KeyError, TypeError):
                rigid_rs = set()
            check("rigidity detector probe (rust parity)", rigid_rs == rigid_ids,
                  ",".join(sorted(rigid_rs)))
        r = run([sys.executable, os.path.join(skill, "scripts", "design_check.py"), rigid_probe])
        check("rigidity design check probe",
              "hover-feedback-missing" in r.stdout and "rhythm-flat" in r.stdout, r.stdout[:160])
        r = run([sys.executable, os.path.join(skill, "scripts", "deep_scan.py"), rigid_probe])
        check("rigidity deep probe", "rigid -" in r.stdout, r.stdout[:160])
        gate_proj = os.path.join(td, "gateproj")
        os.makedirs(gate_proj)
        r = run([sys.executable, os.path.join(skill, "scripts", "gate_install.py"), gate_proj, "--baseline"])
        gate_ok = (os.path.isfile(os.path.join(gate_proj, ".github", "workflows", "slopbane.yml"))
                   and os.path.isfile(os.path.join(gate_proj, ".githooks", "pre-commit"))
                   and os.path.isfile(os.path.join(gate_proj, ".slopbane-baseline.json")))
        check("gate_install writes workflow + hook + baseline", gate_ok, r.stdout[:120])
        check("fingerprint rules probe (python)",
              {"scaffold-title", "scaffold-favicon", "missing-og-image", "serif-accent-word",
               "gradient-avatar", "secret-in-client", "numbered-name", "empty-test"} <= fp_ids,
              ",".join(sorted(fp_ids)))
        rust_bin = os.path.join(skill, "scripts-rust", "bin", "slopbane")
        if os.path.isfile(rust_bin):
            r = run([rust_bin, "--json", fp_probe, fp_code])
            try:
                fr_ids = {f["rule"] for res in json.loads(r.stdout)["results"] for f in res["findings"]}
            except (ValueError, KeyError, TypeError):
                fr_ids = set()
            check("fingerprint rules probe (rust parity)", fr_ids == fp_ids,
                  ",".join(sorted(fr_ids)))
        r = run([py, os.path.join(scripts, "fingerprint_scan.py"), fp_probe])
        check("fingerprint_scan ranked report",
              "Tier 1: production leftovers" in r.stdout and "scaffold-title" in r.stdout,
              r.stdout[:200] + r.stderr[:200])

    # 9. Rust deep port parity (subscores on the vibe sample)
    deep_bin = os.path.join(skill, "scripts-rust-deep", "bin", "slopbane-deep")
    if os.path.isfile(deep_bin):
        sample = os.path.join(examples, "vibe-sample.html")
        rp = run([py, os.path.join(scripts, "deep_scan.py"), "--json", sample])
        rr = run([deep_bin, "--json", sample])
        try:
            pj, rj = json.loads(rp.stdout), json.loads(rr.stdout)
            check("rust deep parity (vibe-sample)",
                  pj["vibe_score"] == rj["vibe_score"] and pj["subscores"] == rj["subscores"],
                  f"py {pj['vibe_score']} {pj['subscores']} vs rs {rj['vibe_score']} {rj['subscores']}")
        except Exception as e:
            check("rust deep parity (vibe-sample)", False, str(e))

    # 10. WASM detector parity via node (when node is available)
    wasm_file = os.path.abspath(os.path.join(skill, "scripts-rust", "wasm", "slopbane.wasm"))
    node = shutil.which("node")
    if node and os.path.isfile(wasm_file):
        sample = os.path.abspath(os.path.join(examples, "slop-sample.html"))
        loader = os.path.abspath(os.path.join(skill, "scripts-rust", "wasm", "slopbane.js"))
        script = (
            f'import {{ loadSlopbane }} from "file://{loader}";\n'
            'import { readFileSync } from "fs";\n'
            f'const sb = await loadSlopbane(readFileSync("{wasm_file}"));\n'
            f'const r = sb.scan("slop-sample.html", readFileSync("{sample}", "utf8"));\n'
            'console.log(JSON.stringify({score: r.score, findings: r.findings}));\n'
        )
        with tempfile.NamedTemporaryFile("w", suffix=".mjs", delete=False) as tf:
            tf.write(script)
            tf_path = tf.name
        r = run([node, tf_path])
        os.unlink(tf_path)
        rn = run([os.path.join(skill, "scripts-rust", "bin", "slopbane"), "--json", sample])
        try:
            wj = json.loads(r.stdout)
            nj = json.loads(rn.stdout)
            check("wasm detector parity (slop-sample)",
                  wj["score"] == nj["score"] and wj["findings"] == nj["findings"],
                  f"wasm {wj} vs native score {nj['score']} findings {nj['findings']}")
        except Exception as e:
            check("wasm detector parity (slop-sample)", False, str(e) + r.stderr[:120])

    # 11. Brain-round tools: wiring, ignore audit, repo check, catalog
    # abstain, hue dose parity, render check (chrome permitting).
    with tempfile.TemporaryDirectory() as td:
        before = os.path.join(td, "before.html")
        after = os.path.join(td, "after.html")
        open(before, "w").write('<a href="/x">x</a><img src="a.png"><div id="m"></div>')
        open(after, "w").write('<a href="/x">x</a>')
        r = run([sys.executable, os.path.join(skill, "scripts", "wiring.py"), before, after])
        check("wiring catches lost connections", r.returncode == 2 and "WIRING FAIL" in r.stdout, r.stdout[:80])
        r = run([sys.executable, os.path.join(skill, "scripts", "wiring.py"), before, before])
        check("wiring passes identical pages", r.returncode == 0 and "WIRING PASS" in r.stdout, r.stdout[:80])

        stale = os.path.join(td, "stale.html")
        open(stale, "w").write(
            "<!-- slopbane-disable em-dash: quoted user copy -->\n"
            "<html><head><title>Clean page title here</title></head>"
            "<body><p>Plain sentence without problems.</p></body></html>")
        r = run([sys.executable, os.path.join(skill, "scripts", "ignore_audit.py"), stale])
        check("ignore audit flags stale suppression", r.returncode == 2 and "stale" in r.stdout, r.stdout[:80])

        hue = os.path.join(td, "hue.html")
        open(hue, "w").write(
            "<html><head><title>Hue dose fixture title</title><style>"
            ".a{color:#ff0000}.b{color:#ff8000}.c{color:#ffff00}"
            ".d{color:#00ff00}.e{color:#0000ff}.f{color:#ff00ff}</style></head>"
            "<body><p>Text for the hue dose probe.</p></body></html>")
        r = run([sys.executable, os.path.join(skill, "scripts", "deep_scan.py"), hue])
        check("deep_scan hue dose fires", "hue sprawl" in r.stdout, r.stdout[:80])
        deep_bin = os.path.join(skill, "scripts-rust-deep", "bin", "slopbane-deep")
        if os.path.isfile(deep_bin):
            r = run([deep_bin, hue])
            check("rust deep hue dose parity", "hue sprawl" in r.stdout, r.stdout[:80])

        r = run([sys.executable, os.path.join(skill, "scripts", "catalog_search.py"),
                 "--kind", "underwater", "--strict"])
        check("catalog abstains on no match", r.returncode == 3 and "NO MATCH" in r.stdout, r.stdout[:80])
        r = run([sys.executable, os.path.join(skill, "scripts", "catalog_search.py"),
                 "--kind", "software", "--strict"])
        check("catalog strict still answers real kinds", r.returncode == 0 and "candidates" in r.stdout, r.stdout[:80])

        # render_check needs a real Chromium; skip silently without one.
        # (The Playwright cache counts: that is where this VM's browser
        # lives, and the old search only looked at CHROME_BIN and
        # ~/workspace/tools/browsers, so the render probes never ran here.)
        chrome = os.environ.get("CHROME_BIN") or ""
        if not chrome:
            for cand in (os.path.expanduser("~/workspace/tools/browsers"),
                         os.path.expanduser("~/.cache/ms-playwright"),
                         os.path.expanduser("~/.cache/puppeteer")):
                if os.path.isdir(cand):
                    for root, _d, names in os.walk(cand):
                        if "chrome-headless-shell" in names:
                            chrome = os.path.join(root, "chrome-headless-shell")
                            break
                        if "chrome" in names:
                            chrome = os.path.join(root, "chrome")
                    if chrome:
                        break
        node = shutil.which("node")
        if chrome and node:
            env = dict(os.environ, CHROME_BIN=chrome)
            widow = os.path.join(td, "widow.html")
            open(widow, "w").write(
                "<html><head><title>Widow line fixture</title><style>"
                "p{width:300px;font-size:16px;line-height:1.5;margin:0}</style></head>"
                "<body><p>" + " ".join(["word"] * 57) + '</p><a href="/x">Action</a></body></html>')
            r = subprocess.run([node, os.path.join(skill, "scripts", "render_check.mjs"),
                                widow, "--widths", "1440"],
                               capture_output=True, text=True, timeout=120, env=env)
            check("render_check catches widow line", r.returncode == 2 and "widow" in r.stdout, r.stdout[:100])
            contrast = os.path.join(td, "contrast.html")
            open(contrast, "w").write(
                "<html><head><title>Low contrast fixture</title><style>"
                "button.cta{color:#fff;background:linear-gradient(90deg,#ff5d3a,#ffb03a);font-size:15px;padding:10px 18px}"
                "span.tag{color:#ff5d3a;background:#ffe3d3;font-size:13px;padding:4px 8px}"
                "</style></head><body>"
                "<button class=\"cta\">Start now</button> <span class=\"tag\">New</span> <a href=\"/x\">Action</a></body></html>")
            r = subprocess.run([node, os.path.join(skill, "scripts", "render_check.mjs"),
                                contrast, "--widths", "1440"],
                               capture_output=True, text=True, timeout=120, env=env)
            check("render_check catches low contrast (1.8:1 / 2.5:1)",
                  r.returncode == 2 and "low contrast" in r.stdout and "1.8:1" in r.stdout, r.stdout[:200])
            cramped = os.path.join(td, "cramped.html")
            open(cramped, "w").write(
                "<html><head><title>Cramped padding fixture</title><style>"
                "div.note{border:1px solid #333;padding:0;font-size:14px}</style></head><body>"
                "<div class=\"note\">Text touches the border</div> <a href=\"/x\">Action</a></body></html>")
            r = subprocess.run([node, os.path.join(skill, "scripts", "render_check.mjs"),
                                cramped, "--widths", "1440"],
                               capture_output=True, text=True, timeout=120, env=env)
            check("render_check catches cramped padding",
                  r.returncode == 2 and "cramped padding" in r.stdout, r.stdout[:200])
            r = subprocess.run([node, os.path.join(skill, "scripts", "render_check.mjs"),
                                os.path.join(skill, "examples", "clean-modern.html"), "--widths", "1440"],
                               capture_output=True, text=True, timeout=120, env=env)
            check("render_check passes clean example (contrast + padding)",
                  r.returncode == 0, r.stdout[:100])
            messy = os.path.join(skill, "examples", "tidiness-messy.html")
            r = subprocess.run([node, os.path.join(skill, "scripts", "tidiness_check.mjs"),
                                messy, "--widths", "1440"],
                               capture_output=True, text=True, timeout=120, env=env)
            check("tidiness_check catches messy edges", r.returncode == 2 and "left edges" in r.stdout, r.stdout[:100])
            r = subprocess.run([node, os.path.join(skill, "scripts", "tidiness_check.mjs"),
                                os.path.join(skill, "examples", "clean-modern.html"), "--widths", "1440"],
                               capture_output=True, text=True, timeout=120, env=env)
            check("tidiness_check passes clean example", r.returncode == 0, r.stdout[:100])
            dumped = os.path.join(td, "rendered.html")
            styles = os.path.join(td, "rendered-styles.txt")
            r = subprocess.run([node, os.path.join(skill, "scripts", "render_dump.mjs"),
                                os.path.join(skill, "examples", "render-only-slop.html"),
                                "--out", dumped, "--styles-out", styles],
                               capture_output=True, text=True, timeout=120, env=env)
            check("render_dump captures JS-injected DOM + computed styles",
                  r.returncode == 0 and os.path.isfile(dumped) and os.path.isfile(styles)
                  and "Lorem ipsum" in open(dumped, encoding="utf-8", errors="replace").read()
                  and "font-family:" in open(styles, encoding="utf-8", errors="replace").read(),
                  r.stdout[:100])
            r = subprocess.run([node, os.path.join(skill, "scripts", "grammar_check.mjs"),
                                os.path.join(skill, "examples", "clean-modern.html")],
                               capture_output=True, text=True, timeout=180, env=env)
            check("grammar_check returns a verdict instead of crashing on the corpus",
                  r.returncode in (0, 2) and "grammar" in r.stdout, r.stdout[:100])
            r = subprocess.run([sys.executable, os.path.join(skill, "scripts", "chrome_leak_check.py")],
                               capture_output=True, text=True, timeout=120, env=env)
            check("chrome leak check: forced timeout leaves no orphan Chrome",
                  r.returncode == 0, r.stdout[:100])

    r = run([sys.executable, os.path.join(skill, "scripts", "repo_check.py"), skill])
    check("repo_check consistent on the skill itself", r.returncode == 0, r.stdout[:120])

    # 12. Comp-led tools: comp_gate, comp_spec, build_phase state machine.
    def write_png(path, w, h, pixel):
        import struct, zlib as _z
        raw = b""
        for y in range(h):
            raw += b"\x00" + b"".join(bytes(pixel(x, y)) for x in range(w))
        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", _z.crc32(tag + data) & 0xFFFFFFFF)
        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", _z.compress(raw))
               + chunk(b"IEND", b""))
        open(path, "wb").write(png)

    with tempfile.TemporaryDirectory() as td:
        comp = os.path.join(td, "comp.png")
        same = os.path.join(td, "same.png")
        diff = os.path.join(td, "diff.png")
        write_png(comp, 64, 48, lambda x, y: (240, 240, 240) if y < 24 else (30, 30, 30))
        write_png(same, 64, 48, lambda x, y: (240, 240, 240) if y < 24 else (30, 30, 30))
        write_png(diff, 64, 48, lambda x, y: (30, 30, 30) if y < 24 else (240, 240, 240))
        r = run([sys.executable, os.path.join(skill, "scripts", "comp_gate.py"), comp, same])
        check("comp_gate passes identical shots", r.returncode == 0 and "COMP PASS" in r.stdout, r.stdout[:80])
        r = run([sys.executable, os.path.join(skill, "scripts", "comp_gate.py"), comp, diff])
        check("comp_gate fails inverted shots", r.returncode == 2 and "COMP FAIL" in r.stdout, r.stdout[:80])
        r = run([sys.executable, os.path.join(skill, "scripts", "comp_gate.py"), comp, diff,
                 "--mask", "0,0,64,48"])
        check("comp_gate mask excludes regions", r.returncode == 0, r.stdout[:80])

        r = run([sys.executable, os.path.join(skill, "scripts", "comp_spec.py"), comp, "--json"])
        try:
            s = json.loads(r.stdout)
            ok = s["roles"]["ground"] == "#f0f0f0" and len(s["layout_bands"]) >= 2
        except Exception:
            ok = False
        check("comp_spec measures palette and bands", ok, r.stdout[:80])

        proj = os.path.join(td, "proj")
        os.makedirs(proj)
        bp = os.path.join(skill, "scripts", "build_phase.py")
        r1 = run([sys.executable, bp, "init", proj, "--comp", comp])
        r2 = run([sys.executable, bp, "advance", proj])
        r3 = run([sys.executable, bp, "advance", proj])
        r4 = run([sys.executable, bp, "advance", proj, "--shot", diff])
        r5 = run([sys.executable, bp, "advance", proj, "--shot", diff])
        r6 = run([sys.executable, bp, "advance", proj, "--shot", same])
        check("build_phase gates hero on comp_gate",
              r1.returncode == 0 and r2.returncode == 0 and r3.returncode == 0
              and r4.returncode == 0 and r5.returncode == 2 and r6.returncode == 0
              and "hero -> sections" in r6.stdout,
              (r5.stdout + r6.stdout)[:120])

    # 13. Sophistication round: divergence, design_check new rules,
    # repeated text, catalog growth, finish review.
    r = run([sys.executable, os.path.join(skill, "scripts", "divergence.py"),
             os.path.join(examples, "slop-sample.html")])
    check("divergence fails the slop exemplar itself", r.returncode == 2 and "FAIL" in r.stdout, r.stdout[:80])
    r = run([sys.executable, os.path.join(skill, "scripts", "divergence.py"),
             os.path.join(examples, "clean-modern.html")])
    check("divergence passes clean-modern", r.returncode == 0 and "PASS" in r.stdout, r.stdout[:80])

    # 13b. similarity() empty-set fix (2026-12-04): shared emptiness is
    # not similarity. A minimal page (no hex, no fonts, no skeleton,
    # all-default material) used to score 0.65 vs vibe-sample and 0.85
    # vs another minimal page, purely from empty colour sets (Jaccard
    # 1.0) and default material matching 5/5. After the fix those are
    # 0.0, while exemplar self-similarity stays 1.0 (axes with no
    # signal are excluded and the weights renormalize, not a flat 0.0
    # for empty axes).
    with tempfile.TemporaryDirectory() as td:
        sim_env = dict(os.environ, HOME=td)
        def run_home(cmd):
            return subprocess.run(cmd, capture_output=True, text=True, env=sim_env)
        minimal = ("<html><head><title>Minimal</title></head><body>"
                   "<h1>Hello</h1><p>Some plain text, no styling at all.</p></body></html>")
        min1 = os.path.join(td, "min1")
        os.makedirs(min1)
        open(os.path.join(min1, "index.html"), "w").write(minimal)
        r = run_home([sys.executable, os.path.join(skill, "scripts", "divergence.py"),
                      min1, "--json"])
        div = json.loads(r.stdout) if r.returncode in (0, 2) else {}
        check("similarity: minimal page has no free similarity to slop",
              r.returncode == 0 and div.get("slop_similarity") == 0.0
              and div.get("distance_from_slop") == 1.0, r.stdout[:160])
        min2 = os.path.join(td, "min2")
        os.makedirs(min2)
        open(os.path.join(min2, "index.html"), "w").write(
            "<html><head><title>Minimal Two</title></head><body>"
            "<h1>Another page</h1><p>Different words, also unstyled.</p></body></html>")
        run_home([sys.executable, os.path.join(skill, "scripts", "convergence.py"),
                  "--register", min1])
        r = run_home([sys.executable, os.path.join(skill, "scripts", "convergence.py"),
                      "--check", min2])
        check("similarity: two minimal pages do not converge",
              r.returncode == 0 and "0% similar" in r.stdout, r.stdout[:160])
        r = run_home([sys.executable, "-c",
                      "import sys; sys.path.insert(0, %r); "
                      "from convergence import fingerprint, similarity, _jac; "
                      "assert _jac([], []) is None; "
                      "assert similarity(fingerprint(%r), fingerprint(%r)) == 1.0; "
                      "assert similarity(fingerprint(%r), fingerprint(%r)) == 0.0; "
                      "print('similarity unit checks ok')"
                      % (os.path.join(skill, "scripts"),
                         os.path.join(examples, "vibe-sample.html"),
                         os.path.join(examples, "vibe-sample.html"),
                         os.path.join(min1, "index.html"),
                         os.path.join(min2, "index.html"))])
        check("similarity: empty sets are no-signal, self-similarity stays 1.0",
              r.returncode == 0 and "similarity unit checks ok" in r.stdout,
              (r.stdout + r.stderr)[:160])
        r = run([sys.executable, os.path.join(skill, "scripts", "divergence.py"),
                 os.path.join(examples, "vibe-sample.html")])
        check("similarity: divergence still fails the sparse exemplar itself",
              r.returncode == 2 and "FAIL" in r.stdout, r.stdout[:80])
        r = run([sys.executable, os.path.join(skill, "scripts", "divergence.py"),
                 os.path.join(examples, "saas-2026-sample.html"), "--json"])
        div = json.loads(r.stdout) if r.returncode in (0, 2) else {}
        check("similarity: saas-2026 still passes divergence at 0.40 (bar 0.5)",
              r.returncode == 0 and div.get("slop_similarity") == 0.4, r.stdout[:160])
        run_home([sys.executable, os.path.join(skill, "scripts", "convergence.py"),
                  "--register", os.path.join(examples, "vibe-fixed.html")])
        r = run_home([sys.executable, os.path.join(skill, "scripts", "convergence.py"),
                      "--check", os.path.join(examples, "zero-tell-midband.html")])
        check("similarity: convergence bar 0.7 still catches a derived pair",
              r.returncode == 2 and "75% similar" in r.stdout, r.stdout[:160])

    # 13c. evidence-mass counterweight (2026-12-04, branch B): the
    # re-based counterweight demands observable identity of its own,
    # not just distance from slop. Mass is intrinsic to the build
    # (palette / fonts / skeleton / observed material traits); the
    # 0.50 bar sits inside the measured gap (trap 0.00, clean builds
    # >= 0.70, render-only-slop 0.55) and is a judgment call, not a
    # calibration - see ship_gate.py step 5b1.
    mass_cases = [
        ("tidiness-messy.html", 0.0, []),
        ("clean-sample.html", 0.7, ["colors", "fonts", "skeleton"]),
        ("clean-modern.html", 1.0, ["colors", "fonts", "skeleton", "material"]),
        ("zero-tell-midband.html", 1.0, ["colors", "fonts", "skeleton", "material"]),
        ("render-only-slop.html", 0.55, ["colors", "fonts"]),
    ]
    mass_ok = True
    mass_detail = ""
    for fname, want_mass, want_axes in mass_cases:
        r = run([sys.executable, os.path.join(skill, "scripts", "divergence.py"),
                 os.path.join(examples, fname), "--json"])
        try:
            div = json.loads(r.stdout)
        except Exception:
            div = {}
        got_mass = div.get("evidence_mass")
        got_axes = div.get("evidence_axes")
        if got_mass != want_mass or got_axes != want_axes:
            mass_ok = False
            mass_detail += f"{fname}: mass {got_mass} axes {got_axes}, want {want_mass} {want_axes}; "
    check("evidence mass: trap 0.00, clean builds >= 0.70, render-only-slop 0.55",
          mass_ok, mass_detail or "all five masses and axes as measured")
    r = run([sys.executable, os.path.join(skill, "scripts", "divergence.py"),
             os.path.join(examples, "tidiness-messy.html")])
    check("divergence report prints evidence mass",
          r.returncode == 0 and "evidence mass 0.00 (axes: none)" in r.stdout, r.stdout[:160])

    with tempfile.TemporaryDirectory() as td:
        dc = os.path.join(td, "dc.html")
        open(dc, "w").write(
            "<html><head><title>Design check fixture</title><style>"
            ".a{font-size:13px;padding:4px;letter-spacing:-0.05em}"
            ".b{font-size:14px}.c{font-size:15px}.d{font-size:16px}"
            ".e{text-align:justify}</style></head><body><p>Text</p></body></html>")
        r = run([sys.executable, os.path.join(skill, "scripts", "design_check.py"), dc])
        ok = all(k in r.stdout for k in ("flat-type-hierarchy", "extreme-negative-tracking",
                                         "cramped-padding", "justified-no-hyphens"))
        check("design_check new rules fire (python)", ok, r.stdout[:120])
        rust_bin = os.path.join(skill, "scripts-rust", "bin", "slopbane")
        if os.path.isfile(rust_bin):
            r = run([rust_bin, "design-check", dc])
            ok = all(k in r.stdout for k in ("flat-type-hierarchy", "extreme-negative-tracking",
                                             "cramped-padding", "justified-no-hyphens"))
            check("design_check new rules parity (rust)", ok, r.stdout[:120])

        rep = os.path.join(td, "rep.html")
        sent = "This card explains the same feature in the same words every single time."
        open(rep, "w").write(
            "<html><head><title>Repeated fixture</title></head><body><p>"
            + " ".join([sent] * 4) + "</p></body></html>")
        r = run([sys.executable, os.path.join(skill, "scripts", "deep_scan.py"), rep])
        check("deep_scan repeated container text fires", "repeated container text" in r.stdout, r.stdout[:80])
        deep_bin = os.path.join(skill, "scripts-rust-deep", "bin", "slopbane-deep")
        if os.path.isfile(deep_bin):
            r = run([deep_bin, rep])
            check("rust deep repeated text parity", "repeated container text" in r.stdout, r.stdout[:80])

        proj = os.path.join(td, "proj")
        os.makedirs(proj)
        open(os.path.join(proj, "DESIGN.md"), "w").write(
            "# X\n\nDirection decision: delegated\n\n## Material system\n- Depth: flat\n")
        fr = os.path.join(skill, "scripts", "finish_review.py")
        r1 = run([sys.executable, fr, "brief", proj])
        brief_path = os.path.join(proj, ".slopbane", "finish-brief.md")
        ok1 = r1.returncode == 0 and os.path.isfile(brief_path) \
            and "Direction decision" in open(brief_path).read()
        r2 = run([sys.executable, fr, "verdict", proj, "--verdict", "fix", "--note", "hero reads generic"])
        r3 = run([sys.executable, fr, "brief", proj])
        ok2 = "1 open item(s)" in r3.stdout
        check("finish_review brief + verdict roundtrip", ok1 and r2.returncode == 0 and ok2,
              (r1.stdout + r3.stdout)[:120])

    # 14. One-prompt kickoff: scaffold + strict gate stays red until research lands
    with tempfile.TemporaryDirectory() as td:
        proj = os.path.join(td, "kickproj")
        r = run([sys.executable, os.path.join(skill, "scripts", "kickoff.py"),
                 proj, "--surface", "commerce", "--brief", "test shop"])
        ok = (r.returncode == 2
              and os.path.exists(os.path.join(proj, "DESIGN.md"))
              and os.path.isdir(os.path.join(proj, ".slopbane", "refs"))
              and "DESIGN GATE FAIL" in r.stdout
              and "reference URLs" in r.stdout)
        check("kickoff scaffolds project, strict gate red on missing research", ok,
              r.stdout[-120:])

    # 15. Antigravity global install covers App/IDE + CLI skill trees
    with tempfile.TemporaryDirectory() as td:
        r = run([sys.executable, os.path.join(skill, "scripts", "install.py"),
                 "--agent", "antigravity", "--scope", "global", "--home", td])
        manifest = os.path.join(td, ".gemini", "config", "skills.json")
        names = []
        if os.path.isfile(manifest):
            import json as _json
            for e in _json.load(open(manifest)).get("entries", []):
                names += e.get("include_only", [])
        ok = (r.returncode == 0
              and os.path.exists(os.path.join(td, ".gemini", "config", "skills", "slopbane", "SKILL.md"))
              and os.path.exists(os.path.join(td, ".gemini", "antigravity-cli", "skills", "slopbane", "SKILL.md"))
              and os.path.exists(os.path.join(td, ".agents", "skills", "slopbane-build", "SKILL.md"))
              and len(names) == 13 and "slopbane-lite" in names)
        check("antigravity global install hits all trees + discovery manifest", ok,
              r.stdout[-120:])

    # 15b. One-shot install: no --agent, no --scope. Auto-detect finds
    # nothing in an empty home, so the common trio installs globally,
    # all thirteen entries verified, manifest written.
    with tempfile.TemporaryDirectory() as td:
        r = run([sys.executable, os.path.join(skill, "scripts", "install.py"),
                 "--home", td, "--force"])
        manifest = os.path.join(td, ".gemini", "config", "skills.json")
        names = []
        if os.path.isfile(manifest):
            import json as _json
            for e in _json.load(open(manifest)).get("entries", []):
                names += e.get("include_only", [])
        ok = (r.returncode == 0
              and "one-shot default: antigravity, codex, claude" in r.stdout
              and "install verification: PASS - 13 entries" in r.stdout
              and len(names) == 13 and "slopbane-lite" in names
              and os.path.isfile(os.path.join(td, ".claude", "commands", "slopbane-lite.md"))
              and os.path.isfile(os.path.join(td, ".agents", "skills", "slopbane-lite", "SKILL.md")))
        check("one-shot no-flag install lands all thirteen entries", ok,
              r.stdout[-200:])

    # 16. Slash command files for every command-file agent, both scopes
    with tempfile.TemporaryDirectory() as td:
        want = [".cursor/commands/slopbane.md", ".gemini/commands/slopbane.toml",
                ".github/prompts/slopbane.prompt.md", ".kilo/commands/slopbane.md",
                ".qoder/commands/slopbane.md", ".pi/prompts/slopbane.md",
                ".qwen/commands/slopbane.md", ".claude/commands/slopbane.md",
                ".opencode/commands/slopbane.md",
                ".cursor/commands/slopbane-code.md",
                ".gemini/commands/slopbane-gate.toml",
                ".claude/commands/slopbane-unslop.md"]
        r = run([sys.executable, os.path.join(skill, "scripts", "install.py"),
                 "--agent", "cursor,gemini,copilot,kilo,qoder,pi,qwen,claude,opencode",
                 "--scope", "project", "--project-dir", td, "--dry-run"])
        ok = r.returncode == 0 and all(w in r.stdout for w in want)
        check("slash command files planned for all command-file agents", ok,
              r.stdout[-160:])

    # 16b. Installer smoke verification: a fresh project install must
    # print "install selftest: PASS"; a dry run installs nothing and
    # prints no selftest line.
    with tempfile.TemporaryDirectory() as td:
        r = run([sys.executable, os.path.join(skill, "scripts", "install.py"),
                 "--agent", "muse", "--scope", "project", "--project-dir", td])
        ok = (r.returncode == 0
              and "install selftest: PASS" in r.stdout
              and "157 rules." in r.stdout
              and os.path.isfile(os.path.join(td, ".agents", "skills", "slopbane", "SKILL.md")))
        check("installer smoke check passes on a fresh install", ok, r.stdout[-160:])
        r = run([sys.executable, os.path.join(skill, "scripts", "install.py"),
                 "--agent", "muse", "--scope", "project", "--project-dir", td])
        check("installer skips smoke check when nothing freshly installed",
              r.returncode == 0 and "install selftest: SKIP" in r.stdout, r.stdout[-120:])
    with tempfile.TemporaryDirectory() as td:
        r = run([sys.executable, os.path.join(skill, "scripts", "install.py"),
                 "--agent", "muse", "--scope", "project", "--project-dir", td, "--dry-run"])
        check("installer dry run installs nothing and skips selftest",
              r.returncode == 0 and "install selftest" not in r.stdout
              and not os.path.exists(os.path.join(td, ".agents", "skills", "slopbane")),
              r.stdout[-120:])

    r = run([sys.executable, os.path.join(skill, "scripts", "catalog_search.py"), "--kind", "finance"])
    check("catalog covers finance with avoid list",
          r.returncode == 0 and "avoid [finance]" in r.stdout and "3 candidates" in r.stdout, r.stdout[:80])

    # 17. Baseline-key parity across implementations on trap fixtures:
    # emoji lines (snippet truncation must count chars, not bytes), a
    # >600-line file with trailing newline (line counting), and
    # commented-code spellings with odd spacing (prefilter must stay a
    # superset of the regex).
    impls = {"python": [py, os.path.join(scripts, "slopbane.py")]}
    if os.path.isfile(rust_bin):
        impls["rust"] = [rust_bin]
    if os.path.isfile(binary):
        impls["go"] = [binary]
    if len(impls) > 1:
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "trap.html"), "w", encoding="utf-8") as fh:
                fh.write('<div class="card"><div class="icon">\U0001F680</div><h3>Fast</h3><p>'
                         + "word " * 60 + "</p></div>\n")
            with open(os.path.join(td, "trap.js"), "w", encoding="utf-8") as fh:
                fh.write("//   const x = 1;\n//const y = 2;\n#  def old():\n")
            with open(os.path.join(td, "long.py"), "w", encoding="utf-8") as fh:
                fh.write("x = 1\n" * 650)
            keysets = {}
            for name, cmd in impls.items():
                bp = os.path.join(td, f"base-{name}.json")
                run(cmd + ["--baseline", bp, td])
                try:
                    keysets[name] = set(json.load(open(bp))["keys"])
                except Exception as e:
                    keysets[name] = {f"error: {e}"}
            vals = list(keysets.values())
            check("baseline keys identical across implementations",
                  all(v == vals[0] for v in vals),
                  "; ".join(f"{k} {len(v)}" for k, v in keysets.items()))

    # 18. Spec compliance: on-token build passes, off-token build fails.
    with tempfile.TemporaryDirectory() as td:
        with open(os.path.join(td, "DESIGN.md"), "w", encoding="utf-8") as fh:
            fh.write("# DESIGN.md: t\n\n## Material system\n"
                     "- Type voice: Inter body, IBM Plex Mono untuk nominal\n\n"
                     "## Tokens\n| token | value | job |\n|---|---|---|\n"
                     "| --ground | #f4efe6 | ground |\n| --ink | #2b1230 | text |\n"
                     "| --font-mono | IBM Plex Mono | numbers |\n")
        with open(os.path.join(td, "index.html"), "w", encoding="utf-8") as fh:
            fh.write("<style>body{background:#f4efe6;color:#2b1230;"
                     "font-family:Inter,sans-serif}.n{font-family:'IBM Plex Mono'}</style>")
        r = run([py, os.path.join(scripts, "spec_compliance.py"), td])
        check("spec compliance passes an on-token build", r.returncode == 0, r.stdout[-160:])
        with open(os.path.join(td, "index.html"), "w", encoding="utf-8") as fh:
            fh.write("<style>body{background:#ff00ff;color:#00ff00;"
                     "font-family:Papyrus}.a{color:#123456}.b{color:#654321}"
                     ".c{color:#abcdef}.d{color:#fedcba}</style>")
        r = run([py, os.path.join(scripts, "spec_compliance.py"), td])
        check("spec compliance fails an off-token build", r.returncode == 2, r.stdout[-160:])

    # 19. Verdict wrapper records + mines candidates (temp taste home).
    with tempfile.TemporaryDirectory() as td:
        env = dict(os.environ, SLOPBANE_HOME=td)
        r = run([py, os.path.join(scripts, "verdict.py"), "rejected",
                 "--family", "selftest family", "--project", "selftest",
                 "--build", os.path.join(skill, "examples")], env=env)
        check("verdict records and mines candidates",
              r.returncode == 0 and "recorded:" in r.stdout and "candidate" in r.stdout,
              r.stdout[-160:])

    # 20. Absorbed-pattern rules probe (motion, forms, copy, palette) with
    # exact cross-implementation parity, plus a clean control probe.
    with tempfile.TemporaryDirectory() as td:
        absorbed = os.path.join(td, "absorbed.html")
        open(absorbed, "w").write(
            '<html><head><meta name="viewport" content="width=device-width, user-scalable=no">'
            "<style>"
            ".a{transition: all .3s ease; cursor: none; z-index: 9999; color:#000; background:#fff}"
            ".b{transition: opacity 1s; animation: spin 2s linear infinite; filter: invert(1)}"
            ".c{transition:transform .15s ease}"
            ".x{color:red!important}.y{color:red!important}.z{color:red!important}"
            ".w{color:red!important}.v{color:red!important}"
            "@keyframes spin{to{transform:rotate(360deg)}}"
            "</style></head><body>"
            "<h1>Welcome to the thing</h1>"
            "<h2>Ready to transform your business?</h2>"
            "<h3>How It Works</h3>"
            "<p>Fast -- simple -- done. Imagine if everything just worked.</p>"
            "<p>Your all-in-one platform.</p>"
            '<div class="bento-grid"><span>Most Popular</span></div>'
            '<div class="typewriter"></div>'
            '<img src="https://undraw.co/illustration.svg" alt="x" width="10">'
            '<div role="button">Click</div>'
            '<input type="text" placeholder="Name">'
            '<input type="email" class="text-sm">'
            '<input maxlength="1"><input maxlength="1"><input maxlength="1"><input maxlength="1">'
            '<label for="ok">OK</label><input id="ok" type="text">'
            '<label>Wrapped <input type="text"></label>'
            '<input type="hidden" name="x">'
            '<div class="text-red-500 bg-blue-500 border-green-500 ring-purple-500 '
            'w-[347px] h-[123px] mt-[13px] mb-[7px] p-[9px] m-[11px] gap-[5px] text-[13px]"></div>'
            "<script>confetti();</script>"
            "</body></html>")
        want_abs = {"transition-all", "no-zoom", "question-headline", "double-hyphen",
                    "dark-inversion", "cursor-none", "infinite-animation", "slow-transition",
                    "typewriter", "most-popular", "welcome-hero", "all-in-one", "bento-grid",
                    "how-it-works", "generic-illustration", "imagine-opener", "z-index-chaos",
                    "aria-button-div", "input-zoom-text", "confetti", "important-sprawl",
                    "input-no-label", "otp-boxes", "no-reduced-motion", "pure-black-white",
                    "accent-sprawl", "arbitrary-values"}

        def absorbed_ids(cmd):
            r = run(cmd + ["--json", absorbed])
            try:
                data = json.loads(r.stdout)
                return {f["rule"] for res in data["results"] for f in res["findings"]}
            except Exception:
                return set()

        py_abs = absorbed_ids([py, os.path.join(scripts, "slopbane.py")])
        check("absorbed rules probe (python)", want_abs <= py_abs,
              ",".join(sorted(want_abs - py_abs)))
        if os.path.isfile(rust_bin):
            rs_abs = absorbed_ids([rust_bin])
            check("absorbed rules probe (rust parity)", rs_abs == py_abs,
                  ",".join(sorted(py_abs ^ rs_abs)))
        if os.path.isfile(binary):
            go_abs = absorbed_ids([binary])
            check("absorbed rules probe (go parity)", go_abs == py_abs,
                  ",".join(sorted(py_abs ^ go_abs)))
        control = os.path.join(td, "control.html")
        open(control, "w").write(
            "<html><head><style>.a{transition:opacity .15s ease}"
            "@media (prefers-reduced-motion: reduce){.a{transition:none}}</style></head><body>"
            '<label for="n">Name</label><input id="n" type="text">'
            '<label>City <input type="text"></label>'
            '<input type="search" aria-label="Search">'
            '<input type="hidden" name="x">'
            "</body></html>")
        r = run([py, os.path.join(scripts, "slopbane.py"), "--json", control])
        try:
            dctl = json.loads(r.stdout)
            ctl_ids = {f["rule"] for res in dctl["results"] for f in res["findings"]}
        except Exception:
            ctl_ids = {"parse-error"}
        check("absorbed rules control probe (python)",
              not ({"input-no-label", "slow-transition", "no-reduced-motion",
                    "transition-all", "otp-boxes"} & ctl_ids),
              ",".join(sorted(ctl_ids)))

    print(f"\n{sum(results)}/{len(results)} checks passed"
          + (f", {len(skipped)} skipped" if skipped else ""))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
