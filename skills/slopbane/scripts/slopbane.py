#!/usr/bin/env python3
# slopbane-disable mock-in-prod: this file defines the detection patterns, it ships no mock data
# slopbane-disable lorem: the lorem rule's own pattern and message live in this file
# slopbane-disable placeholder-identity: the rule's own pattern names the placeholders it hunts
# slopbane-disable emoji-comment: the rule's own pattern contains the emoji range it hunts
# slopbane-disable secret-in-client: the rule pattern itself contains the key shapes it hunts
# slopbane-disable numbered-name: the rule pattern itself contains the numbered names it hunts
# slopbane-disable slop-word: the 45-form catalog below names the words it hunts
# slopbane-disable stock-phrase: the pattern below names the phrases it hunts
# slopbane-disable copy-residue: the pattern below names the residue it hunts
# slopbane-disable buzzword: the 63-form catalog below reuses 18 buzzword forms (brand + literal cases)
# slopbane-disable trusted-by: the stock-phrase pattern below contains "trusted by"
# slopbane-disable ai-opener: the stock-phrase pattern below contains "to the next level"
# slopbane-disable aphoristic-cadence: the stock-phrase pattern below contains "not just"
# slopbane-disable binary-contrast: the stock-phrase pattern below contains "not only ... but also"
"""slopbane.py - deterministic anti-slop scanner (stdlib only, no network).

Scans UI, code and copy for AI-template tells. It flags patterns, it does
not judge purpose: a finding means "justify this or change it", the same
contract as the skill that ships this script.

Usage:
  python3 slopbane.py <file-or-dir> [...]     scan, human report
  python3 slopbane.py --json <path>           machine readable
  python3 slopbane.py --list-rules            print the rule catalog
  python3 slopbane.py --score-only <path>     print only the score
  python3 slopbane.py --baseline base.json <path>
      First run writes the baseline and exits 0. Later runs report and
      gate only on findings that are new against the baseline, so a
      redesign slice is not blocked by pre-existing findings elsewhere.
  python3 slopbane.py --fail-over 40 <path>
      Exit 2 when the score exceeds the threshold, even with no
      hard or purpose findings. For CI gates on legacy projects.

Exit codes: 0 = no blocking findings, 2 = blocking findings, 1 = scan error.
Suppress one rule in a file with a comment: slopbane-disable <rule-id>: <reason> (legacy slop-disable and untemplated-disable still work)

Layers: every finding belongs to one of two layers, derived from its
severity - the layer never changes a score or a gate bar, it only says
what kind of evidence the finding is:
  delivery  hard + purpose: evidence the page was AI-delivered (a stock
            template, a generated cluster, a placeholder, a fake state).
            These block the gate; fix or justify each one.
  style     quality + advisory: reads as generated / needs a reason
            (sprawl, stock pairing, a single familiar palette leg).
            Advisory by itself; fix in the zero loop, justify, or leave.
The human report groups delivery first, then style; --json findings
carry a "layer" field and --list-rules shows a layer column.
"""

import bisect
import json
import os
import re
import sys
from collections import Counter

UI_EXT = {".html", ".htm", ".css", ".jsx", ".tsx", ".js", ".ts", ".vue", ".svelte"}
CODE_EXT = UI_EXT | {".py", ".go", ".rs", ".php", ".rb", ".java", ".kt", ".swift"}
COPY_EXT = {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".md"}
SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", "__pycache__", "vendor"}

# Each rule: id, category, severity, scope set, regex (or None for file-level), message
RULES = [
    # UI surface
    ("ai-gradient", "ui", "purpose", UI_EXT,
     r"(linear|radial|conic)-gradient\([^)]*(purple|violet|fuchsia|#8b5cf6|#a855f7|#6366f1|#3b82f6)[^)]*(blue|cyan|pink|#3b82f6|#06b6d4|#ec4899)",
     "blue-purple family gradient as primary treatment"),
    ("gradient-text", "ui", "purpose", UI_EXT,
     r"background-clip\s*:\s*text|bg-clip-text",
     "gradient text, emphasis should come from weight or size"),
    ("glass-overuse", "ui", "purpose", UI_EXT, None,
     "backdrop blur on more than 2 surfaces"),
    ("glow-shadow", "ui", "purpose", UI_EXT,
     r"box-shadow\s*:[^;]*(0\s+0\s+\d+px|glow)|shadow-\[0_0_",
     "zero-offset glow shadow"),
    ("pill-everything", "ui", "quality", UI_EXT, None,
     "pill radius (9999px / rounded-full) on many unrelated elements"),
    ("centered-hero", "ui", "quality", UI_EXT,
     r"(<h1[^>]*text-align\s*:\s*center|h1\s*\{[^}]*text-align\s*:\s*center|\.hero[^{]*\{[^}]*text-align\s*:\s*center)",
     "centered hero stack (badge, headline, sub, CTAs) - the stock landing template"),
    ("no-imagery", "ui", "advisory", UI_EXT, None,
     "headline and CTAs but zero imagery (no img, svg, video, or background image)"),
    ("stock-section-order", "ui", "advisory", UI_EXT, None,
     "sections in stock template order (features, testimonials, pricing, FAQ)"),
    ("radius-sprawl", "ui", "quality", UI_EXT, None,
     "many distinct border-radius values, no radius scale"),
    ("shadow-sprawl", "ui", "quality", UI_EXT, None,
     "many distinct box-shadow values, no elevation scale"),
    ("font-size-sprawl", "ui", "quality", UI_EXT, None,
     "many distinct font-size values, no type scale"),
    ("side-tab", "ui", "purpose", UI_EXT,
     r"border-(left|right)\s*:\s*[2-9]px|border-l-[248]",
     "colored side stripe on a card or row"),
    ("eyebrow-chip", "ui", "purpose", UI_EXT, None,
     "pill or kicker parked above the headline"),
    ("numbered-sections", "ui", "advisory", COPY_EXT,
     r">\s*0[123]\s*/\s*[^0-9<]|>\s*0[123]\s*</",
     "decorative 01 / 02 / 03 section numbers"),
    ("hero-metric", "ui", "advisory", COPY_EXT,
     r"(10K\+|99\.9%|500M\+|120\+|\d+K\+\s*(users|customers))",
     "hero metric or stat without a source in the file"),
    ("identical-cards", "ui", "purpose", UI_EXT, None,
     "same card class repeated 4+ times with icon, heading, text shape"),
    ("nested-cards", "ui", "purpose", UI_EXT, None,
     "card inside a card (same container class nested)"),
    ("sparkle-icon", "ui", "purpose", UI_EXT,
     r"(Sparkles|Wand2|Magic|Bot|Cpu|Zap|Star|Diamond|Rocket|Orb)\b.{0,30}(icon|Icon|size)|<(Sparkles|Wand2|Bot|Zap|Rocket)\b",
     "generic AI glyph used as a feature icon"),
    ("emoji-icon", "ui", "purpose", UI_EXT,
     r"[\U0001F300-\U0001FAFF✨🚀⚡🔒✅]",
     "emoji standing in for an icon or decoration"),
    ("bounce-easing", "ui", "advisory", UI_EXT,
     r"cubic-bezier\([^)]*1\.[5-9]|\bbounce\b|\belastic\b|animate-bounce",
     "bounce or overshoot easing"),
    ("fade-up-everywhere", "ui", "advisory", UI_EXT, None,
     "same fade-up entrance repeated on many blocks"),
    ("marquee", "ui", "advisory", UI_EXT,
     r"marquee|animate-\[marquee",
     "infinite marquee strip"),
    ("pulsing-dot", "ui", "advisory", UI_EXT,
     r"animate-ping|pulsing-dot",
     "pulsing status dot decoration"),
    ("mono-costume", "ui", "advisory", UI_EXT,
     r"font-mono[^>]{0,80}(heading|title|h1|h2)|<h[12][^>]*font-mono",
     "monospace used as a technical costume on headings"),
    ("overused-font", "ui", "advisory", UI_EXT,
     r"font-family\s*:[^;]*(Inter|Geist|Space Grotesk)\b(?!.*(fallback|brand))",
     "default AI font stack with no brand reason in file"),
    ("tiny-text", "ui", "quality", UI_EXT,
     r"font-size\s*:\s*(1[01]|[0-9])px|text-\[(1[01]|[0-9])px\]",
     "text under 12px"),
    ("wide-tracking-caps", "ui", "advisory", UI_EXT,
     r"letter-spacing\s*:\s*0\.[2-9]em|tracking-\[0\.[2-9]em\]",
     "extreme letter spacing on labels"),
    ("grid-background", "ui", "advisory", UI_EXT,
     r"background-image\s*:[^;]*(linear-gradient\([^)]*1px[^)]*\)\s*,?\s*){2}|bg-grid|dot-grid",
     "grid or dot pattern background"),
    ("dead-control", "ui", "hard", UI_EXT,
     r'href\s*=\s*["\']#["\']|href\s*=\s*["\']javascript:void|onClick\s*=\s*\{\s*\(\s*\)\s*=>\s*\{\s*\}\s*\}|onclick\s*=\s*["\']\s*["\']',
     "link or button that does nothing"),
    ("clickable-div", "ui", "hard", UI_EXT,
     r"<(div|span)[^>]*onClick",
     "clickable div or span instead of a button or link"),
    ("img-no-alt", "a11y", "hard", UI_EXT, None,
     "image without alt"),
    ("img-no-size", "ui", "quality", UI_EXT, None,
     "image without width, height or aspect ratio"),
    ("outline-none", "a11y", "hard", UI_EXT,
     r"outline\s*:\s*(none|0)\b(?!.*focus)",
     "focus outline removed"),
    ("gray-on-color", "a11y", "advisory", UI_EXT,
     r"text-(gray|slate|zinc)-[34]00[^>]{0,120}bg-(blue|purple|indigo|violet|pink|red|green)",
     "gray text on a colored surface"),
    ("tailwind-defaults", "ui", "purpose", UI_EXT, None,
     "default Tailwind palette utilities dominate, no brand palette"),
    ("shadcn-defaults", "ui", "advisory", UI_EXT,
     r"--(background|foreground|card|popover|primary|secondary|muted|accent|destructive|border|input|ring)\s*:\s*[\d.]+ [\d.]+%|bg-background|text-foreground|border-border|bg-card|text-muted-foreground",
     "stock shadcn design tokens shipped unchanged"),
    ("lucide-stock", "ui", "advisory", UI_EXT, None,
     "stock lucide icon set used as the visual identity"),
    ("gradient-border", "ui", "advisory", UI_EXT,
     r"p-\[1px\][^\"']*bg-gradient|bg-gradient[^\"']*p-\[1px\]",
     "gradient border trick on cards or buttons"),
    ("stock-photo", "ui", "purpose", UI_EXT,
     r"images\.unsplash\.com|picsum\.photos|placehold\.co|via\.placeholder|source\.unsplash",
     "stock photo service URL shipped as product imagery"),
    ("centered-hero", "ui", "advisory", UI_EXT, None,
     "centered hero with centered buttons, the default generated hero"),
    ("stock-font-pair", "ui", "advisory", UI_EXT, None,
     "stock AI font pairing shipped as the type system"),
    ("familiar-palette", "ui", "advisory", UI_EXT, None,
     "familiar stock palette combo (paper/ink/red or SaaS purple-blue gradient)"),
    ("dark-instrument", "ui", "purpose", UI_EXT, None,
     "stock dark dev-tool look: dark ground + mono everywhere + hairline panels + letterspaced caps + single amber accent"),
    # Copy
    ("em-dash", "copy", "advisory", COPY_EXT,
     "—",
     "em dash in copy"),
    ("buzzword", "copy", "purpose", COPY_EXT,
     r"\b(AI[- ]Powered|Next[- ]Gen(eration)?|Revolutionary|Seamless(ly)?|Cutting[- ]Edge|Game[- ]Changer|Supercharge|Unlock|Elevate|Empower|Effortless|Ultimate|Powerful|Intelligent|Delve|Leverage|Robust|Streamline)\b",
     "marketing buzzword with no specific claim"),
    ("slop-word", "copy", "purpose", COPY_EXT, None,
     "model-written slop word with no specific claim (45 forms not covered by buzzword)"),
    ("stock-phrase", "copy", "purpose", COPY_EXT,
     r"in today'?s (digital|modern|ever-changing|busy)|unlock the potential|harness the power|the future of [a-z]+ is (here|now)|join (thousands|millions|hundreds) of|trusted by (teams|businesses|companies|brands|people) (worldwide|everywhere|around the world)|ready to (transform|take your|elevate|level up)|ever-evolving|one-stop shop|take (it|your [a-z]+|things) to the next level|\b(it'?s|this is|we'?re|we are) not just (a|an|another)\b|\bnot only\b[^.!?]{1,60}\bbut also\b|let'?s dive in|\bit'?s (important|worth) (to note|noting)\b|\b(in|with) just a few clicks\b|\bwe'?ve got you covered\b|\bthe possibilities are endless\b|\bat your fingertips\b|\b[a-z]+ made (simple|easy)\b",
     "stock phrase that fits any business, say what this business does instead"),
    ("copy-residue", "copy", "hard", COPY_EXT,
     r"\bcertainly!|\bi hope this helps\b|\bas an ai\b|\[insert\b|\[NEED\b[^\]]*\]?|\{\{\s*[\w.]+\s*\}\}|\bgreat question!",
     "chatbot residue, a template token or a [NEED] left on the page"),
    ("copy-brand-word", "copy", "advisory", COPY_EXT, None,
     "the brand name holds a listed slop word, read as the name not the copy"),
    ("generic-cta", "copy", "purpose", COPY_EXT,
     r">\s*(Get Started|Learn More|Try Now|Explore|Discover|Click Here|Submit)\s*<",
     "generic call to action"),
    ("why-us-heading", "copy", "advisory", COPY_EXT,
     r">\s*(Kenapa (kami|memilih|pilih)|Why (choose us|us))\b",
     "generic why-us heading, name the brand or the specific reason instead"),
    ("fake-strikethrough", "copy", "quality", COPY_EXT,
     r"(<s>|<del>)[^<]{0,40}(Rp|\$|€)|harga-coret|was-price|old-price",
     "strikethrough was-price, discounts must be computed not faked"),
    ("generic-section-heading", "copy", "advisory", COPY_EXT,
     r"<h[23][^>]*>\s*(Our Features|What Our (Clients|Customers) Say|Frequently Asked Questions|Fitur Kami|Pertanyaan yang Sering Diajukan|Layanan Kami)\b",
     "stock section heading verbatim, name the section after its actual content"),
    ("fake-proof", "copy", "hard", COPY_EXT, None,
     "compliance or performance claim, verify evidence"),
    ("lorem", "copy", "hard", COPY_EXT | CODE_EXT,
     r"lorem ipsum|dolor sit amet",
     "lorem ipsum placeholder shipped as content"),
    ("aphoristic-cadence", "copy", "advisory", COPY_EXT,
     r"\b(Not just|More than just|It'?s not about|This is where|Welcome to the future)\b",
     "aphoristic AI sentence cadence"),
    ("ai-opener", "copy", "advisory", COPY_EXT,
     r"(In today's fast-paced|Whether you're|Say goodbye to|Unlock the power|Look no further|Welcome to the future of|Everything you need to|Designed with you in mind|Built for (modern )?teams|to the next level)",
     "AI sentence opener, interchangeable with any product"),
    ("triad-copy", "copy", "advisory", COPY_EXT, None,
     "adjective triads repeated, the generated cadence"),
    # Code shape
    ("banner-comment", "code", "purpose", CODE_EXT,
     r"(//|#|/\*)\s*(={3,}|-{3,}|#{3,}|/\*{3,})",
     "decorative banner comment"),
    ("step-narration", "code", "advisory", CODE_EXT,
     r"(//|#)\s*(Step \d+|First,|Next,|Finally,|Then,)",
     "step by step workflow narration in comments"),
    ("empty-label-comment", "code", "advisory", CODE_EXT,
     r"(//|#)\s*(Main logic|Core logic|Business logic|Helper function|Entry point|Error handling)\s*$",
     "empty label comment"),
    ("vague-todo", "code", "advisory", CODE_EXT,
     r"(TODO|FIXME)\s*:?\s*(improve|fix|optimize|refactor|later|more)?\s*$",
     "vague TODO with no task"),
    ("console-log", "code", "quality", CODE_EXT,
     r"console\.(log|debug)\(|print\(.*(debug|test|here)",
     "debug output left in code"),
    ("empty-catch", "code", "hard", CODE_EXT,
     r"catch\s*(\(\s*\)|\(\s*[^)_\s][^)]*\))?\s*\{\s*\}|except[^:]*:\s*(pass|\.\.\.)\s*$",
     "empty catch or except that swallows errors"),
    ("any-type", "code", "quality", {".ts", ".tsx"},
     r":\s*any\b|as any\b",
     "any type escape hatch"),
    ("generic-name", "code", "advisory", CODE_EXT, None,
     "generic identifiers (data, item, temp, helper, utils, manager) dominate"),
    ("mock-in-prod", "code", "purpose", CODE_EXT,
     r"\b(mockData|fakeData|dummyData|sampleData|placeholderData|hardcoded)\b",
     "mock or placeholder data wired as if real"),
    ("patch-script", "code", "quality", {".py", ".js", ".ts"},
     r"\.replace\(\s*['\"][^'\"]*['\"]\s*,\s*['\"]|str\.replace\(",
     "possible file or CSS patching by string replacement, verify intent"),
    ("duplicate-block", "code", "quality", CODE_EXT, None,
     "same 6-line block repeated, copy paste instead of reuse"),
    ("long-file", "code", "advisory", CODE_EXT, None,
     "file over 600 lines, check for a template monolith"),
    ("comment-density", "code", "advisory", CODE_EXT, None,
     "comment on nearly every line, narration instead of notes"),
    ("index-key", "code", "quality", {".jsx", ".tsx", ".js", ".ts", ".vue", ".svelte"},
     r"key=\{\s*(index|i|idx)\s*\}",
     "array index used as list key"),
    ("useeffect-fetch", "code", "advisory", {".jsx", ".tsx", ".js", ".ts"}, None,
     "fetch inside useEffect with no abort or cleanup"),
    ("div-soup", "code", "advisory", UI_EXT, None,
     "div soup, layout built from divs instead of semantic elements"),
    ("inline-style", "code", "advisory", {".jsx", ".tsx", ".js", ".ts", ".vue", ".svelte"}, None,
     "inline style objects sprawl, no design system"),
    ("gradient-blob", "ui", "purpose", UI_EXT,
     r"(blur-(2xl|3xl)|filter:\s*blur\()[^>]{0,100}(rounded-full|bg-(purple|blue|pink|violet|fuchsia|indigo))|(rounded-full|bg-(purple|blue|pink|violet|fuchsia|indigo))[^>]{0,100}(blur-(2xl|3xl)|filter:\s*blur\()|filter\s*:\s*blur\((4[0-9]|[5-9][0-9]|[0-9]{3,})px\)",
     "blurred gradient blob behind the hero, decoration instead of content"),
    ("tilted-mockup", "ui", "advisory", UI_EXT,
     r"perspective\s*:|rotate[XY]\s*\(|rotate-\[|skew-[xy]-|transform-style",
     "perspective-tilted product mockup, nobody screenshotted real software that way"),
    ("trusted-by", "copy", "advisory", COPY_EXT,
     r"trusted by|as seen (on|in)|featured in|powered by \d",
     "borrowed-credibility strip, name real customers with permission or cut it"),
    ("count-up-stats", "ui", "advisory", UI_EXT,
     r"\bcount-?up\b|CountUp|data-count|data-target\s*=\s*[\"']?\d|counter[-_]?(animate|animation)",
     "animated count-up stat, motion dressing up an unsourced number"),
    ("placeholder-avatar", "ui", "advisory", UI_EXT,
     r"ui-avatars\.com|pravatar|dicebear|robohash|i\.pravatar",
     "generated placeholder avatar shipped as a real person"),
    ("ai-comment", "code", "advisory", CODE_EXT,
     r"(//|#|/\*)\s*(This (function|component|method|class|hook|file)|The (function|component) (handles|renders|returns|creates|is responsible)|Helper (function|method) to|Here we|First, we|Finally,|Note: this|Ensure that|This will|This allows|This ensures|Initialize the|Set up the|Define the|Create the|Fetch the|Handle the)",
     "AI narration comment explaining what the code already says, delete it or state the why"),
    ("commented-code", "code", "advisory", CODE_EXT,
     r"^\s*(//|#)\s*(const|let|var|function|return|import|export|if\s*\(|for\s*\(|while\s*\(|class\s+\w+|def\s+\w+)",
     "commented-out code left in the file, version control remembers it"),
    ("emoji-comment", "code", "advisory", CODE_EXT,
     r"(//|#|/\*).{0,40}[🌀-🫿☀-➿]",
     "emoji in a code comment, decoration where a reason belongs"),
    ("placeholder-identity", "copy", "purpose", COPY_EXT | CODE_EXT,
     r"John Doe|Jane Doe|example\.(com|org)|user@example|test@test|Acme (Corp|Inc)|Company Name|your_api_key|your-api-key|YOUR_API_KEY|api_key_here",
     "placeholder identity shipped as a real person or company"),
    ("stock-icon-lib", "ui", "advisory", UI_EXT,
     r"heroicons|@heroicons|material-icons|MaterialIcons|font-?awesome|@fortawesome|react-icons/(fa|md|hi|io)|feather-icons|@mui/icons-material",
     "stock icon library as the visual identity, draw one family for this product"),
    ("scaffold-title", "ui", "hard", UI_EXT,
     r"<title>\s*(Vite \+ React|Create Next App|My App|React App|Vite App|Document|Untitled)\s*</title>|Web site created using create-react-app|Generated by create next app",
     "scaffold default title or meta shipped unchanged, the first thing a source view shows"),
    ("scaffold-favicon", "ui", "advisory", UI_EXT,
     r"rel=\"icon\"[^>]*href=\"[^\"]*(vite|react|next)\.svg\"|href=\"[^\"]*(vite|react|next)\.svg\"[^>]*rel=\"icon\"",
     "framework default favicon, ship the product's own mark"),
    ("missing-og-image", "ui", "advisory", UI_EXT, None,
     "no og:image, link previews render as a blank card"),
    ("secret-in-client", "code", "hard", CODE_EXT,
     r"sk_live_[A-Za-z0-9]|service_role|sk-[A-Za-z0-9]{24,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}",
     "live secret key in client code, rotate it and move it server-side"),
    ("empty-test", "code", "advisory", CODE_EXT,
     r"expect\(\s*true\s*\)\s*\.\s*toBe\(\s*true\s*\)|expect\(\s*1\s*\)\s*\.\s*toBe\(\s*1\s*\)|assertTrue\(\s*true\s*\)|assert\s+True\s*$",
     "test that asserts nothing, coverage costume"),
    ("numbered-name", "code", "advisory", CODE_EXT,
     r"\b(data|result|results|item|items|value|temp|handler|handleClick|newFunction|myFunction)\d+\b|result_final|final_result|data_final",
     "numbered generic name, the name carries no intent"),
    ("serif-accent-word", "ui", "advisory", UI_EXT,
     r"italic[^\"]{0,40}font-serif|font-serif[^\"]{0,40}italic|Instrument Serif[^<]{0,80}italic",
     "one italic serif accent word in a sans page, the current generated hero move"),
    ("gradient-avatar", "ui", "advisory", UI_EXT,
     r"(avatar|initials)[^>]{0,100}bg-gradient|bg-gradient[^>]{0,100}(avatar|initials)",
     "gradient-letter testimonial avatar, invented people with generated faces"),
    ("throat-clearing", "copy", "purpose", COPY_EXT,
     r"Here'?s (the thing|what|this|that|why|the problem)|The (uncomfortable )?truth is|Let me be clear|It turns out|Let that sink in|Full stop\.|Make no mistake|Can we talk about",
     "throat-clearing opener announcing the point instead of making it, cut to the point"),
    ("binary-contrast", "copy", "advisory", COPY_EXT,
     r"isn'?t (just )?(the problem|about|a|an|the) [^.,;]{1,40}[.,] (It'?s|But) |not (just )?[A-Za-z][^.,;]{1,40},? but (also )?(just )?(a|an|the|it'?s|its|this|that|these|those|your|our|my|his|her|their|one|some|any|no|each|every|all|both|either|neither|more|most|less|few|many|much) [A-Za-z]|not (just )?[A-Za-z][^.,;]{1,40},? but also [A-Za-z]|not only [A-Za-z][^.,;]{1,40},? but (also )?[A-Za-z]|It'?s not [^.,;]{1,40}\. It'?s ",
     "binary contrast formula (not X, it's Y), state Y directly"),
    ("neon-color", "ui", "purpose", UI_EXT,
     r"#(00ff41|39ff14|00ff00|7fff00|00ffff|ff00ff|ff10f0|ffff00|ff073a|ccff00|00e5ff|ffea00|76ff03|18ffff|ff4081|e040fb|7c4dff|64ffda|22d3ee|a3e635|4ade80|34d399|e879f9|f472b6|c084fc|a78bfa|facc15)\b",
     "neon color, the fastest visual tell of generated UI; saturation is not identity"),
    ("emoji-bullet", "copy", "advisory", COPY_EXT,
     r"(^|\n|<li[^>]*>)\s*(✅|🚀|💡|🔥|⭐|👉|📌|🎯|💪|✨|🔹|✔️|➡️)",
     "emoji used as a list bullet, decoration where structure belongs"),
    ("arrow-link", "copy", "advisory", COPY_EXT,
     r">[^<]{2,40}\s*(→|➜|⟶)\s*</a>",
     "arrow parked after link text, the generated link costume; the words should carry it"),
    ("buzzword-comment", "code", "advisory", CODE_EXT,
     r"(//|#|/\*|\"\"\")[^\n]{0,80}\b(leverage|robust|seamless(ly)?|utilize|delve|streamline|cutting-edge|state-of-the-art)\b",
     "buzzword in a comment or docstring, marketing voice where a plain reason belongs"),
    ("print-banner", "code", "advisory", CODE_EXT,
     r"(print|console\.log)\(\s*[\"'](=|-|\*|#)[\"']\s*\*|(print|console\.log)\(\s*[\"'](={10,}|-{10,}|\*{10,})[\"']",
     "decorative console banner, generated CLI ceremony; print the fact or nothing"),
    ("stub-implementation", "code", "quality", CODE_EXT,
     r"(pass|raise NotImplementedError)\s*#\s*(TODO|implement|stub)|//\s*TODO:?\s*implement\b",
     "stub shipped as finished, label it a stub in the report or implement it"),
    ("no-hover-feedback", "ui", "quality", UI_EXT, None,
     "interactive elements styled with no hover or focus feedback anywhere, controls that do not respond read as rigid"),
    ("no-motion", "ui", "advisory", UI_EXT, None,
     "interactive page with zero transition or animation, state changes snap and the page feels static"),
    ("transition-all", "ui", "quality", UI_EXT,
     r"transition\s*:\s*all\b|transition-all\b",
     "transition: all, name the properties that actually change"),
    ("no-zoom", "a11y", "hard", UI_EXT,
     r"user-scalable\s*=\s*(no|0)\b|maximum-scale\s*=\s*1(\.0)?\b",
     "viewport blocks pinch zoom, low-vision users are locked out"),
    ("question-headline", "copy", "advisory", COPY_EXT,
     r"<h[12][^>]*>[^<]{8,}\?\s*</h[12]>",
     "headline phrased as a question, state what the visitor gets"),
    ("double-hyphen", "copy", "advisory", COPY_EXT,
     r"[A-Za-z] -- [A-Za-z]",
     "double hyphen standing in for a dash, set real punctuation"),
    ("dark-inversion", "ui", "purpose", UI_EXT,
     r"invert\(\s*(1|100%)\s*\)",
     "dark mode by color inversion, design the dark palette instead"),
    ("cursor-none", "ui", "advisory", UI_EXT,
     r"cursor\s*:\s*none\b|cursor-none\b",
     "native cursor hidden, custom cursors fight the platform"),
    ("infinite-animation", "ui", "advisory", UI_EXT,
     r"animation\s*:[^;{}]*\binfinite\b|animation-iteration-count\s*:\s*infinite",
     "animation loops forever, motion that never ends becomes noise"),
    ("slow-transition", "ui", "advisory", UI_EXT,
     r"transition\s*:[^;{}]*[\s:,]([6-9]\d{2}ms|\d{4,}ms|0\.[6-9]\d*s|[1-9]\d*(\.\d+)?s)\b|transition-duration\s*:\s*([6-9]\d{2}ms|\d{4,}ms|0\.[6-9]\d*s|[1-9]\d*(\.\d+)?s)\b",
     "UI transition slower than 500ms, interface motion should feel instant"),
    ("typewriter", "ui", "advisory", UI_EXT,
     r"typewriter|type-writer|typing-effect|text-typing",
     "typewriter headline effect, the headline should just be readable"),
    ("most-popular", "copy", "advisory", COPY_EXT,
     r">\s*(Most Popular|Paling Populer|Terpopuler|Best Value|Paling Laris)\s*<",
     "most-popular pricing ribbon by reflex, price structure should fit the offer"),
    ("welcome-hero", "copy", "advisory", COPY_EXT,
     r"<h1[^>]*>\s*Welcome to\b",
     "welcome-to hero, show the product instead of greeting the visitor"),
    ("all-in-one", "copy", "purpose", COPY_EXT,
     r"\ball[- ]in[- ]one\b",
     "all-in-one claim, name the job and the person instead"),
    ("bento-grid", "ui", "advisory", UI_EXT,
     r"class(Name)?\s*=\s*[\"'][^\"']*\bbento\b",
     "bento mosaic as the default section layout"),
    ("how-it-works", "copy", "advisory", COPY_EXT,
     r"<h[23][^>]*>\s*(how it works|cara kerja(nya)?)\s*</h[23]>",
     "how-it-works section by template, name the section after the actual steps"),
    ("generic-illustration", "ui", "purpose", UI_EXT,
     r"undraw|storyset|humaaans|open-peeps|blush\.design",
     "stock illustration library, imagery must connect to this product"),
    ("imagine-opener", "copy", "advisory", COPY_EXT,
     r"\bImagine (if|a world|yourself|this)\b",
     "imagine-if opener, describe the real thing instead"),
    ("z-index-chaos", "code", "advisory", UI_EXT,
     r"z-index\s*:\s*(9999|99999|999999|2147483647)\b|z-\[9999\]",
     "magic z-index, stacking belongs to a named layer scale"),
    ("aria-button-div", "a11y", "quality", UI_EXT,
     r"<(div|span)[^>]*role\s*=\s*[\"']button[\"']",
     "ARIA role pasted on a div instead of a real button element"),
    ("input-zoom-text", "ui", "quality", UI_EXT,
     r"input[^{]*\{[^}]*font-size\s*:\s*1[0-5]px|<input[^>]*class(Name)?\s*=\s*[\"'][^\"']*\btext-(xs|sm)\b",
     "input text under 16px, mobile browsers auto-zoom on focus"),
    ("confetti", "ui", "advisory", UI_EXT,
     r"confetti",
     "confetti burst, celebration effects cheapen real completion"),
    ("important-sprawl", "code", "quality", UI_EXT, None,
     "many !important declarations, the cascade is being fought instead of fixed"),
    ("input-no-label", "a11y", "hard", UI_EXT, None,
     "form control with no label, placeholder text is not a label"),
    ("otp-boxes", "ui", "advisory", UI_EXT, None,
     "one-character OTP boxes, they break paste and password managers"),
    ("no-reduced-motion", "ui", "advisory", UI_EXT, None,
     "keyframes with no prefers-reduced-motion path"),
    ("pure-black-white", "ui", "advisory", UI_EXT, None,
     "pure #000 on pure #fff, a pair nobody actually chose"),
    ("accent-sprawl", "ui", "advisory", UI_EXT, None,
     "many accent color families in one surface, no hierarchy"),
    ("arbitrary-values", "code", "quality", UI_EXT, None,
     "arbitrary pixel values instead of the token scale"),
    ("gradient-hue-range", "ui", "purpose", UI_EXT,
     r"(linear|radial|conic)-gradient[^;{}]*(oklch|hsl)a?\([^)]*[\s,](25\d|26\d|27\d|28\d|290)(deg)?[\s,/)]",
     "gradient stops in the 250-290 degree purple-blue hue band, the generated default written in functional notation"),
    ("scroll-listener", "ui", "purpose", UI_EXT,
     r"addEventListener\s*\(\s*[\"']scroll[\"']|\bonscroll\s*=",
     "scroll event listener driving animation or state, use IntersectionObserver or scroll-driven animations"),
    ("autoplay-audio", "ui", "hard", UI_EXT,
     r"<audio[^>]*\bautoplay\b|new Audio\([^)]*\)\s*\.play\(\)",
     "audio that starts on its own, sound needs a user gesture"),
    ("video-no-poster", "ui", "quality", UI_EXT,
     r"<video(?![^>]*\bposter\s*=)",
     "video without a poster frame, the first paint is a black box"),
    ("autoplay-video", "ui", "hard", UI_EXT,
     r"<video(?=[^>]*\bautoplay\b)(?![^>]*\bmuted\b)",
     "autoplaying video with sound, mute it or wait for a gesture"),
    ("repeating-stripes", "ui", "advisory", UI_EXT,
     r"repeating-(linear|radial|conic)-gradient",
     "repeating gradient stripes as decoration, pattern without a product reason"),
    ("radial-halo", "ui", "advisory", UI_EXT,
     r"radial-gradient\(\s*(circle|ellipse)[^;{}]*\btransparent\b",
     "radial halo fading to transparent behind the hero, a spotlight with nothing on stage"),
    ("oversized-h1", "ui", "advisory", UI_EXT,
     r"h1\s*\{[^}]*font-size\s*:\s*([8-9]\d|\d{3,})px|h1\s*\{[^}]*font-size\s*:\s*clamp\([^)]*([8-9]\d|\d{3,})px",
     "headline over 80px, size doing the work hierarchy should do"),
    ("wide-tracking-body", "ui", "quality", UI_EXT,
     r"(^|[\s,}])(body|p)\s*\{[^}]*letter-spacing\s*:\s*0\.[0-9]+(em|rem)",
     "letter spacing on body text, tracking belongs to labels, not paragraphs"),
    ("all-caps-body", "ui", "quality", UI_EXT,
     r"(^|[\s,}])(body|p)\s*\{[^}]*text-transform\s*:\s*uppercase",
     "body text set in all caps, caps are for short labels only"),
    ("line-length", "ui", "advisory", UI_EXT,
     r"max-width\s*:\s*(8\d|9\d|\d{3,})ch",
     "measure over 80ch, lines too long to track back to the next start"),
    ("blinking-cursor", "ui", "advisory", UI_EXT,
     r"animation\s*:[^;{}]*\bblink\b|@keyframes\s+blink\b|class(Name)?\s*=\s*[\"'][^\"']*\bblink\b|animate-blink",
     "blinking block cursor, terminal costume on a page that is not a terminal"),
    ("image-hover-transform", "ui", "advisory", UI_EXT,
     r"img[^{]*:hover\s*\{[^}]*transform|<img[^>]*hover:scale-",
     "image scales or moves on hover, motion applied to content instead of controls"),
    ("layout-transition", "ui", "quality", UI_EXT,
     r"transition\s*:[^;{}]*\b(width|height|top|left|right|bottom|margin|padding|font-size|line-height)\b|transition-property\s*:[^;{}]*\b(width|height|top|left|right|bottom|margin|padding)\b",
     "transition animates a layout property, animate transform and opacity instead"),
    ("float-layout", "ui", "advisory", UI_EXT,
     r"\{[^}]*float\s*:\s*(left|right)[^}]*width\s*:\s*\d+%|\{[^}]*width\s*:\s*\d+%[^}]*float\s*:\s*(left|right)",
     "float used as a layout column, floats are for wrapping text around media"),
    ("webgl-no-reduced-motion", "ui", "advisory", UI_EXT, None,
     "WebGL render loop with no prefers-reduced-motion path"),
    ("fake-form-thanks", "ui", "purpose", UI_EXT, None,
     "form says thanks without sending anything, a success state with no network behind it"),
    ("serif-terracotta", "ui", "advisory", UI_EXT, None,
     "serif display + terracotta accent + cream ground, the converged generated cluster"),
    ("saas-2026-cluster", "ui", "purpose", UI_EXT, None,
     "2026 AI-startup SaaS cluster: cream ground + terracotta accent + serif display with 2+ stock signals"),
    ("no-focus-visible", "ui", "quality", UI_EXT, None,
     "hover states styled but no focus style anywhere, keyboard users get no indicator"),
    ("no-disabled-state", "ui", "advisory", UI_EXT, None,
     "disabled controls in markup with no disabled styling, the state exists but is undesigned"),
    ("monotonous-spacing", "ui", "advisory", UI_EXT, None,
     "every section padded identically, rhythm replaced by repetition"),
    ("pointer-no-raf", "ui", "advisory", UI_EXT, None,
     "pointermove writes styles without requestAnimationFrame, layout thrash on every mousemove"),
    # Second-wave tells (v2.0.0, references/clean-modern.md): the
    # editorial centroid. Each rule is a dose bar, never a single
    # instance: one eyebrow, one radius, one centered block and one
    # middle dot are all legitimate choices.
    ("eyebrow-density", "ui", "advisory", UI_EXT, None,
     "eyebrow label over every heading, structure replaced by a stamp"),
    ("radius-monotony", "ui", "advisory", UI_EXT, None,
     "one border-radius value on every element, radius carries no role"),
    ("centered-everything", "ui", "advisory", UI_EXT, None,
     "everything centered, the page never commits to an edge"),
    ("middle-dot-meta", "copy", "advisory", COPY_EXT, None,
     "middle-dot meta lines repeated, separators doing the hierarchy work"),
]

SEVERITY_WEIGHT = {"hard": 10, "purpose": 5, "quality": 3, "advisory": 1}

# Layer of a finding: delivery = evidence the page was AI-delivered
# (blocks the gate), style = reads as generated (advisory). Derived
# from severity so no rule needs a second severity-like label.
DELIVERY_SEVERITIES = ("hard", "purpose")


def layer_of(severity):
    return "delivery" if severity in DELIVERY_SEVERITIES else "style"


def iter_files(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
        elif os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
                for f in sorted(files):
                    yield os.path.join(root, f)
        else:
            raise FileNotFoundError(p)


def disabled_rules(text):
    out = set()
    for m in re.finditer(r"(?:slop-disable|untemplated-disable|slopbane-disable)\s+([a-z0-9-]+)", text):
        out.add(m.group(1))
    return out


VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input",
             "link", "meta", "source", "track", "wbr"}


def card_content_signature(text, tag_start):
    """Content signature of one card element: its visible text plus the
    destinations of its media (src/srcset/alt/aria-label). Cards rendered
    from one component with different content (different image, logo,
    title, description) get different signatures; cards that only differ
    in an icon name get the same one. The window is the element's own
    subtree (opening tag to its closing tag, capped at 4000 chars) so a
    neighbour card's content cannot leak into the signature."""
    rest = text[tag_start:]
    m = re.match(r"<([A-Za-z][A-Za-z0-9]*)", rest[:32])
    if not m:
        window = rest[:400]
    else:
        tag = m.group(1).lower()
        gt = rest.find(">")
        if gt == -1:
            window = rest[:400]
        elif tag in VOID_TAGS:
            window = rest[:gt + 1]
        else:
            close = re.search(r"</" + tag + r"[\s>]", rest[gt:], re.I)
            if close and close.start() <= 4000:
                window = rest[:gt + close.end()]
            else:
                window = rest[:4000]
    visible = " ".join(re.sub(r"<[^>]+>", " ", window).split()).lower()
    attrs = sorted({a.strip().lower() for a in
                    re.findall(r"(?:src|srcset|alt|aria-label)\s*=\s*[\"']([^\"']*)[\"']",
                               window, re.I) if a.strip()})
    return visible + " || " + "|".join(attrs)


def distinct_card_content(text, positions):
    """True when every occurrence of a repeated card class carries
    different content (a legitimate repeated component); False when at
    least two occurrences share one signature (copied cards)."""
    sigs = set()
    for p in positions:
        tag_start = text.rfind("<", 0, p)
        if tag_start == -1:
            tag_start = p
        sigs.add(card_content_signature(text, tag_start))
    return len(sigs) == len(positions)


# Copy-lint catalogs (2026-12-05, design section 4)
# SLOP_45: the 45 slop-word forms NOT covered by the buzzword rule. SLOP_63 is
# the full 63-form list the brand check tests (45 new + 18 already in buzzword).
# Word order is the source order; brand_word_hits reports the first matching
# form, so the order is part of the output and must stay identical in Rust/Go.
SLOP_45 = ["delves", "tapestry", "testament to", "realm", "embark", "beacon",
           "multifaceted", "paradigm", "myriad", "plethora", "meticulous",
           "meticulously", "intricate", "interplay", "garner", "elevates",
           "elevated", "elevating", "unlocks", "unleash", "unleashes",
           "empowers", "empowering", "harness", "supercharged", "turbocharge",
           "revolutionize", "revolutionise", "transformative", "holistic",
           "next-level", "world-class", "best-in-class", "game-changing",
           "state-of-the-art", "bespoke", "synergy", "reimagine", "reimagined",
           "reimagining", "nestled", "boasts", "unparalleled", "unrivaled",
           "unrivalled"]
SLOP_63 = ["delve", "delves", "tapestry", "testament to", "realm", "embark",
           "beacon", "multifaceted", "paradigm", "myriad", "plethora",
           "meticulous", "meticulously", "intricate", "interplay", "garner",
           "elevate", "elevates", "elevated", "elevating", "unlock", "unlocks",
           "unleash", "unleashes", "empower", "empowers", "empowering",
           "harness", "supercharge", "supercharged", "turbocharge", "seamless",
           "seamlessly", "effortless", "effortlessly", "cutting-edge",
           "revolutionary", "revolutionize", "revolutionise", "transformative",
           "holistic", "next-level", "world-class", "best-in-class",
           "game-changer", "game changer", "game-changing", "state-of-the-art",
           "bespoke", "synergy", "leverage", "reimagine", "reimagined",
           "reimagining", "next-generation", "next-gen", "powerful", "robust",
           "nestled", "boasts", "unparalleled", "unrivaled", "unrivalled"]

# Literal-exception table (design §5.5). Each entry maps a form to the regex
# the text AFTER the hit must match for the hit to count as literal trade
# use, or to a function when the check needs the text BEFORE the hit too.
# All regexes are portable to Rust `regex` and Go `regexp` (no lookahead).
_SLOP_LITERAL = {
    "unlock": r"^\s+(the |your |a )?(door|doors|bike|bikes|car|phone|scooter|scooters|locker|lockers|gate|box|room)\b",
    "unlocks": r"^\s+(the |your |a )?(door|doors|bike|bikes|car|phone|scooter|scooters|locker|lockers|gate|box|room)\b",
    "elevated": r"^\s+(train|track|tracks|walkway|platform|terrace|deck|heart rate|heart-rate|position|ground|site|plot|bed|beds|garden|view|views|railway|line)\b",
    "seamless": r"^\s+(knit|knitted|knitting|garments?|socks?|tights|leggings|bras?|tubes?|pipes?|steel|gutters?|flooring|floors?|stockings|underwear)\b",
    "bespoke": r"^\s+(tailoring|tailor|tailors|suits?|shirts?|shoes|boots|jackets?|trousers|joinery|kitchens?|furniture|cabinetry|wardrobes?)\b",
    "intricate": r"^\s+(lace|beadwork|embroidery|carvings?|inlays?|marquetry|filigree|knotwork|cutwork|quilting|stitch(ing|es)?|engravings?|joints?|dovetails?|smocking|plasterwork|ironwork|woodwork|tracery)\b",
    "powerful": r"^\s+(and\s+)?\d[\d,.]*\s?(w|kw|hp|ps|v|nm|mah|wh|kwh|lumens?|lm|watts?|volts?|pa|bar|cc|l|litres?|liters?|kg|rpm)\b",
    "robust": r"^\s+(steel|stainless|aluminium|aluminum|alloy|oak|ash|beech|timber|cast[- ]iron|iron|carbon|frames?|chassis|casing|housing|hinges?|axles?|welds?|tyres?|tires?|zips?|stitching|canvas|leather)\b",
}
_SLOP_LITERAL_AFTER = {
    "tapestry": r"^\s+(weaving|weavers?|workshops?|class(es)?|courses?|looms?|museum|studio|restoration|conservation|kits?|wool|yarn|frames?)\b",
}
_SLOP_LITERAL_BEFORE = {
    "leverage": r"\b(with|max(imum)?|margin|financial|high|low|no)\s+$",
    "tapestry": r"\b(woven|wool|silk|hand-woven|medieval|antique)\s+$",
}
# Kind-gated forms: literal when the page declares this kind (design §5.5).
_SLOP_KIND_GATE = {"realm": "gaming", "embark": "gaming",
                   "beacon": ("gaming", "tech", "software")}

_ENT = {"nbsp": " ", "amp": "&", "lt": "<", "gt": ">", "quot": '"',
        "apos": "'", "copy": "©", "reg": "®", "trade": "™", "hellip": "…",
        "mdash": "—", "ndash": "–", "lsquo": "‘", "rsquo": "’",
        "ldquo": "“", "rdquo": "”", "laquo": "«", "raquo": "»",
        "times": "×", "divide": "÷", "plusmn": "±", "deg": "°",
        "micro": "µ", "middot": "·", "bull": "•", "dagger": "†",
        "Dagger": "‡", "para": "¶", "sect": "§", "euro": "€",
        "pound": "£", "yen": "¥", "cent": "¢", "curren": "¤",
        "brvbar": "¦", "uml": "¨", "shy": "", "zwnj": "", "zwj": "",
        "lrm": "", "rlm": ""}


def _decode_entities(s):
    def _repl(m):
        if m.group(1):
            try:
                return chr(int(m.group(1)))
            except (ValueError, OverflowError):
                return ""
        if m.group(2):
            try:
                return chr(int(m.group(2), 16))
            except (ValueError, OverflowError):
                return ""
        return _ENT.get(m.group(3), " ")
    return re.sub(r"&(?:#(\d+)|#x([0-9A-Fa-f]+)|(\w+));", _repl, s or "")


def _squash(s):
    return re.sub(r"\s+", " ", s or "").strip()


def _meta_content(tag):
    m = re.search(r"(?:^|\s)content\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))",
                  tag, re.I)
    if not m:
        return ""
    return m.group(1) if m.group(1) is not None else (
        m.group(2) if m.group(2) is not None else m.group(3))


def _attr_of(tag_attrs, name):
    m = re.search(r"(?:^|\s)" + re.escape(name) +
                  r"\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))",
                  tag_attrs, re.I)
    if not m:
        return ""
    return m.group(1) if m.group(1) is not None else (
        m.group(2) if m.group(2) is not None else m.group(3))


def page_kind(text):
    """Site kind the page declares (software|gaming|tech|place|product|
    service), from meta tags or <html data-type>. Empty when undeclared."""
    def meta_named(name):
        for m in re.finditer(r"<meta\b[^>]*>", text, re.I):
            if re.search(r"name\s*=\s*[\"']?" + re.escape(name) + r"[\"'\s>]",
                         m.group(0), re.I):
                return _meta_content(m.group(0)).strip().lower()
        return ""
    site = meta_named("site-kind")
    if site in ("software", "gaming", "tech"):
        return site
    if meta_named("page-kind") == "place":
        return "place"
    t = meta_named("page-type")
    if not t:
        m = re.search(r"<html\b[^>]*>", text, re.I)
        if m:
            mm = re.search(r"data-type\s*=\s*[\"']?([\w-]+)", m.group(0), re.I)
            if mm:
                t = mm.group(1).lower()
    return t if t in ("software", "product", "place", "service") else ""


def page_title(text):
    m = re.search(r"<title>([\s\S]*?)</title>", text, re.I)
    if not m:
        return ""
    return _squash(_decode_entities(re.sub(r"<[^>]+>", " ", m.group(1))))


def brands_of(text, title):
    """Brand strings as the page writes them (og:site_name, application-name,
    logo/brand/wordmark class elements, title before its first separator).
    1-5 words, must contain a letter."""
    out, seen = [], set()

    def keep(s):
        s2 = re.sub(r"^[\s\"'.,:;|\u00b7\u2013\u2014-]+|[\s\"'.,:;|\u00b7\u2013\u2014-]+$",
                    "", _squash(_decode_entities(re.sub(r"<[^>]+>", " ", s or ""))))
        n = len(s2.split())
        if 1 <= n <= 5 and re.search(r"[a-zA-Z]", s2) and s2 not in seen:
            seen.add(s2)
            out.append(s2)

    for m in re.finditer(r"<meta\b[^>]*>", text, re.I):
        if re.search(r"(property|name)\s*=\s*[\"']?(og:site_name|application-name)[\"'\s>]",
                     m.group(0), re.I):
            keep(_meta_content(m.group(0)))
    body = re.sub(r"<head\b[\s\S]*?</head>", " ", text, flags=re.I)
    body = re.sub(r"<(script|style|svg|template)\b[\s\S]*?</\1>", " ", body, flags=re.I)
    for m in re.finditer(r"<(a|div|span|p|strong|b|h1)\b([^>]*)>([\s\S]*?)</\1>",
                         body, re.I):
        if any(re.search(r"(^|[_-])(logo|brand|wordmark)$", c, re.I)
               for c in _attr_of(m.group(2), "class").split()):
            keep(m.group(3))
    t = re.split(r"\s*[:|]\s*|\s+[\u2013\u2014\u00b7-]\s+", title)[0]
    if t and t != title:
        keep(t)
    return out


def _is_word_char(c):
    return c.isascii() and (c.isalnum() or c == "_")


def brand_spans(text, brands):
    """(brand, start, end) occurrences of each brand in the raw text.
    Words are joined by \\s+ so re-wrapped brand names still match; the
    neighbours must not be word characters or '-' (the JS (?<![\\w-]) /
    (?![\\w-]) check, done as a string operation for Rust/Go parity)."""
    spans = {}
    for b in brands:
        phrase = r"\s+".join(re.escape(w) for w in b.split())
        found = []
        for m in re.finditer(phrase, text):
            before_ok = m.start() == 0 or (
                not _is_word_char(text[m.start() - 1])
                and text[m.start() - 1] != "-")
            after_ok = m.end() >= len(text) or (
                not _is_word_char(text[m.end()])
                and text[m.end()] != "-")
            if before_ok and after_ok:
                found.append((m.start(), m.end()))
        if found:
            spans[b] = found
    return spans


def _slop_is_literal(form, after, before, kind):
    """True when a slop-word hit is a literal trade use (design §5.5).
    `harness` uses a string operation because its source check is a
    negative lookahead, which Rust/Go regex cannot express: the first word
    after the hit decides -- a determiner means the word is used as slop
    ("harness the power"), anything else is literal ("a climbing harness")."""
    if form == "harness":
        stripped = after.lstrip()
        if not stripped:
            return True
        first = re.split(r"\s+", stripped, maxsplit=1)[0].lower().strip(".,;:!?()[]{}\"'")
        return first not in {"the", "your", "our", "its", "their", "this",
                             "that", "every", "all", "ai", "data", "power"}
    if form == "leverage":
        if re.search(_SLOP_LITERAL_BEFORE["leverage"], before):
            return True
        if re.match(r"^\s+(of\s+\d|up to|ratios?|limits?|\d)", after):
            return True
        if re.match(r"^[^.]{0,24}\b\d+:\d+\b", after):
            return True
        return False
    gate = _SLOP_KIND_GATE.get(form)
    if gate:
        return kind in gate if isinstance(gate, tuple) else kind == gate
    pat = _SLOP_LITERAL.get(form)
    if pat and re.match(pat, after):
        return True
    pat = _SLOP_LITERAL_AFTER.get(form)
    if pat and re.match(pat, after):
        return True
    pat = _SLOP_LITERAL_BEFORE.get(form)
    if pat and re.search(pat, before):
        return True
    return False


def slop_word_hits(text, lines, spans=()):
    """(hits, forms, occurrences) for surviving slop-word hits in visible
    copy (M2). hits = [(line_no, snippet)] -- one finding per line (the
    engine dedups on (rule, line, snippet) with snippet = the line);
    forms = distinct normalized forms hit; occurrences = visible hits.
    The 40-char after / 50-char before windows, the kind gate and the
    brand spans all need the full file. Because the scan is per-form in
    SLOP_45 order, the first hit named is the first form in visible copy
    (M2 §4.3: stripe names 'reimagining', not 'empowers' from an i18n
    payload in a script span)."""
    kind = page_kind(text)
    brands = brands_of(text, page_title(text))
    brand_occ = [s for occ in brand_spans(text, brands).values() for s in occ]
    hits = {}
    forms = set()
    occ = 0
    for form in SLOP_45:
        pat = r"\b" + re.escape(form).replace(" ", r"\s+") + r"\b"
        for m in re.finditer(pat, text, re.I):
            start, end = m.start(), m.end()
            if spans and inside_spans(spans, start):
                continue
            if any(s <= start < e for s, e in brand_occ):
                continue
            after = text[end:end + 40]
            before = text[max(0, start - 50):start]
            if _slop_is_literal(form, after, before, kind):
                continue
            forms.add(_normalize_form(form))
            occ += 1
            line_no = text.count("\n", 0, start) + 1
            if line_no not in hits and 1 <= line_no <= len(lines):
                hits[line_no] = lines[line_no - 1]
    return sorted(hits.items()), forms, occ


def brand_word_hits(text, lines):
    """(line_no, snippet) -- one finding per brand holding a listed word.
    Line = the first line where the brand string occurs in the raw text."""
    brands = brands_of(text, page_title(text))
    spans = brand_spans(text, brands)
    hits = []
    for b in brands:
        for form in SLOP_63:
            if re.search(r"\b" + re.escape(form).replace(" ", r"\s+") + r"\b",
                         b, re.I):
                occ = spans.get(b)
                line_no = text.count("\n", 0, occ[0][0]) + 1 if occ else 1
                hits.append((line_no,
                             'brand "%s" holds listed word "%s"' % (b, form)))
                break
    return hits


# ---------------------------------------------------------------------------
# Looseness calibration (2026-12-06) -- M1-M6 for large production pages.
# Design: ~/workspace/slopbane-looseness-design-2026-12-06.md
# Bars are calibrated from measured gaps on the frozen corpus; the gate
# bars 10/25/40 are unchanged. Every helper is ported identically to
# Rust/Go (same algorithm spec, same constants).
# ---------------------------------------------------------------------------
EXCLUDED_TAGS = {"script", "style", "svg", "template", "noscript", "code", "pre"}
MARKUP_EXTS = {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".md"}
_TAG_RX = re.compile(r"</?([A-Za-z][A-Za-z0-9-]*)[^>]*>")
# M3 density bars, per 100 opening tags in the whole text. The denominator
# is the page's size (whole text, including script payloads); the numerator
# is the pattern counted in visible markup only. Gaps measured 2026-12-06
# (production max -> slop min): tailwind-defaults 31.20 -> 51.89
# (vibe-sample); pill-everything 2.44 -> 3.33 (slop-sample);
# arbitrary-values 2.69 -> 53 (absorbed selftest probe); glass-overuse
# 0.21 -> 30 (dense fixture); accent-sprawl 0.33 -> 5.66 (vibe-sample).
# Note: a per-visible-tag denominator does NOT separate tailwind-defaults
# (tailwind 56.31 vs vibe-sample 52.88 -- the docs site is denser), which
# is why the denominator is the whole-text tag count, the same "tags"
# measure the div-soup rule already uses.
DENSITY_BARS = {"tailwind-defaults": 40.0, "pill-everything": 3.0,
                "arbitrary-values": 5.0, "glass-overuse": 1.0,
                "accent-sprawl": 2.0}
# M5 dose bars on visible copy: (distinct forms, density per 1000 words).
# Gaps measured 2026-12-06. Buzzword density production max 2.8 -> slop
# min 43.67; distinct forms production max 4 -> slop min 5. The design's
# ">=3 forms" for buzzword is CORRECTED here: stripe carries 4 visible
# buzzword forms, so >=3 would keep it purpose and the design's own
# waterfall (buzzword 5 -> 1 on stripe) could not happen; see
# loose-calibration-2026-12-06.md. Slop-word density 1.40 -> 8.73,
# forms 1 -> 2. Stock-phrase density 0 -> 4.37 (vibe-sample).
DOSE_BARS = {"buzzword": (5, 10.0), "slop-word": (2, 3.0),
             "generic-cta": (2, None), "stock-phrase": (2, 3.0)}
# M2: line-loop copy rules whose matches must lie in visible copy. The
# dose rules (buzzword, generic-cta, stock-phrase) are span-filtered in
# the dose branch of the line loop; slop-word, triad-copy, fake-proof,
# placeholder-identity and trusted-by are span-filtered inside their
# helpers. The full design list (13 rules) is therefore covered.
COPY_SPAN_RULES = {"em-dash", "binary-contrast", "aphoristic-cadence",
                   "ai-opener", "copy-residue", "placeholder-identity",
                   "trusted-by"}
# M4: h1 centering ancestor depth. Gap measured 2026-12-06: vibe-sample
# distance 1 (parent section) -> tailwind distance 4. N=2 sits in the gap.
CENTERED_HERO_DEPTH = 2
# M1 triad-copy: a triad counts only when all three items are adjectives.
# There is no portable "is an adjective" test in regex, so the list is
# the test, shared identically in Python/Rust/Go. Vibe-sample's triad
# ("powerful, intuitive, and scalable") counts; stripe's product lists
# ("Payments, Terminal, Connect, Radar, and Stripe Sigma") do not.
TRIAD_ADJECTIVES = {
    "powerful", "intuitive", "scalable", "seamless", "effortless", "fast",
    "simple", "smart", "modern", "secure", "reliable", "flexible",
    "robust", "elegant", "beautiful", "intelligent", "dynamic", "agile",
    "bold", "clean", "crisp", "sharp", "smooth", "sleek", "swift",
    "rapid", "instant", "endless", "boundless", "limitless", "infinite",
    "universal", "global", "complete", "comprehensive", "unified",
    "integrated", "connected", "automated", "effortless", "frictionless",
    "delightful", "magical", "brilliant", "stunning", "gorgeous",
    "vibrant", "vivid", "rich", "deep", "light", "airy", "minimal",
    "premium", "luxury", "exclusive", "elite", "superior", "ultimate",
    "perfect", "ideal", "optimal", "best", "top", "leading", "first",
    "new", "next", "future", "advanced", "cutting-edge", "state-of-the-art",
    "revolutionary", "innovative", "groundbreaking", "transformative",
    "disruptive", "next-gen", "next-generation", "ai-powered", "smart",
    "adaptive", "responsive", "intuitive", "natural", "human", "friendly",
    "warm", "inviting", "welcoming", "open", "transparent", "honest",
    "trusted", "proven", "tested", "verified", "certified", "secure",
    "safe", "private", "protected", "encrypted", "compliant",
}
# M6 eyebrow-chip: words that mark an eyebrow as carrying a statistic
# rather than a generic label. Word-boundary matched, never substring
# ("arr" would match "narrow", "array", "barrier").
STAT_WORDS = ("gdp", "revenue", "growth", "percent", "percentage", "users",
              "customers", "transactions", "volume", "businesses",
              "countries", "payments", "uptime", "downloads")
_INSTRUCTIONAL_VERBS = {"start", "enter", "add", "type", "provide", "create",
                        "set", "choose", "select", "input", "write", "use"}


def excluded_spans(text, tags=None):
    """(start, end) spans whose content is not visible copy: script, style,
    svg, template, noscript, code, pre. Stack scanner; unclosed tags run
    to EOF; overlapping spans are merged. A match counts as visible iff
    its START lies outside all spans (M2). Pass tags={"svg"} for the
    svg-only spans pure-black-white needs (M1): a <style> block defining
    the page's own colors IS content-surface context, only svg logo
    fills are not."""
    if tags is None:
        tags = EXCLUDED_TAGS
    spans = []
    stack = []
    for m in _TAG_RX.finditer(text):
        tag = m.group(1).lower()
        whole = m.group(0)
        if whole.startswith("</"):
            for j in range(len(stack) - 1, -1, -1):
                if stack[j][1] == tag:
                    spans.append((stack[j][0], m.end()))
                    del stack[j:]
                    break
        elif tag in tags and not whole.rstrip().endswith("/>"):
            stack.append((m.start(), tag))
    for st, _tag in stack:
        spans.append((st, len(text)))
    spans.sort()
    merged = []
    for a, b in spans:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def hidden_spans(text):
    """(start, end) spans of elements carrying aria-hidden="true" (M6
    input-no-label: a control inside a hidden subtree is not
    user-facing). Full-tag stack scanner; void and self-closing tags
    never open a span."""
    spans = []
    stack = []
    for m in _TAG_RX.finditer(text):
        tag = m.group(1).lower()
        whole = m.group(0)
        if whole.startswith("</"):
            for j in range(len(stack) - 1, -1, -1):
                if stack[j][1] == tag:
                    if stack[j][2]:
                        spans.append((stack[j][0], m.end()))
                    del stack[j:]
                    break
        elif tag not in VOID_TAGS and not whole.rstrip().endswith("/>"):
            hid = bool(re.search(r'aria-hidden\s*=\s*["\']true["\']',
                                 whole, re.I))
            stack.append((m.start(), tag, hid))
    for st, _tag, hid in stack:
        if hid:
            spans.append((st, len(text)))
    spans.sort()
    merged = []
    for a, b in spans:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def inside_spans(spans, pos):
    """True when pos lies inside any (start, end) span (binary search)."""
    starts = [a for a, _ in spans]
    i = bisect.bisect_right(starts, pos) - 1
    return i >= 0 and spans[i][0] <= pos < spans[i][1]


def visible_words(text, spans):
    """Visible-word count (M5 density denominator): text outside spans,
    tags and entities stripped, tokens containing a letter counted."""
    out = []
    prev = 0
    for a, b in spans:
        out.append(text[prev:a])
        prev = b
    out.append(text[prev:])
    vis = "".join(out)
    vis = re.sub(r"<[^>]+>", " ", vis)
    vis = re.sub(r"&(?:#\d+|#x[0-9A-Fa-f]+|\w+);", " ", vis)
    return sum(1 for w in vis.split() if re.search(r"[A-Za-z]", w))


def tag_count(text):
    """Opening-tag count in the whole text (M3 density denominator).
    Deliberately the whole text, not markup-only: the denominator is the
    page's size, the numerator is the pattern in visible markup."""
    return len(re.findall(r"<[A-Za-z][A-Za-z0-9-]*", text))


def count_outside(rx, text, spans):
    """Matches of rx whose start lies outside all spans."""
    return sum(1 for m in rx.finditer(text)
               if not inside_spans(spans, m.start()))


def set_outside(rx, text, spans):
    """Group-1 values of rx matches whose start lies outside all spans."""
    out = set()
    for m in rx.finditer(text):
        if not inside_spans(spans, m.start()):
            out.add(m.group(1))
    return out


def _element_spans(text):
    """(start, end, tag, whole-opening-tag) for every non-void element,
    via a stack scanner. Used for ancestor lookups (M4, M6 demo)."""
    elems = []
    stack = []
    for m in _TAG_RX.finditer(text):
        tag = m.group(1).lower()
        whole = m.group(0)
        if whole.startswith("</"):
            for j in range(len(stack) - 1, -1, -1):
                if stack[j][1] == tag:
                    elems.append((stack[j][0], m.end(), tag, stack[j][2]))
                    del stack[j:]
                    break
        elif tag not in VOID_TAGS and not whole.rstrip().endswith("/>"):
            stack.append((m.start(), tag, whole))
    for st, tag, whole in stack:
        elems.append((st, len(text), tag, whole))
    return elems


_CENTER_SIG = re.compile(
    r"text-center|justify-center|mx-auto|text-align\s*:\s*center", re.I)


def h1_centering_distances(text):
    """For each <h1>, the distance (ancestor levels) to the nearest
    ancestor whose own tag carries a centering signal, or None. The
    h1's own tag counts as distance 0 (M4)."""
    elems = _element_spans(text)
    out = []
    for m in re.finditer(r"<h1\b[^>]*>", text, re.I):
        h1_start = m.start()
        h1_tag = m.group(0)
        if _CENTER_SIG.search(h1_tag):
            out.append((h1_start, 0))
            continue
        ancs = [e for e in elems if e[0] < h1_start < e[1]]
        ancs.sort(key=lambda e: e[0], reverse=True)
        dist = None
        for k, e in enumerate(ancs, 1):
            if _CENTER_SIG.search(e[3]):
                dist = k
                break
        out.append((h1_start, dist))
    return out


_CARD_TOKEN = re.compile(r"(?:^|\s)(?:[\w-]*-)?card(?:--[\w-]+)?(?:\s|$)", re.I)


def card_component_elements(text):
    """(tag_start, tag_end, line_no) of opening tags whose class holds a
    card-component token: 'card', 'bento-card',
    'modular-solutions-bento-card', 'card--featured'. BEM sub-elements
    ('bento-card__text', 'card-header', 'card-body',
    'modular-solutions-bento__card-padding') are NOT components (M1)."""
    out = []
    for m in re.finditer(r"<([A-Za-z][A-Za-z0-9-]*)[^>]*>", text):
        cm = re.search(r"class\s*=\s*[\"']([^\"']*)[\"']", m.group(0), re.I)
        if not cm:
            continue
        if _CARD_TOKEN.search(" " + cm.group(1) + " "):
            out.append((m.start(), m.end(),
                        text.count("\n", 0, m.start()) + 1))
    return out


def nested_card_pairs(text):
    """Adjacent same-line card-component pairs (M1 nested-cards): two
    component elements where only whitespace lies between the outer
    tag's '>' and the inner tag's '<', on the same line. True nesting,
    not the substring 'card' in a class name."""
    elems = card_component_elements(text)
    pairs = 0
    for (s1, e1, l1), (s2, e2, l2) in zip(elems, elems[1:]):
        if l1 == l2 and text[e1:s2].strip() == "":
            pairs += 1
    return pairs


def your_company_hits(text, lines, spans):
    """(line_no, snippet) for a standalone 'Your Company' placeholder.
    Skipped inside instructional phrases ('Start your company', 'Enter
    your company website') and inside excluded spans (M1 + M2)."""
    hits = {}
    for m in re.finditer(r"\bYour Company\b", text, re.I):
        if inside_spans(spans, m.start()):
            continue
        before = text[max(0, m.start() - 30):m.start()]
        after = text[m.end():m.end() + 30]
        bw = re.findall(r"[A-Za-z]+", before)
        if bw and bw[-1].lower() in _INSTRUCTIONAL_VERBS:
            continue
        aw = re.findall(r"[A-Za-z]+", after)
        if aw and aw[0].lower() == "website":
            continue
        line_no = text.count("\n", 0, m.start()) + 1
        if line_no not in hits and 1 <= line_no <= len(lines):
            hits[line_no] = lines[line_no - 1]
    return sorted(hits.items())


def backed_by_hits(text, lines, spans):
    """(line_no, snippet) for 'backed by [Name]' where the object is a
    proper noun or a number ('backed by Google', 'backed by 10,000').
    'backed by a robust compliance framework' (generic noun) does not
    fire. The case-sensitive object test is impossible in the shared
    case-insensitive regex, hence a helper (M1)."""
    hits = {}
    for m in re.finditer(r"\bbacked by\s+", text, re.I):
        if inside_spans(spans, m.start()):
            continue
        wm = re.match(r"([A-Za-z0-9][\w.,]*)", text[m.end():m.end() + 40])
        if not wm:
            continue
        word = wm.group(1)
        if word[0].isupper() or word[0].isdigit():
            line_no = text.count("\n", 0, m.start()) + 1
            if line_no not in hits and 1 <= line_no <= len(lines):
                hits[line_no] = lines[line_no - 1]
    return sorted(hits.items())


_FAKE_PROOF_RX = re.compile(
    r"\b(SOC 2|ISO 27001|HIPAA|GDPR compliant|enterprise-grade|bank-level|300% faster|10x faster)\b",
    re.I)
_ATTRIBUTION_RX = re.compile(r"[A-Z][a-z]+ [A-Z][a-z]+,\s*[A-Z]")


def _quote_spans(text):
    """(start, end) spans of <q>...</q> and <blockquote>...</blockquote>
    regions (M6 fake-proof)."""
    spans = []
    for tag in ("q", "blockquote"):
        stack = []
        for m in re.finditer(r"</?" + tag + r"\b[^>]*>", text, re.I):
            if m.group(0).startswith("</"):
                if stack:
                    spans.append((stack.pop(), m.end()))
            else:
                stack.append(m.start())
        for st in stack:
            spans.append((st, len(text)))
    spans.sort()
    merged = []
    for a, b in spans:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def fake_proof_hits(text, lines, spans):
    """(line_no, snippet) for compliance/performance claims in the site's
    own voice. Skipped inside excluded spans (M2) and inside an
    attributed quote (M6): a <q>/<blockquote> whose following 1500 chars
    name an author (two capitalized words, comma, capital letter --
    'Dax Dasilva, Founder and CEO, Lightspeed'). An unattributed quote
    still fires: the claim is then the site's own voice."""
    quotes = _quote_spans(text)
    hits = {}
    for m in _FAKE_PROOF_RX.finditer(text):
        if inside_spans(spans, m.start()):
            continue
        skip = False
        for qs, qe in quotes:
            if qs <= m.start() < qe:
                # Strip tags before testing: the role often sits in its
                # own element ('Dax Dasilva, <span>Founder and CEO, ...'),
                # so the capital after the comma is behind a '<'.
                tail = re.sub(r"<[^>]+>", " ",
                              text[qs:qe + 1500])
                if _ATTRIBUTION_RX.search(tail):
                    skip = True
                break
        if skip:
            continue
        line_no = text.count("\n", 0, m.start()) + 1
        if line_no not in hits and 1 <= line_no <= len(lines):
            hits[line_no] = lines[line_no - 1]
    return sorted(hits.items())


_EYEBROW_RX = re.compile(
    r"<([A-Za-z][A-Za-z0-9]*)[^>]*class\s*=\s*[\"'][^\"']*(?:eyebrow|kicker)[^\"']*[\"'][^>]*>"
    r"([\s\S]*?)</\1>", re.I)
_STAT_WORD_RX = re.compile(
    r"\b(" + "|".join(STAT_WORDS) + r")\b", re.I)


def eyebrow_hits(text, lines, spans):
    """(line_no, snippet, content) for eyebrow/kicker elements. content
    is True when the eyebrow carries a statistic (a digit, %, $, a stat
    word, or a child with a value/metric/number class) -- advisory; a
    generic label ('AI Powered Beta', 'New') stays purpose (M6). The
    legacy rounded-full + uppercase + <h1> shape is kept as a second
    alternative and always counts as a generic label."""
    hits = {}
    for m in _EYEBROW_RX.finditer(text):
        if inside_spans(spans, m.start()):
            continue
        inner_text = _squash(_decode_entities(
            re.sub(r"<[^>]+>", " ", m.group(2))))
        content = bool(re.search(r"\d|%|\$", inner_text))
        if not content and _STAT_WORD_RX.search(inner_text):
            content = True
        if not content and re.search(
                r"class\s*=\s*[\"'][^\"']*(value|metric|number|stat)",
                m.group(2), re.I):
            content = True
        line_no = text.count("\n", 0, m.start()) + 1
        if line_no not in hits and 1 <= line_no <= len(lines):
            hits[line_no] = (lines[line_no - 1], content)
    for m in re.finditer(
            r"rounded-full[^>]{0,120}uppercase[^>]{0,200}<h1", text, re.I):
        if inside_spans(spans, m.start()):
            continue
        line_no = text.count("\n", 0, m.start()) + 1
        if line_no not in hits and 1 <= line_no <= len(lines):
            hits[line_no] = (lines[line_no - 1], False)
    return sorted((ln, sn, ct) for ln, (sn, ct) in hits.items())


def _font_contexts(text):
    """Font-loading contexts (M1 stock-font-pair): font-family declaration
    values, @font-face blocks, and <link> tags mentioning 'font' (href
    '+' and '%20' normalized to spaces so 'Plus+Jakarta+Sans' reads as
    'Plus Jakarta Sans'). A pair fires only when each name appears, with
    word boundaries, in one of these contexts."""
    ctx = []
    for m in re.finditer(r"font-family\s*:\s*([^;}{]+)", text, re.I):
        ctx.append(m.group(1))
    for m in re.finditer(r"@font-face\s*\{[^}]*\}", text, re.I | re.S):
        ctx.append(m.group(0))
    for m in re.finditer(r"<link\b[^>]*>", text, re.I):
        if "font" in m.group(0).lower():
            ctx.append(re.sub(r"\+|%20", " ", m.group(0)))
    return ctx


def _font_pair_hits(text, spans):
    """(fa, fb) stock font pairs present in font-loading contexts (M1).
    Word boundaries on both names, so 'inter' no longer matches inside
    'pointer' / 'internationally' / 'Internet', and 'sora' no longer
    matches inside 'Sorani'."""
    stock_pairs = [
        ("ibm plex sans", "ibm plex mono"),
        ("archivo", "ibm plex mono"), ("space grotesk", "inter"),
        ("poppins", "inter"), ("plus jakarta sans", "inter"),
        ("playfair display", "inter"), ("montserrat", "open sans"),
        ("sora", "inter"), ("manrope", "inter"),
    ]
    ctx = " ".join(_font_contexts(text)).lower()
    out = []
    for fa, fb in stock_pairs:
        if (re.search(r"\b" + re.escape(fa) + r"\b", ctx)
                and re.search(r"\b" + re.escape(fb) + r"\b", ctx)):
            out.append((fa, fb))
    return out


_DEMO_SIG = re.compile(r"clip\s*:|compare|comparison|before-after|slider",
                       re.I)


def img_in_demo_context(text, img_start):
    """True when an <img> sits in a before/after comparison demo (M6
    img-no-alt): the img's own tag carries a clip/compare signal, or an
    ancestor within 3 levels does, or an ancestor within 3 levels whose
    subtree holds >= 2 <img> tags and a clip/compare signal (the second
    image of a slider pair, which carries no signal of its own)."""
    # own tag
    lt = text.rfind("<img", 0, img_start + 4)
    gt = text.find(">", img_start)
    own = text[lt:gt + 1] if lt != -1 and gt != -1 else ""
    if _DEMO_SIG.search(own):
        return True
    elems = _element_spans(text)
    ancs = [e for e in elems if e[0] < img_start < e[1]]
    ancs.sort(key=lambda e: e[0], reverse=True)
    for e in ancs[:3]:
        if _DEMO_SIG.search(e[3]):
            return True
        sub = text[e[0]:e[1]]
        if len(re.findall(r"<img\b", sub, re.I)) >= 2 and _DEMO_SIG.search(sub):
            return True
    return False


def _normalize_form(s):
    """Dose form identity (M5): lowercase, hyphens to spaces, whitespace
    collapsed, surrounding punctuation stripped. 'AI-powered' and
    'AI Powered' are one form."""
    s = (s or "").lower().replace("-", " ")
    s = re.sub(r"\s+", " ", s).strip(" \t.,;:!?()[]{}\"'<>")
    return s


def dose_severity(rule_id, forms, occurrences, words):
    """'purpose' when the dose is above the bar, else 'advisory' (M5).
    forms = distinct normalized visible forms; occurrences = visible
    matches; words = visible words. A rule with no bar on a leg ignores
    that leg (generic-cta has no density leg)."""
    forms_bar, density_bar = DOSE_BARS[rule_id]
    if len(forms) >= forms_bar:
        return "purpose"
    if density_bar is not None and words > 0:
        if occurrences / words * 1000 >= density_bar:
            return "purpose"
    return "advisory"


def scan_file(path):
    ext = os.path.splitext(path)[1].lower()
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as e:
        return {"path": path, "error": str(e), "findings": []}
    lines = text.splitlines()
    off = disabled_rules(text)
    findings = []

    def add(rule, line_no, snippet, sev=None):
        rid, cat, sev0 = rule[0], rule[1], rule[2]
        sev = sev or sev0
        if rid in off:
            return
        findings.append({
            "rule": rid, "category": cat, "severity": sev,
            "layer": layer_of(sev),
            "line": line_no, "message": rule[5],
            "snippet": snippet.strip()[:160],
        })

    # Line start offsets (for mapping a per-line match back to a whole-text
    # position, so M2 span-exclusion can test it).
    line_starts = []
    _pos = 0
    for _ln in lines:
        line_starts.append(_pos)
        _nl = text.find("\n", _pos)
        _pos = len(text) if _nl == -1 else _nl + 1
    # M2: spans whose content is not visible copy (markup files only).
    spans = excluded_spans(text) if ext in MARKUP_EXTS else []
    # M1 pure-black-white needs svg-only spans: a <style> block defining
    # the page's own colors IS content-surface context (the absorbed
    # probe's fixture relies on this); only svg logo fills are excluded.
    svg_spans = excluded_spans(text, {"svg"}) if ext in MARKUP_EXTS else []
    hidden = hidden_spans(text) if ext in MARKUP_EXTS else []
    # M5: dose rules are collected here and resolved after the loop, so
    # the saas-2026-cluster support check still sees buzzword.
    dose_hits = {rid: {} for rid in DOSE_BARS if rid != "slop-word"}
    for rule in RULES:
        rid, cat, sev, scopes, pattern, msg = rule
        if ext not in scopes:
            continue
        if pattern is None:
            continue
        rx = re.compile(pattern, re.IGNORECASE)
        if rid in dose_hits:
            for i, line in enumerate(lines, 1):
                for m in rx.finditer(line):
                    if spans and inside_spans(spans, line_starts[i - 1] + m.start()):
                        continue
                    if rid == "stock-phrase":
                        form = _normalize_form(m.group(0))
                    else:
                        form = _normalize_form(
                            m.group(1) if m.lastindex else m.group(0))
                    dose_hits[rid].setdefault(i, []).append(form)
            continue
        if rid in COPY_SPAN_RULES:
            for i, line in enumerate(lines, 1):
                for m in rx.finditer(line):
                    if not spans or not inside_spans(
                            spans, line_starts[i - 1] + m.start()):
                        add(rule, i, line)
                        break
            continue
        for i, line in enumerate(lines, 1):
            if rx.search(line):
                add(rule, i, line)

    # File-level heuristics
    by_id = {r[0]: r for r in RULES}
    # M5 dose resolution (line-loop dose rules): purpose above the bar,
    # advisory below. Resolved here, before the UI_EXT block, so the
    # saas-2026-cluster support check still sees buzzword.
    if ext in COPY_EXT:
        _words = visible_words(text, spans)
        for _rid, _per_line in dose_hits.items():
            if not _per_line:
                continue
            _forms = set()
            _occ = 0
            for _fl in _per_line.values():
                _forms.update(_fl)
                _occ += len(_fl)
            _sev = dose_severity(_rid, _forms, _occ, _words)
            for _ln, _fl in sorted(_per_line.items()):
                add(by_id[_rid], _ln, lines[_ln - 1], sev=_sev)
    # Per-tag checks (M1/M6): img-no-alt and img-no-size have no line
    # pattern; they need tag-level context (alt, aria-hidden, sizing
    # classes, demo container), so they are evaluated per <img> tag.
    if ext in UI_EXT:
        for _m in re.finditer(r"<img\b[^>]*>", text, re.I):
            _tag = _m.group(0)
            _ln = text.count("\n", 0, _m.start()) + 1
            _line = lines[_ln - 1] if _ln - 1 < len(lines) else _tag
            _tlow = _tag.lower()
            # img-no-alt (hard): no alt attribute, not decorative-marked
            # (aria-hidden / role=presentation), not in a demo/comparison
            # slider. An img WITH alt (even alt="") never fires.
            if not re.search(r"\balt\s*=", _tag, re.I):
                if not re.search(r'aria-hidden\s*=\s*["\']true["\']', _tag, re.I) \
                        and not re.search(r'role\s*=\s*["\']presentation["\']', _tag, re.I):
                    if not img_in_demo_context(text, _m.start()):
                        add(by_id["img-no-alt"], _ln, _line)
            # img-no-size (quality): no width/height/aspect (attribute,
            # CSS sizing class, or style), not decorative-marked
            # (alt="" or aria-hidden or role=presentation), not in a
            # demo/comparison slider. Deviations D-A/D-B, see the
            # calibration log: the design's M1 CSS-sizing alone leaves 6
            # imgs on tailwind; the demo clause and the alt=""-alone
            # marker close the gap on principled a11y grounds (empty alt
            # IS the standard decorative marker; a slider widget sizes
            # its own images via its container).
            _sized = bool(re.search(r"\b(width|height|aspect-ratio)\s*=", _tlow))
            if not _sized:
                _cm = re.search(r"class\s*=\s*[\"']([^\"']*)[\"']", _tag, re.I)
                if _cm:
                    for _tok in _cm.group(1).split():
                        if re.match(r"^(h|w|min-h|min-w|max-h|max-w|size|aspect)-", _tok):
                            _sized = True
                            break
                if not _sized and re.search(
                        r"style\s*=\s*[\"'][^\"']*(width|height)\s*:",
                        _tag, re.I):
                    _sized = True
            _decorative = bool(re.search(r"\balt\s*=\s*[\"']\s*[\"']", _tag)) \
                or "aria-hidden" in _tlow \
                or "role=\"presentation\"" in _tlow \
                or "role='presentation'" in _tlow
            if not _sized and not _decorative \
                    and not img_in_demo_context(text, _m.start()):
                add(by_id["img-no-size"], _ln, _line)
    if ext in UI_EXT:
        # M3: counting rules fire only when the absolute count reaches the
        # old threshold AND the density (markup-only count per 100 opening
        # tags) reaches the calibrated bar. Density bars in DENSITY_BARS.
        _tags = tag_count(text)
        _dens = (lambda n: n / _tags * 100) if _tags else (lambda n: 0.0)
        blur = count_outside(
            re.compile(r"backdrop-(blur|filter)|backdrop-filter\s*:\s*blur", re.I),
            text, spans)
        if blur > 2 and _dens(blur) >= DENSITY_BARS["glass-overuse"]:
            add(by_id["glass-overuse"], 1, f"{blur} backdrop blur surfaces")
        pills = count_outside(
            re.compile(r"rounded-full|border-radius\s*:\s*(9999px|50%)"),
            text, spans)
        if pills >= 6 and _dens(pills) >= DENSITY_BARS["pill-everything"]:
            add(by_id["pill-everything"], 1, f"{pills} pill radius uses")
        card_hits = [(m.group(2), m.start()) for m in re.finditer(
            r'class(Name)?\s*=\s*["\']([^"\']*(?:card|Card)[^"\']*)["\']', text)]
        counts = Counter(c for c, _ in card_hits)
        for cls, n in counts.most_common(3):
            if n >= 4:
                positions = [p for c, p in card_hits if c == cls]
                if distinct_card_content(text, positions):
                    continue
                add(by_id["identical-cards"], 1, f"class '{cls[:60]}' x{n}")
        # M1 nested-cards: a card component nested directly inside another
        # card component (same line, adjacent tags). BEM sub-elements and
        # the substring 'card' in a class name no longer count.
        if nested_card_pairs(text) >= 1:
            add(by_id["nested-cards"], 1, "card element directly inside a card element")
        # M6 eyebrow-chip: an eyebrow carrying a statistic is advisory;
        # a generic label stays purpose. Runs before the saas-2026-cluster
        # support check, which reads 'eyebrow-chip' from fired findings.
        for _ln, _snippet, _content in eyebrow_hits(text, lines, spans):
            add(by_id["eyebrow-chip"], _ln, _snippet,
                sev="advisory" if _content else "purpose")
        fades = len(re.findall(r"fade[-_ ]?up|FadeUp|data-aos", text, re.I))
        if fades >= 5:
            add(by_id["fade-up-everywhere"], 1, f"{fades} fade-up entrances")
        if "<title" in text.lower() and "og:image" not in text.lower():
            add(by_id["missing-og-image"], 1, "head has a title but no og:image")
        interactive = len(re.findall(r"<button|<a\s|onclick|addEventListener|@click|onClick", text))
        styled = "<style" in text.lower() or path.lower().endswith((".css", ".scss"))
        if interactive >= 3 and styled and not re.search(r":hover|:focus|hover:", text):
            add(by_id["no-hover-feedback"], 1, f"{interactive} interactive elements, no hover/focus feedback")
        js_interactive = len(re.findall(r"addEventListener|onclick|@click|onClick", text))
        if js_interactive >= 1 and not re.search(r"transition|animation|@keyframes|prefers-reduced-motion", text, re.I):
            add(by_id["no-motion"], 1, "JS interactivity with zero transition/animation")
        lower = text.lower()
        if ext in {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte"}:
            if "<h1" in lower and ("<button" in lower or "btn" in lower) and not any(
                    t in lower for t in ("<img", "<svg", "<video", "background-image", "<picture")):
                add(by_id["no-imagery"], 1, "headline and CTAs but zero imagery")
            heads = [re.sub(r"<[^>]+>", "", h).strip().lower()
                     for h in re.findall(r"<h2[^>]*>(.*?)</h2>", text, re.I | re.S)]
            groups = [["feature", "fitur", "keunggulan"], ["testimon", "testimoni", "kata mereka"],
                      ["pricing", "harga", "paket"], ["faq", "tanya", "pertanyaan"]]
            first = []
            for g in groups:
                idx = next((i for i, h in enumerate(heads) if any(k in h for k in g)), None)
                first.append(idx)
            present = [i for i in first if i is not None]
            if len(present) >= 3 and present == sorted(present):
                add(by_id["stock-section-order"], 1, "sections in stock template order")
        def distinct_vals(prop):
            vals = set()
            for v in re.findall(prop + r"\s*:\s*([^;}{]+)", text, re.I):
                vals.add(" ".join(v.strip().lower().split()))
            return vals
        radii = distinct_vals("border-radius")
        if len(radii) >= 5:
            add(by_id["radius-sprawl"], 1, f"{len(radii)} distinct border-radius values")
        shadows = {v for v in distinct_vals("box-shadow") if v != "none"}
        if len(shadows) >= 4:
            add(by_id["shadow-sprawl"], 1, f"{len(shadows)} distinct box-shadow values")
        sizes = distinct_vals("font-size")
        if len(sizes) >= 8:
            add(by_id["font-size-sprawl"], 1, f"{len(sizes)} distinct font-size values")
        tw_colors = count_outside(re.compile(
            r"\b(?:bg|text|border|ring|from|via|to|fill|stroke|divide|placeholder|outline|decoration|accent|caret|shadow)-"
            r"(?:slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\d{2,3}\b"),
            text, spans)
        if tw_colors >= 8 and _dens(tw_colors) >= DENSITY_BARS["tailwind-defaults"]:
            add(by_id["tailwind-defaults"], 1, f"{tw_colors} default Tailwind color utilities")
        # M1 lucide-stock: a name counts only in icon-component context --
        # a <Name> component tag, a NameIcon suffix, an import, a data-icon
        # attribute, or inside an <svg> opening tag that also names the
        # lucide library. Bare English words ('Bot abuse', 'Check all your
        # details') no longer count. The component/import checks stay
        # case-sensitive, as the original rule was.
        _lucide_names = {"Sparkles", "Zap", "Shield", "Rocket", "Star", "Check",
                         "ArrowRight", "Play", "Heart", "Globe", "Lock", "Users",
                         "BarChart3", "BarChart", "Settings", "Search", "Menu",
                         "ChevronRight", "Clock", "Award", "Target", "TrendingUp",
                         "Layers", "Database", "Cloud", "Bell", "Calendar",
                         "Mail", "Phone", "MapPin", "CreditCard", "ShoppingCart",
                         "Truck", "RefreshCw", "Headphones", "ThumbsUp",
                         "BadgeCheck", "Wand2", "Bot", "Cpu"}
        _svg_tags = [m.group(0) for m in re.finditer(r"<svg\b[^>]*>", text, re.I)
                     if "lucide" in m.group(0).lower()]
        lucide = set()
        for _name in _lucide_names:
            _ctx_rx = re.compile(
                r"<" + _name + r"\b|" + _name + r"Icon\b|import[^\n;]*\b" + _name + r"\b|"
                r"data-icon\s*=\s*[\"'][^\"']*" + _name)
            for _m in _ctx_rx.finditer(text):
                if not inside_spans(spans, _m.start()):
                    lucide.add(_name)
                    break
            if _name in lucide:
                continue
            for _svg in _svg_tags:
                if _name.lower() in _svg.lower():
                    lucide.add(_name)
                    break
        if len(lucide) >= 4:
            add(by_id["lucide-stock"], 1, f"{len(lucide)} stock lucide icons: {', '.join(sorted(lucide)[:6])}")
        # M4 centered-hero: the h1 itself or an ancestor within
        # CENTERED_HERO_DEPTH levels must carry a centering signal. A
        # 'text-center' scattered elsewhere in the file no longer counts.
        _centered = any(
            dist is not None and dist <= CENTERED_HERO_DEPTH
            for _pos, dist in h1_centering_distances(text))
        if _centered:
            add(by_id["centered-hero"], 1, "text-center + justify-center + h1")
        # M1 stock-font-pair: word boundaries on both names, and both must
        # appear in a font-loading context (font-family, @font-face, font
        # <link>). 'inter' inside 'pointer' / 'internationally' no longer
        # counts; 'sora' inside 'Sorani' no longer counts.
        for fa, fb in _font_pair_hits(text, spans):
            add(by_id["stock-font-pair"], 1, f"stock pairing: {fa} + {fb}")
            break
        low = text.lower()
        cream = any(h in low for h in ("#f7f5ef", "#f5f1e8", "#faf7f0", "#f6f1e7", "#f8f5ee", "#fff8ec"))
        ink = any(h in low for h in ("#1a1a18", "#111111", "#171717", "#1a1a1a", "#000000"))
        red = any(h in low for h in ("#c1271b", "#dc2626", "#e11d48", "#ff3b30", "#d92b2b"))
        saas_grad = bool(re.search(r"gradient[^;{}]*(#6366f1|#8b5cf6|#7c3aed)", low)) and \
            bool(re.search(r"gradient[^;{}]*(#3b82f6|#2563eb|#06b6d4)", low))
        if cream and ink and red:
            add(by_id["familiar-palette"], 1, "paper cream + ink black + single red: the stock anti-slop look")
        elif saas_grad:
            add(by_id["familiar-palette"], 1, "purple-to-blue gradient: the stock SaaS look")
        # Dark instrument cluster: no single tell proves it, the cluster does.
        # v1 trading dashboard passed the line rules yet read as a stock
        # dark dev-tool terminal: dark ground + mono everywhere + hairline
        # panels + letterspaced caps + one amber accent. Fire only when
        # at least 4 of the 5 signals are present, so a deliberate dark
        # instrument with its own identity does not trip it.
        dark_signals = []
        if any(h in low for h in ("#101418", "#0f1115", "#111418", "#101216", "#0d1117", "#0f1419", "#12161c", "#0d1216")):
            dark_signals.append("dark ground")
        mono_hits = len(re.findall(r"ibm plex mono|jetbrains mono|font-mono|monospace", low))
        if mono_hits >= 4:
            dark_signals.append(f"mono x{mono_hits}")
        hairline_hits = len(re.findall(r"1px solid|border:\s*1px|border-width\s*:\s*1px", low))
        if hairline_hits >= 3 and any(h in low for h in ("#232b33", "#1f2937", "#21262d", "#23272f", "#1e242e")):
            dark_signals.append(f"hairline panels x{hairline_hits}")
        caps_hits = len(re.findall(r"text-transform\s*:\s*uppercase", low)) + len(re.findall(r"letter-spacing\s*:\s*0\.0[4-9]em|letter-spacing\s*:\s*[1-9]px", low))
        if caps_hits >= 3:
            dark_signals.append(f"letterspaced caps x{caps_hits}")
        if any(h in low for h in ("#f5a524", "#f59e0b", "#eab308", "#d97706", "#fbbf24")):
            dark_signals.append("single amber accent")
        if len(dark_signals) >= 4:
            add(by_id["dark-instrument"], 1, f"stock dark dev-tool cluster ({len(dark_signals)}/5): {', '.join(dark_signals)}")
        tags = re.findall(r"</?([a-zA-Z][a-zA-Z0-9-]*)", text)
        if len(tags) > 40:
            divs = sum(1 for t in tags if t.lower() == "div")
            if divs / len(tags) > 0.45:
                add(by_id["div-soup"], 1, f"{divs}/{len(tags)} tags are div")
        important = len(re.findall(r"!important", text))
        if important >= 5:
            add(by_id["important-sprawl"], 1, f"{important} !important declarations")
        otp = len(re.findall(r"<input[^>]*maxlength\s*=\s*[\"']1[\"']", text, re.I))
        if otp >= 4:
            add(by_id["otp-boxes"], 1, f"{otp} single-character OTP boxes")
        if re.search(r"@keyframes|animation\s*:", text, re.I) and "prefers-reduced-motion" not in low:
            add(by_id["no-reduced-motion"], 1, "animations with no prefers-reduced-motion path")
        # M1 pure-black-white: #000/#fff count only in content-surface
        # context. Matches inside an <svg> span (logo fills like
        # fill="var(--customerLogoColor, #000)") or inside a fill=
        # attribute value are logo ink, not a chosen black/white surface.
        # A <style> block is NOT excluded: it defines the page's own
        # colors, which is exactly content-surface context (2026-12-06:
        # excluding it broke the absorbed-rules probe, whose #000/#fff
        # live in a <style> block).
        _bw_black = [m for m in re.finditer(
            r"#000000\b|#000\b|rgb\(\s*0\s*,\s*0\s*,\s*0\s*\)", text, re.I)
            if not inside_spans(svg_spans, m.start())
            and not re.search(r"fill\s*=\s*[\"'][^\"']*$",
                              text[max(0, m.start() - 80):m.start()], re.I)]
        _bw_white = [m for m in re.finditer(
            r"#ffffff\b|#fff\b|rgb\(\s*255\s*,\s*255\s*,\s*255\s*\)", text, re.I)
            if not inside_spans(svg_spans, m.start())
            and not re.search(r"fill\s*=\s*[\"'][^\"']*$",
                              text[max(0, m.start() - 80):m.start()], re.I)]
        if _bw_black and _bw_white:
            add(by_id["pure-black-white"], 1, "pure #000 and pure #fff in one surface")
        fams = set_outside(re.compile(
            r"\b(?:text|bg|border|ring|from|via|to|fill|stroke)-"
            r"(red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\d{2,3}\b"),
            text, spans)
        if len(fams) >= 4 and _dens(len(fams)) >= DENSITY_BARS["accent-sprawl"]:
            add(by_id["accent-sprawl"], 1, f"{len(fams)} accent families: {', '.join(sorted(fams))}")
        arbitrary = count_outside(
            re.compile(r"-\[\d+(\.\d+)?(px|rem|em|%)\]"), text, spans)
        if arbitrary >= 8 and _dens(arbitrary) >= DENSITY_BARS["arbitrary-values"]:
            add(by_id["arbitrary-values"], 1, f"{arbitrary} arbitrary pixel values")
        webgl = ("getcontext" in low and "webgl" in low) or "webglrenderer" in low
        if webgl and "requestanimationframe" in low and "prefers-reduced-motion" not in low and "matchmedia" not in low:
            add(by_id["webgl-no-reduced-motion"], 1, "WebGL render loop with no prefers-reduced-motion path")
        thanks_copy = re.search(
            r"thank you|thanks|terima kasih|berhasil terkirim|pesan terkirim|message sent|successfully (sent|submitted)|we('ll| will) be in touch",
            low)
        network = ("fetch(" in text or "xmlhttprequest" in low or "axios" in low
                   or "$.ajax" in text or "sendbeacon" in low)
        if "preventdefault" in low and thanks_copy and not network:
            add(by_id["fake-form-thanks"], 1, "form says thanks without sending anything")
        serif_display = any(s in low for s in (
            "playfair", "fraunces", "instrument serif", "source serif", "noto serif",
            "libre baskerville", "eb garamond", "cormorant", "font-serif"))
        terracotta = any(h in low for h in (
            "#c05621", "#c2410c", "#9a3412", "#b4552d", "#a0522d", "#c66a3d", "#a44a24", "#b45309"))
        if serif_display and terracotta and cream:
            add(by_id["serif-terracotta"], 1, "serif display + terracotta accent + cream ground")
        # 2026 AI-startup SaaS cluster: the converged 2026 default is a
        # palette core (cream ground + terracotta accent + serif display)
        # PLUS stock supporting signals. The core alone is not slop - a
        # deliberate cream page with its own serif has only 2 of the 3
        # core legs and no support, and a real SaaS page has the support
        # signals but none of the core. Fire only when the full core is
        # present AND >= 2 support signals converge, so neither a
        # deliberate cream background nor a stock SaaS layout trips it
        # on its own.
        if serif_display and terracotta and cream:
            fired = {f["rule"] for f in findings}
            support = []
            if "stock-font-pair" in fired:
                support.append("stock font pair")
            if "centered-hero" in fired:
                support.append("centered hero")
            if "buzzword" in fired:
                support.append("buzzwords")
            if saas_grad:
                support.append("purple-blue gradient")
            if "bento-grid" in fired:
                support.append("bento grid")
            if "gradient-blob" in fired:
                support.append("gradient blob")
            if "count-up-stats" in fired:
                support.append("count-up stats")
            if "eyebrow-chip" in fired:
                support.append("eyebrow chip")
            if len(support) >= 2:
                add(by_id["saas-2026-cluster"], 1,
                    f"2026 SaaS cluster (support {len(support)}/8): {', '.join(support)}")
        hover_styled = ":hover" in low or "hover:" in low
        focus_styled = ":focus" in low or "focus:" in low or "focus-visible:" in low
        if interactive >= 3 and styled and hover_styled and not focus_styled:
            add(by_id["no-focus-visible"], 1, "hover states styled but no focus style anywhere")
        disabled_styled = (":disabled" in low or "[disabled]" in low or "disabled:" in low
                           or "aria-disabled" in low)
        if styled and re.search(r"<(button|input|select|textarea)\b[^>]*\bdisabled\b", text, re.I) and not disabled_styled:
            add(by_id["no-disabled-state"], 1, "disabled controls in markup with no disabled styling")
        section_pads = [" ".join(v.strip().lower().split()) for v in
                        re.findall(r"\bsection[^{]*\{[^}]*?padding\s*:\s*([^;}{]+)", text, re.I)]
        if len(section_pads) >= 4 and len(set(section_pads)) == 1:
            add(by_id["monotonous-spacing"], 1,
                f"{len(section_pads)} sections all padded '{section_pads[0]}'")
        pointer_move = "pointermove" in low or "mousemove" in low
        if pointer_move and ".style" in text and "requestanimationframe" not in low:
            add(by_id["pointer-no-raf"], 1, "pointermove writes styles without requestAnimationFrame")
        # Second-wave dose rules (v2.0.0). Eyebrow density counts
        # eyebrow-labelled elements against h2 headings: at least 4
        # labels and at least as many labels as headings means the
        # label stamps every section. One kicker over the hero stays
        # eyebrow-chip territory.
        eyebrows = len(re.findall(
            r"class(Name)?\s*=\s*[\"'][^\"']*\b(eyebrow|kicker|overline)\b",
            text, re.I))
        h2_count = len(re.findall(r"<h2\b", text, re.I))
        if eyebrows >= 4 and h2_count >= 3 and eyebrows >= h2_count:
            add(by_id["eyebrow-density"], 1,
                f"{eyebrows} eyebrow labels over {h2_count} headings")
        # Radius monotony: many radius declarations, one distinct
        # non-zero value. The opposite failure of radius-sprawl.
        # Pill values are excluded; pill-everything owns those.
        radius_decls = [" ".join(v.strip().lower().split()) for v in
                        re.findall(r"border-radius\s*:\s*([^;}{]+)", text, re.I)]
        radius_decls = [v for v in radius_decls
                        if v not in ("0", "0px") and "999" not in v and v != "50%"]
        rounded_classes = re.findall(
            r"\brounded-(sm|md|lg|xl|2xl|3xl)\b", text)
        if len(radius_decls) >= 8 and len(set(radius_decls)) == 1:
            add(by_id["radius-monotony"], 1,
                f"{len(radius_decls)} border-radius declarations, all '{radius_decls[0]}'")
        elif len(rounded_classes) >= 8 and len(set(rounded_classes)) == 1:
            add(by_id["radius-monotony"], 1,
                f"{len(rounded_classes)} rounded-{rounded_classes[0]} classes, no other radius step")
        # Centered everything: centering signals dominate and left
        # alignment barely exists. A centered hero alone is
        # centered-hero; this is the whole page refusing an edge.
        center_signals = len(re.findall(
            r"text-align\s*:\s*center|text-center\b", text, re.I))
        left_signals = len(re.findall(
            r"text-align\s*:\s*left|text-left\b", text, re.I))
        if center_signals >= 8 and left_signals <= 1:
            add(by_id["centered-everything"], 1,
                f"{center_signals} centering signals, {left_signals} left-aligned")
        if ext in {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte"}:
            label_fors = set(re.findall(r"<label[^>]*\bfor\s*=\s*[\"']([^\"']+)[\"']", text, re.I))
            label_spans = [(m.start(), m.end())
                           for m in re.finditer(r"<label\b.*?</label\s*>", text, re.I | re.S)]
            for m in re.finditer(r"<(input|select|textarea)\b[^>]*>", text, re.I):
                tag = m.group(0)
                tlow = tag.lower()
                if m.group(1).lower() == "input" and re.search(
                        r"type\s*=\s*[\"'](hidden|submit|button|reset|image)[\"']", tlow):
                    continue
                # M6 input-no-label: a non-user-facing control does not
                # fire -- an internal tabindex="-1" input, or a control
                # inside an aria-hidden subtree.
                if re.search(r"tabindex\s*=\s*[\"']-1[\"']", tlow):
                    continue
                if hidden and inside_spans(hidden, m.start()):
                    continue
                if "aria-label" in tlow:
                    continue
                idm = re.search(r"\bid\s*=\s*[\"']([^\"']+)[\"']", tag, re.I)
                if idm and idm.group(1) in label_fors:
                    continue
                if any(s <= m.start() < e for s, e in label_spans):
                    continue
                line_no = text.count("\n", 0, m.start()) + 1
                add(by_id["input-no-label"], line_no,
                    lines[line_no - 1] if line_no - 1 < len(lines) else tag)
    if ext in COPY_EXT:
        # M1 triad-copy: count only triads whose three items are all
        # adjectives (TRIAD_ADJECTIVES), in visible copy only (M2).
        triads = 0
        for _m in re.finditer(
                r"\b([A-Za-z][\w-]*),\s+([A-Za-z][\w-]*),\s+and\s+([A-Za-z][\w-]*)\b",
                text):
            if spans and inside_spans(spans, _m.start()):
                continue
            if all(_w.lower() in TRIAD_ADJECTIVES
                   for _w in (_m.group(1), _m.group(2), _m.group(3))):
                triads += 1
        if triads >= 3:
            add(by_id["triad-copy"], 1, f"{triads} adjective triads")
        # Middle-dot meta (v2.0.0): separator-built meta lines
        # repeated. Counted outside excluded spans so code and style
        # content never counts as copy.
        dot_meta = count_outside(re.compile(r"\s·\s|&middot;"), text, spans)
        if dot_meta >= 6:
            add(by_id["middle-dot-meta"], 1,
                f"{dot_meta} middle-dot meta separators")
        # M2+M5 slop-word: hits in visible copy only; purpose above the
        # dose bar, advisory below.
        _slop_hits, _slop_forms, _slop_occ = slop_word_hits(text, lines, spans)
        if _slop_hits:
            _words = visible_words(text, spans)
            _sev = dose_severity("slop-word", _slop_forms, _slop_occ, _words)
            for line_no, snippet in _slop_hits:
                add(by_id["slop-word"], line_no, snippet, sev=_sev)
        for line_no, snippet in brand_word_hits(text, lines):
            add(by_id["copy-brand-word"], line_no, snippet)
        # M1 placeholder-identity ('Your Company' helper) and trusted-by
        # ('backed by' helper): the line-loop regex covers the other
        # alternatives; the helpers cover the context-sensitive ones.
        for line_no, snippet in your_company_hits(text, lines, spans):
            add(by_id["placeholder-identity"], line_no, snippet)
        for line_no, snippet in backed_by_hits(text, lines, spans):
            add(by_id["trusted-by"], line_no, snippet)
        # M6 fake-proof: claims in the site's own voice only.
        for line_no, snippet in fake_proof_hits(text, lines, spans):
            add(by_id["fake-proof"], line_no, snippet)
    if ext in {".jsx", ".tsx", ".js", ".ts"}:
        if "useEffect" in text and "fetch(" in text and "AbortController" not in text:
            add(by_id["useeffect-fetch"], 1, "useEffect + fetch( with no AbortController")
    if ext in {".jsx", ".tsx", ".js", ".ts", ".vue", ".svelte"}:
        inline_styles = len(re.findall(r"style=\{\{", text))
        if inline_styles >= 6:
            add(by_id["inline-style"], 1, f"{inline_styles} inline style objects")
    if ext in CODE_EXT:
        generic = len(re.findall(r"\b(data|item|temp|tmp|helper|utils|manager|handler|result|value|obj)\b", text))
        words = max(len(re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", text)), 1)
        if generic >= 25 and generic / words > 0.06:
            add(by_id["generic-name"], 1, f"{generic} generic identifiers")
        norm = [re.sub(r"\s+", " ", ln.strip()) for ln in lines]
        norm = [ln for ln in norm if len(ln) > 3 and not ln.startswith(("//", "#", "*", "import", "from"))]
        seen = {}
        dup = 0
        for i in range(len(norm) - 5):
            block = tuple(norm[i:i + 6])
            if block in seen:
                dup += 1
            seen[block] = i
        if dup >= 1:
            add(by_id["duplicate-block"], 1, f"{dup} repeated 6-line blocks")
        if len(lines) > 600:
            add(by_id["long-file"], 1, f"{len(lines)} lines")
        code_lines = [ln for ln in lines if ln.strip()]
        comment_lines = [ln for ln in code_lines if ln.strip().startswith(("//", "#", "*", "/*"))]
        if len(code_lines) > 40 and len(comment_lines) / len(code_lines) > 0.45:
            add(by_id["comment-density"], 1, f"{len(comment_lines)}/{len(code_lines)} comment lines")

    # De-duplicate identical rule+line, cap repeats per rule at 5
    seen_keys = set()
    capped = []
    per_rule = Counter()
    for f in findings:
        key = (f["rule"], f["line"], f["snippet"])
        if key in seen_keys or per_rule[f["rule"]] >= 5:
            continue
        seen_keys.add(key)
        per_rule[f["rule"]] += 1
        capped.append(f)
    return {"path": path, "findings": capped}


def main(argv):
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    if "--list-rules" in argv:
        for r in RULES:
            print(f"{r[0]}\t{r[1]}\t{r[2]}\t{layer_of(r[2])}\t{r[5]}")
        print(f"\n{len(RULES)} rules.")
        return 0
    as_json = "--json" in argv
    score_only = "--score-only" in argv
    baseline_path = None
    fail_over = None
    paths = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--baseline" and i + 1 < len(argv):
            baseline_path = argv[i + 1]
            i += 2
        elif a == "--fail-over" and i + 1 < len(argv):
            try:
                fail_over = int(argv[i + 1])
            except ValueError:
                print("error: --fail-over needs an integer", file=sys.stderr)
                return 1
            i += 2
        elif a.startswith("--"):
            i += 1
        else:
            paths.append(a)
            i += 1
    if not paths:
        print(__doc__)
        return 1
    try:
        files = list(iter_files(paths))
    except FileNotFoundError as e:
        print(f"error: not found: {e}", file=sys.stderr)
        return 1
    results = [scan_file(f) for f in files]

    def finding_key(path, f):
        try:
            rel = os.path.relpath(path)
        except ValueError:
            rel = path
        return f"{rel}|{f['rule']}|{f['line']}|{f['snippet']}"

    new_only = False
    if baseline_path:
        current_keys = {finding_key(r["path"], f) for r in results for f in r["findings"]}
        if not os.path.exists(baseline_path):
            with open(baseline_path, "w", encoding="utf-8") as fh:
                json.dump({"keys": sorted(current_keys)}, fh, indent=2)
            print(f"baseline written: {baseline_path} ({len(current_keys)} findings recorded)")
            return 0
        try:
            base = set(json.load(open(baseline_path, encoding="utf-8")).get("keys", []))
        except (OSError, json.JSONDecodeError) as e:
            print(f"error: cannot read baseline: {e}", file=sys.stderr)
            return 1
        for r in results:
            r["findings"] = [f for f in r["findings"] if finding_key(r["path"], f) not in base]
        new_only = True

    all_findings = [f for r in results for f in r["findings"]]
    raw = sum(SEVERITY_WEIGHT[f["severity"]] for f in all_findings)
    score = min(100, raw)  # 0 clean, 100 saturated slop
    blocking = [f for f in all_findings if f["severity"] in ("hard", "purpose")]
    if fail_over is not None and score > fail_over:
        blocking = blocking or all_findings or [{"severity": "quality"}]
    if as_json:
        print(json.dumps({"score": score, "files": len(results),
                          "findings": len(all_findings), "results": results}, indent=2))
    elif score_only:
        print(score)
    else:
        for r in results:
            if r.get("error"):
                print(f"{r['path']}: ERROR {r['error']}")
                continue
            if not r["findings"]:
                continue
            print(f"\n{r['path']}")
            delivery = [f for f in r["findings"] if f["severity"] in DELIVERY_SEVERITIES]
            style = [f for f in r["findings"] if f["severity"] not in DELIVERY_SEVERITIES]
            if delivery:
                print("  Delivery artifacts (evidence the page was AI-delivered):")
                for f in sorted(delivery, key=lambda x: x["line"]):
                    print(f"    L{f['line']} [{f['severity']}] {f['rule']}: {f['message']}")
                    print(f"        {f['snippet']}")
            if style:
                print("  Style warnings (reads as generated, justify or change):")
                for f in sorted(style, key=lambda x: x["line"]):
                    print(f"    L{f['line']} [{f['severity']}] {f['rule']}: {f['message']}")
                    print(f"        {f['snippet']}")
        by_sev = Counter(f["severity"] for f in all_findings)
        by_layer = Counter(f["layer"] for f in all_findings)
        scope_note = " new against baseline," if new_only else ""
        print(f"\nSlop score: {score}/100 across {len(results)} files,{scope_note} "
              f"{len(all_findings)} findings "
              f"(hard {by_sev.get('hard',0)}, purpose {by_sev.get('purpose',0)}, "
              f"quality {by_sev.get('quality',0)}, advisory {by_sev.get('advisory',0)}) "
              f"[delivery {by_layer.get('delivery',0)}, style {by_layer.get('style',0)}]")
        print("A finding is not a verdict. Justify it in one line or change it.")
    return 2 if blocking else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
