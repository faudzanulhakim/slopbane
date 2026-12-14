#!/usr/bin/env python3
"""DESIGN.md token frontmatter: parse, validate, and read tokens.

Since v1.8.0 the token frontmatter at the top of DESIGN.md is the
single source of truth for design tokens. The markdown tokens table
it replaces could not be validated: names drifted, values hid in
prose, and nothing checked that a token carried a reason. The
frontmatter fixes the shape:

    ---
    colors:
      ground: { value: "#f7f5ef", job: "page ground" }
      ink: { value: "#1c1a15", job: "text" }
      accent: { value: "#b3541e", job: "single accent, beam and numerals" }
    typography:
      display: { value: "Iowan Old Style", substitute: "Georgia", job: "display type" }
      body: { value: "system-ui", substitute: "system-ui", job: "body type, system stack" }
      h1: { value: "40px", job: "hero heading size, 32px below 700px" }
    spacing:
      section: { value: "64px", job: "section padding" }
    rounded:
      card: { value: "4px", job: "card radius" }
    ---

Rules the gate enforces (design_gate.py imports this module):
  - Closed vocabulary: group names and token names come from the
    fixed lists below. A name outside the list fails the gate. Free
    naming is how token sets rot into hundreds of one-off role names.
  - Every token carries value + job. The job is the reason the token
    exists, one short phrase. Typography family roles (display, body,
    mono) also carry substitute: the fallback family when the named
    font is unavailable, with tracking or weight corrections noted in
    the job when the substitute needs them. A substitute equal to the
    value is allowed only when the job says the font is a system or
    open font.
  - Values are disciplined: colors are lowercase #rrggbb hex, sizes
    carry a unit (px, rem, em, or a clamp() of those), and
    placeholder values fail.
  - Body prose references tokens as {colors.accent}. A reference to
    an undefined token fails the gate.

The parser is a strict subset of YAML, stdlib only (this repo carries
no YAML dependency and every checker here is stdlib only). It accepts
exactly the shape above: groups at indent 0, token names at indent 2,
fields at indent 4 or in a one-line flow mapping, plain or quoted
string scalars, full-line comments. Anything outside the subset is
an error with a line number, never a silent guess. In particular an
unquoted colon inside a plain scalar (job: accent: beam) and an
unquoted hex value (value: #fff, where YAML reads a comment) fail
loudly instead of parsing into the wrong record.

Consumers (spec_compliance, token_export, promise_check,
builder_brief) read through read_tokens(): frontmatter first, the
legacy markdown tokens table as fallback so older projects stay
measured instead of invisible. The gate is stricter than the
readers: a Persuade DESIGN.md without frontmatter fails design_gate
until it migrates, unless it records the Operate/Read exemption line.
"""
# slopbane-disable patch-script: strict-subset YAML parser; string replacement is scalar unescaping, not file or CSS patching
import re

GROUPS = ("colors", "typography", "spacing", "rounded")

# Closed vocabulary per group. Derived from the tokens the starter,
# the plan fixtures, and the scaffold actually use, plus a small
# reasoned headroom (semantic status colors, input/chip radius).
# Extending a list is a deliberate schema change, not a per-build
# choice: that is the point of closing it.
VOCABULARY = {
    "colors": {
        "ground", "surface", "card", "ink", "muted", "hairline",
        "accent", "accent-2", "accent-3", "tint", "on-accent", "link",
        "success", "warning", "error", "info",
    },
    "typography": {
        "display", "body", "mono",
        "h1", "h2", "h3", "lead", "base", "num", "quote", "small",
        "caption",
    },
    "spacing": {"unit", "section", "card", "grid-gap", "gutter", "stack"},
    "rounded": {"card", "button", "pill", "input", "chip"},
}

FAMILY_ROLES = {"display", "body", "mono"}
REQUIRED = {
    "colors": {"ground", "ink", "accent"},
    "typography": {"display", "body"},
    "spacing": set(),
    "rounded": set(),
}
FIELDS = {"value", "job", "substitute"}

HEX_VALUE = re.compile(r"^#[0-9a-f]{6}$")
SIZE_VALUE = re.compile(
    r"^(0|\d+(?:\.\d+)?(px|rem|em)|clamp\([^()]+\)|"
    r"\{colors\.[a-z0-9-]+\}|\{typography\.[a-z0-9-]+\}|"
    r"\{spacing\.[a-z0-9-]+\}|\{rounded\.[a-z0-9-]+\})$")
REF = re.compile(r"\{([a-z]+)\.([a-z0-9-]+)\}")
NAME = re.compile(r"^[a-z][a-z0-9-]*$")

TOKENS_EXEMPT = re.compile(
    r"(?im)^\s*[-*]?\s*tokens\s*:\s*(not applicable|n/a|operate|read)\b")
GAPS_EXEMPT = re.compile(
    r"(?im)^\s*[-*]?\s*known gaps\s*:\s*(not applicable|n/a|operate|read)\b")


def split_frontmatter(text):
    """Return (frontmatter_text, body, error).

    Frontmatter exists only when the first line is exactly --- and a
    closing --- line follows. No opening fence means no frontmatter
    (frontmatter_text None, body is the whole text, error None). An
    opening fence without a closing fence is an error.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text, None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "\n".join(lines[1:i]), "\n".join(lines[i + 1:]), None
    return None, text, "frontmatter opens with --- but never closes"


def _scalar(raw, lineno, errors):
    """Parse one strict-subset scalar. Returns the string or None."""
    s = raw.strip()
    if not s:
        errors.append(f"line {lineno}: empty value")
        return None
    if s.startswith('"'):
        if len(s) < 2 or not s.endswith('"') or s.count('"') < 2:
            errors.append(f"line {lineno}: unterminated double-quoted string")
            return None
        inner = s[1:-1]
        if '"' in inner.replace('\\"', ""):
            errors.append(f"line {lineno}: unescaped quote in string")
            return None
        return inner.replace('\\"', '"').replace("\\\\", "\\")
    if s.startswith("'"):
        if len(s) < 2 or not s.endswith("'"):
            errors.append(f"line {lineno}: unterminated single-quoted string")
            return None
        return s[1:-1].replace("''", "'")
    # Plain scalar: the strict subset rejects the shapes YAML would
    # misread. An unquoted hex is a comment in YAML; an unquoted
    # colon-space starts a nested mapping. Both must fail loudly.
    if s.startswith("#"):
        errors.append(
            f"line {lineno}: unquoted value starting with # reads as a "
            "YAML comment; quote hex values")
        return None
    if ": " in s or s.endswith(":"):
        errors.append(
            f"line {lineno}: unquoted colon in plain scalar; "
            "quote the value")
        return None
    if " #" in s:
        errors.append(
            f"line {lineno}: inline comments are outside the token "
            "frontmatter subset; quote the value or drop the comment")
        return None
    if s[0] in "!&*[]{},|>@`%":
        errors.append(
            f"line {lineno}: YAML construct starting with {s[0]!r} is "
            "outside the token frontmatter subset")
        return None
    if s.startswith("- "):
        errors.append(
            f"line {lineno}: lists are outside the token frontmatter subset")
        return None
    return s


def _flow_fields(inner, lineno, errors):
    """Parse the inside of a one-line flow mapping { k: v, k2: v2 }."""
    fields = {}
    parts, buf, quote = [], [], None
    for ch in inner:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            buf.append(ch)
        elif ch == ",":
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    if quote:
        errors.append(f"line {lineno}: unterminated quote in flow mapping")
        return fields
    parts.append("".join(buf))
    for part in parts:
        part = part.strip()
        if not part:
            continue
        m = re.match(r"^([a-z][a-z0-9-]*)\s*:\s*(.+)$", part)
        if not m:
            errors.append(
                f"line {lineno}: expected field: value in flow mapping, "
                f"got {part!r} (quote values that contain commas)")
            continue
        key = m.group(1)
        if key in fields:
            errors.append(f"line {lineno}: duplicate field {key!r}")
            continue
        val = _scalar(m.group(2), lineno, errors)
        if val is not None:
            fields[key] = val
    return fields


def parse_frontmatter(fm_text):
    """Parse token frontmatter text. Returns (tokens, errors).

    tokens is {group: {name: {field: value}}}. On any error the
    caller must treat the frontmatter as invalid; tokens may be
    partial and exists only for diagnostics.
    """
    tokens, errors = {}, []
    group = None
    token = None
    for lineno, raw in enumerate(fm_text.splitlines(), start=2):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if "\t" in raw:
            errors.append(f"line {lineno}: tabs are not allowed, use spaces")
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = raw.strip()
        if indent == 0:
            m = re.match(r"^([a-z][a-z0-9-]*):$", line)
            if not m:
                errors.append(
                    f"line {lineno}: expected a token group at indent 0, "
                    f"got {line!r}")
                group, token = None, None
                continue
            group = m.group(1)
            token = None
            if group in tokens:
                errors.append(f"line {lineno}: duplicate group {group!r}")
            tokens.setdefault(group, {})
        elif indent == 2:
            if group is None:
                errors.append(f"line {lineno}: token outside any group")
                continue
            m = re.match(r"^([a-z][a-z0-9-]*):\s*(.*)$", line)
            if not m:
                errors.append(
                    f"line {lineno}: expected token name at indent 2, "
                    f"got {line!r}")
                token = None
                continue
            name, rest = m.group(1), m.group(2).strip()
            if name in tokens[group]:
                errors.append(
                    f"line {lineno}: duplicate token {group}.{name}")
            token = tokens[group].setdefault(name, {})
            if rest:
                if rest.startswith("{") and rest.endswith("}"):
                    token.update(_flow_fields(rest[1:-1], lineno, errors))
                else:
                    errors.append(
                        f"line {lineno}: token {group}.{name} must be a "
                        "flow mapping { value: ..., job: ... } or a block "
                        "of fields at indent 4")
        elif indent == 4:
            if token is None:
                errors.append(f"line {lineno}: field outside any token")
                continue
            m = re.match(r"^([a-z][a-z0-9-]*)\s*:\s*(.+)$", line)
            if not m:
                errors.append(
                    f"line {lineno}: expected field: value at indent 4, "
                    f"got {line!r}")
                continue
            key = m.group(1)
            if key in token:
                errors.append(f"line {lineno}: duplicate field {key!r}")
                continue
            val = _scalar(m.group(2), lineno, errors)
            if val is not None:
                token[key] = val
        else:
            errors.append(
                f"line {lineno}: indent {indent} is outside the token "
                "frontmatter subset (0, 2, or 4 spaces)")
    return tokens, errors


def validate_tokens(tokens):
    """Schema validation over parsed tokens. Returns error strings."""
    errors = []
    for group in tokens:
        if group not in GROUPS:
            errors.append(
                f"unknown token group {group!r} "
                f"(allowed: {', '.join(GROUPS)})")
    for group in GROUPS:
        if group not in tokens:
            errors.append(f"missing token group {group!r}")
            continue
        names = tokens[group]
        if not names:
            errors.append(f"token group {group!r} is empty")
        for req in sorted(REQUIRED[group]):
            if req not in names:
                errors.append(f"missing required token {group}.{req}")
        for name, fields in names.items():
            where = f"{group}.{name}"
            if name not in VOCABULARY[group]:
                errors.append(
                    f"{where}: name outside the closed {group} "
                    f"vocabulary ({', '.join(sorted(VOCABULARY[group]))})")
                continue
            for field in fields:
                if field not in FIELDS:
                    errors.append(
                        f"{where}: unknown field {field!r} "
                        "(allowed: value, job, substitute)")
            value = fields.get("value", "")
            job = fields.get("job", "")
            if not value:
                errors.append(f"{where}: missing value")
            elif "TODO" in value:
                errors.append(f"{where}: value is still a TODO placeholder")
            if not job or len(job.strip()) < 3:
                errors.append(
                    f"{where}: missing job (the one-phrase reason this "
                    "token exists)")
            elif "TODO" in job:
                errors.append(f"{where}: job is still a TODO placeholder")
            if group == "colors" and value and not REF.fullmatch(value):
                if not HEX_VALUE.match(value):
                    errors.append(
                        f"{where}: color value {value!r} is not lowercase "
                        "#rrggbb hex")
            if group in ("spacing", "rounded") and value:
                if not SIZE_VALUE.match(value):
                    errors.append(
                        f"{where}: value {value!r} needs a unit "
                        "(px, rem, em, 0, or clamp(...))")
            if group == "typography":
                if name in FAMILY_ROLES:
                    sub = fields.get("substitute", "")
                    if not sub:
                        errors.append(
                            f"{where}: missing substitute (the fallback "
                            "family when the named font is unavailable)")
                    elif "TODO" in sub:
                        errors.append(
                            f"{where}: substitute is still a TODO placeholder")
                    elif sub == value and not re.search(
                            r"\b(system|open)\b", job, re.I):
                        errors.append(
                            f"{where}: substitute equals value; say in the "
                            "job that this is a system or open font, or "
                            "name a real fallback")
                else:
                    if "substitute" in fields:
                        errors.append(
                            f"{where}: substitute belongs on family roles "
                            "(display, body, mono), not size roles")
                    if value and not SIZE_VALUE.match(value):
                        errors.append(
                            f"{where}: size value {value!r} needs a unit "
                            "(px, rem, em, or clamp(...))")
    return errors


def check_refs(text, tokens):
    """Every {group.name} reference must resolve to a defined token."""
    errors = []
    for group, name in REF.findall(text):
        if group not in GROUPS:
            errors.append(
                f"reference {{{group}.{name}}}: unknown token group")
        elif name not in tokens.get(group, {}):
            errors.append(
                f"reference {{{group}.{name}}} does not resolve to a "
                "defined token")
    return errors


def frontmatter_errors(text):
    """Full frontmatter verdict for design_gate.

    Returns (ok, detail). The Operate/Read exemption line excuses a
    missing frontmatter; a present frontmatter is always validated.
    """
    fm_text, _body, err = split_frontmatter(text)
    if err:
        return False, err
    if fm_text is None:
        if TOKENS_EXEMPT.search(text):
            return True, "exempt (Operate/Read surface)"
        return False, ("no token frontmatter; add the --- token block "
                       "or record the Operate/Read exemption line")
    tokens, errors = parse_frontmatter(fm_text)
    if not errors:
        errors = validate_tokens(tokens)
    if errors:
        return False, "; ".join(errors[:4])
    count = sum(len(v) for v in tokens.values())
    return True, f"{count} tokens, closed vocabulary, job per token"


def refs_errors(text):
    """Reference verdict for design_gate. Returns (ok, detail)."""
    if not REF.search(text):
        return True, "no token references to resolve"
    fm_text, _body, err = split_frontmatter(text)
    if err or fm_text is None:
        return False, "token references present but no token frontmatter"
    tokens, errors = parse_frontmatter(fm_text)
    if errors:
        return False, "token frontmatter does not parse"
    bad = check_refs(text, tokens)
    if bad:
        return False, "; ".join(sorted(set(bad))[:4])
    return True, f"{len(REF.findall(text))} references resolve"


def known_gaps_errors(text):
    """Known Gaps verdict for design_gate. Returns (ok, detail).

    A Persuade DESIGN.md records at least one specific gap, or none
    with an explicit reason. The Operate/Read exemption line excuses
    the section entirely, same pattern as the composition record.
    """
    if GAPS_EXEMPT.search(text):
        return True, "exempt (Operate/Read surface)"
    m = re.search(r"^##[^\n]*known gaps[^\n]*$(.*?)(?=^##|\Z)",
                  text, re.I | re.M | re.S)
    if not m:
        return False, ("no Known gaps section; record what the build "
                       "does not cover, or none with a reason")
    body = m.group(1)
    bullets = [ln.strip() for ln in body.splitlines()
               if re.match(r"\s*[-*]\s+\S", ln)]
    for bullet in bullets:
        item = re.sub(r"^[-*]\s+", "", bullet)
        if re.match(r"(?i)none\b", item):
            reason = re.sub(r"(?i)^none\s*[:\-]?\s*", "", item)
            if len(reason) >= 20 and "TODO" not in reason:
                return True, "none, with a recorded reason"
            return False, ("Known gaps says none without a reason; "
                           "record why nothing is uncovered")
        if len(item) >= 20 and "TODO" not in item:
            return True, f"{len(bullets)} gap(s) recorded"
    return False, ("Known gaps section holds no specific gap; name one "
                   "uncovered state, surface, or limit")


def css_var_name(group, name):
    """Stable CSS custom property name for a frontmatter token."""
    if group == "colors":
        return f"--{name}"
    if group == "typography":
        if name in FAMILY_ROLES:
            return f"--font-{name}"
        if name == "base":
            return "--size-base"
        return f"--type-{name}"
    if group == "spacing":
        if name == "grid-gap":
            return "--gap-grid"
        if name == "gutter":
            return "--gutter"
        return f"--space-{name}"
    if group == "rounded":
        if name == "button":
            return "--radius-btn"
        return f"--radius-{name}"
    return f"--{name}"


def parse_legacy_table(text):
    """Legacy markdown tokens table -> {css-var-name: value}.

    Kept for the measurement tools so projects written before the
    frontmatter stay measured. The gate does not accept the table
    as a substitute for frontmatter on Persuade surfaces.
    """
    out = {}
    in_tokens = False
    for line in text.splitlines():
        if re.match(r"^##\s+Tokens\b", line, re.I):
            in_tokens = True
            continue
        if in_tokens and re.match(r"^##\s+", line):
            break
        if not in_tokens or not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or cells[0].lower() in ("token", "role", "---"):
            continue
        name = cells[0].strip("`")
        if not name.startswith("--"):
            name = "--" + name.lower().replace(" ", "-")
        if cells[1]:
            out[name] = cells[1].strip("`")
    return out


def read_tokens(text):
    """Read tokens for measurement tools. Frontmatter first.

    Returns a dict: source ("frontmatter", "legacy", or None),
    tokens {group: {name: fields}} when frontmatter parsed, flat
    {css-var-name: value}, colors {name: hex}, fonts {family lower}.
    """
    fm_text, _body, err = split_frontmatter(text)
    if fm_text is not None and not err:
        tokens, errors = parse_frontmatter(fm_text)
        if not errors:
            flat, colors, fonts = {}, {}, set()
            for group, names in tokens.items():
                for name, fields in names.items():
                    value = fields.get("value", "")
                    if not value:
                        continue
                    flat[css_var_name(group, name)] = value
                    if group == "colors" and HEX_VALUE.match(value):
                        colors[name] = value
                    if group == "typography" and name in FAMILY_ROLES:
                        fonts.add(value.lower())
                        sub = fields.get("substitute", "")
                        if sub:
                            fonts.add(sub.lower())
            return {"source": "frontmatter", "tokens": tokens,
                    "flat": flat, "colors": colors, "fonts": fonts}
    flat = parse_legacy_table(text)
    if flat:
        colors, fonts = {}, set()
        for var, value in flat.items():
            m = re.search(r"#([0-9a-fA-F]{3,8})\b", value)
            if m:
                h = m.group(1).lower()
                if len(h) == 3:
                    h = "".join(c * 2 for c in h)
                colors[var.lstrip("-")] = "#" + h[:6]
            if "font" in var:
                fam = re.sub(r"\d{3}\b", "", value).strip().strip("'\"")
                if fam:
                    fonts.add(fam.split(",")[0].strip().lower())
        return {"source": "legacy", "tokens": {}, "flat": flat,
                "colors": colors, "fonts": fonts}
    return {"source": None, "tokens": {}, "flat": {}, "colors": {},
            "fonts": set()}
