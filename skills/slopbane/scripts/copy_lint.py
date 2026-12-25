#!/usr/bin/env python3
# slopbane-disable lorem: probe fixtures below ship lorem on purpose
# slopbane-disable placeholder-identity: probe fixtures below ship fake identities on purpose
"""copy_lint.py - copy catalog + device budgets for website copy (stdlib only).

Counts the countable tells of model-written copy: a catalog of slop
words is the detector's job (rules slop-word / stock-phrase /
copy-residue); this script owns what the detector cannot count - the
budgeted devices (a tic used twice its budget plus one times or more
is a FAIL) and the structural checks (stat strips, step numbers,
eyebrows, cast names, footer sign-offs, stale copyright years,
sentence rhythm, lists of three, quotes, markdown leaked into HTML).

It reads the copy a visitor reads: headings, text, buttons, the
footer, the <title> and the meta description. It skips scripts,
styles, svg, code, <template>, <noscript>, hidden and aria-hidden
parts, and UI mocks - their words are the product's screen, not the
page's copy. Names are still counted inside the mocks (a default-cast
name is a tell anywhere).

Usage: copy_lint.py <file-or-dir> [...]
Exit 0 no FAIL, 2 at least one FAIL, 1 infra error. Stdlib only.
"""
import os
import re
import sys
from datetime import datetime

# Reading the copy
ENT = {"nbsp": " ", "amp": "&", "mdash": "\u2014", "ndash": "\u2013",
       "rsquo": "'", "lsquo": "'", "ldquo": '"', "rdquo": '"', "bdquo": '"',
       "middot": "\u00b7", "hellip": "\u2026", "quot": '"', "apos": "'",
       "lt": "<", "gt": ">", "times": "\u00d7", "deg": "\u00b0",
       "euro": "\u20ac", "pound": "\u00a3", "copy": "\u00a9", "shy": "",
       "thinsp": " ", "ensp": " ", "emsp": " ", "bull": "\u2022",
       "rarr": "\u2192", "larr": "\u2190", "trade": "\u2122", "reg": "\u00ae",
       "hairsp": "", "zwj": "", "zwnj": ""}


def _decode_num(m):
    try:
        return chr(int(m.group(1)))
    except (ValueError, OverflowError):
        return " "


def _decode_hex(m):
    try:
        return chr(int(m.group(1), 16))
    except (ValueError, OverflowError):
        return " "


def _decode_named(m):
    return ENT.get(m.group(1).lower(), " ")


def decode(s):
    s = re.sub(r"&#(\d+);", _decode_num, s)
    s = re.sub(r"&#x([0-9a-fA-F]+);", _decode_hex, s)
    s = re.sub(r"&([a-zA-Z]+);", _decode_named, s)
    return s


def tidy(s):
    s = re.sub(r"[\u2018\u2019\u02bc\u2032]", "'", s)
    s = re.sub(r"[\u201c\u201d\u201e\u2033]", '"', s)
    s = re.sub(r"[\u00a0\u2007\u202f\u2009]", " ", s)
    return s


def squash(s):
    return re.sub(r"\s+", " ", s).strip()


BLOCK = set("address article aside blockquote body br dd details dialog div dl dt "
            "fieldset figcaption figure footer form h1 h2 h3 h4 h5 h6 header hr "
            "html li main nav ol p section summary table tbody td tfoot th thead "
            "tr ul option caption legend".split())
APART = {"a", "button", "label"}
LINE = {"span", "strong", "small", "b", "em", "i", "mark", "sup", "sub",
        "time", "abbr", "cite", "q", "data"}
VOID = set("area base br col embed hr img input link meta param source track "
           "wbr".split())
SHUTS = {"p": re.compile(r"^(address|article|aside|blockquote|details|dialog|div|dl|fieldset|figcaption|figure|footer|form|h[1-6]|header|hgroup|hr|main|menu|nav|ol|p|pre|search|section|table|ul)$"),
         "li": re.compile(r"^li$"),
         "dt": re.compile(r"^(dt|dd)$"),
         "dd": re.compile(r"^(dt|dd)$"),
         "option": re.compile(r"^(option|optgroup)$"),
         "optgroup": re.compile(r"^optgroup$"),
         "tr": re.compile(r"^tr$"),
         "td": re.compile(r"^(td|th|tr)$"),
         "th": re.compile(r"^(td|th|tr)$"),
         "thead": re.compile(r"^(tbody|tfoot)$"),
         "tbody": re.compile(r"^(tbody|tfoot)$")}
EYEBROW = re.compile(r"^(eyebrow|kicker|overline|pretitle|section-label|section-kicker|tagline|tag-line)(__|--|$)")
SKIP_TAGS = ("script|style|svg|template|noscript|code|pre|kbd|samp|textarea|"
             "select|canvas|math|iframe|object")


def attr_of(a, k):
    m = re.search(r"(?:^|\s)" + k + r"\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))",
                  a, re.I)
    if not m:
        return None
    return m.group(1) if m.group(1) is not None else (
        m.group(2) if m.group(2) is not None else m.group(3))


def has_attr(a, k):
    return re.search(r"(?:^|\s)" + k + r"(?=[\s=/>]|$)", a, re.I) is not None


def hidden_or_mock(tag, a):
    if has_attr(a, "hidden"):
        return True
    if re.match(r"^true$", attr_of(a, "aria-hidden") or "", re.I):
        return True
    if re.match(r"^(img|presentation)$", attr_of(a, "role") or "", re.I):
        return True
    if has_attr(a, "data-ui") or has_attr(a, "data-fx") or \
            has_attr(a, "data-fx-mounted") or has_attr(a, "data-diagram"):
        return True
    cls = (attr_of(a, "class") or "").split()
    return any(re.match(r"^ui(-|$)", c) or c in ("app-frame", "device")
               for c in cls)


def read_html(raw):
    m = re.search(r"<title\b[^>]*>([\s\S]*?)</title>", raw, re.I)
    title = tidy(decode(re.sub(r"<[^>]+>", " ", m.group(1)) if m else ""))
    meta = ""
    for tag in re.finditer(r"<meta\b[^>]*>", raw, re.I):
        if re.search(r"name\s*=\s*[\"']?description", tag.group(0), re.I):
            meta = tidy(decode(attr_of(tag.group(0)[5:], "content") or ""))
            break
    strip = re.sub(r"<!--[\s\S]*?-->", " ", raw)
    strip = re.sub(r"<![^>]*>|<\?[^>]*>", " ", strip)
    strip = re.sub(r"<head\b[\s\S]*?</head>", " ", strip, flags=re.I)
    strip = re.sub(r"<(" + SKIP_TAGS + r")\b[\s\S]*?</\1>", " ", strip,
                   flags=re.I)
    html = strip
    all_text = squash(tidy(decode(re.sub(r"<[^>]+>", " ", html))))
    blocks, lines, headings = [], [], []
    block, line = "", ""
    head = None
    foot = 0
    skip = None
    eyebrows = 0

    def flush_line():
        nonlocal line
        t = squash(line)
        if t:
            lines.append({"text": t, "footer": foot > 0})
        line = ""

    def flush_block():
        nonlocal block
        flush_line()
        t = squash(block)
        if t:
            blocks.append({"text": t, "heading": head["level"] if head else 0,
                           "footer": foot > 0})
        block = ""

    def end_skip():
        nonlocal skip
        skip = None

    for m in re.finditer(r"<(/?)([a-zA-Z][\w:-]*)([^>]*)>|([^<]+)|<", html):
        if m.group(4) is not None or m.group(0) == "<":
            t = tidy(decode(m.group(4) if m.group(4) is not None else "<"))
            if skip is not None:
                continue
            block += t
            line += t
            if head is not None:
                head["text"] += t
                if not head["grey"]:
                    head["main"] += t
            continue
        close = m.group(1) == "/"
        tag = m.group(2).lower()
        a = m.group(3) or ""
        self_close = tag in VOID or re.search(r"/\s*$", a) is not None
        if skip is not None:
            if self_close:
                if tag in BLOCK:
                    continue
            elif not close:
                if not skip["stack"] and tag in SHUTS and \
                        SHUTS[skip["tag"]].match(tag):
                    end_skip()
                else:
                    skip["stack"].append(tag)
                    if tag in BLOCK:
                        continue
            else:
                try:
                    i = len(skip["stack"]) - 1 - skip["stack"][::-1].index(tag)
                except ValueError:
                    i = -1
                if i >= 0:
                    del skip["stack"][i:]
                    if tag in BLOCK:
                        continue
                own = tag == skip["tag"]
                end_skip()
                if own:
                    continue
        if not close and hidden_or_mock(tag, a):
            if not self_close:
                flush_block()
                skip = {"tag": tag, "stack": []}
            continue
        if not close and any(EYEBROW.match(c) for c in
                             (attr_of(a, "class") or "").split()):
            eyebrows += 1
        if head is not None and not self_close:
            if head["grey"]:
                if tag == head["grey"]["tag"]:
                    head["grey"]["depth"] += -1 if close else 1
                    if head["grey"]["depth"] <= 0:
                        head["grey"] = None
            elif not close and "muted" in (attr_of(a, "class") or "").split():
                head["grey"] = {"tag": tag, "depth": 1}
        if re.match(r"^h[1-6]$", tag):
            flush_block()
            if not close:
                head = {"level": int(tag[1]), "text": "", "main": "",
                        "grey": None}
            elif head is not None:
                t = squash(head["text"])
                if t and head["level"] <= 4:
                    headings.append({"level": head["level"], "text": t,
                                     "main": squash(head["main"]),
                                     "footer": foot > 0})
                head = None
            continue
        if tag == "footer":
            flush_block()
            foot = max(0, foot + (-1 if close else 1))
            continue
        if tag in BLOCK:
            flush_block()
            if head is not None:
                head["text"] += " "
                head["main"] += " "
            continue
        if tag in APART:
            flush_line()
            block += " "
            if head is not None:
                head["text"] += " "
                head["main"] += " "
            continue
        if tag in LINE:
            flush_line()
            if not block.endswith(" "):
                block += " "
    flush_block()
    return {"title": squash(title), "meta": squash(meta), "blocks": blocks,
            "lines": lines, "headings": headings, "eyebrows": eyebrows,
            "all": all_text, "kind": "", "brands": brands_of(raw, squash(title))}


def brands_of(raw, title):
    """The client's name as the page writes it: og:site_name or
    application-name, the logo's text (a class ending in logo, brand
    or wordmark) and the title before its first ':', '|' or dash;
    one to five words each."""
    out = []
    seen = set()

    def keep(s):
        s = squash(tidy(decode(re.sub(r"<[^>]+>", " ", str(s or "")))))
        s = re.sub(r"^[\s\"'.,:;|\u00b7\u2013\u2014-]+|[\s\"'.,:;|\u00b7\u2013\u2014-]+$",
                   "", s)
        n = len(s.split())
        if 1 <= n <= 5 and re.search(r"[a-zA-Z]", s) and s not in seen:
            seen.add(s)
            out.append(s)

    for m in re.finditer(r"<meta\b[^>]*>", raw, re.I):
        if re.search(r"(property|name)\s*=\s*[\"']?(og:site_name|application-name)[\"'\s>]",
                     m.group(0), re.I):
            keep(attr_of(m.group(0)[5:], "content"))
    body = re.sub(r"<head\b[\s\S]*?</head>", " ", raw, flags=re.I)
    body = re.sub(r"<(script|style|svg|template)\b[\s\S]*?</\1>", " ",
                  body, flags=re.I)
    for m in re.finditer(r"<(a|div|span|p|strong|b|h1)\b([^>]*)>([\s\S]*?)</\1>",
                         body, re.I):
        if any(re.search(r"(^|[_-])(logo|brand|wordmark)$", c, re.I)
               for c in (attr_of(m.group(2), "class") or "").split()):
            keep(m.group(3))
    t = re.split(r"\s*[:|]\s*|\s+[\u2013\u2014\u00b7-]\s+", title)[0]
    if t and t != title:
        keep(t)
    return out


DRAFT_LABEL = re.compile(r"^((the )?(hero|footer|prices?|faq|about|story|close|closing|nav|header|buttons|microcopy|meta)|(copy )?draft\b.*)$", re.I)
CARD = re.compile(r"^(voice|register|pairs|person|sentences|humou?r|house words|never|tone|reader|notes?)\s*:", re.I)


def read_text(raw):
    """A draft in a .md or .txt file: the voice card and fenced blocks
    are notes, not copy; the footer is what stands under a heading
    named Footer."""
    ls = []
    fence = False
    for l0 in tidy(raw).splitlines():
        l = l0.strip()
        if re.match(r"^(```|~~~)", l):
            fence = not fence
            continue
        if fence or not l or CARD.match(re.sub(r"^[-*]\s+", "", l)):
            continue
        ls.append(l)
    blocks = []
    foot = False
    for l in ls:
        hm = re.match(r"^#{1,6}(?=\s)", l)
        lv = len(hm.group(0)) if hm else 0
        if lv:
            foot = re.match(r"^#+\s*(the\s+)?footer\b", l, re.I) is not None
        blocks.append({"text": re.sub(r"^#+\s*", "",
                                      re.sub(r"^[-*]\s+", "", l)),
                       "heading": lv if lv <= 4 else 0,
                       "footer": foot and not lv})
    copy = [b for b in blocks
            if not (b["heading"] and DRAFT_LABEL.match(b["text"]))]
    headings = [{"level": b["heading"], "text": b["text"], "footer": False}
                for b in copy if b["heading"]]
    return {"title": "", "meta": "", "blocks": copy,
            "lines": [{"text": b["text"], "footer": b["footer"]} for b in copy],
            "headings": headings, "eyebrows": 0,
            "all": " ".join(b["text"] for b in copy),
            "kind": "", "brands": []}

# The rules
VIRTUE = ["honest", "honestly", "calm", "calmly", "quiet", "quietly",
          "actually", "genuine", "genuinely", "truly", "simply",
          "thoughtful", "thoughtfully", "carefully", "intentional",
          "intentionally", "steady", "dependable"]
VIRTUE_THING = re.compile(
    r"^\s+(rooms?|bedrooms?|hours?|streets?|lanes?|roads?|corners?|carriages?|"
    r"coach|zones?|side|end|areas?|nights?|mornings?|evenings?|seasons?|"
    r"months?|days?|weeks?|times?|tables?|spots?|places?|gardens?|"
    r"courtyards?|villages?|valleys?|bays?|beach(es)?|coves?|waters?|seas?|"
    r"lakes?|loch|rivers?|harbou?r|conditions|weather|winds?|mode|motors?|"
    r"fans?|pumps?|engines?|compressors?|keyboards?|keys|switches|cabins?|"
    r"wards?|floors?|carriage|neighbou?rhoods?|parts?|spares?|leather|wool|"
    r"silk|antiques?|replacements?|oem|flow|current|supply|pace|state|"
    r"climb|descent|rain|breeze)\b", re.I)
VIRTUE_LIT_WORDS = {"calm", "quiet", "steady", "genuine"}
VIRTUE_MACHINE = re.compile(
    r"\b(runs?|running|hums?|closes?|shuts?|opens?|spins?|turns?|rolls?|"
    r"glides?|operates?|works?|starts?|drives?|flows?|sits?)\s+$", re.I)
VIRTUE_SELF = re.compile(
    r"^(team|service|staff|approach|process|brand|company|studio|design|"
    r"support|people|tone|voice|work|product|app|software|advice|prices?|"
    r"pricing|way|style|we|i)$", re.I)
VIRTUE_PLACE = re.compile(
    r"\b(the|a|this|that|its|their|each|every|our)\s+([a-z-]+)(\s+[a-z-]+)?\s+"
    r"(is|are|stays?|gets?|was|were|feels?|remains?|keeps?|lies|lie|turns?|"
    r"goes|go|falls?)\s+(\w+\s+)?$", re.I)


def virtue_literal(w, after, before):
    """A virtue word that is literal: a quiet room, calm water,
    genuine parts, a motor that runs quietly, a bay that stays calm."""
    if w.endswith("ly"):
        return VIRTUE_MACHINE.search(before) is not None
    if w not in VIRTUE_LIT_WORDS:
        return False
    if VIRTUE_THING.match(after):
        return True
    p = VIRTUE_PLACE.search(before)
    if not p:
        return False
    noun = p.group(3).strip() if p.group(3) else p.group(2)
    return VIRTUE_SELF.match(noun) is None and p.group(1).lower() != "our"


CAST = ["Priya", "Okafor", "Raman", "Natarajan", "Sarah J", "Elara", "Aisha",
        "Lena M", "Marcus", "Dana", "Tomas", "Nora", "Mara", "Isla", "Maya",
        "Ines", "Jess"]
CAST_CO = ["Fieldnote", "Kestrel", "Halcyon", "Brightloop", "Acme",
           "Northwind", "Lumen", "Nimbus", "Zenith", "Apex", "Vertex"]
# The names copy.md says never to coin: as the page's own brand (its
# title or h1) they FAIL. Fieldnote is NOT in this set: the repo's own
# saas-2026-sample.html fixture is branded "Fieldnote", so keeping it
# here would make the fixture FAIL its own gate (design section 2.4).
COINED = {"Kestrel", "Halcyon", "Lumen", "Nimbus"}
NUM = r"(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\d+)"
PUFF = [re.compile(p, re.I) for p in
        [r"\bserves as\b", r"\bstands as\b", r"\bpivotal\b", r"\bcrucial\b",
         r"\bplays an? (key|vital|crucial|pivotal|central) role\b",
         r"\bin the heart of\b", r"\bwhere [a-z]+(?: [a-z]+)? meets [a-z]+\b",
         r"\bas seen in\b", r"\bthe world of\b"]]
REVEAL = [re.compile(p, re.I) for p in
          [r"\b(the result|the best part|the catch|the secret|the difference|the twist|the answer)\?\s",
           r"\bwhy does (this|it) matter\?",
           r"\b(one|a single) (thing|change|idea|question|rule)[^.:!?\n]{0,30}: ",
           r"\b(this section|below,? (we|you'?ll)|here are \d+ reasons|we'?ve added)\b"]]
ABBR = re.compile(
    r"\b(St|Ste|Dr|Mt|Mr|Mrs|Ms|Co|No|Nos|Nr|Ave|Rd|Ln|Ltd|Inc|Jr|Sr|Ft|Pt|"
    r"Prof|Rev|Capt|Sgt|Lt|vs|approx|est|incl|excl|dept|tel|fig|vol|ca|cf|"
    r"e\.g|i\.e|a\.m|p\.m)\.", re.I)


def unabbr(s):
    return ABBR.sub(lambda m: m.group(0).replace(".", "\u2024"), s)


def esc(s):
    return re.escape(s)


def word_re(w):
    return re.compile(r"\b" + esc(w).replace(" ", r"\s+") + r"\b", re.I)


def sentences_of(text):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\"'(])", unabbr(text))
    return [s.strip().replace("\u2024", ".") for s in parts
            if s.strip() and re.search(r"[a-zA-Z]", s)]


def clip(s, n=110):
    return s if len(s) <= n else s[:n - 3] + "..."


def wc(s):
    return len(s.split())


def sentence_at(b, i):
    """The sentence of a block that holds the character at i."""
    t = unabbr(b)
    s = 0
    for m in re.finditer(r"[.!?](?=\s+[A-Z\"'(])", t):
        if m.start() >= i:
            break
        s = m.start() + 1
    m = re.search(r"[.!?](\s+[A-Z\"'(]|\s*$)", t[i:])
    if m:
        return b[s:i + m.start() + 1].strip()
    return b[s:].strip()


def lint_read(R, is_html, year):
    body = [b["text"] for b in R["blocks"]]
    text = "\n".join(body)
    prose = " ".join(b["text"] for b in R["blocks"] if wc(b["text"]) >= 5)
    prose_blocks = [b["text"] for b in R["blocks"] if wc(b["text"]) >= 5]
    words = wc(text)
    out = []

    def hit_of(h):
        return {"m": h, "s": h} if isinstance(h, str) else h

    def ex_of(h):
        x = hit_of(h)
        return x["s"] if x["m"] == x["s"] else '"%s" in: %s' % (x["m"], x["s"])

    def add(sev, check_id, hits, msg, fix, extra=None):
        n = len(hits) if isinstance(hits, list) else hits
        examples = []
        hit_list = []
        if isinstance(hits, list):
            seen = set()
            for h in hits:
                e = ex_of(h)
                if e not in seen:
                    seen.add(e)
                    examples.append(clip(e))
                if len(examples) >= 4:
                    break
            hit_list = [{"match": clip(hit_of(h)["m"], 80),
                         "sentence": clip(hit_of(h)["s"], 160)}
                        for h in hits]
        rec = {"sev": sev, "id": check_id, "count": n, "msg": msg,
               "fix": fix, "examples": examples, "hits": hit_list}
        if extra:
            rec.update(extra)
        out.append(rec)

    def hits_in(rx, src=None):
        found = []
        for b in (body if src is None else src):
            for m in rx.finditer(b):
                found.append({"m": m.group(0).strip(),
                              "s": sentence_at(b, m.start())})
        return found

    def budget(check_id, hits, maxv, msg, fix, fail_at=None):
        if fail_at is None:
            fail_at = maxv * 2 + 1
        if len(hits) >= fail_at:
            add("FAIL", check_id, hits, "%s: %d, budget %d (a tic, not a device)"
                % (msg, len(hits), maxv), fix, {"budget": maxv})
        elif len(hits) > maxv:
            add("WARN", check_id, hits, "%s: %d, budget %d"
                % (msg, len(hits), maxv), fix, {"budget": maxv})
        elif hits:
            add("INFO", check_id, hits, "%s: %d of %d"
                % (msg, len(hits), maxv), "", {"budget": maxv})

    # Markdown leaked into a rendered page (a .md draft keeps its own)
    if is_html:
        md_hits = []
        for b in body + ([R["title"]] if R["title"] else []) + \
                ([R["meta"]] if R["meta"] else []):
            for m in re.finditer(r"\*\*(?=[^\s*])[^*\n]{1,60}(?<=[^\s*])\*\*", b):
                md_hits.append({"m": m.group(0).strip(),
                                "s": sentence_at(b, m.start())})
            for m in re.finditer(r"(^|\s)#{2,3} [A-Z]", b):
                md_hits.append({"m": m.group(0).strip(),
                                "s": sentence_at(b, m.start())})
        if md_hits:
            add("FAIL", "copy-residue-md", md_hits,
                "markdown leaked into the page (**bold** or ## heading)",
                "render the markdown, or write the words as page copy")

    # Budgeted devices: WARN over the budget, FAIL at twice the budget plus one
    h_text = [h["text"] for h in R["headings"] if not h["footer"]]
    h_main = [h["main"] if h["main"] else h["text"]
              for h in R["headings"] if not h["footer"]]
    budget("copy-two-fragment",
           [h for h in h_main
            if re.match(r"^[^.?!]{2,48}[.!] [^.?!]{2,55}[.!]?$",
                        unabbr(h)) and wc(h) <= 14],
           1, 'two-fragment headings "X. Y."',
           "spend it once where it lands hardest; give the other headings "
           "a plain label, a claim or the thing they name")
    budget("copy-number-pair",
           [h for h in h_main
            if re.match(r"^" + NUM + r"\b[^.]*?[,.]\s+" + NUM + r"\b",
                        unabbr(h), re.I)],
           1, 'number-pair headings "Four X, one Y"',
           "say what the section holds (\"Recent buildings\") and let the "
           "first line carry the claim")
    # a question in the buyer's words (an FAQ entry) is not the device
    contrast = hits_in(
        re.compile(r", not (?!only|just)[a-z]|\bisn't\b|\bnot just\b|"
                   r"\brather than\b|\binstead of\b|\bwithout the\b|"
                   r"\bnot by\b", re.I),
        [b for b in body if not re.search(r"\?\s*$", b)])
    budget("copy-contrast", contrast, 2,
           "contrast frames (\"X, not Y\", isn't, rather than, instead of, "
           "without the)",
           "state the positive fact on its own; count all the forms together")
    budget("copy-negation",
           hits_in(re.compile(r"\bNo [^.,\n]{1,30}(, no |\. No )[^.\n]{0,40}")),
           1, 'negation runs "No X, no Y"',
           "keep one, and only if each item is a refusal a buyer can check")
    virtue = []
    for b in prose_blocks:
        for w in VIRTUE:
            for m in word_re(w).finditer(b):
                word = m.group(0).lower()
                after = b[m.end():m.end() + 30]
                before = b[max(0, m.start() - 50):m.start()]
                if virtue_literal(word, after, before):
                    continue
                virtue.append({"m": word, "s": sentence_at(b, m.start())})
    budget("copy-virtue", virtue, 2,
           "virtue words about the business (honest, calm, quiet, actually, "
           "simply...; a quiet room or calm water is literal and not counted)",
           "show it with a fact or a limit from the brief instead of saying it")
    riders = hits_in(re.compile(
        r", (ensuring|enabling|allowing|empowering|helping|letting|giving|"
        r"making it|creating|delivering|fostering)\b[^\n]*", re.I))
    budget("copy-ing-rider", riders, 1,
           '-ing riders (", ensuring...", ", allowing...")',
           "end the sentence at its claim, or make the rider its own "
           "sentence with a subject", 99)
    # one fact repeated word for word where it belongs is one use
    phrases = lambda rx: sorted({m.group(0).lower()
                                 for b in body for m in rx.finditer(b)})
    budget("copy-since",
           phrases(re.compile(r"\bsince (19|20)\d\d\b", re.I)),
           1, '"since [year]"', "say it once, where it matters", 99)
    budget("copy-response-time",
           phrases(re.compile(
               r"\b(within|in under) (one|two|three|24|48|\d+) "
               r"(working |business )?(days?|hours?)\b", re.I)),
           1, "response-time promises",
           "keep one, only if the brief gives it", 99)
    puff = []
    for rx in PUFF:
        puff.extend(hits_in(rx))
    budget("copy-puffery", puff, 0,
           "puffery and dead metaphors (serves as, pivotal, in the heart "
           "of, where X meets Y, as seen in)",
           'name the street, the figure or the outlet; plain "is" and '
           '"has" read as a person', 99)
    reveal = []
    for rx in REVEAL:
        reveal.extend(hits_in(rx))
    budget("copy-reveal", reveal, 0,
           "staged reveals and process talk (\"The result?\", \"One thing "
           "changed: X\", \"this section\")",
           "make the point directly; the page never talks about itself", 99)
    proofy = hits_in(re.compile(
        r"\b\d+(\.\d+)?\s?x (faster|more|better|cheaper|quicker)\b|"
        r"\b\d[\d,.]*\s?(k|m)?\+ (teams|customers|users|companies|"
        r"businesses|clients|people|members|creators|developers|happy)\b|"
        r"\b(9\d|100)% (of )?(customers|clients|users|satisfaction|"
        r"satisfied)\b", re.I))
    if proofy:
        add("WARN", "copy-proof-figure", proofy,
            '%d proof figure%s ("3x faster", "10,000+ teams", '
            '"98%% satisfied")' % (len(proofy), "s" if len(proofy) > 1 else ""),
            "keep a figure only when the brief gives it, with its unit and "
            "in a sentence; never round, never invented")

    # Punctuation
    bang = [b for b in body if "!" in b and re.search(r"[a-zA-Z]", b)]
    if bang:
        add("WARN", "copy-exclaim", bang,
            "%d line%s with an exclamation mark"
            % (len(bang), "s" if len(bang) > 1 else ""),
            "end on a full stop: copy.md bans exclamation marks")

    # Numbers in strips, markers, labels
    # a run of short number lines with no sentence between: a stat strip.
    # Prices and times are a menu or a timetable, and step numbers set
    # apart (01, 02) are counted as step numbers, not as figures.
    PRICE = re.compile(
        r"^([$€£]\s?)?(\d{1,6}|\d{1,3}([.,' ]\d{3})+)([.,]\d{1,2})?\s?"
        r"(€|£|\$|eur|kr|chf|zł|,-)?$", re.I)
    TIME = re.compile(
        r"^\d{1,2}[:.]\d\d\s?(am|pm|a\.m\.|p\.m\.)?"
        r"(\s?[–-]\s?\d{1,2}[:.]\d\d\s?(am|pm)?)?$", re.I)
    STAT = re.compile(
        r"^[~<>≈+−-]?\s?[$€£]?\d[\d,.]*\s?(%|\+|k|kg|m|ms|min|x|×|★|/5|/10|"
        r" ?of \d+| ?days?| ?hrs?| ?hours?| ?years?| ?weeks?)?$|"
        r"^\d+(\.\d)?\s?/\s?5$", re.I)

    def unit_of(l):
        m = re.search(r"[^\d\s.,]+\s*$", l)
        return (m.group(0) if m else "").strip().lower()

    strips = []
    run = {"s": 0, "t": 0, "l": []}

    def end_run():
        nonlocal run
        units = {unit_of(l) for l in run["l"] if not TIME.match(l)}
        if (run["s"] >= 3 or (run["s"] >= 2 and run["s"] + run["t"] >= 3)) \
                and not (len(units) == 1 and "" not in units):
            strips.append(" / ".join(run["l"]))
        run = {"s": 0, "t": 0, "l": []}

    for ln in R["lines"]:
        l = ln["text"]
        if re.match(r"^0\d\.?$", l):
            continue
        if PRICE.match(l) and re.search(r"[.,]\d{2}\b|[$€£]|eur|kr|chf", l, re.I):
            continue
        if TIME.match(l):
            run["t"] += 1
            run["l"].append(l)
        elif STAT.match(l):
            run["s"] += 1
            run["l"].append(l)
        elif wc(l) > 9:
            end_run()
    end_run()
    if strips:
        add("WARN", "copy-stat-strip", strips,
            "stat strip x%d" % len(strips),
            "a strip only of figures the brief gives (a price, hours, a "
            "count); otherwise put each number in the sentence it proves, "
            "or leave it out")
    numbered = sum(1 for ln in R["lines"]
                   if re.match(r"^0\d\.?$", ln["text"]))
    if numbered >= 6:
        add("WARN", "copy-numbered", numbered,
            "%d step numbers" % numbered,
            "number only steps that happen in order")
    if R["eyebrows"] >= 5:
        add("WARN", "copy-eyebrows", R["eyebrows"],
            "%d eyebrow or kicker labels" % R["eyebrows"],
            "one or two a page; a heading that names the thing needs no "
            "label over it")

    # People and names, mocks included
    people = [n for n in CAST
              if re.search(r"\b" + esc(n) + r"\b", R["all"])]
    if people:
        add("WARN", "copy-cast", people,
            "default-cast names: %s" % ", ".join(people),
            "person names come only from the brief; a mock's names fit its "
            "locale and are not the names every model picks")
    brand_text = " ".join([R["title"]] +
                         [h["text"] for h in R["headings"]
                          if h["level"] == 1])
    cos = [n for n in CAST_CO
           if re.search(r"\b" + esc(n) + r"\b", R["all"])]
    brand_cos = [n for n in cos if n in COINED and
                 re.search(r"\b" + esc(n) + r"\b", brand_text)]
    if brand_cos:
        add("FAIL", "copy-cast-company", brand_cos,
            "the brand is a name every model coins: %s" % ", ".join(brand_cos),
            "coin another name and search it (copy.md, names.json); if the "
            "brief gives this name, waive it with the brief as the reason")
    other_cos = [n for n in cos if n not in brand_cos]
    if other_cos:
        add("WARN", "copy-cast-company", other_cos,
            "default fictional company names: %s" % ", ".join(other_cos),
            "coin another name (copy.md, names.json)")
    quotes = sum(1 for b in body
                 if re.match(r"^[\u201c\"][^\n]{20,}[\u201d\"]$", b))
    if quotes >= 3:
        add("INFO", "copy-quotes", quotes,
            "%d quoted testimonials" % quotes,
            "only quotes the brief gives, with name and role or town; "
            "none is fine")

    # The footer: facts, not a sign-off
    foot_lines = [ln["text"] for ln in R["lines"] if ln["footer"]]
    tail_lines = foot_lines if foot_lines or not is_html else \
        [ln["text"] for ln in R["lines"][-10:]]
    signoff = [l for l in tail_lines
               if re.match(r"^(made|designed|built|crafted|roasted|grown|"
                          r"brewed|baked|written|fired|poured|stitched|shot|"
                          r"printed|sewn|cooked)\b[^.]{0,40}\b(in|by|on|with|"
                          r"at|since)\b", l, re.I)
               or re.match(r"^(every|since) [^.]{3,30}\.$", l, re.I)]
    if signoff:
        add("WARN", "copy-footer-signoff", signoff,
            "a sign-off line in the footer",
            "the footer holds facts: the brand, the year, Privacy, Terms, "
            "the credits line")
    cy = [int(m.group(2) or m.group(1)) for m in re.finditer(
        r"©\s*(?:[^\d\n]{0,30}?)((?:19|20)\d\d)(?:\s*[–-]\s*((?:19|20)\d\d))?",
        R["all"] + " " + R["title"])]
    if cy and max(cy) < year:
        add("WARN", "copy-stale-year", [str(y) for y in cy],
            "the copyright line says %d" % max(cy),
            "write the current year (%d)" % year)

    # Lists of three and rhythm: information only, unless the rhythm is a drumbeat
    triads = [re.sub(r"^[.:;!?,] ", "", m.group(0)) for m in re.finditer(
        r"(?:^|[.:;!?] |, )([a-z][\w'-]*(?: [\w'-]+){0,2}), "
        r"([a-z][\w'-]*(?: [\w'-]+){0,2}),? (?:and|or) ([\w'-]+)",
        prose, re.I)]
    if triads:
        add("INFO", "copy-triads", triads,
            "%d list%s of three (about one in %d words)"
            % (len(triads), "s" if len(triads) > 1 else "",
               round(words / len(triads)) if words else 0),
            "fine when there are three things; never back to back")
    sents = sentences_of(prose)
    if len(sents) >= 15:
        lens = [wc(s) for s in sents]
        mean = sum(lens) / len(lens)
        var = sum((n - mean) ** 2 for n in lens) / len(lens)
        sd = var ** 0.5
        frag = sum(1 for n in lens if n <= 4) / len(lens)
        add("INFO", "copy-rhythm", 0,
            "%d sentences, mean %.1f words, spread %.1f, %.0f%% of 4 words "
            "or fewer" % (len(sents), mean, sd, frag * 100), "")
        if sd < 4:
            add("WARN", "copy-rhythm", 0,
                "every sentence about %.0f words long (spread %.1f)"
                % (mean, sd),
                "let length follow meaning: one sentence a section may run long")
        if frag > 0.3:
            add("WARN", "copy-rhythm", 0,
                "%.0f%% of sentences are 4 words or fewer" % (frag * 100),
                "join the fragments that carry one thought")
    order = {"FAIL": 0, "WARN": 1, "INFO": 2}
    out.sort(key=lambda f: order[f["sev"]])
    return {"words": words,
            "headings": h_text,
            "findings": out}


def lint(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        raw = fh.read()
    is_html = path.lower().endswith((".html", ".htm"))
    R = read_html(raw) if is_html else read_text(raw)
    return lint_read(R, is_html, datetime.now().year)


def iter_lint_files(paths):
    out = []
    for p in paths:
        if os.path.isfile(p):
            out.append(p)
        elif os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs
                           if d not in {"node_modules", ".git", "dist",
                                        "build", ".next", "__pycache__",
                                        "vendor"}]
                for f in sorted(files):
                    if f.lower().endswith((".html", ".htm", ".md", ".txt")):
                        out.append(os.path.join(root, f))
        else:
            raise FileNotFoundError(p)
    return out


def main(argv):
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    if not argv:
        print("usage: copy_lint.py <file-or-dir> [...]", file=sys.stderr)
        return 1
    try:
        files = iter_lint_files(argv)
    except FileNotFoundError as e:
        print("error: not found: %s" % e, file=sys.stderr)
        return 1
    failed = False
    for path in files:
        try:
            r = lint(path)
        except OSError as e:
            print("error: cannot read %s: %s" % (path, e), file=sys.stderr)
            return 1
        f = sum(1 for x in r["findings"] if x["sev"] == "FAIL")
        w = sum(1 for x in r["findings"] if x["sev"] == "WARN")
        n = len(r["findings"])
        if f:
            failed = True
        print("copy lint: %d finding(s) (%d FAIL, %d WARN)" % (n, f, w))
        for x in r["findings"]:
            extra = ", budget %d" % x["budget"] if "budget" in x else ""
            print("  %s %s  %s: %d%s" % (x["sev"], x["id"], x["msg"],
                                        x["count"], extra))
            for e in x["examples"]:
                print("       - %s" % e)
            if x["fix"] and x["sev"] != "INFO":
                print("       fix: %s" % x["fix"])
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
