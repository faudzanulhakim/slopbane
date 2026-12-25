#!/usr/bin/env python3
"""DESIGN.md gate: the direction record is enforceable, not aspirational.

Field lesson (2026-11-28): every slop failure that day traced back to a
DESIGN.md that was thin, article-based, or skipped. This checker fails
the gate when the record is missing its load-bearing sections:

  - reference URLs (at least 3 http links)
  - a Visual traits section (from actually viewed screenshots/demos)
  - a Material system section (depth/edge/geometry/surface/type)
  - taken / developed / refused record
  - Signature decisions: at least 3 screenshot-visible decisions that
    appear in no reference (identity presence, not just absence of tells)
  - Seed layout consequence: how the seed world changed the layout
    itself, not only labels or figures
  - Reference skeletons: region order of each viewed reference, so the
    skeleton gate can measure layout divergence
  - Direction decision: a recorded line naming who chose the direction
    (user-picked, delegated, or user example). Field lesson 2026-11-30:
    every build the agent directed alone was rejected by eye; every
    accepted build had the direction chosen by the user. An unrecorded
    direction is an agent guess, and the gate refuses it.
  - Anti-stack composition record (v1.7.0): the four lines from
    references/anti-stack.md - Composition arc, Dominant object, Wow
    moment, Thread - or one line recording that the composition does
    not apply (Operate/Read surfaces: the five-second rule and the
    category grammar lead there).
  - Token frontmatter (v1.8.0): the YAML token block at the top of
    DESIGN.md is the single source of truth for tokens (see
    references/design-md-format.md). Closed vocabulary per group,
    value + job on every token, substitute on typography family
    roles, strict-subset YAML parsing so a malformed block fails
    loudly instead of parsing into the wrong record. Body references
    like {colors.accent} must resolve. Operate/Read surfaces may
    record the exemption line instead.
  - Known gaps (v1.8.0): one specific uncovered state, surface, or
    limit, or none with a recorded reason. A build that claims no
    gaps and gives no reason has not looked.
  - Reference provenance (v1.9.0): every reference URL carries a
    class, shipped (a live product that can anchor the visual
    system) or concept (a mockup, a prompt tutorial, an AI-generated
    concept; feature ideas only). Field lesson 2026-12-14: a rebuild
    copied a prompt-tutorial concept as its visual system and read
    as generated slop, because the reference itself was generated.
    A reference without a class fails. A concept recorded as the
    visual-system reference fails.
  - Identity record (v1.9.0): the product ritual, the dominant
    object, and one line naming what was deliberately not copied
    from the reference. References give the family of feel. The
    composition comes from the product ritual. Copying a reference
    composition whole is a template with a different source.
    Operate/Read surfaces may record the exemption line instead.
  - Taste profile (v1.9.0): the owner's proven taste profile, or an
    explicit experiment declaration when the direction leaves that
    profile on purpose. An unrecorded profile means the agent's
    default taste picks the direction, and the default drifts to
    loud systems that show off instead of the owner's proven taste.
  - States record (v2.0.0): the primary surface records its designed
    data states before build: empty, loading, error, success. Each
    state names what the user sees, or records not applicable with a
    reason. A happy-path-only record ships an unfinished screen,
    however clean the happy path looks (references/clean-modern.md).
  - Signature interaction (v2.0.0): one named brand-driven
    interaction or motion, recorded with its element and movement.
    A vague record decides nothing, the same failure as a vague
    signature decision. Operate/Read surfaces may record the
    exemption line instead.
  - reference screenshots present in .slopbane/refs/ (warn if absent)

Usage: design_gate.py <project> [--strict]
Exit 0 pass, 2 fail, 1 infra error. Stdlib only.
"""
# slopbane-disable console-log: CLI checker; printed verdicts are the product
import argparse
import colorsys
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design_tokens

def section_body(text, title_rx):
    # Heading match must stay on one line: with DOTALL, a greedy .* before
    # the title spans earlier sections and backtracks to the LAST mention
    # of the title anywhere in the file, so a cross-reference in a later
    # section (e.g. Known gaps) silently empties the real section body.
    m = re.search(r"^##[^\n]*" + title_rx + r"[^\n]*$(.*?)(?=^##|\Z)",
                  text, re.I | re.M | re.S)
    return m.group(1) if m else ""


def signature_ok(text):
    body = section_body(text, r"signature decisions")
    bullets = [ln for ln in body.splitlines() if re.match(r"\s*[-*]\s+\S", ln)]
    return len(bullets) >= 3


LAYOUT_WORDS = re.compile(
    r"\b(grid|layout|asymmetr\w*|asimetris|overlap|tumpang|full-bleed|sticky|split|"
    r"sidebar|column|kolom|diagonal|offset|breakout|masonry|horizontal|pinned|"
    r"layer\w*|lapis\w*|order|urutan|density|kepadatan|whitespace|rail|"
    r"drill-down|drawer|panel|section order|region)\b", re.I)


def signature_layout_ok(text):
    # Field lesson 2026-11-30: color/type-only signatures still read as the
    # stock template; at least one signature must move the layout itself.
    body = section_body(text, r"signature decisions")
    bullets = [ln for ln in body.splitlines() if re.match(r"\s*[-*]\s+\S", ln)]
    return any(LAYOUT_WORDS.search(b) for b in bullets)


def seed_layout_ok(text):
    body = section_body(text, r"seed layout consequence")
    return len([ln for ln in body.splitlines() if ln.strip()]) >= 1


def direction_decision_ok(text):
    return bool(re.search(
        r"(?im)^\s*[-*]?\s*direction decision:\s*.*\b(user|delegated|example)\b", text))


def ref_skeletons_ok(text):
    body = section_body(text, r"reference skeletons")
    return bool(re.search(r"^\s*[-*]\s*[\w .-]+:\s*\S+", body, re.M))


def product_direction_ok(text):
    body = section_body(text, r"(?:product direction|arah produk)")
    if not body:
        return False
    low = body.lower()
    audience = any(w in low for w in ("audience", "audiens", "pengguna", "target user", "who exactly"))
    action = any(w in low for w in ("primary action", "aksi utama", "tindakan utama", "job to be done", "tugas utama"))
    lines = [ln for ln in body.splitlines() if ln.strip()]
    return audience and action and len(lines) >= 3


def token_frontmatter_ok(text):
    return design_tokens.frontmatter_errors(text)


def token_refs_ok(text):
    return design_tokens.refs_errors(text)


def known_gaps_ok(text):
    return design_tokens.known_gaps_errors(text)


VAGUE_WORDS = re.compile(
    r"\b(modern|clean|sleek|minimal(ist)?|elegant|professional|beautiful|stunning|premium|"
    r"rapi|bersih|elegan|mewah|canggih)\b", re.I)
CONCRETE_WORDS = re.compile(
    r"(\d|#|px|border|shadow|radius|font|color|warna|chip|card|kartu|button|tombol|"
    r"badge|sticker|marquee|hero|nav|table|tabel|form|icon|ikon|grid|layout|asymmetr|"
    r"asimetris|overlap|sticky|split|sidebar|column|kolom|offset|panel|drawer|rail)", re.I)


def signature_concrete_ok(text):
    # A signature bullet that is only vague adjectives ("modern clean
    # look") decides nothing. Every bullet needs a concrete anchor:
    # a number, a hex, a unit, or a named element/material.
    body = section_body(text, r"signature decisions")
    bullets = [ln for ln in body.splitlines() if re.match(r"\s*[-*]\s+\S", ln)]
    if len(bullets) < 3:
        return False
    return all(CONCRETE_WORDS.search(b) or not VAGUE_WORDS.search(b) for b in bullets)


def traits_depth_ok(text):
    body = section_body(text, r"visual traits")
    lines = [ln for ln in body.splitlines() if ln.strip()]
    return len(lines) >= 3


def composition_ok(text):
    """Anti-stack composition record (v1.7.0, references/anti-stack.md).

    A Persuade build records all four lines: Composition arc,
    Dominant object, Wow moment, Thread. An Operate/Read surface
    records one line saying the composition does not apply instead
    (the five-second rule and the category grammar lead there).
    """
    low = text.lower()
    if re.search(r"(composition|anti-stack)\s*:\s*(not applicable|n/a|operate|read)",
                 low):
        return True
    return all(k in low for k in ("composition arc:", "dominant object:",
                                  "wow moment:", "thread:"))


URL_RX = re.compile(r"https?://[^\s)]+")
PROVENANCE_ENTRY = re.compile(
    r"^\s*[-*]\s*(https?://[^\s)]+)\s+(shipped|concept)\b(.*)$", re.I | re.M)


def provenance_ok(text):
    """Reference provenance record (v1.9.0, references/anti-stiffness.md).

    Every reference URL is recorded with its class:

      ## Reference provenance
      - https://example-shop.example/ shipped, visual-system reference: live store
      - https://example-concept.example/ concept, feature ideas only: prompt tutorial

    A shipped reference is a live product and may anchor the visual
    system. A concept reference (mockup, prompt tutorial, generated
    concept) may supply feature ideas only; recording one as the
    visual-system reference fails. A reference URL with no class
    fails. Required URLs come from the References section when one
    exists, else from every URL outside the provenance entries.
    """
    entries = {}
    for m in PROVENANCE_ENTRY.finditer(text):
        url = m.group(1).rstrip(".,;")
        entries[url] = (m.group(2).lower(), m.group(3).lower())
    prov_body = section_body(text, r"reference provenance")
    for line in prov_body.splitlines():
        if URL_RX.search(line) and not PROVENANCE_ENTRY.match(line):
            return False, "provenance entry without a shipped/concept class"
    for url, (cls, rest) in entries.items():
        if cls == "concept" and "visual-system reference" in rest \
                and "not a visual" not in rest:
            return False, f"concept reference recorded as visual-system reference: {url}"
    refs_body = section_body(text, r"^references$")
    if refs_body and URL_RX.search(refs_body):
        required = [u.rstrip(".,;") for u in URL_RX.findall(refs_body)]
    else:
        required = []
        for line in text.splitlines():
            if PROVENANCE_ENTRY.match(line):
                continue
            required += [u.rstrip(".,;") for u in URL_RX.findall(line)]
    missing = [u for u in dict.fromkeys(required) if u not in entries]
    if missing:
        return False, "reference without provenance class: " + ", ".join(missing[:3])
    if not entries:
        return False, "no reference provenance entries recorded"
    # Research gate (field lesson 2026-12-23): a direction with no
    # shipped reference behind it is the seed talking, not research.
    # At least two shipped references, each naming the trait taken.
    shipped = [(u, rest) for u, (cls, rest) in entries.items()
               if cls == "shipped"]
    hosts = {re.sub(r"^https?://(www\.)?", "", u).split("/")[0]
             for u, _ in shipped}
    if len(shipped) < 3 or len(hosts) < 3:
        return False, ("fewer than three shipped references on "
                       "different hosts recorded; research shipped "
                       "products before building")
    thin = [u for u, rest in shipped if len(rest.split()) < 3]
    if thin:
        return False, ("shipped reference without recorded traits: "
                       + ", ".join(thin[:3]))
    # Traits must name composition and imagery type, not only colours
    # (field lesson 2026-12-23: colour-only traits let a generic
    # calm-dark template pass as researched).
    comp = ("composition", "layout", "skeleton", "hero", "grid",
            "sequence", "dossier", "split", "stack", "rail", "band",
            "column", "shelf", "plan", "arc")
    imag = ("photo", "imagery", "image", "visual", "object", "drawing",
            "scene", "illustration", "render", "cover", "portrait")
    inter = ("interaction", "booking", "queue", "cart", "checkout",
             "search", "filter", "appointment", "order", "play",
             "drag", "scrub", "estimate", "antrian", "pesan")
    content = ("price", "harga", "stock", "stok", "schedule", "jadwal",
               "spec", "catalog", "menu", "inventory", "data", "number",
               "angka", "service", "layanan", "product", "produk")
    lacking = [u for u, rest in shipped
               if not any(w in rest for w in comp)
               or not any(w in rest for w in imag)
               or not any(w in rest for w in inter)
               or not any(w in rest for w in content)]
    if lacking:
        return False, ("shipped reference traits must name composition, "
                       "imagery, interaction and content: "
                       + ", ".join(lacking[:3]))
    return True, ""


def identity_ok(text):
    """Identity record (v1.9.0, references/anti-stiffness.md).

    A Persuade build records the product ritual, the dominant object
    (shared with the composition record), and one line naming what
    was deliberately not copied from the reference. Operate/Read
    surfaces record the exemption line instead; the composition
    exemption excuses the identity record on the same surface logic.
    """
    low = text.lower()
    if re.search(r"(identity|composition|anti-stack)\s*:\s*"
                 r"(not applicable|n/a|operate|read)", low):
        return True
    return all(k in low for k in ("product ritual:", "dominant object:")) \
        and bool(re.search(r"(deliberately )?not copied", low))


def hero_imagery_ok(text):
    """Hero imagery record (field lesson 2026-12-23, pendulum lock-in).

    After poster-pop was refused, a fresh build swung to the opposite
    template: calm dark ground, flat vector mountain illustration as
    hero, checklist, search chips, summary card. Refusing one family
    must not install another. A Persuade build records its hero
    imagery on one line:

      Hero imagery: photo of the counter at dawn, steam over the tray.
      Hero imagery: product object, the tote shown whole at 600px.
      Hero imagery: ritual scene, the roll spread on the light table.
      Hero imagery: drawn system, product-specific schematic of Pit 3
        because the pit itself cannot be photographed whole.

    Flat generic vector illustration (mountains, abstract shapes,
    stock scenes) as the hero visual fails. Illustration passes only
    as a drawn system justified as product-specific. Commerce and
    landing surfaces need a real photo, the product object, or the
    ritual scene. Operate/Read surfaces record the exemption line.
    """
    low = text.lower()
    if re.search(r"(hero imagery|composition|anti-stack)\s*:\s*"
                 r"(not applicable|n/a|operate|read)", low):
        return True, ""
    m = re.search(r"(?im)^\s*[-*]?\s*hero imagery\s*:\s*(.+)$", text)
    if not m:
        return False, ("no hero imagery recorded; name the photo, "
                       "product object, or ritual scene that leads")
    body = m.group(1).strip().lower()
    generic = ("flat vector", "generic illustration", "stock illustration",
               "abstract shape", "abstract illustration", "mountain illustration",
               "vector illustration", "flat illustration", "generic vector")
    if any(g in body for g in generic) and "drawn system" not in body:
        return False, ("flat generic vector illustration is not a hero; "
                       "use a real photo, the product object, or the ritual scene")
    if "illustration" in body and "drawn system" not in body:
        return False, ("illustration hero needs a drawn system justified "
                       "as product-specific, or a photo/object/scene")
    if "drawn system" in body:
        if not any(w in body for w in ("product-specific", "because",
                                       "schematic", "diagram of")):
            return False, ("drawn system hero needs its product-specific "
                           "justification on the same line")
        return True, ""
    if any(w in body for w in ("photo", "product object", "ritual scene",
                               "object shown", "scene of", "cover photo")):
        return True, ""
    return False, ("hero imagery must name a real photo, the product "
                   "object, the ritual scene, or a justified drawn system")


def taste_profile_ok(text):
    """Taste profile record (v1.9.0, references/anti-stiffness.md).

    DESIGN.md records the owner's proven taste profile in one line,
    or declares the direction an experiment outside that profile.
    The exemption line covers surfaces where no owner taste applies.
    """
    return bool(re.search(
        r"(?im)^\s*[-*]?\s*taste (profile|experiment)\s*:\s*\S+", text))


STATE_NAMES = ("empty", "loading", "error", "success")


def states_ok(text):
    """States record (v2.0.0, references/clean-modern.md).

    The primary surface records each designed data state on its own
    line, naming what the user sees:

      Empty state: the crate shows three starter records and one add action.
      Loading state: skeleton rows hold the list height while records load.
      Error state: the failed sync names the record and offers retry.
      Success state: the saved record lands at the top of the crate.

    A state that cannot occur records not applicable with a reason
    on the same line. A whole-record exemption line covers surfaces
    with no data states at all, with the reason named.
    """
    if re.search(r"(?im)^\s*[-*]?\s*states record\s*:\s*not applicable\s*\(.+\)",
                 text):
        return True, ""
    missing = []
    for name in STATE_NAMES:
        m = re.search(r"(?im)^\s*[-*]?\s*" + name + r" state\s*:\s*(.+)$", text)
        if not m or len(m.group(1).split()) < 3:
            missing.append(name)
    if missing:
        return False, "states not recorded: " + ", ".join(missing)
    return True, ""


def signature_interaction_ok(text):
    """Signature interaction record (v2.0.0, references/clean-modern.md).

    One named brand-driven interaction or motion: the element, the
    trigger, the movement. The record must carry a concrete anchor
    (a duration, an element, a movement verb with an object), the
    same concreteness bar as signature decisions. Operate/Read
    surfaces record the exemption line instead.
    """
    m = re.search(r"(?im)^\s*[-*]?\s*signature interaction\s*:\s*(.+)$", text)
    if not m:
        return False, "no signature interaction recorded"
    body = m.group(1).strip()
    if re.match(r"(?i)not applicable\s*\(.+\)", body):
        return True, ""
    if len(body.split()) < 4:
        return False, "signature interaction record too thin to build from"
    concrete = CONCRETE_WORDS.search(body) or re.search(
        r"\b(ms|milliseconds|hover|click|drag|scroll|press|tap|swipe|"
        r"spin|slide|lift|tilt|expand|collapse|flip|pull|push)\b", body, re.I)
    if not concrete:
        return False, "signature interaction is vague-only, name the element and movement"
    if VAGUE_WORDS.search(body) and not re.search(r"\d", body) \
            and not CONCRETE_WORDS.search(body):
        return False, "signature interaction is vague-only, name the element and movement"
    return True, ""



def synthesis_ok(text):
    """Research-combine-upgrade record (owner correction 2026-12-25).

    The pipeline that produced approved benchmarks was never a
    checklist: research shipped references, combine what each does
    best, upgrade past each one. One record, four parts:

      ## Synthesis matrix
      - Ref A: taken ...; developed ...; refused ...
      - Ref B: taken ...; developed ...; refused ...
      - Ref C: taken ...; developed ...; refused ...
      Upgrade thesis: combined X does Y better than each reference
        because ...
      Physical structure: the activity, place or transaction ritual
        that is the layout (shopfront counter, tile table, arena).
      Owner eye loop: first render is a draft; screenshot hero and
        full page compared against references and benchmarks;
        rebuild structure if it reads as a section tour; owner
        verdict pending.

    Averaging references or cloning one fails the thesis line.
    Operate/Read surfaces record the exemption instead.
    """
    low = text.lower()
    if re.search(r"(synthesis|composition|anti-stack)\s*:\s*"
                 r"(not applicable|n/a|operate|read)", low):
        return True, ""
    body = section_body(text, r"synthesis matrix")
    rows = [ln for ln in body.splitlines()
            if all(w in ln.lower() for w in
                   ("taken", "developed", "refused"))]
    if len(rows) < 3:
        return False, ("synthesis matrix needs 3+ reference rows, each "
                       "taken/developed/refused; combine references, "
                       "do not average or clone one")
    missing = []
    m = re.search(r"(?im)^\s*[-*]?\s*upgrade thesis\s*:\s*(.+)$", text)
    if not m or len(m.group(1).split()) < 8 or not any(
            w in m.group(1).lower() for w in
            ("better", "past", "beyond", "lebih", "melampaui")):
        missing.append("upgrade thesis naming what the combined "
                       "version does better than each reference")
    m = re.search(r"(?im)^\s*[-*]?\s*physical structure\s*:\s*(.+)$",
                  text)
    if not m or len(m.group(1).split()) < 5:
        missing.append("physical structure (activity, place or "
                       "transaction ritual as layout)")
    m = re.search(r"(?im)^\s*[-*]?\s*owner eye loop\s*:\s*(.+)$", text)
    if not m or not all(w in m.group(1).lower() for w in
                        ("screenshot", "draft")):
        missing.append("owner eye loop (draft screenshot compared "
                       "before delivery, owner verdict pending)")
    if missing:
        return False, "research-combine-upgrade record thin: " + \
            "; ".join(missing)
    return True, ""


PLACE_MATERIAL = ("wall","dinding","wood","kayu","metal","logam","stone","batu",
 "glass","kaca","floor","lantai","counter","bench","bangku","signage","uniform",
 "seragam","room","ruang","place","tempat","material","bahan","ritual","counter",
 "stall","warung","arena","table","meja","cabinet","kabinet","shelf","rak",
 "vehicle","kendaraan","soil","tanah","clay","keramik","canvas","kanvas")
CATEGORY_CLICHE = [
 (("plant","tanaman","greenhouse","florist","nursery"), (70,170), "plant=green"),
 (("finance","fintech","bank","keuangan"), (90,260), "finance=green/blue"),
 (("coffee","kopi","roastery","cafe"), (10,45), "coffee=brown"),
 (("gaming","game","esports","top up"), (240,320), "gaming=purple"),
]
def _hues(text):
    out=[]
    for hx in set(re.findall(r"#([0-9a-fA-F]{6})\b", text.split("---")[1] if text.startswith("---") else text)):
        r,g,b=(int(hx[i:i+2],16)/255 for i in (0,2,4))
        h,s,v=colorsys.rgb_to_hsv(r,g,b)
        if s>0.25 and v>0.15: out.append(h*360)
    return out
def palette_source_ok(text):
    """Palette derived from place/material, not product category.
    Field lesson 2026-12-25: plant shop arrived all green because
    category picked palette. Require Palette source line naming
    place/material; category cliche hues without it fail."""
    if re.search(r"(palette source|composition)\s*:\s*(not applicable|n/a|operate|read)", text.lower()):
        return True,""
    m=re.search(r"(?im)^\s*[-*]?\s*palette source\s*:\s*(.+)$", text)
    if not m or len(m.group(1).split())<6:
        return False,"no palette source recorded; palette must derive from the place and its materials, not the product category"
    body=m.group(1).lower()
    if not any(w in body for w in PLACE_MATERIAL):
        return False,"palette source names no place or material; category colour is a centroid"
    low=text.lower(); hues=_hues(text)
    for words,(lo,hi),label in CATEGORY_CLICHE:
        if any(w in low for w in words):
            hits=sum(1 for h in hues if lo<=h<=hi)
            cat_words=("because plant","because green","leaf colour","leaf color","warna daun","karena tanaman","category colour","category color")
            if hits>=2 and any(w in body for w in cat_words):
                return False,f"category palette centroid ({label}) justified by category, not place/material"
    return True,""
def screenshot_critique_ok(text):
    """Five lines max, before delivery: hero+full vs refs/benchmarks,
    named stiff points, rebuild decision. Pending allowed pre-build."""
    m=re.search(r"(?im)^\s*[-*]?\s*screenshot critique\s*:\s*(.+)$", text)
    if not m: return False,"no screenshot critique recorded (hero + full vs references/benchmarks, stiff points, rebuild decision; pending before first render)"
    b=m.group(1).lower()
    if "pending" in b and "hero" in b and "full" in b: return True,""
    if all(w in b for w in ("hero","full")) and any(w in b for w in ("stiff","kaku","rebuild","ship","pass")):
        return True,""
    return False,"screenshot critique thin: name hero, full page, stiff points and rebuild/ship decision"

def physical_continuity_ok(text):
    """Physical object persists through scroll (portfolio 2026-12-25).
    Hero desk then plain navy sections = skin. Record how same place
    carries every section, not hero only."""
    if re.search(r"(physical continuity|composition)\s*:\s*(not applicable|n/a|operate|read)", text.lower()):
        return True,""
    m=re.search(r"(?im)^\s*[-*]?\s*physical continuity\s*:\s*(.+)$", text)
    if not m or len(m.group(1).split())<10:
        return False,"no physical continuity recorded; same place/object must persist through scroll, not hero only"
    b=m.group(1).lower()
    if "hero only" in b or "only in hero" in b or "hanya di hero" in b:
        return False,"physical structure ends at hero; below-hero sections need the same place"
    if not any(w in b for w in ("throughout","through scroll","every section","all sections","sepanjang","seluruh halaman","same surface","same place","permukaan yang sama")):
        return False,"physical continuity must name persistence throughout scroll / every section"
    return True,""
def real_evidence_ok(text):
    """Real screenshots/photos or explicit none+consequence.
    Zero assets + fake CSS gauge/graph = AI tell (2026-12-25)."""
    if re.search(r"(real evidence assets|composition)\s*:\s*(not applicable|n/a|operate|read)", text.lower()):
        return True,""
    m=re.search(r"(?im)^\s*[-*]?\s*real evidence assets\s*:\s*(.+)$", text)
    if not m:
        return False,"no real evidence assets recorded; list real screenshots/photos or explicit none with consequence"
    b=m.group(1).strip(); low=b.lower()
    if low.startswith("none") or "no real assets" in low or "tidak ada aset" in low:
        if any(w in low for w in ("no fake","without fake","tanpa visual palsu","typographic","editorial","text-led","consequence","akibatnya","owner eye")) and len(b.split())>=8:
            return True,""
        return False,"explicit none needs consequence: no fake CSS visuals, typographic/editorial evidence instead"
    items=[x for x in re.split(r"[;,]", b) if x.strip()]
    real=[x for x in items if any(w in x.lower() for w in ("screenshot","photo","foto",".png",".jpg",".jpeg",".webp","http"))]
    if len(real)>=2:
        return True,""
    return False,"real evidence assets need 2+ named screenshots/photos with source/file, or explicit none with consequence"
def section_rhythm_ok(text):
    """Section rhythm variation plan: forms/densities differ."""
    if re.search(r"(section rhythm|composition)\s*:\s*(not applicable|n/a|operate|read)", text.lower()):
        return True,""
    m=re.search(r"(?im)^\s*[-*]?\s*section rhythm(?: variation)?\s*:\s*(.+)$", text)
    if not m or len(m.group(1).split())<10:
        return False,"no section rhythm variation plan; eyebrow+h2+paragraph+grid repeated is template"
    b=m.group(1).lower()
    forms=("full-bleed","overlap","editorial list","list","table","tabel","single object","one object","dense","calm","horizontal","sticky","asymmetric","asimetris","varied","bervariasi","different form","bentuk berbeda","density","kepadatan")
    hits=sum(1 for w in forms if w in b)
    if hits<3:
        return False,"section rhythm plan names fewer than 3 distinct forms/densities"
    if "same formula" in b or "formula sama" in b:
        return False,"section rhythm repeats same formula"
    return True,""

# The 23 recipes in skills/slopbane/sections/sections-library.md.
# A section plan may only name these ids; keep this list in sync with
# the library (a selftest probe checks the plan fixtures against it).
KNOWN_RECIPES = {
    "nav-fixed", "nav-split", "hero-split", "hero-product",
    "hero-statement", "proof-strip", "proof-quote", "features-2x2",
    "features-bento", "features-steps", "features-tabs",
    "product-dossier", "price-tiers", "close-statement", "footer-links",
    "hero-kinetic", "features-asymmetric", "features-bento-unequal",
    "proof-live", "close-marquee",
    "hero-object", "overlap-break", "narrative-scroll",
}


def parse_starter_plan(text):
    """Plan lines from the ## Starter / Section plan: block.

    Returns a list of (recipe-id, job) pairs, or None when the DESIGN.md
    does not declare a Starter at all. TODO / placeholder lines do not
    count: a plan is a contract, not a scaffold reminder.
    """
    if not re.search(r"Starter:", text, re.I):
        return None
    body = section_body(text, r"starter")
    if not body:
        return []
    plan = []
    in_plan = False
    for line in body.splitlines():
        if re.match(r"\s*Section plan:", line, re.I):
            in_plan = True
            continue
        if not in_plan:
            continue
        m = re.match(r"\s*-\s*([a-z0-9-]+)\s*:\s*(.+?)\s*$", line)
        if m and m.group(1).lower() != "todo" and "<" not in m.group(1) \
                and "<" not in m.group(2) and m.group(2).strip():
            plan.append((m.group(1), m.group(2).strip()))
    return plan


def starter_plan_ok(text, project):
    """Only evaluated when DESIGN.md declares `Starter:` (§7.2).

    Requires: a ## Starter section with a Starter: line and a Section
    plan: holding at least one `- <recipe-id>: <job>` line naming a
    known recipe, and the starter files present in the project
    (index.html copied from the starter, or starter.css linked).
    """
    plan = parse_starter_plan(text)
    if plan is None:
        return True  # not a starter project; the check does not apply
    if not plan:
        return False
    if any(recipe not in KNOWN_RECIPES for recipe, _ in plan):
        return False
    index = os.path.join(project, "index.html")
    if not os.path.isfile(index):
        return False
    css = os.path.join(project, "starter.css")
    if os.path.isfile(css):
        return True
    try:
        return "starter.css" in open(index, encoding="utf-8", errors="replace").read()
    except OSError:
        return False


CHECKS = [
    ("reference URLs (>=3)", lambda t: len(re.findall(r"https?://[^\s)]+", t)) >= 3),
    ("Visual traits section", lambda t: bool(re.search(r"^##.*visual traits", t, re.I | re.M))),
    ("Material system section", lambda t: bool(re.search(r"^##.*material system", t, re.I | re.M))),
    ("taken/developed/refused record", lambda t: all(w in t.lower() for w in ("taken", "developed", "refused")) or all(w in t.lower() for w in ("diambil", "dikembangkan", "ditolak"))),
    ("Token frontmatter (closed vocabulary, job per token)", token_frontmatter_ok),
    ("Token references resolve", token_refs_ok),
    ("Known gaps recorded", known_gaps_ok),
    ("Signature decisions (>=3)", signature_ok),
    ("Signature includes a layout decision", signature_layout_ok),
    ("Seed layout consequence", seed_layout_ok),
    ("Reference skeletons", ref_skeletons_ok),
    ("Direction decision recorded", direction_decision_ok),
    ("Anti-stack composition record (arc + object + moment + thread)", composition_ok),
    ("Reference provenance recorded (shipped vs concept)", provenance_ok),
    ("Identity record (ritual + dominant object + not copied)", identity_ok),
    ("Taste profile recorded", taste_profile_ok),
    ("Hero imagery record (photo/object/scene, no flat generic vector)", hero_imagery_ok),
    ("Research-combine-upgrade (synthesis matrix + upgrade thesis + physical structure + owner eye loop)", synthesis_ok),
    ("Palette source (place/material, not category centroid)", palette_source_ok),
    ("Screenshot critique (hero + full vs benchmarks)", screenshot_critique_ok),
    ("Physical continuity (same place throughout scroll, not hero only)", physical_continuity_ok),
    ("Real evidence assets (screenshots/photos or explicit none)", real_evidence_ok),
    ("Section rhythm variation (no eyebrow+h2+paragraph+grid repeat)", section_rhythm_ok),
    ("States recorded (empty, loading, error, success)", states_ok),
    ("Signature interaction recorded", signature_interaction_ok),
    ("Product direction specific (audience + primary action)", product_direction_ok),
    ("Signature decisions are concrete (no vague-only bullets)", signature_concrete_ok),
    ("Visual traits depth (>=3 lines)", traits_depth_ok),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--strict", action="store_true", help="missing .slopbane/refs screenshots also fail")
    args = ap.parse_args()
    path = os.path.join(args.project, "DESIGN.md")
    if not os.path.isfile(path):
        print(f"DESIGN GATE FAIL: no DESIGN.md in {args.project}")
        return 2
    text = open(path, encoding="utf-8", errors="replace").read()
    failed = []
    for name, fn in CHECKS:
        result = fn(text)
        if isinstance(result, tuple):
            ok, detail = result
        else:
            ok, detail = result, ""
        print(f"  {'PASS' if ok else 'FAIL'}  {name}"
              + (f" ({detail})" if detail and not ok else ""))
        if not ok:
            failed.append(name)
    # Starter plan (§7.2): only when DESIGN.md declares `Starter:`.
    # Evaluated after the CHECKS loop because it needs the project path
    # (to verify the starter files), not just the DESIGN.md text.
    if re.search(r"Starter:", text, re.I):
        ok = starter_plan_ok(text, args.project)
        print(f"  {'PASS' if ok else 'FAIL'}  Starter section plan (recipe ids + starter files)")
        if not ok:
            failed.append("Starter section plan")
    refs = os.path.join(args.project, ".slopbane", "refs")
    shots = []
    if os.path.isdir(refs):
        shots = [f for f in os.listdir(refs) if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
    if shots:
        print(f"  PASS  reference screenshots in .slopbane/refs ({len(shots)})")
    else:
        print("  WARN  no reference screenshots in .slopbane/refs/ (view real products, save shots there)")
        if args.strict:
            failed.append("reference screenshots")
    if failed:
        print(f"DESIGN GATE FAIL: missing {', '.join(failed)}")
        return 2
    print("DESIGN GATE PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
