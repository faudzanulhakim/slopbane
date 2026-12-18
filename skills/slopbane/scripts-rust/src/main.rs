// slopbane: fast deterministic anti-slop scanner (Rust).
// Same rules, scoring and exit codes as slopbane.py and the Go build,
// plus parallel scanning, an incremental content-hash cache, and SARIF output.
//
// Usage:
//   slopbane <file-or-dir> [...]      scan, human report
//   slopbane --json <path>            machine readable
//   slopbane --sarif <path>           SARIF 2.1.0 for code scanning
//   slopbane --list-rules             print the rule catalog
//   slopbane --score-only <path>      print only the score
//   slopbane --baseline base.json <path>
//   slopbane --fail-over 40 <path>
//   slopbane --jobs 8 <path>          worker count (default: CPUs)
//   slopbane --cache cache.json <path>  incremental scan cache
//
// Exit codes: 0 = no blocking findings, 2 = blocking findings, 1 = scan error.
// Suppress one rule in a file with a comment: slopbane-disable <rule-id>: <reason> (legacy slop-disable and untemplated-disable still work)

use regex::Regex;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashMap, HashSet};
use std::path::{Path, PathBuf};
use std::process::exit;
use std::sync::{mpsc, Arc, Mutex, OnceLock};

const VERSION: &str = "1.1.1";
const RULES_VERSION: &str = "147r-v1";

const UI_EXT: &[&str] = &[".html", ".htm", ".css", ".jsx", ".tsx", ".js", ".ts", ".vue", ".svelte"];
const COPY_EXT: &[&str] = &[".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".md"];
const CODE_EXT: &[&str] = &[
    ".html", ".htm", ".css", ".jsx", ".tsx", ".js", ".ts", ".vue", ".svelte", ".py", ".go", ".rs",
    ".php", ".rb", ".java", ".kt", ".swift",
];
const COPY_OR_CODE: &[&str] = &[
    ".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".md", ".css", ".js", ".ts", ".py", ".go",
    ".rs", ".php", ".rb", ".java", ".kt", ".swift",
];
const TS_EXT: &[&str] = &[".ts", ".tsx"];
const PATCH_EXT: &[&str] = &[".py", ".js", ".ts"];
const JSX_EXT: &[&str] = &[".jsx", ".tsx", ".js", ".ts", ".vue", ".svelte"];
const EFFECT_EXT: &[&str] = &[".jsx", ".tsx", ".js", ".ts"];

const SKIP_DIRS: &[&str] = &["node_modules", ".git", "dist", "build", ".next", "__pycache__", "vendor"];

fn severity_weight(sev: &str) -> i64 {
    match sev {
        "hard" => 10,
        "purpose" => 5,
        "quality" => 3,
        _ => 1,
    }
}

// Layer of a finding: delivery = evidence the page was AI-delivered
// (blocks the gate), style = reads as generated (advisory). Derived
// from severity so no rule needs a second severity-like label.
fn layer_of(sev: &str) -> &'static str {
    match sev {
        "hard" | "purpose" => "delivery",
        _ => "style",
    }
}

type CheckFn = fn(&str) -> bool;

struct Rule {
    id: &'static str,
    category: &'static str,
    severity: &'static str,
    scopes: &'static [&'static str],
    pattern: &'static str,
    message: &'static str,
    check: Option<CheckFn>,
}

fn rx(p: &str) -> Regex {
    Regex::new(&format!("(?i){p}")).expect("bad regex")
}

fn video_segments(line: &str) -> Vec<&str> {
    let bytes = line.as_bytes();
    let needle = b"<video";
    let mut segs = Vec::new();
    let mut i = 0;
    while i + needle.len() <= bytes.len() {
        if bytes[i..i + needle.len()].eq_ignore_ascii_case(needle) {
            let tail = &line[i..];
            let seg = match tail.find('>') {
                Some(end) => &tail[..end],
                None => tail,
            };
            segs.push(seg);
            i += if seg.is_empty() { 1 } else { seg.len() };
        } else {
            i += 1;
        }
    }
    segs
}

fn rules() -> &'static Vec<Rule> {
    static RULES: OnceLock<Vec<Rule>> = OnceLock::new();
    RULES.get_or_init(|| {
        vec![
            Rule { id: "ai-gradient", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: r"(linear|radial|conic)-gradient\([^)]*(purple|violet|fuchsia|#8b5cf6|#a855f7|#6366f1|#3b82f6)[^)]*(blue|cyan|pink|#3b82f6|#06b6d4|#ec4899)", message: "blue-purple family gradient as primary treatment", check: None },
            Rule { id: "gradient-text", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: r"background-clip\s*:\s*text|bg-clip-text", message: "gradient text, emphasis should come from weight or size", check: None },
            Rule { id: "glass-overuse", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: "", message: "backdrop blur on more than 2 surfaces", check: None },
            Rule { id: "glow-shadow", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: r"box-shadow\s*:[^;]*(0\s+0\s+\d+px|glow)|shadow-\[0_0_", message: "zero-offset glow shadow", check: None },
            Rule { id: "pill-everything", category: "ui", severity: "quality", scopes: UI_EXT, pattern: "", message: "pill radius (9999px / rounded-full) on many unrelated elements", check: None },
            Rule { id: "centered-hero", category: "ui", severity: "quality", scopes: UI_EXT, pattern: r"(<h1[^>]*text-align\s*:\s*center|h1\s*\{[^}]*text-align\s*:\s*center|\.hero[^{]*\{[^}]*text-align\s*:\s*center)", message: "centered hero stack (badge, headline, sub, CTAs) - the stock landing template", check: None },
            Rule { id: "no-imagery", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "headline and CTAs but zero imagery (no img, svg, video, or background image)", check: None },
            Rule { id: "stock-section-order", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "sections in stock template order (features, testimonials, pricing, FAQ)", check: None },
            Rule { id: "radius-sprawl", category: "ui", severity: "quality", scopes: UI_EXT, pattern: "", message: "many distinct border-radius values, no radius scale", check: None },
            Rule { id: "shadow-sprawl", category: "ui", severity: "quality", scopes: UI_EXT, pattern: "", message: "many distinct box-shadow values, no elevation scale", check: None },
            Rule { id: "font-size-sprawl", category: "ui", severity: "quality", scopes: UI_EXT, pattern: "", message: "many distinct font-size values, no type scale", check: None },
            Rule { id: "side-tab", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: r"border-(left|right)\s*:\s*[2-9]px|border-l-[248]", message: "colored side stripe on a card or row", check: None },
            Rule { id: "eyebrow-chip", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: "", message: "pill or kicker parked above the headline", check: None },
            Rule { id: "numbered-sections", category: "ui", severity: "advisory", scopes: COPY_EXT, pattern: r">\s*0[123]\s*/\s*[^0-9<]|>\s*0[123]\s*</", message: "decorative 01 / 02 / 03 section numbers", check: None },
            Rule { id: "hero-metric", category: "ui", severity: "advisory", scopes: COPY_EXT, pattern: r"(10K\+|99\.9%|500M\+|120\+|\d+K\+\s*(users|customers))", message: "hero metric or stat without a source in the file", check: None },
            Rule { id: "identical-cards", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: "", message: "same card class repeated 4+ times with icon, heading, text shape", check: None },
            Rule { id: "nested-cards", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: "", message: "card inside a card (same container class nested)", check: None },
            Rule { id: "sparkle-icon", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: r"(Sparkles|Wand2|Magic|Bot|Cpu|Zap|Star|Diamond|Rocket|Orb)\b.{0,30}(icon|Icon|size)|<(Sparkles|Wand2|Bot|Zap|Rocket)\b", message: "generic AI glyph used as a feature icon", check: None },
            Rule { id: "emoji-icon", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: "[\u{1F300}-\u{1FAFF}\u{2728}\u{1F680}\u{26A1}\u{1F512}\u{2705}]", message: "emoji standing in for an icon or decoration", check: None },
            Rule { id: "bounce-easing", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"cubic-bezier\([^)]*1\.[5-9]|\bbounce\b|\belastic\b|animate-bounce", message: "bounce or overshoot easing", check: None },
            Rule { id: "fade-up-everywhere", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "same fade-up entrance repeated on many blocks", check: None },
            Rule { id: "marquee", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"marquee|animate-\[marquee", message: "infinite marquee strip", check: None },
            Rule { id: "pulsing-dot", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"animate-ping|pulsing-dot", message: "pulsing status dot decoration", check: None },
            Rule { id: "mono-costume", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"font-mono[^>]{0,80}(heading|title|h1|h2)|<h[12][^>]*font-mono", message: "monospace used as a technical costume on headings", check: None },
            Rule { id: "overused-font", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "default AI font stack with no brand reason in file", check: Some(|line: &str| {
                // Mirror Python's negative lookahead (?!.*(fallback|brand)):
                // "fallback"/"brand" only count AFTER the font name on the
                // line, not before it. Try every font match, like re.search.
                for m in font_rx().find_iter(line) {
                    let rest = line[m.end()..].to_lowercase();
                    if !rest.contains("fallback") && !rest.contains("brand") {
                        return true;
                    }
                }
                false
            }) },
            Rule { id: "tiny-text", category: "ui", severity: "quality", scopes: UI_EXT, pattern: r"font-size\s*:\s*(1[01]|[0-9])px|text-\[(1[01]|[0-9])px\]", message: "text under 12px", check: None },
            Rule { id: "wide-tracking-caps", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"letter-spacing\s*:\s*0\.[2-9]em|tracking-\[0\.[2-9]em\]", message: "extreme letter spacing on labels", check: None },
            Rule { id: "grid-background", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"background-image\s*:[^;]*(linear-gradient\([^)]*1px[^)]*\)\s*,?\s*){2}|bg-grid|dot-grid", message: "grid or dot pattern background", check: None },
            Rule { id: "dead-control", category: "ui", severity: "hard", scopes: UI_EXT, pattern: r#"href\s*=\s*["']#["']|href\s*=\s*["']javascript:void|onClick\s*=\s*\{\s*\(\s*\)\s*=>\s*\{\s*\}\s*\}|onclick\s*=\s*["']\s*["']"#, message: "link or button that does nothing", check: None },
            Rule { id: "clickable-div", category: "ui", severity: "hard", scopes: UI_EXT, pattern: r"<(div|span)[^>]*onClick", message: "clickable div or span instead of a button or link", check: None },
            Rule { id: "img-no-alt", category: "a11y", severity: "hard", scopes: UI_EXT, pattern: "", message: "image without alt", check: None },
            Rule { id: "img-no-size", category: "ui", severity: "quality", scopes: UI_EXT, pattern: "", message: "image without width, height or aspect ratio", check: None },
            Rule { id: "outline-none", category: "a11y", severity: "hard", scopes: UI_EXT, pattern: "", message: "focus outline removed", check: Some(|line: &str| {
                // Mirror Python's (?!.*focus): "focus" only counts AFTER
                // the outline declaration on the line, not before it.
                for m in outline_rx().find_iter(line) {
                    let rest = line[m.end()..].to_lowercase();
                    if !rest.contains("focus") {
                        return true;
                    }
                }
                false
            }) },
            Rule { id: "gray-on-color", category: "a11y", severity: "advisory", scopes: UI_EXT, pattern: r"text-(gray|slate|zinc)-[34]00[^>]{0,120}bg-(blue|purple|indigo|violet|pink|red|green)", message: "gray text on a colored surface", check: None },
            Rule { id: "tailwind-defaults", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: "", message: "default Tailwind palette utilities dominate, no brand palette", check: None },
            Rule { id: "shadcn-defaults", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"--(background|foreground|card|popover|primary|secondary|muted|accent|destructive|border|input|ring)\s*:\s*[\d.]+ [\d.]+%|bg-background|text-foreground|border-border|bg-card|text-muted-foreground", message: "stock shadcn design tokens shipped unchanged", check: None },
            Rule { id: "lucide-stock", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "stock lucide icon set used as the visual identity", check: None },
            Rule { id: "gradient-border", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r#"p-\[1px\][^"']*bg-gradient|bg-gradient[^"']*p-\[1px\]"#, message: "gradient border trick on cards or buttons", check: None },
            Rule { id: "stock-photo", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: r"images\.unsplash\.com|picsum\.photos|placehold\.co|via\.placeholder|source\.unsplash", message: "stock photo service URL shipped as product imagery", check: None },
            Rule { id: "centered-hero", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "centered hero with centered buttons, the default generated hero", check: None },
            Rule { id: "stock-font-pair", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "stock AI font pairing shipped as the type system", check: None },
            Rule { id: "familiar-palette", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "familiar stock palette combo (paper/ink/red or SaaS purple-blue gradient)", check: None },
            Rule { id: "dark-instrument", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: "", message: "stock dark dev-tool look: dark ground + mono everywhere + hairline panels + letterspaced caps + single amber accent", check: None },
            Rule { id: "em-dash", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: "—", message: "em dash in copy", check: None },
            Rule { id: "buzzword", category: "copy", severity: "purpose", scopes: COPY_EXT, pattern: r"\b(AI[- ]Powered|Next[- ]Gen(eration)?|Revolutionary|Seamless(ly)?|Cutting[- ]Edge|Game[- ]Changer|Supercharge|Unlock|Elevate|Empower|Effortless|Ultimate|Powerful|Intelligent|Delve|Leverage|Robust|Streamline)\b", message: "marketing buzzword with no specific claim", check: None },
            Rule { id: "slop-word", category: "copy", severity: "purpose", scopes: COPY_EXT, pattern: "", message: "model-written slop word with no specific claim (45 forms not covered by buzzword)", check: None },
            Rule { id: "stock-phrase", category: "copy", severity: "purpose", scopes: COPY_EXT, pattern: r"in today'?s (digital|modern|ever-changing|busy)|unlock the potential|harness the power|the future of [a-z]+ is (here|now)|join (thousands|millions|hundreds) of|trusted by (teams|businesses|companies|brands|people) (worldwide|everywhere|around the world)|ready to (transform|take your|elevate|level up)|ever-evolving|one-stop shop|take (it|your [a-z]+|things) to the next level|\b(it'?s|this is|we'?re|we are) not just (a|an|another)\b|\bnot only\b[^.!?]{1,60}\bbut also\b|let'?s dive in|\bit'?s (important|worth) (to note|noting)\b|\b(in|with) just a few clicks\b|\bwe'?ve got you covered\b|\bthe possibilities are endless\b|\bat your fingertips\b|\b[a-z]+ made (simple|easy)\b", message: "stock phrase that fits any business, say what this business does instead", check: None },
            Rule { id: "copy-residue", category: "copy", severity: "hard", scopes: COPY_EXT, pattern: r"\bcertainly!|\bi hope this helps\b|\bas an ai\b|\[insert\b|\[NEED\b[^\]]*\]?|\{\{\s*[\w.]+\s*\}\}|\bgreat question!", message: "chatbot residue, a template token or a [NEED] left on the page", check: None },
            Rule { id: "copy-brand-word", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: "", message: "the brand name holds a listed slop word, read as the name not the copy", check: None },
            Rule { id: "generic-cta", category: "copy", severity: "purpose", scopes: COPY_EXT, pattern: r">\s*(Get Started|Learn More|Try Now|Explore|Discover|Click Here|Submit)\s*<", message: "generic call to action", check: None },
            Rule { id: "why-us-heading", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: r">\s*(Kenapa (kami|memilih|pilih)|Why (choose us|us))\b", message: "generic why-us heading, name the brand or the specific reason instead", check: None },
            Rule { id: "fake-strikethrough", category: "copy", severity: "quality", scopes: COPY_EXT, pattern: r"(<s>|<del>)[^<]{0,40}(Rp|\$|€)|harga-coret|was-price|old-price", message: "strikethrough was-price, discounts must be computed not faked", check: None },
            Rule { id: "generic-section-heading", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: r"<h[23][^>]*>\s*(Our Features|What Our (Clients|Customers) Say|Frequently Asked Questions|Fitur Kami|Pertanyaan yang Sering Diajukan|Layanan Kami)\b", message: "stock section heading verbatim, name the section after its actual content", check: None },
            Rule { id: "fake-proof", category: "copy", severity: "hard", scopes: COPY_EXT, pattern: "", message: "compliance or performance claim, verify evidence", check: None },
            Rule { id: "lorem", category: "copy", severity: "hard", scopes: COPY_OR_CODE, pattern: r"lorem ipsum|dolor sit amet", message: "lorem ipsum placeholder shipped as content", check: None },
            Rule { id: "aphoristic-cadence", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: r"\b(Not just|More than just|It'?s not about|This is where|Welcome to the future)\b", message: "aphoristic AI sentence cadence", check: None },
            Rule { id: "ai-opener", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: r"(In today's fast-paced|Whether you're|Say goodbye to|Unlock the power|Look no further|Welcome to the future of|Everything you need to|Designed with you in mind|Built for (modern )?teams|to the next level)", message: "AI sentence opener, interchangeable with any product", check: None },
            Rule { id: "triad-copy", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: "", message: "adjective triads repeated, the generated cadence", check: None },
            Rule { id: "banner-comment", category: "code", severity: "purpose", scopes: CODE_EXT, pattern: r"(//|#|/\*)\s*(={3,}|-{3,}|#{3,}|/\*{3,})", message: "decorative banner comment", check: None },
            Rule { id: "step-narration", category: "code", severity: "advisory", scopes: CODE_EXT, pattern: r"(//|#)\s*(Step \d+|First,|Next,|Finally,|Then,)", message: "step by step workflow narration in comments", check: None },
            Rule { id: "empty-label-comment", category: "code", severity: "advisory", scopes: CODE_EXT, pattern: r"(//|#)\s*(Main logic|Core logic|Business logic|Helper function|Entry point|Error handling)\s*$", message: "empty label comment", check: None },
            Rule { id: "vague-todo", category: "code", severity: "advisory", scopes: CODE_EXT, pattern: r"(TODO|FIXME)\s*:?\s*(improve|fix|optimize|refactor|later|more)?\s*$", message: "vague TODO with no task", check: None },
            Rule { id: "console-log", category: "code", severity: "quality", scopes: CODE_EXT, pattern: r"console\.(log|debug)\(|print\(.*(debug|test|here)", message: "debug output left in code", check: None },
            Rule { id: "empty-catch", category: "code", severity: "hard", scopes: CODE_EXT, pattern: r"catch\s*(\(\s*\)|\(\s*[^)_\s][^)]*\))?\s*\{\s*\}|except[^:]*:\s*(pass|\.\.\.)\s*$", message: "empty catch or except that swallows errors", check: None },
            Rule { id: "any-type", category: "code", severity: "quality", scopes: TS_EXT, pattern: r":\s*any\b|as any\b", message: "any type escape hatch", check: None },
            Rule { id: "generic-name", category: "code", severity: "advisory", scopes: CODE_EXT, pattern: "", message: "generic identifiers (data, item, temp, helper, utils, manager) dominate", check: None },
            Rule { id: "mock-in-prod", category: "code", severity: "purpose", scopes: CODE_EXT, pattern: r"\b(mockData|fakeData|dummyData|sampleData|placeholderData|hardcoded)\b", message: "mock or placeholder data wired as if real", check: None },
            Rule { id: "patch-script", category: "code", severity: "quality", scopes: PATCH_EXT, pattern: r#"\.replace\(\s*['"][^'"]*['"]\s*,\s*['"]|str\.replace\("#, message: "possible file or CSS patching by string replacement, verify intent", check: None },
            Rule { id: "duplicate-block", category: "code", severity: "quality", scopes: CODE_EXT, pattern: "", message: "same 6-line block repeated, copy paste instead of reuse", check: None },
            Rule { id: "long-file", category: "code", severity: "advisory", scopes: CODE_EXT, pattern: "", message: "file over 600 lines, check for a template monolith", check: None },
            Rule { id: "comment-density", category: "code", severity: "advisory", scopes: CODE_EXT, pattern: "", message: "comment on nearly every line, narration instead of notes", check: None },
            Rule { id: "index-key", category: "code", severity: "quality", scopes: JSX_EXT, pattern: r"key=\{\s*(index|i|idx)\s*\}", message: "array index used as list key", check: None },
            Rule { id: "useeffect-fetch", category: "code", severity: "advisory", scopes: EFFECT_EXT, pattern: "", message: "fetch inside useEffect with no abort or cleanup", check: None },
            Rule { id: "div-soup", category: "code", severity: "advisory", scopes: UI_EXT, pattern: "", message: "div soup, layout built from divs instead of semantic elements", check: None },
            Rule { id: "inline-style", category: "code", severity: "advisory", scopes: JSX_EXT, pattern: "", message: "inline style objects sprawl, no design system", check: None },
            Rule { id: "gradient-blob", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: r"(blur-(2xl|3xl)|filter:\s*blur\()[^>]{0,100}(rounded-full|bg-(purple|blue|pink|violet|fuchsia|indigo))|(rounded-full|bg-(purple|blue|pink|violet|fuchsia|indigo))[^>]{0,100}(blur-(2xl|3xl)|filter:\s*blur\()|filter\s*:\s*blur\((4[0-9]|[5-9][0-9]|[0-9]{3,})px\)", message: "blurred gradient blob behind the hero, decoration instead of content", check: None },
            Rule { id: "tilted-mockup", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"perspective\s*:|rotate[XY]\s*\(|rotate-\[|skew-[xy]-|transform-style", message: "perspective-tilted product mockup, nobody screenshotted real software that way", check: None },
            Rule { id: "trusted-by", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: r"trusted by|as seen (on|in)|featured in|powered by \d", message: "borrowed-credibility strip, name real customers with permission or cut it", check: None },
            Rule { id: "count-up-stats", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r#"\bcount-?up\b|CountUp|data-count|data-target\s*=\s*["']?\d|counter[-_]?(animate|animation)"#, message: "animated count-up stat, motion dressing up an unsourced number", check: None },
            Rule { id: "placeholder-avatar", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"ui-avatars\.com|pravatar|dicebear|robohash|i\.pravatar", message: "generated placeholder avatar shipped as a real person", check: None },
            Rule { id: "ai-comment", category: "code", severity: "advisory", scopes: CODE_EXT, pattern: r"(//|#|/\*)\s*(This (function|component|method|class|hook|file)|The (function|component) (handles|renders|returns|creates|is responsible)|Helper (function|method) to|Here we|First, we|Finally,|Note: this|Ensure that|This will|This allows|This ensures|Initialize the|Set up the|Define the|Create the|Fetch the|Handle the)", message: "AI narration comment explaining what the code already says, delete it or state the why", check: None },
            Rule { id: "commented-code", category: "code", severity: "advisory", scopes: CODE_EXT, pattern: r"^\s*(//|#)\s*(const|let|var|function|return|import|export|if\s*\(|for\s*\(|while\s*\(|class\s+\w+|def\s+\w+)", message: "commented-out code left in the file, version control remembers it", check: None },
            Rule { id: "emoji-comment", category: "code", severity: "advisory", scopes: CODE_EXT, pattern: r"(//|#|/\*).{0,40}[🌀-🫿☀-➿]", message: "emoji in a code comment, decoration where a reason belongs", check: None },
            Rule { id: "placeholder-identity", category: "copy", severity: "purpose", scopes: COPY_OR_CODE, pattern: r"John Doe|Jane Doe|example\.(com|org)|user@example|test@test|Acme (Corp|Inc)|Company Name|your_api_key|your-api-key|YOUR_API_KEY|api_key_here", message: "placeholder identity shipped as a real person or company", check: None },
            Rule { id: "stock-icon-lib", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"heroicons|@heroicons|material-icons|MaterialIcons|font-?awesome|@fortawesome|react-icons/(fa|md|hi|io)|feather-icons|@mui/icons-material", message: "stock icon library as the visual identity, draw one family for this product", check: None },
            Rule { id: "scaffold-title", category: "ui", severity: "hard", scopes: UI_EXT, pattern: r"<title>\s*(Vite \+ React|Create Next App|My App|React App|Vite App|Document|Untitled)\s*</title>|Web site created using create-react-app|Generated by create next app", message: "scaffold default title or meta shipped unchanged, the first thing a source view shows", check: None },
            Rule { id: "scaffold-favicon", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r#"rel="icon"[^>]*href="[^"]*(vite|react|next)\.svg"|href="[^"]*(vite|react|next)\.svg"[^>]*rel="icon""#, message: "framework default favicon, ship the product's own mark", check: None },
            Rule { id: "missing-og-image", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "no og:image, link previews render as a blank card", check: None },
            Rule { id: "secret-in-client", category: "code", severity: "hard", scopes: CODE_EXT, pattern: r"sk_live_[A-Za-z0-9]|service_role|sk-[A-Za-z0-9]{24,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}", message: "live secret key in client code, rotate it and move it server-side", check: None },
            Rule { id: "empty-test", category: "code", severity: "advisory", scopes: CODE_EXT, pattern: r"expect\(\s*true\s*\)\s*\.\s*toBe\(\s*true\s*\)|expect\(\s*1\s*\)\s*\.\s*toBe\(\s*1\s*\)|assertTrue\(\s*true\s*\)|assert\s+True\s*$", message: "test that asserts nothing, coverage costume", check: None },
            Rule { id: "numbered-name", category: "code", severity: "advisory", scopes: CODE_EXT, pattern: r"\b(data|result|results|item|items|value|temp|handler|handleClick|newFunction|myFunction)\d+\b|result_final|final_result|data_final", message: "numbered generic name, the name carries no intent", check: None },
            Rule { id: "serif-accent-word", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r#"italic[^"]{0,40}font-serif|font-serif[^"]{0,40}italic|Instrument Serif[^<]{0,80}italic"#, message: "one italic serif accent word in a sans page, the current generated hero move", check: None },
            Rule { id: "gradient-avatar", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"(avatar|initials)[^>]{0,100}bg-gradient|bg-gradient[^>]{0,100}(avatar|initials)", message: "gradient-letter testimonial avatar, invented people with generated faces", check: None },
            Rule { id: "throat-clearing", category: "copy", severity: "purpose", scopes: COPY_EXT, pattern: r"Here'?s (the thing|what|this|that|why|the problem)|The (uncomfortable )?truth is|Let me be clear|It turns out|Let that sink in|Full stop\.|Make no mistake|Can we talk about", message: "throat-clearing opener announcing the point instead of making it, cut to the point", check: None },
            Rule { id: "binary-contrast", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: r"isn'?t (just )?(the problem|about|a|an|the) [^.,;]{1,40}[.,] (It'?s|But) |not (just )?[A-Za-z][^.,;]{1,40},? but (also )?(just )?(a|an|the|it'?s|its|this|that|these|those|your|our|my|his|her|their|one|some|any|no|each|every|all|both|either|neither|more|most|less|few|many|much) [A-Za-z]|not (just )?[A-Za-z][^.,;]{1,40},? but also [A-Za-z]|not only [A-Za-z][^.,;]{1,40},? but (also )?[A-Za-z]|It'?s not [^.,;]{1,40}\. It'?s ", message: "binary contrast formula (not X, it's Y), state Y directly", check: None },
            Rule { id: "neon-color", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: r"#(00ff41|39ff14|00ff00|7fff00|00ffff|ff00ff|ff10f0|ffff00|ff073a|ccff00|00e5ff|ffea00|76ff03|18ffff|ff4081|e040fb|7c4dff|64ffda|22d3ee|a3e635|4ade80|34d399|e879f9|f472b6|c084fc|a78bfa|facc15)\b", message: "neon color, the fastest visual tell of generated UI; saturation is not identity", check: None },
            Rule { id: "emoji-bullet", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: r"(^|\n|<li[^>]*>)\s*(✅|🚀|💡|🔥|⭐|👉|📌|🎯|💪|✨|🔹|✔️|➡️)", message: "emoji used as a list bullet, decoration where structure belongs", check: None },
            Rule { id: "arrow-link", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: r">[^<]{2,40}\s*(→|➜|⟶)\s*</a>", message: "arrow parked after link text, the generated link costume; the words should carry it", check: None },
            Rule { id: "buzzword-comment", category: "code", severity: "advisory", scopes: CODE_EXT, pattern: r#"(//|#|/\*|""")[^\n]{0,80}\b(leverage|robust|seamless(ly)?|utilize|delve|streamline|cutting-edge|state-of-the-art)\b"#, message: "buzzword in a comment or docstring, marketing voice where a plain reason belongs", check: None },
            Rule { id: "print-banner", category: "code", severity: "advisory", scopes: CODE_EXT, pattern: r#"(print|console\.log)\(\s*["'](=|-|\*|#)["']\s*\*|(print|console\.log)\(\s*["'](={10,}|-{10,}|\*{10,})["']"#, message: "decorative console banner, generated CLI ceremony; print the fact or nothing", check: None },
            Rule { id: "stub-implementation", category: "code", severity: "quality", scopes: CODE_EXT, pattern: r"(pass|raise NotImplementedError)\s*#\s*(TODO|implement|stub)|//\s*TODO:?\s*implement\b", message: "stub shipped as finished, label it a stub in the report or implement it", check: None },
            Rule { id: "no-hover-feedback", category: "ui", severity: "quality", scopes: UI_EXT, pattern: "", message: "interactive elements styled with no hover or focus feedback anywhere, controls that do not respond read as rigid", check: None },
            Rule { id: "no-motion", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "interactive page with zero transition or animation, state changes snap and the page feels static", check: None },
            Rule { id: "transition-all", category: "ui", severity: "quality", scopes: UI_EXT, pattern: r"transition\s*:\s*all\b|transition-all\b", message: "transition: all, name the properties that actually change", check: None },
            Rule { id: "no-zoom", category: "a11y", severity: "hard", scopes: UI_EXT, pattern: r"user-scalable\s*=\s*(no|0)\b|maximum-scale\s*=\s*1(\.0)?\b", message: "viewport blocks pinch zoom, low-vision users are locked out", check: None },
            Rule { id: "question-headline", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: r"<h[12][^>]*>[^<]{8,}\?\s*</h[12]>", message: "headline phrased as a question, state what the visitor gets", check: None },
            Rule { id: "double-hyphen", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: r"[A-Za-z] -- [A-Za-z]", message: "double hyphen standing in for a dash, set real punctuation", check: None },
            Rule { id: "dark-inversion", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: r"invert\(\s*(1|100%)\s*\)", message: "dark mode by color inversion, design the dark palette instead", check: None },
            Rule { id: "cursor-none", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"cursor\s*:\s*none\b|cursor-none\b", message: "native cursor hidden, custom cursors fight the platform", check: None },
            Rule { id: "infinite-animation", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"animation\s*:[^;{}]*\binfinite\b|animation-iteration-count\s*:\s*infinite", message: "animation loops forever, motion that never ends becomes noise", check: None },
            Rule { id: "slow-transition", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"transition\s*:[^;{}]*[\s:,]([6-9]\d{2}ms|\d{4,}ms|0\.[6-9]\d*s|[1-9]\d*(\.\d+)?s)\b|transition-duration\s*:\s*([6-9]\d{2}ms|\d{4,}ms|0\.[6-9]\d*s|[1-9]\d*(\.\d+)?s)\b", message: "UI transition slower than 500ms, interface motion should feel instant", check: None },
            Rule { id: "typewriter", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"typewriter|type-writer|typing-effect|text-typing", message: "typewriter headline effect, the headline should just be readable", check: None },
            Rule { id: "most-popular", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: r">\s*(Most Popular|Paling Populer|Terpopuler|Best Value|Paling Laris)\s*<", message: "most-popular pricing ribbon by reflex, price structure should fit the offer", check: None },
            Rule { id: "welcome-hero", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: r"<h1[^>]*>\s*Welcome to\b", message: "welcome-to hero, show the product instead of greeting the visitor", check: None },
            Rule { id: "all-in-one", category: "copy", severity: "purpose", scopes: COPY_EXT, pattern: r"\ball[- ]in[- ]one\b", message: "all-in-one claim, name the job and the person instead", check: None },
            Rule { id: "bento-grid", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r#"class(Name)?\s*=\s*["'][^"']*\bbento\b"#, message: "bento mosaic as the default section layout", check: None },
            Rule { id: "how-it-works", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: r"<h[23][^>]*>\s*(how it works|cara kerja(nya)?)\s*</h[23]>", message: "how-it-works section by template, name the section after the actual steps", check: None },
            Rule { id: "generic-illustration", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: r"undraw|storyset|humaaans|open-peeps|blush\.design", message: "stock illustration library, imagery must connect to this product", check: None },
            Rule { id: "imagine-opener", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: r"\bImagine (if|a world|yourself|this)\b", message: "imagine-if opener, describe the real thing instead", check: None },
            Rule { id: "z-index-chaos", category: "code", severity: "advisory", scopes: UI_EXT, pattern: r"z-index\s*:\s*(9999|99999|999999|2147483647)\b|z-\[9999\]", message: "magic z-index, stacking belongs to a named layer scale", check: None },
            Rule { id: "aria-button-div", category: "a11y", severity: "quality", scopes: UI_EXT, pattern: r#"<(div|span)[^>]*role\s*=\s*["']button["']"#, message: "ARIA role pasted on a div instead of a real button element", check: None },
            Rule { id: "input-zoom-text", category: "ui", severity: "quality", scopes: UI_EXT, pattern: r#"input[^{]*\{[^}]*font-size\s*:\s*1[0-5]px|<input[^>]*class(Name)?\s*=\s*["'][^"']*\btext-(xs|sm)\b"#, message: "input text under 16px, mobile browsers auto-zoom on focus", check: None },
            Rule { id: "confetti", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"confetti", message: "confetti burst, celebration effects cheapen real completion", check: None },
            Rule { id: "important-sprawl", category: "code", severity: "quality", scopes: UI_EXT, pattern: "", message: "many !important declarations, the cascade is being fought instead of fixed", check: None },
            Rule { id: "input-no-label", category: "a11y", severity: "hard", scopes: UI_EXT, pattern: "", message: "form control with no label, placeholder text is not a label", check: None },
            Rule { id: "otp-boxes", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "one-character OTP boxes, they break paste and password managers", check: None },
            Rule { id: "no-reduced-motion", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "keyframes with no prefers-reduced-motion path", check: None },
            Rule { id: "pure-black-white", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "pure #000 on pure #fff, a pair nobody actually chose", check: None },
            Rule { id: "accent-sprawl", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "many accent color families in one surface, no hierarchy", check: None },
            Rule { id: "arbitrary-values", category: "code", severity: "quality", scopes: UI_EXT, pattern: "", message: "arbitrary pixel values instead of the token scale", check: None },
            Rule { id: "gradient-hue-range", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: r"(linear|radial|conic)-gradient[^;{}]*(oklch|hsl)a?\([^)]*[\s,](25\d|26\d|27\d|28\d|290)(deg)?[\s,/)]", message: "gradient stops in the 250-290 degree purple-blue hue band, the generated default written in functional notation", check: None },
            Rule { id: "scroll-listener", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: r#"addEventListener\s*\(\s*["']scroll["']|\bonscroll\s*="#, message: "scroll event listener driving animation or state, use IntersectionObserver or scroll-driven animations", check: None },
            Rule { id: "autoplay-audio", category: "ui", severity: "hard", scopes: UI_EXT, pattern: r"<audio[^>]*\bautoplay\b|new Audio\([^)]*\)\s*\.play\(\)", message: "audio that starts on its own, sound needs a user gesture", check: None },
            Rule { id: "video-no-poster", category: "ui", severity: "quality", scopes: UI_EXT, pattern: "", message: "video without a poster frame, the first paint is a black box", check: Some(|line: &str| {
                video_segments(line).iter().any(|seg| !poster_rx().is_match(seg))
            }) },
            Rule { id: "autoplay-video", category: "ui", severity: "hard", scopes: UI_EXT, pattern: "", message: "autoplaying video with sound, mute it or wait for a gesture", check: Some(|line: &str| {
                video_segments(line).iter().any(|seg| autoplay_rx().is_match(seg) && !muted_rx().is_match(seg))
            }) },
            Rule { id: "repeating-stripes", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"repeating-(linear|radial|conic)-gradient", message: "repeating gradient stripes as decoration, pattern without a product reason", check: None },
            Rule { id: "radial-halo", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"radial-gradient\(\s*(circle|ellipse)[^;{}]*\btransparent\b", message: "radial halo fading to transparent behind the hero, a spotlight with nothing on stage", check: None },
            Rule { id: "oversized-h1", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"h1\s*\{[^}]*font-size\s*:\s*([8-9]\d|\d{3,})px|h1\s*\{[^}]*font-size\s*:\s*clamp\([^)]*([8-9]\d|\d{3,})px", message: "headline over 80px, size doing the work hierarchy should do", check: None },
            Rule { id: "wide-tracking-body", category: "ui", severity: "quality", scopes: UI_EXT, pattern: r"(^|[\s,}])(body|p)\s*\{[^}]*letter-spacing\s*:\s*0\.[0-9]+(em|rem)", message: "letter spacing on body text, tracking belongs to labels, not paragraphs", check: None },
            Rule { id: "all-caps-body", category: "ui", severity: "quality", scopes: UI_EXT, pattern: r"(^|[\s,}])(body|p)\s*\{[^}]*text-transform\s*:\s*uppercase", message: "body text set in all caps, caps are for short labels only", check: None },
            Rule { id: "line-length", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"max-width\s*:\s*(8\d|9\d|\d{3,})ch", message: "measure over 80ch, lines too long to track back to the next start", check: None },
            Rule { id: "blinking-cursor", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r#"animation\s*:[^;{}]*\bblink\b|@keyframes\s+blink\b|class(Name)?\s*=\s*["'][^"']*\bblink\b|animate-blink"#, message: "blinking block cursor, terminal costume on a page that is not a terminal", check: None },
            Rule { id: "image-hover-transform", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"img[^{]*:hover\s*\{[^}]*transform|<img[^>]*hover:scale-", message: "image scales or moves on hover, motion applied to content instead of controls", check: None },
            Rule { id: "layout-transition", category: "ui", severity: "quality", scopes: UI_EXT, pattern: r"transition\s*:[^;{}]*\b(width|height|top|left|right|bottom|margin|padding|font-size|line-height)\b|transition-property\s*:[^;{}]*\b(width|height|top|left|right|bottom|margin|padding)\b", message: "transition animates a layout property, animate transform and opacity instead", check: None },
            Rule { id: "float-layout", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: r"\{[^}]*float\s*:\s*(left|right)[^}]*width\s*:\s*\d+%|\{[^}]*width\s*:\s*\d+%[^}]*float\s*:\s*(left|right)", message: "float used as a layout column, floats are for wrapping text around media", check: None },
            Rule { id: "webgl-no-reduced-motion", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "WebGL render loop with no prefers-reduced-motion path", check: None },
            Rule { id: "fake-form-thanks", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: "", message: "form says thanks without sending anything, a success state with no network behind it", check: None },
            Rule { id: "serif-terracotta", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "serif display + terracotta accent + cream ground, the converged generated cluster", check: None },
            Rule { id: "saas-2026-cluster", category: "ui", severity: "purpose", scopes: UI_EXT, pattern: "", message: "2026 AI-startup SaaS cluster: cream ground + terracotta accent + serif display with 2+ stock signals", check: None },
            Rule { id: "no-focus-visible", category: "ui", severity: "quality", scopes: UI_EXT, pattern: "", message: "hover states styled but no focus style anywhere, keyboard users get no indicator", check: None },
            Rule { id: "no-disabled-state", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "disabled controls in markup with no disabled styling, the state exists but is undesigned", check: None },
            Rule { id: "monotonous-spacing", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "every section padded identically, rhythm replaced by repetition", check: None },
            Rule { id: "pointer-no-raf", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "pointermove writes styles without requestAnimationFrame, layout thrash on every mousemove", check: None },
            // Second-wave tells (v2.0.0, references/clean-modern.md): dose bars.
            Rule { id: "eyebrow-density", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "eyebrow label over every heading, structure replaced by a stamp", check: None },
            Rule { id: "radius-monotony", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "one border-radius value on every element, radius carries no role", check: None },
            Rule { id: "centered-everything", category: "ui", severity: "advisory", scopes: UI_EXT, pattern: "", message: "everything centered, the page never commits to an edge", check: None },
            Rule { id: "middle-dot-meta", category: "copy", severity: "advisory", scopes: COPY_EXT, pattern: "", message: "middle-dot meta lines repeated, separators doing the hierarchy work", check: None },
        ]
    })
}

fn rule_regexes() -> &'static Vec<Option<Regex>> {
    static RES: OnceLock<Vec<Option<Regex>>> = OnceLock::new();
    RES.get_or_init(|| {
        rules()
            .iter()
            .map(|r| {
                if r.pattern.is_empty() {
                    None
                } else {
                    Some(rx(r.pattern))
                }
            })
            .collect()
    })
}

fn rule_by_id(id: &str) -> &'static Rule {
    // Last-wins, like Python's {r[0]: r for r in RULES} dict and Go's
    // byID map: "centered-hero" is registered twice (quality line rule,
    // advisory file-level rule) and the file-level add must resolve to
    // the advisory entry (weight 1), not the quality entry (weight 3).
    rules().iter().rev().find(|r| r.id == id).expect("rule id")
}

const GENERIC_WORDS: &[&str] = &[
    "data", "item", "temp", "tmp", "helper", "utils", "manager", "handler", "result", "value", "obj",
];

fn count_words(text: &str) -> (usize, usize) {
    let bytes = text.as_bytes();
    let (mut generic, mut words) = (0usize, 0usize);
    let mut start: Option<usize> = None;
    let is_start = |c: u8| c == b'_' || c.is_ascii_alphabetic();
    let is_part = |c: u8| is_start(c) || c.is_ascii_digit();
    let mut flush = |end: usize, start: &mut Option<usize>| {
        if let Some(s) = *start {
            words += 1;
            if GENERIC_WORDS.contains(&&text[s..end]) {
                generic += 1;
            }
            *start = None;
        }
    };
    for i in 0..bytes.len() {
        let c = bytes[i];
        if start.is_none() {
            if is_start(c) {
                start = Some(i);
            }
        } else if !is_part(c) {
            flush(i, &mut start);
        }
    }
    flush(bytes.len(), &mut start);
    (generic, words)
}

fn prefilter(id: &str) -> &'static [&'static str] {
    match id {
        "ai-gradient" => &["gradient"],
        "gradient-text" => &["background-clip", "bg-clip"],
        "glow-shadow" => &["box-shadow", "shadow-["],
        "side-tab" => &["border-"],
        "numbered-sections" => &["0"],
        "hero-metric" => &["+", "%"],
        "sparkle-icon" => &["sparkles", "wand", "magic", "bot", "cpu", "zap", "star", "diamond", "rocket", "orb"],
        "emoji-icon" => &["\u{0}nonascii"],
        "bounce-easing" => &["cubic-bezier", "bounce", "elastic"],
        "marquee" => &["marquee"],
        "pulsing-dot" => &["animate-ping", "pulsing"],
        "mono-costume" => &["font-mono"],
        "overused-font" => &["font-family"],
        "tiny-text" => &["font-size", "text-["],
        "wide-tracking-caps" => &["letter-spacing", "tracking-["],
        "grid-background" => &["background-image", "bg-grid", "dot-grid"],
        "dead-control" => &["href", "onclick"],
        "clickable-div" => &["onclick"],
        "outline-none" => &["outline"],
        "gray-on-color" => &["text-"],
        "em-dash" => &["—"],
        "buzzword" => &["ai", "next", "revolutionary", "seamless", "cutting", "game", "supercharge", "unlock", "elevate", "empower", "effortless", "ultimate", "powerful", "intelligent", "delve", "leverage", "robust", "streamline"],
        "stock-phrase" => &["in today", "unlock the potential", "harness the power", "the future of", "join thousands", "join millions", "join hundreds", "trusted by", "ready to", "ever-evolving", "one-stop shop", "to the next level", "not just", "not only", "let's dive in", "lets dive in", "to note", "noting", "just a few clicks", "got you covered", "the possibilities are endless", "at your fingertips", "made simple", "made easy"],
        "copy-residue" => &["certainly!", "i hope this helps", "as an ai", "[insert", "[need", "{{", "great question!"],
        "generic-cta" => &["get started", "learn more", "try now", "explore", "discover", "click here", "submit"],
        "why-us-heading" => &["kenapa", "why choose", "why us"],
        "fake-strikethrough" => &["<s>", "<del>", "harga-coret", "was-price", "old-price"],
        "generic-section-heading" => &["our features", "what our", "frequently asked", "fitur kami", "pertanyaan yang sering", "layanan kami"],
        "lorem" => &["lorem", "dolor"],
        "aphoristic-cadence" => &["not just", "more than just", "not about", "this is where", "welcome to the future"],
        "banner-comment" => &["===", "---", "###", "/***"],
        "step-narration" => &["step ", "first,", "next,", "finally,", "then,"],
        "empty-label-comment" => &["logic", "helper function", "entry point", "error handling"],
        "vague-todo" => &["todo", "fixme"],
        "console-log" => &["console.", "print("],
        "empty-catch" => &["catch", "except"],
        "any-type" => &["any"],
        "mock-in-prod" => &["mockdata", "fakedata", "dummydata", "sampledata", "placeholderdata", "hardcoded"],
        "patch-script" => &[".replace("],
        "gradient-blob" => &["blur"],
        "tilted-mockup" => &["perspective", "rotate", "skew", "transform-style"],
        "trusted-by" => &["trusted by", "as seen", "featured in", "powered by"],
        "count-up-stats" => &["count", "counter", "data-target"],
        "placeholder-avatar" => &["avatar", "pravatar", "dicebear", "robohash"],
        "ai-comment" => &["this function", "this component", "this method", "this class", "this hook", "this file", "the function", "the component", "helper", "here we", "first, we", "finally,", "note: this", "ensure that", "this will", "this allows", "this ensures", "initialize the", "set up the", "define the", "create the", "fetch the", "handle the"],
        "buzzword-comment" => &["leverage", "robust", "seamless", "utilize", "delve", "streamline", "cutting-edge", "state-of-the-art"],
        "print-banner" => &["print(", "console.log("],
        "stub-implementation" => &["todo", "notimplementederror", "pass"],
        "commented-code" => &["//", "#"],
        "emoji-comment" => &["//", "#", "/*"],
        "placeholder-identity" => &["john doe", "jane doe", "example.", "user@example", "test@test", "acme", "company name", "your_api_key", "your-api-key", "api_key_here"],
        "stock-icon-lib" => &["heroicon", "material-icon", "materialicon", "fontawesome", "font-awesome", "fortawesome", "react-icons", "feather-icons", "mui/icons"],
        "scaffold-title" => &["<title>", "create-react-app", "create next app"],
        "scaffold-favicon" => &["vite.svg", "react.svg", "next.svg"],
        "secret-in-client" => &["sk_live_", "service_role", "sk-", "akia", "ghp_"],
        "empty-test" => &["expect(", "asserttrue", "assert true"],
        "numbered-name" => &["data", "result", "item", "value", "temp", "handler", "handleclick", "newfunction", "myfunction"],
        "serif-accent-word" => &["italic", "instrument serif"],
        "gradient-avatar" => &["avatar", "initials"],
        "throat-clearing" => &["here's", "heres", "truth is", "let me be clear", "it turns out", "sink in", "full stop", "make no mistake", "can we talk"],
        "binary-contrast" => &["isn't", "isnt", "not ", "it's not", "its not"],
        "neon-color" => &["#00ff", "#39ff", "#7fff", "#ff00", "#ff10", "#ffff00", "#ff07", "#ccff", "#00e5", "#ffea", "#76ff", "#18ff", "#ff40", "#e040", "#7c4d", "#64ff", "#22d3", "#a3e6", "#4ade", "#34d3", "#e879", "#f472", "#c084", "#a78b", "#facc"],
        "emoji-bullet" => &["✅", "🚀", "💡", "🔥", "⭐", "👉", "📌", "🎯", "💪", "✨", "🔹", "✔️", "➡️"],
        "arrow-link" => &["→", "➜", "⟶"],
        "transition-all" => &["transition"],
        "no-zoom" => &["user-scalable", "maximum-scale"],
        "question-headline" => &["<h1", "<h2"],
        "double-hyphen" => &[" -- "],
        "dark-inversion" => &["invert("],
        "cursor-none" => &["cursor"],
        "infinite-animation" => &["infinite"],
        "slow-transition" => &["transition"],
        "typewriter" => &["typewriter", "type-writer", "typing"],
        "most-popular" => &["most popular", "paling populer", "terpopuler", "best value", "paling laris"],
        "welcome-hero" => &["welcome to"],
        "all-in-one" => &["all-in-one", "all in one"],
        "bento-grid" => &["bento"],
        "how-it-works" => &["how it works", "cara kerja"],
        "generic-illustration" => &["undraw", "storyset", "humaaans", "open-peeps", "blush"],
        "imagine-opener" => &["imagine"],
        "z-index-chaos" => &["z-index", "z-["],
        "aria-button-div" => &["role"],
        "input-zoom-text" => &["input"],
        "confetti" => &["confetti"],
        "gradient-hue-range" => &["gradient"],
        "scroll-listener" => &["scroll"],
        "autoplay-audio" => &["audio"],
        "video-no-poster" => &["<video"],
        "autoplay-video" => &["<video"],
        "repeating-stripes" => &["repeating-"],
        "radial-halo" => &["radial-gradient"],
        "oversized-h1" => &["h1"],
        "wide-tracking-body" => &["letter-spacing"],
        "all-caps-body" => &["text-transform"],
        "line-length" => &["max-width"],
        "blinking-cursor" => &["blink"],
        "image-hover-transform" => &["img"],
        "layout-transition" => &["transition"],
        "float-layout" => &["float"],
        _ => &[],
    }
}

fn line_passes_prefilter(id: &str, lower: &str) -> bool {
    let pf = prefilter(id);
    if pf.is_empty() {
        return true;
    }
    // The gate must stay a superset of its regex: also test a
    // whitespace-collapsed copy so multi-space spellings the regex
    // accepts are never gated out.
    let collapsed: String = lower.split_whitespace().collect::<Vec<_>>().join(" ");
    for lit in pf {
        if *lit == "\u{0}nonascii" {
            if lower.bytes().any(|b| b >= 0x80) {
                return true;
            }
            continue;
        }
        if lower.contains(lit) || collapsed.contains(lit) {
            return true;
        }
    }
    false
}

#[derive(Serialize, Deserialize, Clone)]
struct Finding {
    rule: String,
    category: String,
    severity: String,
    #[serde(default)]
    layer: String,
    line: usize,
    message: String,
    snippet: String,
}

#[derive(Serialize, Deserialize, Clone)]
struct FileResult {
    path: String,
    #[serde(skip_serializing_if = "String::is_empty", default)]
    error: String,
    findings: Vec<Finding>,
}

fn disable_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?:slop-disable|untemplated-disable|slopbane-disable)\s+([a-z0-9-]+)").unwrap())
}
fn blur_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"backdrop-(blur|filter)|backdrop-filter\s*:\s*blur"))
}
fn pill_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"rounded-full|border-radius\s*:\s*(9999px|50%)").unwrap())
}
fn card_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r#"class(Name)?\s*=\s*["']([^"']*(?:card|Card)[^"']*)["']"#).unwrap())
}
fn card_attr_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r#"(?i)(?:src|srcset|alt|aria-label)\s*=\s*["']([^"']*)["']"#).unwrap())
}

fn card_content_signature(text: &str, tag_start: usize) -> String {
    // Content signature of one card element: its visible text plus the
    // destinations of its media (src/srcset/alt/aria-label). Cards
    // rendered from one component with different content get different
    // signatures; cards that only differ in an icon name get the same
    // one. The window is the element's own subtree (opening tag to its
    // closing tag, capped at 4000 chars) so a neighbour card's content
    // cannot leak into the signature.
    const VOID_TAGS: [&str; 13] = ["area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"];
    let rest = text.get(tag_start..).unwrap_or("");
    let window: String = {
        let tag = tag_rx().captures(rest)
            .filter(|c| c.get(0).map(|m| m.start()) == Some(0))
            .and_then(|c| c.get(1))
            .map(|m| m.as_str().to_lowercase());
        match tag {
            Some(t) if VOID_TAGS.contains(&t.as_str()) => {
                let gt = rest.find('>').map(|i| i + 1).unwrap_or(rest.len());
                rest.get(..gt).unwrap_or(rest).to_string()
            }
            Some(t) => {
                let gt = rest.find('>').map(|i| i + 1).unwrap_or(rest.len());
                let close_re = Regex::new(&format!("(?i)</{}[\\s>]", t)).unwrap();
                match close_re.find(&rest[gt..]) {
                    Some(m) if m.start() <= 4000 => rest.get(..gt + m.end()).unwrap_or(rest).to_string(),
                    _ => rest.chars().take(4000).collect(),
                }
            }
            None => rest.chars().take(400).collect(),
        }
    };
    let visible = strip_tag_rx().replace_all(&window, " ");
    let visible = visible.split_whitespace().collect::<Vec<_>>().join(" ").to_lowercase();
    let mut attrs: Vec<String> = card_attr_rx().captures_iter(&window)
        .filter_map(|c| c.get(1))
        .map(|m| m.as_str().trim().to_lowercase())
        .filter(|s| !s.is_empty())
        .collect();
    attrs.sort();
    attrs.dedup();
    format!("{} || {}", visible, attrs.join("|"))
}

fn distinct_card_content(text: &str, positions: &[usize]) -> bool {
    // True when every occurrence of a repeated card class carries
    // different content (a legitimate repeated component); False when
    // at least two occurrences share one signature (copied cards).
    let mut sigs: HashSet<String> = HashSet::new();
    for &p in positions {
        let tag_start = text[..p].rfind('<').unwrap_or(p);
        sigs.insert(card_content_signature(text, tag_start));
    }
    sigs.len() == positions.len()
}
fn fade_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"fade[-_ ]?up|FadeUp|data-aos"))
}
fn radius_val_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?i)border-radius\s*:\s*([^;}{]+)").unwrap())
}
fn shadow_val_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?i)box-shadow\s*:\s*([^;}{]+)").unwrap())
}
fn font_size_val_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?i)font-size\s*:\s*([^;}{]+)").unwrap())
}
fn h2_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?is)<h2[^>]*>(.*?)</h2>").unwrap())
}
fn strip_tag_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"<[^>]+>").unwrap())
}
fn interactive_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"<button|<a\s|onclick|addEventListener|@click|onClick").unwrap())
}
fn js_interactive_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"addEventListener|onclick|@click|onClick").unwrap())
}
fn feedback_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r":hover|:focus|hover:").unwrap())
}
fn motion_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"transition|animation|@keyframes|prefers-reduced-motion"))
}
fn ws_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"\s+").unwrap())
}
fn alt_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"\balt\s*="))
}
fn outline_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"outline\s*:\s*(none|0)\b"))
}
fn font_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"font-family\s*:[^;]*(Inter|Geist|Space Grotesk)\b"))
}
fn tw_color_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"\b(?:bg|text|border|ring|from|via|to|fill|stroke|divide|placeholder|outline|decoration|accent|caret|shadow)-(?:slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\d{2,3}\b").unwrap())
}
fn tag_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"</?([a-zA-Z][a-zA-Z0-9-]*)").unwrap())
}
fn eyebrow_density_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r#"(?i)class(Name)?\s*=\s*["'][^"']*\b(eyebrow|kicker|overline)\b"#).unwrap())
}
fn h2_tag_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?i)<h2\b").unwrap())
}
fn rounded_class_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"\brounded-(sm|md|lg|xl|2xl|3xl)\b").unwrap())
}
fn center_signal_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?i)text-align\s*:\s*center|text-center\b").unwrap())
}
fn left_signal_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?i)text-align\s*:\s*left|text-left\b").unwrap())
}
fn dot_meta_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"\s·\s|&middot;").unwrap())
}
fn triad_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"\b([A-Za-z][\w-]*),\s+([A-Za-z][\w-]*),\s+and\s+([A-Za-z][\w-]*)\b").unwrap())
}
fn saas_grad_purple_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"gradient[^;{}]*(#6366f1|#8b5cf6|#7c3aed)").unwrap())
}
fn saas_grad_blue_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"gradient[^;{}]*(#3b82f6|#2563eb|#06b6d4)").unwrap())
}
fn dark_mono_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"ibm plex mono|jetbrains mono|font-mono|monospace").unwrap())
}
fn dark_hairline_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"1px solid|border:\s*1px|border-width\s*:\s*1px").unwrap())
}
fn dark_caps_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"text-transform\s*:\s*uppercase|letter-spacing\s*:\s*0\.0[4-9]em|letter-spacing\s*:\s*[1-9]px").unwrap())
}
fn inline_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"style=\{\{").unwrap())
}
fn otp_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r#"<input[^>]*maxlength\s*=\s*["']1["']"#))
}
fn keyframes_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"@keyframes|animation\s*:"))
}
fn pure_black_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"#000000\b|#000\b|rgb\(\s*0\s*,\s*0\s*,\s*0\s*\)"))
}
fn pure_white_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"#ffffff\b|#fff\b|rgb\(\s*255\s*,\s*255\s*,\s*255\s*\)"))
}
fn accent_fam_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"\b(?:text|bg|border|ring|from|via|to|fill|stroke)-(red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\d{2,3}\b").unwrap())
}
// Looseness calibration (2026-12-06) regexes.
fn tag_full_rx() -> &'static Regex {
    // Python's _TAG_RX: </?([A-Za-z][A-Za-z0-9-]*)[^>]*>
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"</?([A-Za-z][A-Za-z0-9-]*)[^>]*>").unwrap())
}
fn aria_hidden_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r#"aria-hidden\s*=\s*["']true["']"#))
}
fn role_presentation_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r#"role\s*=\s*["']presentation["']"#))
}
fn class_attr_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r#"class\s*=\s*["']([^"']*)["']"#))
}
fn img_tag_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?i)<img\b[^>]*>").unwrap())
}
fn size_class_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"^(h|w|min-h|min-w|max-h|max-w|size|aspect)-").unwrap())
}
fn style_size_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r#"style\s*=\s*["'][^"']*(width|height)\s*:"#))
}
fn width_height_attr_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"\b(width|height|aspect-ratio)\s*="))
}
fn alt_empty_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r#"\balt\s*=\s*["']\s*["']"#).unwrap())
}
fn center_sig_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"text-center|justify-center|mx-auto|text-align\s*:\s*center"))
}
fn h1_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"<h1\b[^>]*>"))
}
fn card_token_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?i)(?:^|\s)(?:[\w-]*-)?card(?:--[\w-]+)?(?:\s|$)").unwrap())
}
fn open_tag_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"<([A-Za-z][A-Za-z0-9-]*)[^>]*>").unwrap())
}
fn fake_proof_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"\b(SOC 2|ISO 27001|HIPAA|GDPR compliant|enterprise-grade|bank-level|300% faster|10x faster)\b"))
}
fn attribution_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"[A-Z][a-z]+ [A-Z][a-z]+,\s*[A-Z]").unwrap())
}
fn eyebrow_open_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r#"<([A-Za-z][A-Za-z0-9-]*)[^>]*class\s*=\s*["'][^"']*(?:eyebrow|kicker)[^"']*["'][^>]*>"#))
}
fn eyebrow_legacy_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"rounded-full[^>]{0,120}uppercase[^>]{0,200}<h1"))
}
fn stat_word_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"\b(gdp|revenue|growth|percent|percentage|users|customers|transactions|volume|businesses|countries|payments|uptime|downloads)\b"))
}
fn stat_class_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r#"class\s*=\s*["'][^"']*(value|metric|number|stat)"#))
}
fn digit_or_symbol_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"\d|%|\$").unwrap())
}
fn font_family_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"font-family\s*:\s*([^;}{]+)"))
}
fn font_face_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?is)@font-face\s*\{[^}]*\}").unwrap())
}
fn link_tag_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"<link\b[^>]*>"))
}
fn demo_sig_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"clip\s*:|compare|comparison|before-after|slider"))
}
fn img_count_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"<img\b"))
}
fn your_company_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"\bYour Company\b"))
}
fn backed_by_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"\bbacked by\s+"))
}
fn backed_word_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"^([A-Za-z0-9][\w.,]*)").unwrap())
}
fn word_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"[A-Za-z]+").unwrap())
}
fn fill_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r#"fill\s*=\s*["'][^"']*$"#))
}
fn tag_count_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"<[A-Za-z][A-Za-z0-9-]*").unwrap())
}
fn svg_tag_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?i)<svg\b[^>]*>").unwrap())
}
fn tabindex_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r#"tabindex\s*=\s*["']-1["']"#))
}
fn arbitrary_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"-\[\d+(\.\d+)?(px|rem|em|%)\]").unwrap())
}
fn label_for_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r#"<label[^>]*\bfor\s*=\s*["']([^"']+)["']"#))
}
fn label_span_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?is)<label\b.*?</label\s*>").unwrap())
}
fn control_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"<(input|select|textarea)\b[^>]*>"))
}
fn skip_type_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r#"type\s*=\s*["'](hidden|submit|button|reset|image)["']"#).unwrap())
}
fn id_attr_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r#"\bid\s*=\s*["']([^"']+)["']"#))
}
fn poster_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"\bposter\s*="))
}
fn autoplay_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"\bautoplay\b"))
}
fn muted_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"\bmuted\b"))
}
fn thanks_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"thank you|thanks|terima kasih|berhasil terkirim|pesan terkirim|message sent|successfully (sent|submitted)|we('ll| will) be in touch"))
}
fn section_pad_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"\bsection[^{]*\{[^}]*?padding\s*:\s*([^;}{]+)"))
}
fn disabled_attr_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| rx(r"<(button|input|select|textarea)\b[^>]*\bdisabled\b"))
}

fn truncate160(s: &str) -> String {
    // 160 chars, not bytes: the Python detector slices by character and
    // baseline keys must match across implementations.
    s.chars().take(160).collect()
}

fn fnv1a64(data: &[u8]) -> u64 {
    let mut h: u64 = 0xcbf29ce484222325;
    for &b in data {
        h ^= b as u64;
        h = h.wrapping_mul(0x100000001b3);
    }
    h
}

// Copy-lint catalogs (2026-12-05, design section 4)
// SLOP_45: the 45 slop-word forms NOT covered by buzzword. SLOP_63 is the
// full 63-form list the brand check tests. Word order is the source order;
// brand_word_hits reports the first matching form, so the order is part of
// the output and must stay identical in Python/Go.
const SLOP_45: &[&str] = &[
    "delves", "tapestry", "testament to", "realm", "embark", "beacon",
    "multifaceted", "paradigm", "myriad", "plethora", "meticulous",
    "meticulously", "intricate", "interplay", "garner", "elevates",
    "elevated", "elevating", "unlocks", "unleash", "unleashes",
    "empowers", "empowering", "harness", "supercharged", "turbocharge",
    "revolutionize", "revolutionise", "transformative", "holistic",
    "next-level", "world-class", "best-in-class", "game-changing",
    "state-of-the-art", "bespoke", "synergy", "reimagine", "reimagined",
    "reimagining", "nestled", "boasts", "unparalleled", "unrivaled",
    "unrivalled",
];
const SLOP_63: &[&str] = &[
    "delve", "delves", "tapestry", "testament to", "realm", "embark",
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
    "nestled", "boasts", "unparalleled", "unrivaled", "unrivalled",
];

const ENT: &[(&str, &str)] = &[
    ("nbsp", " "), ("amp", "&"), ("lt", "<"), ("gt", ">"), ("quot", "\""),
    ("apos", "'"), ("copy", "©"), ("reg", "®"), ("trade", "™"),
    ("hellip", "…"), ("mdash", "—"), ("ndash", "–"), ("lsquo", "‘"),
    ("rsquo", "’"), ("ldquo", "“"), ("rdquo", "”"), ("laquo", "«"),
    ("raquo", "»"), ("times", "×"), ("divide", "÷"), ("plusmn", "±"),
    ("deg", "°"), ("micro", "µ"), ("middot", "·"), ("bull", "•"),
    ("dagger", "†"), ("Dagger", "‡"), ("para", "¶"), ("sect", "§"),
    ("euro", "€"), ("pound", "£"), ("yen", "¥"), ("cent", "¢"),
    ("curren", "¤"), ("brvbar", "¦"), ("uml", "¨"), ("shy", ""),
    ("zwnj", ""), ("zwj", ""), ("lrm", ""), ("rlm", ""),
];

fn entity_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"&(?:#(\d+)|#x([0-9A-Fa-f]+)|(\w+));").unwrap())
}

fn decode_entities(s: &str) -> String {
    entity_rx()
        .replace_all(s, |caps: &regex::Captures| {
            if let Some(m) = caps.get(1) {
                return m
                    .as_str()
                    .parse::<u32>()
                    .ok()
                    .and_then(char::from_u32)
                    .map(|c| c.to_string())
                    .unwrap_or_default();
            }
            if let Some(m) = caps.get(2) {
                return u32::from_str_radix(m.as_str(), 16)
                    .ok()
                    .and_then(char::from_u32)
                    .map(|c| c.to_string())
                    .unwrap_or_default();
            }
            if let Some(m) = caps.get(3) {
                return ENT
                    .iter()
                    .find(|(k, _)| *k == m.as_str())
                    .map(|(_, v)| v.to_string())
                    .unwrap_or_else(|| " ".to_string());
            }
            String::new()
        })
        .into_owned()
}

fn squash(s: &str) -> String {
    ws_rx().replace_all(s.trim(), " ").into_owned()
}

fn meta_content(tag: &str) -> String {
    // content="..." | content='...' | content=bare (first match wins).
    if let Some(caps) = content_rx().captures(tag) {
        if let Some(m) = caps.get(1).or(caps.get(2)).or(caps.get(3)) {
            return m.as_str().to_string();
        }
    }
    String::new()
}

fn content_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| {
        Regex::new(r#"(?:^|\s)content\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))"#).unwrap()
    })
}

fn attr_of(attrs: &str, name: &str) -> String {
    let rx = Regex::new(&format!(
        r#"(?:^|\s){}\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))"#,
        regex::escape(name)
    ))
    .unwrap();
    if let Some(caps) = rx.captures(attrs) {
        if let Some(m) = caps.get(1).or(caps.get(2)).or(caps.get(3)) {
            return m.as_str().to_string();
        }
    }
    String::new()
}

fn page_kind(text: &str) -> String {
    fn meta_named(text: &str, name: &str) -> String {
        for m in meta_tag_rx().find_iter(text) {
            if name_rx(name).is_match(m.as_str()) {
                return meta_content(m.as_str()).trim().to_lowercase();
            }
        }
        String::new()
    }
    let site = meta_named(text, "site-kind");
    if ["software", "gaming", "tech"].contains(&site.as_str()) {
        return site;
    }
    if meta_named(text, "page-kind") == "place" {
        return "place".to_string();
    }
    let mut t = meta_named(text, "page-type");
    if t.is_empty() {
        if let Some(m) = html_tag_rx().find(text) {
            if let Some(caps) = data_type_rx().captures(m.as_str()) {
                t = caps[1].to_lowercase();
            }
        }
    }
    if ["software", "product", "place", "service"].contains(&t.as_str()) {
        t
    } else {
        String::new()
    }
}

fn meta_tag_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"<meta\b[^>]*>").unwrap())
}

fn name_rx(name: &str) -> Regex {
    Regex::new(&format!(r#"name\s*=\s*["']?{}["'\s>]"#, regex::escape(name))).unwrap()
}

fn html_tag_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"<html\b[^>]*>").unwrap())
}

fn data_type_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r#"data-type\s*=\s*["']?([\w-]+)"#).unwrap())
}

fn page_title(text: &str) -> String {
    if let Some(caps) = title_rx().captures(text) {
        let inner = tag_strip_rx().replace_all(&caps[1], " ");
        return squash(&decode_entities(&inner));
    }
    String::new()
}

fn title_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?is)<title>(.*?)</title>").unwrap())
}

fn tag_strip_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"<[^>]+>").unwrap())
}

fn brands_of(text: &str, title: &str) -> Vec<String> {
    let mut out: Vec<String> = Vec::new();
    let mut seen: HashSet<String> = HashSet::new();
    let keep = |s: &str, out: &mut Vec<String>, seen: &mut HashSet<String>| {
        let stripped = tag_strip_rx().replace_all(s, " ");
        let decoded = decode_entities(&stripped);
        let sq = squash(&decoded);
        let trimmed = sq
            .trim_matches(|c: char| {
                c.is_whitespace()
                    || "\"'.,:;|\u{00b7}\u{2013}\u{2014}-".contains(c)
            })
            .to_string();
        let n = trimmed.split_whitespace().count();
        if (1..=5).contains(&n)
            && trimmed.chars().any(|c| c.is_ascii_alphabetic())
            && !seen.contains(&trimmed)
        {
            seen.insert(trimmed.clone());
            out.push(trimmed);
        }
    };
    for m in meta_tag_rx().find_iter(text) {
        let tag = m.as_str();
        if site_name_rx().is_match(tag) {
            let content = meta_content(tag);
            keep(&content, &mut out, &mut seen);
        }
    }
    let body = head_rx().replace_all(text, " ");
    let body = skip_tag_rx().replace_all(&body, " ");
    // Walk opening tags left to right, consuming each element up to its
    // own closing tag (the regex crate has no backreference for </\1>).
    // This mirrors re.finditer: a matched element is consumed whole, so a
    // nested logo element inside a consumed element is never tested.
    let mut pos = 0;
    while let Some(caps) = brand_open_rx().captures_at(&body, pos) {
        let whole = caps.get(0).unwrap();
        let tag = caps
            .get(1)
            .map(|m| m.as_str().to_lowercase())
            .unwrap_or_default();
        let attrs = caps.get(2).map(|m| m.as_str()).unwrap_or("");
        let classes = attr_of(attrs, "class");
        let is_brand = classes
            .split_whitespace()
            .any(|c| brand_class_rx().is_match(c));
        match find_close(&body, &tag, whole.end()) {
            Some((cstart, cend)) => {
                if is_brand {
                    keep(&body[whole.end()..cstart], &mut out, &mut seen);
                }
                pos = cend;
            }
            None => {
                pos = whole.start() + 1;
            }
        }
    }
    let t = title_split_rx().split(title).next().unwrap_or("").to_string();
    if !t.is_empty() && t != title {
        keep(&t, &mut out, &mut seen);
    }
    out
}

fn site_name_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| {
        Regex::new(r#"(?i)(property|name)\s*=\s*["']?(og:site_name|application-name)["'\s>]"#)
            .unwrap()
    })
}

fn head_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?is)<head\b.*?</head>").unwrap())
}

fn skip_tag_rx() -> &'static Regex {
    // The regex crate has no backreferences, so the four tags are spelled
    // out as an alternation instead of <(script|style|svg|template)>...</\1>.
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| {
        Regex::new(
            r"(?is)<script\b.*?</script>|<style\b.*?</style>|<svg\b.*?</svg>|<template\b.*?</template>",
        )
        .unwrap()
    })
}

fn brand_open_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| {
        Regex::new(r"(?is)<(a|div|span|p|strong|b|h1)\b([^>]*)>").unwrap()
    })
}

fn brand_close_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?i)</(a|div|span|p|strong|b|h1)>").unwrap())
}

// First (start, end) of the closing tag </tag> at or after `from`, skipping
// closing tags of other names (the non-greedy (.*?)</\1> in the Python port).
fn find_close(body: &str, tag: &str, from: usize) -> Option<(usize, usize)> {
    let mut search = from;
    while let Some(m) = brand_close_rx().find_at(body, search) {
        let name = &m.as_str()[2..m.as_str().len() - 1];
        if name.eq_ignore_ascii_case(tag) {
            return Some((m.start(), m.end()));
        }
        search = m.end();
    }
    None
}

fn brand_class_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"(?i)(^|[_-])(logo|brand|wordmark)$").unwrap())
}

fn title_split_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| Regex::new(r"\s*[:|]\s*|\s+[–—·-]\s+").unwrap())
}

fn is_word_char(c: char) -> bool {
    c.is_ascii_alphanumeric() || c == '_'
}

fn brand_spans(text: &str, brands: &[String]) -> HashMap<String, Vec<(usize, usize)>> {
    let mut spans: HashMap<String, Vec<(usize, usize)>> = HashMap::new();
    for b in brands {
        let phrase = b
            .split_whitespace()
            .map(regex::escape)
            .collect::<Vec<_>>()
            .join(r"\s+");
        let rx = match Regex::new(&phrase) {
            Ok(r) => r,
            Err(_) => continue,
        };
        let mut found = Vec::new();
        for m in rx.find_iter(text) {
            let before_ok = m.start() == 0
                || (!text[..m.start()]
                    .chars()
                    .last()
                    .map(is_word_char)
                    .unwrap_or(false)
                    && !text[..m.start()].ends_with('-'));
            let after_ok = m.end() >= text.len()
                || (!text[m.end()..]
                    .chars()
                    .next()
                    .map(is_word_char)
                    .unwrap_or(false)
                    && !text[m.end()..].starts_with('-'));
            if before_ok && after_ok {
                found.push((m.start(), m.end()));
            }
        }
        if !found.is_empty() {
            spans.insert(b.clone(), found);
        }
    }
    spans
}

fn chars_after(text: &str, byte_idx: usize, n: usize) -> String {
    text[byte_idx..].chars().take(n).collect()
}

fn chars_before(text: &str, byte_idx: usize, n: usize) -> String {
    let s = &text[..byte_idx];
    let chars: Vec<char> = s.chars().collect();
    let start = chars.len().saturating_sub(n);
    chars[start..].iter().collect()
}

fn slop_literal_rx(pat: &str) -> Regex {
    Regex::new(&format!("(?i){pat}")).unwrap()
}

fn slop_is_literal(form: &str, after: &str, before: &str, kind: &str) -> bool {
    // `harness` uses a string operation: its source check is a negative
    // lookahead, which the regex crate cannot express. The first word
    // after the hit decides -- a determiner means slop ("harness the
    // power"), anything else is literal ("a climbing harness").
    if form == "harness" {
        let stripped = after.trim_start();
        if stripped.is_empty() {
            return true;
        }
        let first = stripped.split_whitespace().next().unwrap_or("");
        let first = first
            .trim_matches(&[
                '.', ',', ';', ':', '!', '?', '(', ')', '[', ']', '{', '}', '"', '\'',
            ][..])
            .to_lowercase();
        return !matches!(
            first.as_str(),
            "the" | "your" | "our" | "its" | "their" | "this" | "that" | "every"
                | "all" | "ai" | "data" | "power"
        );
    }
    if form == "leverage" {
        if slop_literal_rx(r"\b(with|max(imum)?|margin|financial|high|low|no)\s+$")
            .is_match(before)
        {
            return true;
        }
        if slop_literal_rx(r"^\s+(of\s+\d|up to|ratios?|limits?|\d)").is_match(after) {
            return true;
        }
        if slop_literal_rx(r"^[^.]{0,24}\b\d+:\d+\b").is_match(after) {
            return true;
        }
        return false;
    }
    match form {
        "realm" => return kind == "gaming",
        "embark" => return kind == "gaming",
        "beacon" => return matches!(kind, "gaming" | "tech" | "software"),
        _ => {}
    }
    let after_pat: Option<&str> = match form {
        "unlock" | "unlocks" => Some(
            r"^\s+(the |your |a )?(door|doors|bike|bikes|car|phone|scooter|scooters|locker|lockers|gate|box|room)\b",
        ),
        "elevated" => Some(
            r"^\s+(train|track|tracks|walkway|platform|terrace|deck|heart rate|heart-rate|position|ground|site|plot|bed|beds|garden|view|views|railway|line)\b",
        ),
        "seamless" => Some(
            r"^\s+(knit|knitted|knitting|garments?|socks?|tights|leggings|bras?|tubes?|pipes?|steel|gutters?|flooring|floors?|stockings|underwear)\b",
        ),
        "bespoke" => Some(
            r"^\s+(tailoring|tailor|tailors|suits?|shirts?|shoes|boots|jackets?|trousers|joinery|kitchens?|furniture|cabinetry|wardrobes?)\b",
        ),
        "intricate" => Some(
            r"^\s+(lace|beadwork|embroidery|carvings?|inlays?|marquetry|filigree|knotwork|cutwork|quilting|stitch(ing|es)?|engravings?|joints?|dovetails?|smocking|plasterwork|ironwork|woodwork|tracery)\b",
        ),
        "powerful" => Some(
            r"^\s+(and\s+)?\d[\d,.]*\s?(w|kw|hp|ps|v|nm|mah|wh|kwh|lumens?|lm|watts?|volts?|pa|bar|cc|l|litres?|liters?|kg|rpm)\b",
        ),
        "robust" => Some(
            r"^\s+(steel|stainless|aluminium|aluminum|alloy|oak|ash|beech|timber|cast[- ]iron|iron|carbon|frames?|chassis|casing|housing|hinges?|axles?|welds?|tyres?|tires?|zips?|stitching|canvas|leather)\b",
        ),
        "tapestry" => Some(
            r"^\s+(weaving|weavers?|workshops?|class(es)?|courses?|looms?|museum|studio|restoration|conservation|kits?|wool|yarn|frames?)\b",
        ),
        _ => None,
    };
    if let Some(p) = after_pat {
        if slop_literal_rx(p).is_match(after) {
            return true;
        }
    }
    if form == "tapestry" {
        if slop_literal_rx(r"\b(woven|wool|silk|hand-woven|medieval|antique)\s+$")
            .is_match(before)
        {
            return true;
        }
    }
    false
}

fn phrase_rx(form: &str) -> Option<Regex> {
    let pat = format!(
        r"(?i)\b{}\b",
        form.split_whitespace()
            .map(regex::escape)
            .collect::<Vec<_>>()
            .join(r"\s+")
    );
    Regex::new(&pat).ok()
}

fn slop_word_hits(text: &str, lines: &[&str], spans: &[(usize, usize)]) -> (Vec<(usize, String)>, HashSet<String>, usize) {
    let kind = page_kind(text);
    let title = page_title(text);
    let brands = brands_of(text, &title);
    let spans_map = brand_spans(text, &brands);
    let flat: Vec<(usize, usize)> =
        spans_map.values().flat_map(|v| v.iter().copied()).collect();
    let mut hits: BTreeMap<usize, String> = BTreeMap::new();
    let mut forms: HashSet<String> = HashSet::new();
    let mut occ = 0usize;
    for form in SLOP_45 {
        let rx = match phrase_rx(form) {
            Some(r) => r,
            None => continue,
        };
        for m in rx.find_iter(text) {
            let start = m.start();
            let end = m.end();
            if inside_spans(spans, start) {
                continue;
            }
            if flat.iter().any(|(s, e)| *s <= start && start < *e) {
                continue;
            }
            let after = chars_after(text, end, 40);
            let before = chars_before(text, start, 50);
            if slop_is_literal(form, &after, &before, &kind) {
                continue;
            }
            forms.insert(normalize_form(form));
            occ += 1;
            let line_no = text[..start].matches('\n').count() + 1;
            if !hits.contains_key(&line_no) && line_no >= 1 && line_no <= lines.len() {
                hits.insert(line_no, lines[line_no - 1].to_string());
            }
        }
    }
    (hits.into_iter().collect(), forms, occ)
}

fn brand_word_hits(text: &str) -> Vec<(usize, String)> {
    let title = page_title(text);
    let brands = brands_of(text, &title);
    let spans = brand_spans(text, &brands);
    let mut hits = Vec::new();
    for b in &brands {
        for form in SLOP_63 {
            let rx = match phrase_rx(form) {
                Some(r) => r,
                None => continue,
            };
            if rx.is_match(b) {
                let line_no = match spans.get(b) {
                    Some(occ) if !occ.is_empty() => {
                        text[..occ[0].0].matches('\n').count() + 1
                    }
                    _ => 1,
                };
                hits.push((
                    line_no,
                    format!("brand \"{b}\" holds listed word \"{form}\""),
                ));
                break;
            }
        }
    }
    hits
}

// ---------------------------------------------------------------------------
// Looseness calibration (2026-12-06) -- M1-M6 for large production pages.
// Bars are calibrated from measured gaps on the frozen corpus; the gate
// bars 10/25/40 are unchanged. Every helper mirrors slopbane.py exactly
// (same algorithm spec, same constants).
// ---------------------------------------------------------------------------
const EXCLUDED_TAGS: &[&str] = &["script", "style", "svg", "template", "noscript", "code", "pre"];
const MARKUP_EXTS: &[&str] = &[".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".md"];
const VOID_TAGS: &[&str] = &[
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track",
    "wbr",
];
const COPY_SPAN_RULES: &[&str] = &[
    "em-dash", "binary-contrast", "aphoristic-cadence", "ai-opener", "copy-residue",
    "placeholder-identity", "trusted-by",
];
// M4: h1 centering ancestor depth. Gap measured 2026-12-06: vibe-sample
// distance 1 (parent section) -> tailwind distance 4. N=2 sits in the gap.
const CENTERED_HERO_DEPTH: usize = 2;
// M3 density bars, per 100 opening tags in the whole text.
fn density_bar(id: &str) -> f64 {
    match id {
        "tailwind-defaults" => 40.0,
        "pill-everything" => 3.0,
        "arbitrary-values" => 5.0,
        "glass-overuse" => 1.0,
        "accent-sprawl" => 2.0,
        _ => 0.0,
    }
}
// M5 dose bars on visible copy: (distinct forms, density per 1000 words).
// Buzzword forms bar is 5, NOT 3: stripe carries 4 visible forms.
fn dose_bar(id: &str) -> (usize, Option<f64>) {
    match id {
        "buzzword" => (5, Some(10.0)),
        "slop-word" => (2, Some(3.0)),
        "generic-cta" => (2, None),
        "stock-phrase" => (2, Some(3.0)),
        _ => (usize::MAX, None),
    }
}
// M1 triad-copy: a triad counts only when all three items are adjectives.
const TRIAD_ADJECTIVES: &[&str] = &[
    "powerful", "intuitive", "scalable", "seamless", "effortless", "fast", "simple", "smart",
    "modern", "secure", "reliable", "flexible", "robust", "elegant", "beautiful", "intelligent",
    "dynamic", "agile", "bold", "clean", "crisp", "sharp", "smooth", "sleek", "swift", "rapid",
    "instant", "endless", "boundless", "limitless", "infinite", "universal", "global", "complete",
    "comprehensive", "unified", "integrated", "connected", "automated", "frictionless",
    "delightful", "magical", "brilliant", "stunning", "gorgeous", "vibrant", "vivid", "rich",
    "deep", "light", "airy", "minimal", "premium", "luxury", "exclusive", "elite", "superior",
    "ultimate", "perfect", "ideal", "optimal", "best", "top", "leading", "first", "new", "next",
    "future", "advanced", "cutting-edge", "state-of-the-art", "revolutionary", "innovative",
    "groundbreaking", "transformative", "disruptive", "next-gen", "next-generation", "ai-powered",
    "adaptive", "responsive", "natural", "human", "friendly", "warm", "inviting", "welcoming",
    "open", "transparent", "honest", "trusted", "proven", "tested", "verified", "certified",
    "safe", "private", "protected", "encrypted", "compliant",
];
const INSTRUCTIONAL_VERBS: &[&str] = &[
    "start", "enter", "add", "type", "provide", "create", "set", "choose", "select", "input",
    "write", "use",
];

fn merge_spans(mut spans: Vec<(usize, usize)>) -> Vec<(usize, usize)> {
    spans.sort();
    let mut merged: Vec<(usize, usize)> = Vec::new();
    for (a, b) in spans {
        if let Some(last) = merged.last_mut() {
            if a <= last.1 {
                last.1 = last.1.max(b);
                continue;
            }
        }
        merged.push((a, b));
    }
    merged
}

fn excluded_spans(text: &str, tags: &[&str]) -> Vec<(usize, usize)> {
    // (start, end) spans whose content is not visible copy: script, style,
    // svg, template, noscript, code, pre. Stack scanner; unclosed tags run
    // to EOF; overlapping spans are merged. Pass tags=&["svg"] for the
    // svg-only spans pure-black-white needs (M1): a <style> block defining
    // the page's own colors IS content-surface context, only svg logo
    // fills are not.
    let mut spans: Vec<(usize, usize)> = Vec::new();
    let mut stack: Vec<(usize, String)> = Vec::new();
    for m in tag_full_rx().find_iter(text) {
        let whole = m.as_str();
        let tag = tag_full_rx().captures(whole).map(|c| c[1].to_lowercase()).unwrap_or_default();
        if whole.starts_with("</") {
            if let Some(j) = stack.iter().rposition(|(_, t)| *t == tag) {
                spans.push((stack[j].0, m.end()));
                stack.truncate(j);
            }
        } else if tags.contains(&tag.as_str()) && !whole.trim_end().ends_with("/>") {
            stack.push((m.start(), tag));
        }
    }
    for (st, _) in stack {
        spans.push((st, text.len()));
    }
    merge_spans(spans)
}

fn hidden_spans(text: &str) -> Vec<(usize, usize)> {
    // (start, end) spans of elements carrying aria-hidden="true".
    // Full-tag stack scanner; void and self-closing tags never open a span.
    let mut spans: Vec<(usize, usize)> = Vec::new();
    let mut stack: Vec<(usize, String, bool)> = Vec::new();
    for m in tag_full_rx().find_iter(text) {
        let whole = m.as_str();
        let tag = tag_full_rx().captures(whole).map(|c| c[1].to_lowercase()).unwrap_or_default();
        if whole.starts_with("</") {
            if let Some(j) = stack.iter().rposition(|(_, t, _)| *t == tag) {
                if stack[j].2 {
                    spans.push((stack[j].0, m.end()));
                }
                stack.truncate(j);
            }
        } else if !VOID_TAGS.contains(&tag.as_str()) && !whole.trim_end().ends_with("/>") {
            let hid = aria_hidden_rx().is_match(whole);
            stack.push((m.start(), tag, hid));
        }
    }
    for (st, _, hid) in stack {
        if hid {
            spans.push((st, text.len()));
        }
    }
    merge_spans(spans)
}

fn inside_spans(spans: &[(usize, usize)], pos: usize) -> bool {
    // True when pos lies inside any (start, end) span (binary search).
    let i = spans.partition_point(|(a, _)| *a <= pos);
    if i == 0 {
        return false;
    }
    let (a, b) = spans[i - 1];
    a <= pos && pos < b
}

fn visible_words(text: &str, spans: &[(usize, usize)]) -> usize {
    // Visible-word count (M5 density denominator): text outside spans,
    // tags and entities stripped, tokens containing a letter counted.
    let mut out = String::new();
    let mut prev = 0;
    for (a, b) in spans {
        out.push_str(&text[prev..*a]);
        prev = *b;
    }
    out.push_str(&text[prev..]);
    let vis = strip_tag_rx().replace_all(&out, " ");
    let vis = entity_rx().replace_all(&vis, " ");
    vis.split_whitespace()
        .filter(|w| w.chars().any(|c| c.is_ascii_alphabetic()))
        .count()
}

fn tag_count(text: &str) -> usize {
    // Opening-tag count in the whole text (M3 density denominator).
    tag_count_rx().find_iter(text).count()
}

fn count_outside(re: &Regex, text: &str, spans: &[(usize, usize)]) -> usize {
    re.find_iter(text).filter(|m| !inside_spans(spans, m.start())).count()
}

fn set_outside(re: &Regex, text: &str, spans: &[(usize, usize)]) -> HashSet<String> {
    re.captures_iter(text)
        .filter(|c| {
            let m = c.get(0).unwrap();
            !inside_spans(spans, m.start())
        })
        .filter_map(|c| c.get(1).map(|g| g.as_str().to_string()))
        .collect()
}

struct ElemSpan {
    start: usize,
    end: usize,
    tag: String,
    open: String,
}

fn element_spans(text: &str) -> Vec<ElemSpan> {
    // (start, end, tag, whole-opening-tag) for every non-void element,
    // via a stack scanner. Used for ancestor lookups (M4, M6 demo).
    let mut elems: Vec<ElemSpan> = Vec::new();
    let mut stack: Vec<(usize, String, String)> = Vec::new();
    for m in tag_full_rx().find_iter(text) {
        let whole = m.as_str();
        let tag = tag_full_rx().captures(whole).map(|c| c[1].to_lowercase()).unwrap_or_default();
        if whole.starts_with("</") {
            if let Some(j) = stack.iter().rposition(|(_, t, _)| *t == tag) {
                let (st, _, open) = stack[j].clone();
                elems.push(ElemSpan { start: st, end: m.end(), tag, open });
                stack.truncate(j);
            }
        } else if !VOID_TAGS.contains(&tag.as_str()) && !whole.trim_end().ends_with("/>") {
            stack.push((m.start(), tag, whole.to_string()));
        }
    }
    for (st, tag, open) in stack {
        elems.push(ElemSpan { start: st, end: text.len(), tag, open });
    }
    elems
}

fn h1_centering_distances(text: &str) -> Vec<(usize, Option<usize>)> {
    // For each <h1>, the distance (ancestor levels) to the nearest
    // ancestor whose own tag carries a centering signal, or None. The
    // h1's own tag counts as distance 0 (M4).
    let elems = element_spans(text);
    let mut out = Vec::new();
    for m in h1_rx().find_iter(text) {
        let h1_start = m.start();
        let h1_tag = m.as_str();
        if center_sig_rx().is_match(h1_tag) {
            out.push((h1_start, Some(0)));
            continue;
        }
        let mut ancs: Vec<&ElemSpan> = elems
            .iter()
            .filter(|e| e.start < h1_start && h1_start < e.end)
            .collect();
        ancs.sort_by_key(|e| std::cmp::Reverse(e.start));
        let mut dist = None;
        for (k, e) in ancs.iter().enumerate() {
            if center_sig_rx().is_match(&e.open) {
                dist = Some(k + 1);
                break;
            }
        }
        out.push((h1_start, dist));
    }
    out
}

fn card_component_elements(text: &str) -> Vec<(usize, usize, usize)> {
    // (tag_start, tag_end, line_no) of opening tags whose class holds a
    // card-component token. BEM sub-elements are NOT components (M1).
    let mut out = Vec::new();
    for m in open_tag_rx().find_iter(text) {
        let tag = m.as_str();
        let cls = match class_attr_rx().captures(tag) {
            Some(caps) => caps.get(1).map(|g| g.as_str()).unwrap_or("").to_string(),
            None => continue,
        };
        let padded = format!(" {cls} ");
        if card_token_rx().is_match(&padded) {
            out.push((m.start(), m.end(), line_of(text, m.start())));
        }
    }
    out
}

fn nested_card_pairs(text: &str) -> usize {
    // Adjacent same-line card-component pairs (M1 nested-cards): two
    // component elements where only whitespace lies between the outer
    // tag's '>' and the inner tag's '<', on the same line.
    let elems = card_component_elements(text);
    let mut pairs = 0;
    for w in elems.windows(2) {
        let (_, e1, l1) = w[0];
        let (s2, _, l2) = w[1];
        if l1 == l2 && text[e1..s2].trim().is_empty() {
            pairs += 1;
        }
    }
    pairs
}

fn your_company_hits(text: &str, lines: &[&str], spans: &[(usize, usize)]) -> Vec<(usize, String)> {
    // (line_no, snippet) for a standalone 'Your Company' placeholder.
    // Skipped inside instructional phrases and inside excluded spans.
    let mut hits: BTreeMap<usize, String> = BTreeMap::new();
    for m in your_company_rx().find_iter(text) {
        if inside_spans(spans, m.start()) {
            continue;
        }
        let before = chars_before(text, m.start(), 30);
        let after = chars_after(text, m.end(), 30);
        let bw: Vec<&str> = word_rx().find_iter(&before).map(|x| x.as_str()).collect();
        if let Some(last) = bw.last() {
            if INSTRUCTIONAL_VERBS.contains(&last.to_lowercase().as_str()) {
                continue;
            }
        }
        let aw: Vec<&str> = word_rx().find_iter(&after).map(|x| x.as_str()).collect();
        if let Some(first) = aw.first() {
            if first.to_lowercase() == "website" {
                continue;
            }
        }
        let line_no = line_of(text, m.start());
        if !hits.contains_key(&line_no) && line_no >= 1 && line_no <= lines.len() {
            hits.insert(line_no, lines[line_no - 1].to_string());
        }
    }
    hits.into_iter().collect()
}

fn backed_by_hits(text: &str, lines: &[&str], spans: &[(usize, usize)]) -> Vec<(usize, String)> {
    // (line_no, snippet) for 'backed by [Name]' where the object is a
    // proper noun or a number. A generic noun object does not fire (M1).
    let mut hits: BTreeMap<usize, String> = BTreeMap::new();
    for m in backed_by_rx().find_iter(text) {
        if inside_spans(spans, m.start()) {
            continue;
        }
        let tail = chars_after(text, m.end(), 40);
        let word = match backed_word_rx().captures(&tail) {
            Some(caps) => caps[1].to_string(),
            None => continue,
        };
        let first = word.chars().next().unwrap_or(' ');
        if first.is_uppercase() || first.is_ascii_digit() {
            let line_no = line_of(text, m.start());
            if !hits.contains_key(&line_no) && line_no >= 1 && line_no <= lines.len() {
                hits.insert(line_no, lines[line_no - 1].to_string());
            }
        }
    }
    hits.into_iter().collect()
}

fn quote_spans(text: &str) -> Vec<(usize, usize)> {
    // (start, end) spans of <q>...</q> and <blockquote>...</blockquote>
    // regions (M6 fake-proof).
    let mut spans: Vec<(usize, usize)> = Vec::new();
    for tag in ["q", "blockquote"] {
        let qrx = Regex::new(&format!(r"(?i)</?{}\b[^>]*>", tag)).unwrap();
        let mut stack: Vec<usize> = Vec::new();
        for m in qrx.find_iter(text) {
            if m.as_str().starts_with("</") {
                if let Some(st) = stack.pop() {
                    spans.push((st, m.end()));
                }
            } else {
                stack.push(m.start());
            }
        }
        for st in stack {
            spans.push((st, text.len()));
        }
    }
    merge_spans(spans)
}

fn fake_proof_hits(text: &str, lines: &[&str], spans: &[(usize, usize)]) -> Vec<(usize, String)> {
    // (line_no, snippet) for compliance/performance claims in the site's
    // own voice. Skipped inside excluded spans and inside an attributed
    // quote (M6). The tail is tag-stripped before the attribution test.
    let quotes = quote_spans(text);
    let mut hits: BTreeMap<usize, String> = BTreeMap::new();
    for m in fake_proof_rx().find_iter(text) {
        if inside_spans(spans, m.start()) {
            continue;
        }
        let mut skip = false;
        for (qs, qe) in &quotes {
            if *qs <= m.start() && m.start() < *qe {
                let tail: String = text[*qs..]
                    .chars()
                    .take(text[*qs..*qe].chars().count() + 1500)
                    .collect();
                let stripped = strip_tag_rx().replace_all(&tail, " ");
                if attribution_rx().is_match(&stripped) {
                    skip = true;
                }
                break;
            }
        }
        if skip {
            continue;
        }
        let line_no = line_of(text, m.start());
        if !hits.contains_key(&line_no) && line_no >= 1 && line_no <= lines.len() {
            hits.insert(line_no, lines[line_no - 1].to_string());
        }
    }
    hits.into_iter().collect()
}

fn eyebrow_hits(text: &str, lines: &[&str], spans: &[(usize, usize)]) -> Vec<(usize, String, bool)> {
    // (line_no, snippet, content) for eyebrow/kicker elements. content
    // is True when the eyebrow carries a statistic -- advisory; a generic
    // label stays purpose (M6). The legacy rounded-full + uppercase +
    // <h1> shape is kept as a second alternative, always a generic label.
    let mut hits: BTreeMap<usize, (String, bool)> = BTreeMap::new();
    let mut pos = 0;
    while let Some(caps) = eyebrow_open_rx().captures_at(text, pos) {
        let whole = caps.get(0).unwrap();
        let tag = caps.get(1).unwrap().as_str().to_lowercase();
        let close_rx = Regex::new(&format!(r"(?i)</{}\s*>", regex::escape(&tag))).unwrap();
        match close_rx.find_at(text, whole.end()) {
            Some(cm) => {
                if !inside_spans(spans, whole.start()) {
                    let inner = &text[whole.end()..cm.start()];
                    let inner_text =
                        squash(&decode_entities(&strip_tag_rx().replace_all(inner, " ")));
                    let mut content = digit_or_symbol_rx().is_match(&inner_text);
                    if !content && stat_word_rx().is_match(&inner_text) {
                        content = true;
                    }
                    if !content && stat_class_rx().is_match(inner) {
                        content = true;
                    }
                    let line_no = line_of(text, whole.start());
                    if !hits.contains_key(&line_no) && line_no >= 1 && line_no <= lines.len() {
                        hits.insert(line_no, (lines[line_no - 1].to_string(), content));
                    }
                }
                pos = cm.end();
            }
            None => {
                pos = whole.start() + 1;
            }
        }
    }
    for m in eyebrow_legacy_rx().find_iter(text) {
        if inside_spans(spans, m.start()) {
            continue;
        }
        let line_no = line_of(text, m.start());
        if !hits.contains_key(&line_no) && line_no >= 1 && line_no <= lines.len() {
            hits.insert(line_no, (lines[line_no - 1].to_string(), false));
        }
    }
    hits.into_iter().map(|(ln, (sn, ct))| (ln, sn, ct)).collect()
}

fn font_contexts(text: &str) -> Vec<String> {
    // Font-loading contexts (M1 stock-font-pair): font-family declaration
    // values, @font-face blocks, and <link> tags mentioning 'font'.
    let mut ctx = Vec::new();
    for caps in font_family_rx().captures_iter(text) {
        ctx.push(caps[1].to_string());
    }
    for m in font_face_rx().find_iter(text) {
        ctx.push(m.as_str().to_string());
    }
    for m in link_tag_rx().find_iter(text) {
        let tag = m.as_str();
        if tag.to_lowercase().contains("font") {
            ctx.push(tag.replace('+', " ").replace("%20", " "));
        }
    }
    ctx
}

fn font_pair_hits(text: &str) -> Vec<(&'static str, &'static str)> {
    // (fa, fb) stock font pairs present in font-loading contexts (M1).
    // Word boundaries on both names.
    let stock_pairs: [(&str, &str); 9] = [
        ("ibm plex sans", "ibm plex mono"),
        ("archivo", "ibm plex mono"),
        ("space grotesk", "inter"),
        ("poppins", "inter"),
        ("plus jakarta sans", "inter"),
        ("playfair display", "inter"),
        ("montserrat", "open sans"),
        ("sora", "inter"),
        ("manrope", "inter"),
    ];
    let ctx = font_contexts(text).join(" ").to_lowercase();
    let mut out = Vec::new();
    for (fa, fb) in stock_pairs {
        let ra = Regex::new(&format!(r"\b{}\b", regex::escape(fa))).unwrap();
        let rb = Regex::new(&format!(r"\b{}\b", regex::escape(fb))).unwrap();
        if ra.is_match(&ctx) && rb.is_match(&ctx) {
            out.push((fa, fb));
        }
    }
    out
}

fn img_in_demo_context(text: &str, img_start: usize) -> bool {
    // True when an <img> sits in a before/after comparison demo (M6):
    // the img's own tag carries a clip/compare signal, or an ancestor
    // within 3 levels does, or an ancestor within 3 levels whose subtree
    // holds >= 2 <img> tags and a clip/compare signal.
    let prefix_end = (img_start + 4).min(text.len());
    let lt = text[..prefix_end].rfind("<img");
    let gt = text[img_start..].find('>').map(|i| img_start + i);
    let own = match (lt, gt) {
        (Some(l), Some(g)) => &text[l..g + 1],
        _ => "",
    };
    if demo_sig_rx().is_match(own) {
        return true;
    }
    let elems = element_spans(text);
    let mut ancs: Vec<&ElemSpan> = elems
        .iter()
        .filter(|e| e.start < img_start && img_start < e.end)
        .collect();
    ancs.sort_by_key(|e| std::cmp::Reverse(e.start));
    for e in ancs.iter().take(3) {
        if demo_sig_rx().is_match(&e.open) {
            return true;
        }
        let sub = &text[e.start..e.end];
        if img_count_rx().find_iter(sub).count() >= 2 && demo_sig_rx().is_match(sub) {
            return true;
        }
    }
    false
}

fn normalize_form(s: &str) -> String {
    // Dose form identity (M5): lowercase, hyphens to spaces, whitespace
    // collapsed, surrounding punctuation stripped.
    let lower = s.to_lowercase().replace('-', " ");
    let collapsed = ws_rx().replace_all(&lower, " ").into_owned();
    collapsed
        .trim_matches(|c: char| " \t.,;:!?()[]{}\"'<>".contains(c))
        .to_string()
}

fn dose_severity(rule_id: &str, forms: &HashSet<String>, occurrences: usize, words: usize) -> &'static str {
    // 'purpose' when the dose is above the bar, else 'advisory' (M5).
    let (forms_bar, density_bar) = dose_bar(rule_id);
    if forms.len() >= forms_bar {
        return "purpose";
    }
    if let Some(db) = density_bar {
        if words > 0 && occurrences as f64 / words as f64 * 1000.0 >= db {
            return "purpose";
        }
    }
    "advisory"
}

fn scan_file(path: &str, data: &[u8]) -> FileResult {
    let ext = Path::new(path)
        .extension()
        .map(|e| format!(".{}", e.to_string_lossy().to_lowercase()))
        .unwrap_or_default();
    let text = String::from_utf8_lossy(data).into_owned();
    // Match Python str.splitlines(): no trailing empty line after a final
    // newline, and an empty file has zero lines.
    let lines: Vec<&str> = if text.is_empty() {
        Vec::new()
    } else {
        let mut v: Vec<&str> = text.split('\n').collect();
        if text.ends_with('\n') {
            v.pop();
        }
        v
    };
    let lowers: Vec<String> = lines.iter().map(|l| l.to_lowercase()).collect();
    let mut off: HashSet<String> = HashSet::new();
    for cap in disable_rx().captures_iter(&text) {
        off.insert(cap[1].to_string());
    }
    let mut findings: Vec<Finding> = Vec::new();
    let add = |r: &Rule, line_no: usize, snippet: &str, findings: &mut Vec<Finding>| {
        if off.contains(r.id) {
            return;
        }
        let s = truncate160(snippet.trim());
        findings.push(Finding {
            rule: r.id.to_string(),
            category: r.category.to_string(),
            severity: r.severity.to_string(),
            layer: layer_of(r.severity).to_string(),
            line: line_no,
            message: r.message.to_string(),
            snippet: s,
        });
    };
    // Second add closure with a severity override (M5 dose resolution):
    // the existing add closure cannot take a severity.
    let add_sev = |r: &Rule, line_no: usize, snippet: &str, sev: &str, findings: &mut Vec<Finding>| {
        if off.contains(r.id) {
            return;
        }
        let s = truncate160(snippet.trim());
        findings.push(Finding {
            rule: r.id.to_string(),
            category: r.category.to_string(),
            severity: sev.to_string(),
            layer: layer_of(sev).to_string(),
            line: line_no,
            message: r.message.to_string(),
            snippet: s,
        });
    };
    // Line start offsets (for mapping a per-line match back to a whole-text
    // position, so M2 span-exclusion can test it).
    let mut line_starts: Vec<usize> = Vec::new();
    let mut _pos = 0usize;
    for ln in &lines {
        line_starts.push(_pos);
        _pos += ln.len() + 1;
    }
    // M2: spans whose content is not visible copy (markup files only).
    let spans: Vec<(usize, usize)> = if MARKUP_EXTS.contains(&ext.as_str()) {
        excluded_spans(&text, EXCLUDED_TAGS)
    } else {
        Vec::new()
    };
    // M1 pure-black-white needs svg-only spans: a <style> block defining
    // the page's own colors IS content-surface context (the absorbed
    // probe's fixture relies on this); only svg logo fills are excluded.
    let svg_spans: Vec<(usize, usize)> = if MARKUP_EXTS.contains(&ext.as_str()) {
        excluded_spans(&text, &["svg"])
    } else {
        Vec::new()
    };
    let hidden: Vec<(usize, usize)> = if MARKUP_EXTS.contains(&ext.as_str()) {
        hidden_spans(&text)
    } else {
        Vec::new()
    };
    // M5: dose rules are collected here and resolved after the loop, so
    // the saas-2026-cluster support check still sees buzzword.
    let mut dose_hits: BTreeMap<&'static str, BTreeMap<usize, Vec<String>>> = BTreeMap::new();
    for rid in ["buzzword", "generic-cta", "stock-phrase"] {
        dose_hits.insert(rid, BTreeMap::new());
    }
    let res = rule_regexes();
    for (ri, r) in rules().iter().enumerate() {
        if !r.scopes.contains(&ext.as_str()) || (res[ri].is_none() && r.check.is_none()) {
            continue;
        }
        if dose_hits.contains_key(r.id) {
            if let Some(re) = &res[ri] {
                for (i, line) in lines.iter().enumerate() {
                    if !line_passes_prefilter(r.id, &lowers[i]) {
                        continue;
                    }
                    for caps in re.captures_iter(line) {
                        let m = caps.get(0).unwrap();
                        if inside_spans(&spans, line_starts[i] + m.start()) {
                            continue;
                        }
                        let form = if r.id == "stock-phrase" {
                            normalize_form(m.as_str())
                        } else {
                            let g = caps.get(1).map(|g| g.as_str()).unwrap_or(m.as_str());
                            normalize_form(g)
                        };
                        dose_hits.get_mut(r.id).unwrap().entry(i + 1).or_default().push(form);
                    }
                }
            }
            continue;
        }
        if COPY_SPAN_RULES.contains(&r.id) {
            if let Some(re) = &res[ri] {
                for (i, line) in lines.iter().enumerate() {
                    if !line_passes_prefilter(r.id, &lowers[i]) {
                        continue;
                    }
                    for m in re.find_iter(line) {
                        if !inside_spans(&spans, line_starts[i] + m.start()) {
                            add(r, i + 1, line, &mut findings);
                            break;
                        }
                    }
                }
            }
            continue;
        }
        for (i, line) in lines.iter().enumerate() {
            if !line_passes_prefilter(r.id, &lowers[i]) {
                continue;
            }
            let hit = if let Some(re) = &res[ri] {
                re.is_match(line)
            } else if let Some(check) = r.check {
                check(line)
            } else {
                false
            };
            if hit {
                add(r, i + 1, line, &mut findings);
            }
        }
    }
    // M5 dose resolution (line-loop dose rules): purpose above the bar,
    // advisory below. Resolved here, before the UI_EXT block, so the
    // saas-2026-cluster support check still sees buzzword.
    if COPY_EXT.contains(&ext.as_str()) {
        let words = visible_words(&text, &spans);
        for (rid, per_line) in &dose_hits {
            if per_line.is_empty() {
                continue;
            }
            let mut forms: HashSet<String> = HashSet::new();
            let mut occ = 0usize;
            for fl in per_line.values() {
                forms.extend(fl.iter().cloned());
                occ += fl.len();
            }
            let sev = dose_severity(rid, &forms, occ, words);
            for (ln, _) in per_line {
                add_sev(rule_by_id(rid), *ln, lines[ln - 1], sev, &mut findings);
            }
        }
    }
    if UI_EXT.contains(&ext.as_str()) {
        // Per-tag checks (M1/M6): img-no-alt and img-no-size have no line
        // pattern; they need tag-level context (alt, aria-hidden, sizing
        // classes, demo container), so they are evaluated per <img> tag.
        for m in img_tag_rx().find_iter(&text) {
            let tag = m.as_str();
            let ln = line_of(&text, m.start());
            let line = if ln - 1 < lines.len() { lines[ln - 1] } else { tag };
            let tlow = tag.to_lowercase();
            // img-no-alt (hard): no alt attribute, not decorative-marked
            // (aria-hidden / role=presentation), not in a demo/comparison
            // slider. An img WITH alt (even alt="") never fires.
            if !alt_rx().is_match(tag) {
                if !aria_hidden_rx().is_match(tag) && !role_presentation_rx().is_match(tag)
                    && !img_in_demo_context(&text, m.start())
                {
                    add(rule_by_id("img-no-alt"), ln, line, &mut findings);
                }
            }
            // img-no-size (quality): no width/height/aspect (attribute,
            // CSS sizing class, or style), not decorative-marked
            // (alt="" or aria-hidden or role=presentation), not in a
            // demo/comparison slider.
            let mut sized = width_height_attr_rx().is_match(&tlow);
            if !sized {
                if let Some(cm) = class_attr_rx().captures(tag) {
                    let cls = cm.get(1).map(|g| g.as_str()).unwrap_or("");
                    for tok in cls.split_whitespace() {
                        if size_class_rx().is_match(tok) {
                            sized = true;
                            break;
                        }
                    }
                }
                if !sized && style_size_rx().is_match(tag) {
                    sized = true;
                }
            }
            let decorative = alt_empty_rx().is_match(tag)
                || tlow.contains("aria-hidden")
                || tlow.contains("role=\"presentation\"")
                || tlow.contains("role='presentation'");
            if !sized && !decorative && !img_in_demo_context(&text, m.start()) {
                add(rule_by_id("img-no-size"), ln, line, &mut findings);
            }
        }
        // M3: counting rules fire only when the absolute count reaches the
        // old threshold AND the density (markup-only count per 100 opening
        // tags) reaches the calibrated bar.
        let tags_n = tag_count(&text);
        let dens = |n: usize| -> f64 {
            if tags_n > 0 {
                n as f64 / tags_n as f64 * 100.0
            } else {
                0.0
            }
        };
        let blur = count_outside(blur_rx(), &text, &spans);
        if blur > 2 && dens(blur) >= density_bar("glass-overuse") {
            add(rule_by_id("glass-overuse"), 1, &format!("{blur} backdrop blur surfaces"), &mut findings);
        }
        let pills = count_outside(pill_rx(), &text, &spans);
        if pills >= 6 && dens(pills) >= density_bar("pill-everything") {
            add(rule_by_id("pill-everything"), 1, &format!("{pills} pill radius uses"), &mut findings);
        }
        let mut hits: Vec<(String, usize)> = Vec::new();
        for cap in card_rx().captures_iter(&text) {
            if let (Some(cls), Some(m)) = (cap.get(2), cap.get(0)) {
                hits.push((cls.as_str().to_string(), m.start()));
            }
        }
        let mut counts: HashMap<String, usize> = HashMap::new();
        for (cls, _) in &hits {
            *counts.entry(cls.clone()).or_insert(0) += 1;
        }
        let mut sorted: Vec<(String, usize)> = counts.into_iter().collect();
        sorted.sort_by(|a, b| b.1.cmp(&a.1));
        for (i, (k, v)) in sorted.iter().enumerate() {
            if i >= 3 {
                break;
            }
            if *v >= 4 {
                let positions: Vec<usize> = hits.iter().filter(|(c, _)| c == k).map(|(_, p)| *p).collect();
                if distinct_card_content(&text, &positions) {
                    continue;
                }
                let cls = if k.len() > 60 { &k[..60] } else { k.as_str() };
                add(rule_by_id("identical-cards"), 1, &format!("class '{cls}' x{v}"), &mut findings);
            }
        }
        // M1 nested-cards: a card component nested directly inside another
        // card component (same line, adjacent tags). BEM sub-elements and
        // the substring 'card' in a class name no longer count.
        if nested_card_pairs(&text) >= 1 {
            add(rule_by_id("nested-cards"), 1, "card element directly inside a card element", &mut findings);
        }
        // M6 eyebrow-chip: an eyebrow carrying a statistic is advisory;
        // a generic label stays purpose. Runs before the saas-2026-cluster
        // support check, which reads 'eyebrow-chip' from fired findings.
        for (ln, snippet, content) in eyebrow_hits(&text, &lines, &spans) {
            add_sev(
                rule_by_id("eyebrow-chip"),
                ln,
                &snippet,
                if content { "advisory" } else { "purpose" },
                &mut findings,
            );
        }
        let fades = fade_rx().find_iter(&text).count();
        if fades >= 5 {
            add(rule_by_id("fade-up-everywhere"), 1, &format!("{fades} fade-up entrances"), &mut findings);
        }
        let low_text = text.to_lowercase();
        if low_text.contains("<title") && !low_text.contains("og:image") {
            add(rule_by_id("missing-og-image"), 1, "head has a title but no og:image", &mut findings);
        }
        let interactive = interactive_rx().find_iter(&text).count();
        let styled = low_text.contains("<style") || ext == ".css" || ext == ".scss";
        if interactive >= 3 && styled && !feedback_rx().is_match(&text) {
            add(rule_by_id("no-hover-feedback"), 1, &format!("{interactive} interactive elements, no hover/focus feedback"), &mut findings);
        }
        let js_interactive = js_interactive_rx().find_iter(&text).count();
        if js_interactive >= 1 && !motion_rx().is_match(&text) {
            add(rule_by_id("no-motion"), 1, "JS interactivity with zero transition/animation", &mut findings);
        }
        if [".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte"].contains(&ext.as_str()) {
            let has_imagery = low_text.contains("<img") || low_text.contains("<svg")
                || low_text.contains("<video") || low_text.contains("background-image")
                || low_text.contains("<picture");
            if low_text.contains("<h1") && (low_text.contains("<button") || low_text.contains("btn")) && !has_imagery {
                add(rule_by_id("no-imagery"), 1, "headline and CTAs but zero imagery", &mut findings);
            }
            let heads: Vec<String> = h2_rx().captures_iter(&text)
                .map(|c| strip_tag_rx().replace_all(&c[1], "").trim().to_lowercase())
                .collect();
            let groups: [&[&str]; 4] = [
                &["feature", "fitur", "keunggulan"],
                &["testimon", "testimoni", "kata mereka"],
                &["pricing", "harga", "paket"],
                &["faq", "tanya", "pertanyaan"],
            ];
            let mut present: Vec<usize> = Vec::new();
            for g in groups {
                if let Some(i) = heads.iter().position(|h| g.iter().any(|k| h.contains(k))) {
                    present.push(i);
                }
            }
            let mut sorted_present = present.clone();
            sorted_present.sort_unstable();
            if present.len() >= 3 && present == sorted_present {
                add(rule_by_id("stock-section-order"), 1, "sections in stock template order", &mut findings);
            }
        }
        let distinct_vals = |re: &Regex| -> HashSet<String> {
            re.captures_iter(&text)
                .map(|c| c[1].split_whitespace().collect::<Vec<_>>().join(" ").to_lowercase())
                .collect()
        };
        let radii = distinct_vals(radius_val_rx());
        if radii.len() >= 5 {
            add(rule_by_id("radius-sprawl"), 1, &format!("{} distinct border-radius values", radii.len()), &mut findings);
        }
        let mut shadows = distinct_vals(shadow_val_rx());
        shadows.remove("none");
        if shadows.len() >= 4 {
            add(rule_by_id("shadow-sprawl"), 1, &format!("{} distinct box-shadow values", shadows.len()), &mut findings);
        }
        let sizes = distinct_vals(font_size_val_rx());
        if sizes.len() >= 8 {
            add(rule_by_id("font-size-sprawl"), 1, &format!("{} distinct font-size values", sizes.len()), &mut findings);
        }
        let tw_colors = count_outside(tw_color_rx(), &text, &spans);
        if tw_colors >= 8 && dens(tw_colors) >= density_bar("tailwind-defaults") {
            add(rule_by_id("tailwind-defaults"), 1, &format!("{tw_colors} default Tailwind color utilities"), &mut findings);
        }
        // M1 lucide-stock: a name counts only in icon-component context --
        // a <Name> component tag, a NameIcon suffix, an import, a data-icon
        // attribute, or inside an <svg> opening tag that also names the
        // lucide library. Bare English words no longer count. The
        // component/import checks stay case-sensitive, as the original
        // rule was.
        const LUCIDE_NAMES: &[&str] = &[
            "Sparkles", "Zap", "Shield", "Rocket", "Star", "Check", "ArrowRight", "Play", "Heart",
            "Globe", "Lock", "Users", "BarChart3", "BarChart", "Settings", "Search", "Menu",
            "ChevronRight", "Clock", "Award", "Target", "TrendingUp", "Layers", "Database",
            "Cloud", "Bell", "Calendar", "Mail", "Phone", "MapPin", "CreditCard", "ShoppingCart",
            "Truck", "RefreshCw", "Headphones", "ThumbsUp", "BadgeCheck", "Wand2", "Bot", "Cpu",
        ];
        let svg_tags: Vec<&str> = svg_tag_rx()
            .find_iter(&text)
            .map(|m| m.as_str())
            .filter(|t| t.to_lowercase().contains("lucide"))
            .collect();
        let mut lucide_set: HashSet<String> = HashSet::new();
        for name in LUCIDE_NAMES {
            let ctx_rx = Regex::new(&format!(
                r#"<{name}\b|{name}Icon\b|import[^\n;]*\b{name}\b|data-icon\s*=\s*["'][^"']*{name}"#
            ))
            .unwrap();
            for m in ctx_rx.find_iter(&text) {
                if !inside_spans(&spans, m.start()) {
                    lucide_set.insert(name.to_string());
                    break;
                }
            }
            if lucide_set.contains(*name) {
                continue;
            }
            let lower_name = name.to_lowercase();
            for svg in &svg_tags {
                if svg.to_lowercase().contains(&lower_name) {
                    lucide_set.insert(name.to_string());
                    break;
                }
            }
        }
        if lucide_set.len() >= 4 {
            let mut names: Vec<String> = lucide_set.iter().cloned().collect();
            names.sort();
            if names.len() > 6 {
                names.truncate(6);
            }
            add(
                rule_by_id("lucide-stock"),
                1,
                &format!("{} stock lucide icons: {}", lucide_set.len(), names.join(", ")),
                &mut findings,
            );
        }
        let low = text.to_lowercase();
        // M4 centered-hero: the h1 itself or an ancestor within
        // CENTERED_HERO_DEPTH levels must carry a centering signal.
        let centered = h1_centering_distances(&text)
            .iter()
            .any(|(_, d)| matches!(d, Some(v) if *v <= CENTERED_HERO_DEPTH));
        if centered {
            add(rule_by_id("centered-hero"), 1, "text-center + justify-center + h1", &mut findings);
        }
        // M1 stock-font-pair: word boundaries on both names, and both must
        // appear in a font-loading context (font-family, @font-face, font
        // <link>).
        for (a, b) in font_pair_hits(&text) {
            add(rule_by_id("stock-font-pair"), 1, &format!("stock pairing: {a} + {b}"), &mut findings);
            break;
        }
        let contains_any = |hs: &[&str]| hs.iter().any(|h| low.contains(h));
        let cream = contains_any(&["#f7f5ef", "#f5f1e8", "#faf7f0", "#f6f1e7", "#f8f5ee", "#fff8ec"]);
        let ink = contains_any(&["#1a1a18", "#111111", "#171717", "#1a1a1a", "#000000"]);
        let red = contains_any(&["#c1271b", "#dc2626", "#e11d48", "#ff3b30", "#d92b2b"]);
        let saas_grad = saas_grad_purple_rx().is_match(&low) && saas_grad_blue_rx().is_match(&low);
        if cream && ink && red {
            add(rule_by_id("familiar-palette"), 1, "paper cream + ink black + single red: the stock anti-slop look", &mut findings);
        } else if saas_grad {
            add(rule_by_id("familiar-palette"), 1, "purple-to-blue gradient: the stock SaaS look", &mut findings);
        }
        // Dark instrument cluster: no single tell proves it, the cluster does.
        // v1 trading dashboard passed the line rules yet read as a stock
        // dark dev-tool terminal: dark ground + mono everywhere + hairline
        // panels + letterspaced caps + one amber accent. Fire only when
        // at least 4 of the 5 signals are present, so a deliberate dark
        // instrument with its own identity does not trip it.
        let mut dark_signals: Vec<String> = Vec::new();
        if contains_any(&["#101418", "#0f1115", "#111418", "#101216", "#0d1117", "#0f1419", "#12161c", "#0d1216"]) {
            dark_signals.push("dark ground".to_string());
        }
        let mono_hits = dark_mono_rx().find_iter(&low).count();
        if mono_hits >= 4 {
            dark_signals.push(format!("mono x{mono_hits}"));
        }
        let hairline_hits = dark_hairline_rx().find_iter(&low).count();
        if hairline_hits >= 3 && contains_any(&["#232b33", "#1f2937", "#21262d", "#23272f", "#1e242e"]) {
            dark_signals.push(format!("hairline panels x{hairline_hits}"));
        }
        let caps_hits = dark_caps_rx().find_iter(&low).count();
        if caps_hits >= 3 {
            dark_signals.push(format!("letterspaced caps x{caps_hits}"));
        }
        if contains_any(&["#f5a524", "#f59e0b", "#eab308", "#d97706", "#fbbf24"]) {
            dark_signals.push("single amber accent".to_string());
        }
        if dark_signals.len() >= 4 {
            add(
                rule_by_id("dark-instrument"),
                1,
                &format!("stock dark dev-tool cluster ({}/5): {}", dark_signals.len(), dark_signals.join(", ")),
                &mut findings,
            );
        }
        let tags: Vec<_> = tag_rx().captures_iter(&text).collect();
        if tags.len() > 40 {
            let divs = tags.iter().filter(|c| c[1].eq_ignore_ascii_case("div")).count();
            if divs as f64 / tags.len() as f64 > 0.45 {
                add(rule_by_id("div-soup"), 1, &format!("{}/{} tags are div", divs, tags.len()), &mut findings);
            }
        }
        let important = text.matches("!important").count();
        if important >= 5 {
            add(rule_by_id("important-sprawl"), 1, &format!("{important} !important declarations"), &mut findings);
        }
        let otp = otp_rx().find_iter(&text).count();
        if otp >= 4 {
            add(rule_by_id("otp-boxes"), 1, &format!("{otp} single-character OTP boxes"), &mut findings);
        }
        if keyframes_rx().is_match(&text) && !low.contains("prefers-reduced-motion") {
            add(rule_by_id("no-reduced-motion"), 1, "animations with no prefers-reduced-motion path", &mut findings);
        }
        // M1 pure-black-white: #000/#fff count only in content-surface
        // context. Matches inside an <svg> span or inside a fill=
        // attribute value are logo ink, not a chosen black/white surface.
        // A <style> block is NOT excluded: it defines the page's own
        // colors, which is exactly content-surface context (2026-12-06:
        // excluding it broke the absorbed-rules probe, whose #000/#fff
        // live in a <style> block).
        let bw_black = pure_black_rx().find_iter(&text).any(|m| {
            !inside_spans(&svg_spans, m.start())
                && !fill_rx().is_match(&chars_before(&text, m.start(), 80))
        });
        let bw_white = pure_white_rx().find_iter(&text).any(|m| {
            !inside_spans(&svg_spans, m.start())
                && !fill_rx().is_match(&chars_before(&text, m.start(), 80))
        });
        if bw_black && bw_white {
            add(rule_by_id("pure-black-white"), 1, "pure #000 and pure #fff in one surface", &mut findings);
        }
        let fam_set: HashSet<String> = set_outside(accent_fam_rx(), &text, &spans);
        if fam_set.len() >= 4 && dens(fam_set.len()) >= density_bar("accent-sprawl") {
            let mut fams: Vec<String> = fam_set.iter().cloned().collect();
            fams.sort();
            add(rule_by_id("accent-sprawl"), 1, &format!("{} accent families: {}", fam_set.len(), fams.join(", ")), &mut findings);
        }
        let arbitrary = count_outside(arbitrary_rx(), &text, &spans);
        if arbitrary >= 8 && dens(arbitrary) >= density_bar("arbitrary-values") {
            add(rule_by_id("arbitrary-values"), 1, &format!("{arbitrary} arbitrary pixel values"), &mut findings);
        }
        let webgl = (low.contains("getcontext") && low.contains("webgl")) || low.contains("webglrenderer");
        if webgl && low.contains("requestanimationframe") && !low.contains("prefers-reduced-motion") && !low.contains("matchmedia") {
            add(rule_by_id("webgl-no-reduced-motion"), 1, "WebGL render loop with no prefers-reduced-motion path", &mut findings);
        }
        let network = text.contains("fetch(") || low.contains("xmlhttprequest") || low.contains("axios") || text.contains("$.ajax") || low.contains("sendbeacon");
        if low.contains("preventdefault") && thanks_rx().is_match(&low) && !network {
            add(rule_by_id("fake-form-thanks"), 1, "form says thanks without sending anything", &mut findings);
        }
        let serif_display = contains_any(&["playfair", "fraunces", "instrument serif", "source serif", "noto serif", "libre baskerville", "eb garamond", "cormorant", "font-serif"]);
        let terracotta = contains_any(&["#c05621", "#c2410c", "#9a3412", "#b4552d", "#a0522d", "#c66a3d", "#a44a24", "#b45309"]);
        if serif_display && terracotta && cream {
            add(rule_by_id("serif-terracotta"), 1, "serif display + terracotta accent + cream ground", &mut findings);
        }
        // 2026 AI-startup SaaS cluster: the converged 2026 default is a
        // palette core (cream ground + terracotta accent + serif display)
        // PLUS stock supporting signals. The core alone is not slop - a
        // deliberate cream page with its own serif has only 2 of the 3
        // core legs and no support, and a real SaaS page has the support
        // signals but none of the core. Fire only when the full core is
        // present AND >= 2 support signals converge, so neither a
        // deliberate cream background nor a stock SaaS layout trips it
        // on its own.
        if serif_display && terracotta && cream {
            let fired: HashSet<&str> = findings.iter().map(|f| f.rule.as_str()).collect();
            let mut support: Vec<&str> = Vec::new();
            if fired.contains("stock-font-pair") {
                support.push("stock font pair");
            }
            if fired.contains("centered-hero") {
                support.push("centered hero");
            }
            if fired.contains("buzzword") {
                support.push("buzzwords");
            }
            if saas_grad {
                support.push("purple-blue gradient");
            }
            if fired.contains("bento-grid") {
                support.push("bento grid");
            }
            if fired.contains("gradient-blob") {
                support.push("gradient blob");
            }
            if fired.contains("count-up-stats") {
                support.push("count-up stats");
            }
            if fired.contains("eyebrow-chip") {
                support.push("eyebrow chip");
            }
            if support.len() >= 2 {
                add(
                    rule_by_id("saas-2026-cluster"),
                    1,
                    &format!("2026 SaaS cluster (support {}/8): {}", support.len(), support.join(", ")),
                    &mut findings,
                );
            }
        }
        let hover_styled = low.contains(":hover") || low.contains("hover:");
        let focus_styled = low.contains(":focus") || low.contains("focus:") || low.contains("focus-visible:");
        if interactive >= 3 && styled && hover_styled && !focus_styled {
            add(rule_by_id("no-focus-visible"), 1, "hover states styled but no focus style anywhere", &mut findings);
        }
        let disabled_styled = low.contains(":disabled") || low.contains("[disabled]") || low.contains("disabled:") || low.contains("aria-disabled");
        if styled && disabled_attr_rx().is_match(&text) && !disabled_styled {
            add(rule_by_id("no-disabled-state"), 1, "disabled controls in markup with no disabled styling", &mut findings);
        }
        let section_pads: Vec<String> = section_pad_rx().captures_iter(&text)
            .map(|c| c[1].split_whitespace().collect::<Vec<_>>().join(" ").to_lowercase())
            .collect();
        if section_pads.len() >= 4 {
            let distinct: HashSet<&String> = section_pads.iter().collect();
            if distinct.len() == 1 {
                add(rule_by_id("monotonous-spacing"), 1, &format!("{} sections all padded '{}'", section_pads.len(), section_pads[0]), &mut findings);
            }
        }
        let pointer_move = low.contains("pointermove") || low.contains("mousemove");
        if pointer_move && text.contains(".style") && !low.contains("requestanimationframe") {
            add(rule_by_id("pointer-no-raf"), 1, "pointermove writes styles without requestAnimationFrame", &mut findings);
        }
        // Second-wave dose rules (v2.0.0), mirror of slopbane.py.
        let eyebrows = eyebrow_density_rx().find_iter(&text).count();
        let h2_count = h2_tag_rx().find_iter(&text).count();
        if eyebrows >= 4 && h2_count >= 3 && eyebrows >= h2_count {
            add(rule_by_id("eyebrow-density"), 1, &format!("{eyebrows} eyebrow labels over {h2_count} headings"), &mut findings);
        }
        let radius_decls: Vec<String> = radius_val_rx().captures_iter(&text)
            .map(|c| c[1].split_whitespace().collect::<Vec<_>>().join(" ").to_lowercase())
            .filter(|v| v != "0" && v != "0px" && !v.contains("999") && v != "50%")
            .collect();
        let rounded_classes: Vec<String> = rounded_class_rx().captures_iter(&text).map(|c| c[1].to_string()).collect();
        let distinct_radius: HashSet<&String> = radius_decls.iter().collect();
        let distinct_rounded: HashSet<&String> = rounded_classes.iter().collect();
        if radius_decls.len() >= 8 && distinct_radius.len() == 1 {
            add(rule_by_id("radius-monotony"), 1, &format!("{} border-radius declarations, all '{}'", radius_decls.len(), radius_decls[0]), &mut findings);
        } else if rounded_classes.len() >= 8 && distinct_rounded.len() == 1 {
            add(rule_by_id("radius-monotony"), 1, &format!("{} rounded-{} classes, no other radius step", rounded_classes.len(), rounded_classes[0]), &mut findings);
        }
        let center_signals = center_signal_rx().find_iter(&text).count();
        let left_signals = left_signal_rx().find_iter(&text).count();
        if center_signals >= 8 && left_signals <= 1 {
            add(rule_by_id("centered-everything"), 1, &format!("{center_signals} centering signals, {left_signals} left-aligned"), &mut findings);
        }
        if [".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte"].contains(&ext.as_str()) {
            let label_fors: HashSet<String> = label_for_rx().captures_iter(&text).map(|c| c[1].to_string()).collect();
            let label_spans: Vec<(usize, usize)> = label_span_rx().find_iter(&text).map(|m| (m.start(), m.end())).collect();
            for cap in control_rx().captures_iter(&text) {
                let whole = cap.get(0).unwrap();
                let tag = whole.as_str();
                let kind = cap[1].to_lowercase();
                let tlow = tag.to_lowercase();
                if kind == "input" && skip_type_rx().is_match(&tlow) {
                    continue;
                }
                // M6 input-no-label: a non-user-facing control does not
                // fire -- an internal tabindex="-1" input, or a control
                // inside an aria-hidden subtree.
                if tabindex_rx().is_match(&tlow) {
                    continue;
                }
                if !hidden.is_empty() && inside_spans(&hidden, whole.start()) {
                    continue;
                }
                if tlow.contains("aria-label") {
                    continue;
                }
                if let Some(idm) = id_attr_rx().captures(tag) {
                    if label_fors.contains(&idm[1]) {
                        continue;
                    }
                }
                if label_spans.iter().any(|(s, e)| *s <= whole.start() && whole.start() < *e) {
                    continue;
                }
                let line_no = text[..whole.start()].matches('\n').count() + 1;
                let snippet = if line_no - 1 < lines.len() { lines[line_no - 1] } else { tag };
                add(rule_by_id("input-no-label"), line_no, snippet, &mut findings);
            }
        }
    }
    if COPY_EXT.contains(&ext.as_str()) {
        // M1 triad-copy: count only triads whose three items are all
        // adjectives (TRIAD_ADJECTIVES), in visible copy only (M2).
        let mut triads = 0usize;
        for caps in triad_rx().captures_iter(&text) {
            let m = caps.get(0).unwrap();
            if inside_spans(&spans, m.start()) {
                continue;
            }
            let words: Vec<String> = (1..=3).map(|i| caps[i].to_lowercase()).collect();
            if words.iter().all(|w| TRIAD_ADJECTIVES.contains(&w.as_str())) {
                triads += 1;
            }
        }
        if triads >= 3 {
            add(rule_by_id("triad-copy"), 1, &format!("{triads} adjective triads"), &mut findings);
        }
        // Middle-dot meta (v2.0.0): separator-built meta lines repeated.
        let dot_meta = count_outside(dot_meta_rx(), &text, &spans);
        if dot_meta >= 6 {
            add(rule_by_id("middle-dot-meta"), 1, &format!("{dot_meta} middle-dot meta separators"), &mut findings);
        }
        // M2+M5 slop-word: hits in visible copy only; purpose above the
        // dose bar, advisory below.
        let (slop_hits, slop_forms, slop_occ) = slop_word_hits(&text, &lines, &spans);
        if !slop_hits.is_empty() {
            let words = visible_words(&text, &spans);
            let sev = dose_severity("slop-word", &slop_forms, slop_occ, words);
            for (line_no, snippet) in slop_hits {
                add_sev(rule_by_id("slop-word"), line_no, &snippet, sev, &mut findings);
            }
        }
        for (line_no, snippet) in brand_word_hits(&text) {
            add(rule_by_id("copy-brand-word"), line_no, &snippet, &mut findings);
        }
        // M1 placeholder-identity ('Your Company' helper) and trusted-by
        // ('backed by' helper): the line-loop regex covers the other
        // alternatives; the helpers cover the context-sensitive ones.
        for (line_no, snippet) in your_company_hits(&text, &lines, &spans) {
            add(rule_by_id("placeholder-identity"), line_no, &snippet, &mut findings);
        }
        for (line_no, snippet) in backed_by_hits(&text, &lines, &spans) {
            add(rule_by_id("trusted-by"), line_no, &snippet, &mut findings);
        }
        // M6 fake-proof: claims in the site's own voice only.
        for (line_no, snippet) in fake_proof_hits(&text, &lines, &spans) {
            add(rule_by_id("fake-proof"), line_no, &snippet, &mut findings);
        }
    }
    if EFFECT_EXT.contains(&ext.as_str()) {
        if text.contains("useEffect") && text.contains("fetch(") && !text.contains("AbortController") {
            add(rule_by_id("useeffect-fetch"), 1, "useEffect + fetch( with no AbortController", &mut findings);
        }
    }
    if JSX_EXT.contains(&ext.as_str()) {
        let inline_styles = inline_rx().find_iter(&text).count();
        if inline_styles >= 6 {
            add(rule_by_id("inline-style"), 1, &format!("{inline_styles} inline style objects"), &mut findings);
        }
    }
    if CODE_EXT.contains(&ext.as_str()) {
        let (generic, words0) = count_words(&text);
        let words = if words0 < 1 { 1 } else { words0 };
        if generic >= 25 && generic as f64 / words as f64 > 0.06 {
            add(rule_by_id("generic-name"), 1, &format!("{generic} generic identifiers"), &mut findings);
        }
        let mut norm: Vec<String> = Vec::new();
        for ln in &lines {
            let t = ws_rx().replace_all(ln.trim(), " ").into_owned();
            if t.len() > 3
                && !t.starts_with("//")
                && !t.starts_with('#')
                && !t.starts_with('*')
                && !t.starts_with("import")
                && !t.starts_with("from")
            {
                norm.push(t);
            }
        }
        let hashes: Vec<u64> = norm.iter().map(|l| fnv1a64(l.as_bytes())).collect();
        let mut seen: HashSet<[u64; 6]> = HashSet::new();
        let mut dup = 0usize;
        if hashes.len() >= 6 {
            for i in 0..=hashes.len() - 6 {
                let mut block = [0u64; 6];
                block.copy_from_slice(&hashes[i..i + 6]);
                if seen.contains(&block) {
                    dup += 1;
                }
                seen.insert(block);
            }
        }
        if dup >= 1 {
            add(rule_by_id("duplicate-block"), 1, &format!("{dup} repeated 6-line blocks"), &mut findings);
        }
        if lines.len() > 600 {
            add(rule_by_id("long-file"), 1, &format!("{} lines", lines.len()), &mut findings);
        }
        let (mut code_lines, mut comment_lines) = (0usize, 0usize);
        for ln in &lines {
            let t = ln.trim();
            if t.is_empty() {
                continue;
            }
            code_lines += 1;
            if t.starts_with("//") || t.starts_with('#') || t.starts_with('*') || t.starts_with("/*") {
                comment_lines += 1;
            }
        }
        if code_lines > 40 && comment_lines as f64 / code_lines as f64 > 0.45 {
            add(rule_by_id("comment-density"), 1, &format!("{comment_lines}/{code_lines} comment lines"), &mut findings);
        }
    }
    // dedupe + cap 5 per rule
    let mut seen_keys: HashSet<String> = HashSet::new();
    let mut per_rule: HashMap<String, usize> = HashMap::new();
    let mut capped: Vec<Finding> = Vec::new();
    for f in findings {
        let key = format!("{}|{}|{}", f.rule, f.line, f.snippet);
        let count = per_rule.get(&f.rule).copied().unwrap_or(0);
        if seen_keys.contains(&key) || count >= 5 {
            continue;
        }
        seen_keys.insert(key);
        per_rule.insert(f.rule.clone(), count + 1);
        capped.push(f);
    }
    FileResult { path: path.to_string(), error: String::new(), findings: capped }
}

fn iter_files(paths: &[String]) -> Result<Vec<String>, String> {
    let mut out: Vec<String> = Vec::new();
    for p in paths {
        let meta = std::fs::metadata(p).map_err(|e| format!("{p}: {e}"))?;
        if !meta.is_dir() {
            out.push(p.clone());
            continue;
        }
        let mut stack: Vec<PathBuf> = vec![PathBuf::from(p)];
        while let Some(dir) = stack.pop() {
            let entries = match std::fs::read_dir(&dir) {
                Ok(e) => e,
                Err(_) => continue,
            };
            for entry in entries.flatten() {
                let path = entry.path();
                let is_dir = entry.file_type().map(|t| t.is_dir()).unwrap_or(false);
                if is_dir {
                    let name = entry.file_name().to_string_lossy().into_owned();
                    if !SKIP_DIRS.contains(&name.as_str()) {
                        stack.push(path);
                    }
                } else {
                    out.push(path.to_string_lossy().into_owned());
                }
            }
        }
    }
    out.sort();
    Ok(out)
}

// Minimal SHA-256 (FIPS 180-4) for the scan cache; avoids a crypto dependency.
fn sha256_hex(data: &[u8]) -> String {
    const K: [u32; 64] = [
        0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
        0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
        0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
        0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
        0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
        0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
        0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
        0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
    ];
    let mut h: [u32; 8] = [
        0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19,
    ];
    let bitlen = (data.len() as u64) * 8;
    let mut msg = data.to_vec();
    msg.push(0x80);
    while msg.len() % 64 != 56 {
        msg.push(0);
    }
    msg.extend_from_slice(&bitlen.to_be_bytes());
    for chunk in msg.chunks_exact(64) {
        let mut w = [0u32; 64];
        for i in 0..16 {
            w[i] = u32::from_be_bytes([chunk[i * 4], chunk[i * 4 + 1], chunk[i * 4 + 2], chunk[i * 4 + 3]]);
        }
        for i in 16..64 {
            let s0 = w[i - 15].rotate_right(7) ^ w[i - 15].rotate_right(18) ^ (w[i - 15] >> 3);
            let s1 = w[i - 2].rotate_right(17) ^ w[i - 2].rotate_right(19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16]
                .wrapping_add(s0)
                .wrapping_add(w[i - 7])
                .wrapping_add(s1);
        }
        let (mut a, mut b, mut c, mut d, mut e, mut f, mut g, mut hh) =
            (h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7]);
        for i in 0..64 {
            let s1 = e.rotate_right(6) ^ e.rotate_right(11) ^ e.rotate_right(25);
            let ch = (e & f) ^ ((!e) & g);
            let t1 = hh
                .wrapping_add(s1)
                .wrapping_add(ch)
                .wrapping_add(K[i])
                .wrapping_add(w[i]);
            let s0 = a.rotate_right(2) ^ a.rotate_right(13) ^ a.rotate_right(22);
            let maj = (a & b) ^ (a & c) ^ (b & c);
            let t2 = s0.wrapping_add(maj);
            hh = g;
            g = f;
            f = e;
            e = d.wrapping_add(t1);
            d = c;
            c = b;
            b = a;
            a = t1.wrapping_add(t2);
        }
        h[0] = h[0].wrapping_add(a);
        h[1] = h[1].wrapping_add(b);
        h[2] = h[2].wrapping_add(c);
        h[3] = h[3].wrapping_add(d);
        h[4] = h[4].wrapping_add(e);
        h[5] = h[5].wrapping_add(f);
        h[6] = h[6].wrapping_add(g);
        h[7] = h[7].wrapping_add(hh);
    }
    h.iter().map(|x| format!("{x:08x}")).collect()
}

#[derive(Serialize, Deserialize, Clone)]
struct CacheEntry {
    hash: String,
    findings: Vec<Finding>,
}

#[derive(Serialize, Deserialize, Default)]
struct CacheFile {
    rules_version: String,
    entries: BTreeMap<String, CacheEntry>,
}

// Path relative to cwd, matching Python os.path.relpath: absolutize
// first, then walk up with ".." segments. Baseline keys must match
// across implementations even for scan paths outside the cwd.
fn relpath(path: &str) -> String {
    let cwd = match std::env::current_dir() {
        Ok(c) => c,
        Err(_) => return path.trim_start_matches("./").to_string(),
    };
    let p = Path::new(path);
    let abs = if p.is_absolute() { p.to_path_buf() } else { cwd.join(p) };
    let mut comps: Vec<String> = Vec::new();
    for c in abs.components() {
        match c {
            std::path::Component::ParentDir => {
                comps.pop();
            }
            std::path::Component::Normal(s) => comps.push(s.to_string_lossy().to_string()),
            _ => {}
        }
    }
    let cwd_comps: Vec<String> = cwd
        .components()
        .filter_map(|c| match c {
            std::path::Component::Normal(s) => Some(s.to_string_lossy().to_string()),
            _ => None,
        })
        .collect();
    let mut i = 0;
    while i < comps.len() && i < cwd_comps.len() && comps[i] == cwd_comps[i] {
        i += 1;
    }
    let mut parts: Vec<String> = vec!["..".to_string(); cwd_comps.len() - i];
    parts.extend(comps[i..].iter().cloned());
    if parts.is_empty() {
        ".".to_string()
    } else {
        parts.join("/")
    }
}

fn key_of(path: &str, f: &Finding) -> String {
    format!("{}|{}|{}|{}", relpath(path), f.rule, f.line, f.snippet)
}

// Subcommands: apca / design-check / design-gate (ports of the Python tools).

fn hex_rgb(h: &str) -> Option<(u8, u8, u8)> {
    let h = h.trim_start_matches('#');
    let h = if h.len() == 3 {
        h.chars().flat_map(|c| [c, c]).collect::<String>()
    } else {
        h.to_string()
    };
    if h.len() != 6 {
        return None;
    }
    Some((
        u8::from_str_radix(&h[0..2], 16).ok()?,
        u8::from_str_radix(&h[2..4], 16).ok()?,
        u8::from_str_radix(&h[4..6], 16).ok()?,
    ))
}

fn lum_hex(hexs: &str) -> f64 {
    let (r, g, b) = hex_rgb(hexs).unwrap_or((0, 0, 0));
    let f = |v: u8| {
        let c = v as f64 / 255.0;
        if c <= 0.03928 { c / 12.92 } else { ((c + 0.055) / 1.055).powf(2.4) }
    };
    0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
}

fn wcag_ratio(a: &str, b: &str) -> f64 {
    let (la, lb) = (lum_hex(a), lum_hex(b));
    (la.max(lb) + 0.05) / (la.min(lb) + 0.05)
}

fn apca_lc(fg: &str, bg: &str) -> f64 {
    fn y(c: (u8, u8, u8)) -> f64 {
        let (r, g, b) = (c.0 as f64 / 255.0, c.1 as f64 / 255.0, c.2 as f64 / 255.0);
        let mut yy = r.powf(2.4) * 0.2126729 + g.powf(2.4) * 0.7151522 + b.powf(2.4) * 0.0721750;
        if yy <= 0.022 {
            yy += (0.022 - yy).powf(1.414);
        }
        yy
    }
    let (txt_y, bg_y) = (y(hex_rgb(fg).unwrap_or((0, 0, 0))), y(hex_rgb(bg).unwrap_or((0, 0, 0))));
    if (bg_y - txt_y).abs() < 0.0005 {
        return 0.0;
    }
    if bg_y > txt_y {
        let sapc = (bg_y.powf(0.56) - txt_y.powf(0.57)) * 1.14;
        if sapc < 0.1 { 0.0 } else { (sapc - 0.027) * 100.0 }
    } else {
        let sapc = (bg_y.powf(0.65) - txt_y.powf(0.62)) * 1.14;
        if sapc > -0.1 { 0.0 } else { (sapc + 0.027) * 100.0 }
    }
}

fn cmd_apca(args: &[String]) -> i32 {
    if args.len() < 2 {
        eprintln!("usage: slopbane apca <#fg> <#bg>");
        return 1;
    }
    let (fg, bg) = (&args[0], &args[1]);
    let r = wcag_ratio(fg, bg);
    let lc = apca_lc(fg, bg);
    let verdict = if lc.abs() >= 75.0 {
        "body text OK"
    } else if lc.abs() >= 60.0 {
        "large text OK"
    } else if lc.abs() >= 45.0 {
        "UI components only"
    } else {
        "too low - do not ship text on this pair"
    };
    println!("{fg} on {bg}: WCAG {r:.1}:1, APCA Lc {lc:.1} ({verdict})");
    0
}

fn line_of(text: &str, pos: usize) -> usize {
    text[..pos].matches('\n').count() + 1
}

fn design_check_file(text: &str) -> Vec<(usize, &'static str, String)> {
    let mut out: Vec<(usize, &'static str, String)> = Vec::new();
    let spacing = Regex::new(r"\b(margin|padding|gap|row-gap|column-gap)(-(top|bottom|left|right))?\s*:\s*([^;}{]+)").unwrap();
    let pxval = Regex::new(r"(-?\d+(?:\.\d+)?)px").unwrap();
    let lineh = Regex::new(r"line-height\s*:\s*([\d.]+)").unwrap();
    let upper = Regex::new(r"text-transform\s*:\s*uppercase").unwrap();
    let tracking = Regex::new(r"letter-spacing\s*:").unwrap();
    let heading = Regex::new(r"(?i)<h([1-6])\b").unwrap();
    let btn_rule = Regex::new(r"(?i)([^{}]*\b(button|\.btn|input|select|textarea)[^{}]*)\{([^{}]*)\}").unwrap();
    let color = Regex::new(r"(?:^|[^-a-zA-Z0-9_])color\s*:\s*(#[0-9a-fA-F]{6})").unwrap();
    let bgre = Regex::new(r"background(?:-color)?\s*:\s*(#[0-9a-fA-F]{6})").unwrap();
    let fontsz = Regex::new(r"font-size\s*:\s*([\d.]+)px").unwrap();
    let clampmax = Regex::new(r"font-size\s*:\s*clamp\([^)]*?([\d.]+)px\s*\)").unwrap();
    let padv = Regex::new(r"padding\s*:\s*([\d.]+)px(?:\s+[\d.]+px)?").unwrap();
    let block = Regex::new(r"([^{}]*)\{([^{}]*)\}").unwrap();
    let hsel = Regex::new(r"\bh[1-6]\b").unwrap();

    let (mut off, mut total_sp) = (0i64, 0i64);
    let mut distinct_sp: HashSet<String> = HashSet::new();
    for m in spacing.find_iter(text) {
        let cap = spacing.captures_at(text, m.start()).unwrap();
        for v in pxval.find_iter(cap.get(4).map(|g| g.as_str()).unwrap_or("")) {
            total_sp += 1;
            if let Some(g) = pxval.captures(v.as_str()).and_then(|c| c.get(1)) {
                distinct_sp.insert(g.as_str().to_string());
            }
            let val: f64 = pxval.captures(v.as_str()).and_then(|c| c.get(1)).and_then(|g| g.as_str().parse().ok()).unwrap_or(0.0);
            if val % 4.0 != 0.0 {
                off += 1;
            }
        }
    }
    if total_sp >= 10 && (off as f64 / total_sp as f64) > 0.25 {
        out.push((1, "spacing-off-scale", format!("{off}/{total_sp} spacing values off the 4px scale")));
    }
    if total_sp >= 8 && distinct_sp.len() <= 2 {
        out.push((1, "rhythm-flat",
            format!("{total_sp} spacing values collapse to {} distinct value(s); sections breathe by content, not by metronome", distinct_sp.len())));
    }
    for cap in block.captures_iter(text) {
        let m = cap.get(0).unwrap();
        let selector = cap.get(1).map(|g| g.as_str()).unwrap_or("");
        let body = cap.get(2).map(|g| g.as_str()).unwrap_or("");
        if let Some(lh) = lineh.captures(body) {
            let v: f64 = lh.get(1).unwrap().as_str().parse().unwrap_or(0.0);
            if v < 1.35 {
                let big = fontsz.captures(body).and_then(|c| c.get(1)).and_then(|g| g.as_str().parse::<f64>().ok()).map(|x| x >= 24.0).unwrap_or(false)
                    || clampmax.captures(body).and_then(|c| c.get(1)).and_then(|g| g.as_str().parse::<f64>().ok()).map(|x| x >= 24.0).unwrap_or(false);
                if !hsel.is_match(selector) && !big {
                    out.push((line_of(text, m.start()), "line-height-tight", format!("line-height {} under 1.35", lh.get(1).unwrap().as_str())));
                }
            }
        }
        if upper.is_match(body) && !tracking.is_match(body) {
            out.push((line_of(text, m.start()), "uppercase-no-tracking", "uppercase text without letter-spacing".to_string()));
        }
        if let (Some(fg), Some(bg)) = (color.captures(body), bgre.captures(body)) {
            let (fgs, bgs) = (fg.get(1).unwrap().as_str(), bg.get(1).unwrap().as_str());
            let r = wcag_ratio(fgs, bgs);
            let lc = apca_lc(fgs, bgs).abs();
            if r < 4.5 {
                out.push((line_of(text, m.start()), "contrast-pair", format!("{fgs} on {bgs} = {r:.1}:1 WCAG, APCA Lc {lc:.0}, under 4.5")));
            } else if lc < 45.0 {
                out.push((line_of(text, m.start()), "contrast-apca", format!("{fgs} on {bgs} passes WCAG {r:.1}:1 but APCA Lc {lc:.0} under 45 - saturated-color trap")));
            }
        }
    }
    let heads: Vec<i64> = heading.captures_iter(text).filter_map(|c| c.get(1)).filter_map(|g| g.as_str().parse().ok()).collect();
    if !heads.is_empty() {
        let h1 = heads.iter().filter(|h| **h == 1).count();
        if h1 > 1 {
            out.push((1, "heading-order", format!("{h1} h1 elements; one page, one h1")));
        }
        let mut prev = 0i64;
        for h in &heads {
            if prev != 0 && *h > prev + 1 {
                out.push((1, "heading-order", format!("heading level skips h{prev} -> h{h}")));
                break;
            }
            prev = *h;
        }
    }
    for cap in btn_rule.captures_iter(text) {
        let m = cap.get(0).unwrap();
        let body = cap.get(3).map(|g| g.as_str()).unwrap_or("");
        if let (Some(fs), Some(pad)) = (fontsz.captures(body), padv.captures(body)) {
            let fsv: f64 = fs.get(1).unwrap().as_str().parse().unwrap_or(0.0);
            let padv_v: f64 = pad.get(1).unwrap().as_str().parse().unwrap_or(0.0);
            let est = fsv * 1.4 + 2.0 * padv_v;
            if est < 40.0 {
                out.push((line_of(text, m.start()), "touch-target-small",
                    format!("control height ~{est:.0}px under 40px (font {}px, padding {}px)", fs.get(1).unwrap().as_str(), pad.get(1).unwrap().as_str())));
            }
        }
    }
    let interactive_rules = btn_rule.find_iter(text).count();
    let feedback = Regex::new(r":hover|:focus-visible").unwrap();
    if interactive_rules >= 2 && !feedback.is_match(text) {
        out.push((1, "hover-feedback-missing",
            format!("{interactive_rules} interactive rules styled with no :hover or :focus-visible anywhere; controls must answer the pointer")));
    }
    let mut sizes: Vec<f64> = fontsz.captures_iter(text)
        .filter_map(|c| c.get(1)).filter_map(|g| g.as_str().parse().ok()).collect();
    sizes.sort_by(|a, b| a.partial_cmp(b).unwrap());
    sizes.dedup();
    if sizes.len() >= 4 {
        let max_step = sizes.windows(2).filter(|w| w[0] > 0.0)
            .map(|w| w[1] / w[0]).fold(0.0f64, f64::max);
        if max_step > 0.0 && max_step < 1.25 {
            out.push((1, "flat-type-hierarchy",
                format!("{} font sizes ({:.0}-{:.0}px) with no step over 1.25x; hierarchy needs a jump the eye can rank",
                    sizes.len(), sizes[0], sizes[sizes.len() - 1])));
        }
    }
    let neg_tracking = Regex::new(r"letter-spacing\s*:\s*(-[\d.]+)em").unwrap();
    for cap in neg_tracking.captures_iter(text) {
        let v: f64 = cap.get(1).unwrap().as_str().parse().unwrap_or(0.0);
        if v < -0.02 {
            out.push((line_of(text, cap.get(0).unwrap().start()), "extreme-negative-tracking",
                format!("letter-spacing {}em tightens past legibility; display type earns -0.02em at most", cap.get(1).unwrap().as_str())));
        }
    }
    let justify = Regex::new(r"text-align\s*:\s*justify").unwrap();
    let hyphens = Regex::new(r"hyphens\s*:\s*auto").unwrap();
    let pad_single = Regex::new(r"(?:^|[;{]\s*)padding\s*:\s*([\d.]+)px\s*;").unwrap();
    for cap in block.captures_iter(text) {
        let m = cap.get(0).unwrap();
        let body = cap.get(2).map(|g| g.as_str()).unwrap_or("");
        if justify.is_match(body) && !hyphens.is_match(body) {
            out.push((line_of(text, m.start()), "justified-no-hyphens",
                "justified text without hyphens: auto; narrow columns open rivers of white".to_string()));
        }
        if fontsz.is_match(body) {
            if let Some(pad) = pad_single.captures(body) {
                let v: f64 = pad.get(1).unwrap().as_str().parse().unwrap_or(0.0);
                if v < 8.0 {
                    out.push((line_of(text, m.start()), "cramped-padding",
                        format!("text container padding {}px under 8px; text needs air from its own edge", pad.get(1).unwrap().as_str())));
                }
            }
        }
    }
    out
}

fn cmd_design_check(args: &[String]) -> i32 {
    const EXTS: [&str; 8] = [".css", ".scss", ".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte"];
    let mut total = 0usize;
    for p in args {
        let mut files: Vec<String> = Vec::new();
        let path = Path::new(p);
        if path.is_dir() {
            let mut stack = vec![path.to_path_buf()];
            while let Some(d) = stack.pop() {
                if let Ok(rd) = std::fs::read_dir(&d) {
                    for e in rd.flatten() {
                        let ep = e.path();
                        let name = e.file_name().to_string_lossy().to_string();
                        if ep.is_dir() {
                            if !matches!(name.as_str(), "node_modules" | ".git" | "dist" | "build") {
                                stack.push(ep);
                            }
                        } else if EXTS.iter().any(|x| name.to_lowercase().ends_with(x)) {
                            files.push(ep.to_string_lossy().to_string());
                        }
                    }
                }
            }
            files.sort();
        } else if path.is_file() {
            files.push(p.clone());
        }
        for f in &files {
            let text = match std::fs::read_to_string(f) {
                Ok(t) => t,
                Err(_) => continue,
            };
            for (line, rule, msg) in design_check_file(&text) {
                println!("{f}:{line} [{rule}] {msg}");
                total += 1;
            }
        }
    }
    if total == 0 {
        println!("design check: clean");
        0
    } else {
        println!("design check: {total} finding(s)");
        2
    }
}

fn cmd_design_gate(args: &[String]) -> i32 {
    if args.is_empty() {
        eprintln!("usage: slopbane design-gate <project> [--strict]");
        return 1;
    }
    let project = &args[0];
    let strict = args.iter().any(|a| a == "--strict");
    let path = Path::new(project).join("DESIGN.md");
    if !path.is_file() {
        println!("DESIGN GATE FAIL: no DESIGN.md in {project}");
        return 2;
    }
    let text = std::fs::read_to_string(&path).unwrap_or_default();
    let lower = text.to_lowercase();
    let url_re = Regex::new(r"https?://[^\s)]+").unwrap();
    let vt_re = Regex::new(r"(?im)^##.*visual traits").unwrap();
    let ms_re = Regex::new(r"(?im)^##.*material system").unwrap();
    let tok_re = Regex::new(r"(?im)^##.*token").unwrap();
    let section_body = |title: &str| -> String {
        let re = Regex::new(&format!(r"(?ims)^##.*{title}.*?$(.*?)(?:^##|\z)")).unwrap();
        re.captures(&text).and_then(|c| c.get(1)).map(|g| g.as_str().to_string()).unwrap_or_default()
    };
    let sig_body = section_body("signature decisions");
    let sig_bullet_lines: Vec<&str> = sig_body.lines().filter(|l| {
        let t = l.trim_start();
        (t.starts_with("- ") || t.starts_with("* ")) && t.len() > 2
    }).collect();
    let sig_bullets = sig_bullet_lines.len();
    let layout_re = Regex::new(r"(?i)\b(grid|layout|asymmetr\w*|asimetris|overlap|tumpang|full-bleed|sticky|split|sidebar|column|kolom|diagonal|offset|breakout|masonry|horizontal|pinned|layer\w*|lapis\w*|order|urutan|density|kepadatan|whitespace|rail|drill-down|drawer|panel|section order|region)\b").unwrap();
    let sig_layout = sig_bullet_lines.iter().any(|l| layout_re.is_match(l));
    let seed_body = section_body("seed layout consequence");
    let refskel_body = section_body("reference skeletons");
    let refskel_re = Regex::new(r"(?m)^\s*[-*]\s*[\w .-]+:\s*\S+").unwrap();
    let dirdec_re = Regex::new(r"(?im)^\s*[-*]?\s*direction decision:.*\b(user|delegated|example)\b").unwrap();
    let pd_body = section_body("(?:product direction|arah produk)");
    let pd_low = pd_body.to_lowercase();
    let pd_ok = !pd_body.is_empty()
        && ["audience", "audiens", "pengguna", "target user", "who exactly"].iter().any(|w| pd_low.contains(w))
        && ["primary action", "aksi utama", "tindakan utama", "job to be done", "tugas utama"].iter().any(|w| pd_low.contains(w))
        && pd_body.lines().filter(|l| !l.trim().is_empty()).count() >= 3;
    let tok_body = section_body("tokens");
    let tok_src = if tok_body.is_empty() { text.clone() } else { tok_body };
    let tok_low = tok_src.to_lowercase();
    let tok_depth = ["font", "type", "size", "ukuran"].iter().any(|w| tok_low.contains(w))
        && ["space", "spacing", "gap", "jarak", "padding", "grid unit"].iter().any(|w| tok_low.contains(w));
    let vague_re = Regex::new(r"(?i)\b(modern|clean|sleek|minimal(ist)?|elegant|professional|beautiful|stunning|premium|rapi|bersih|elegan|mewah|canggih)\b").unwrap();
    let concrete_re = Regex::new(r"(?i)(\d|#|px|border|shadow|radius|font|color|warna|chip|card|kartu|button|tombol|badge|sticker|marquee|hero|nav|table|tabel|form|icon|ikon|grid|layout|asymmetr|asimetris|overlap|sticky|split|sidebar|column|kolom|offset|panel|drawer|rail)").unwrap();
    let sig_concrete = sig_bullets >= 3
        && sig_bullet_lines.iter().all(|b| concrete_re.is_match(b) || !vague_re.is_match(b));
    let traits_body = section_body("visual traits");
    let traits_depth = traits_body.lines().filter(|l| !l.trim().is_empty()).count() >= 3;
    let checks: [(&str, bool); 14] = [
        ("reference URLs (>=3)", url_re.find_iter(&text).count() >= 3),
        ("Visual traits section", vt_re.is_match(&text)),
        ("Material system section", ms_re.is_match(&text)),
        ("taken/developed/refused record",
            ["taken", "developed", "refused"].iter().all(|w| lower.contains(w))
                || ["diambil", "dikembangkan", "ditolak"].iter().all(|w| lower.contains(w))),
        ("tokens table", tok_re.is_match(&text) || (text.matches('#').count() >= 6 && text.contains('|'))),
        ("Signature decisions (>=3)", sig_bullets >= 3),
        ("Signature includes a layout decision", sig_layout),
        ("Seed layout consequence", seed_body.lines().any(|l| !l.trim().is_empty())),
        ("Reference skeletons", refskel_re.is_match(&refskel_body)),
        ("Direction decision recorded", dirdec_re.is_match(&text)),
        ("Product direction specific (audience + primary action)", pd_ok),
        ("Tokens include type + spacing", tok_depth),
        ("Signature decisions are concrete (no vague-only bullets)", sig_concrete),
        ("Visual traits depth (>=3 lines)", traits_depth),
    ];
    let mut failed: Vec<&str> = Vec::new();
    for (name, ok) in &checks {
        println!("  {}  {}", if *ok { "PASS" } else { "FAIL" }, name);
        if !ok {
            failed.push(name);
        }
    }
    let refs = Path::new(project).join(".slopbane").join("refs");
    let mut shots = 0usize;
    if refs.is_dir() {
        if let Ok(rd) = std::fs::read_dir(&refs) {
            shots = rd.flatten().filter(|e| {
                let n = e.file_name().to_string_lossy().to_lowercase();
                n.ends_with(".png") || n.ends_with(".jpg") || n.ends_with(".jpeg") || n.ends_with(".webp")
            }).count();
        }
    }
    if shots > 0 {
        println!("  PASS  reference screenshots in .slopbane/refs ({shots})");
    } else {
        println!("  WARN  no reference screenshots in .slopbane/refs/ (view real products, save shots there)");
        if strict {
            failed.push("reference screenshots");
        }
    }
    if !failed.is_empty() {
        println!("DESIGN GATE FAIL: missing {}", failed.join(", "));
        return 2;
    }
    println!("DESIGN GATE PASS");
    0
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match args.first().map(|s| s.as_str()) {
        Some("apca") => exit(cmd_apca(&args[1..])),
        Some("design-check") => exit(cmd_design_check(&args[1..])),
        Some("design-gate") => exit(cmd_design_gate(&args[1..])),
        _ => {}
    }
    let has = |flag: &str| args.iter().any(|a| a == flag);
    if has("--version") {
        println!("slopbane {VERSION}");
        return;
    }
    if has("--list-rules") {
        for r in rules() {
            println!("{}\t{}\t{}\t{}\t{}", r.id, r.category, r.severity, layer_of(r.severity), r.message);
        }
        println!("\n{} rules.", rules().len());
        return;
    }
    let as_json = has("--json");
    let as_sarif = has("--sarif");
    let score_only = has("--score-only");
    let mut baseline_path = String::new();
    let mut cache_path = String::new();
    let mut fail_over: i64 = -1;
    let mut jobs: usize = std::thread::available_parallelism().map(|n| n.get()).unwrap_or(1);
    let mut paths: Vec<String> = Vec::new();
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--baseline" => {
                i += 1;
                baseline_path = args.get(i).cloned().unwrap_or_default();
            }
            "--cache" => {
                i += 1;
                cache_path = args.get(i).cloned().unwrap_or_default();
            }
            "--fail-over" => {
                i += 1;
                match args.get(i).and_then(|v| v.parse::<i64>().ok()) {
                    Some(v) => fail_over = v,
                    None => {
                        eprintln!("error: --fail-over needs an integer");
                        exit(1);
                    }
                }
            }
            "--jobs" => {
                i += 1;
                match args.get(i).and_then(|v| v.parse::<usize>().ok()) {
                    Some(v) if v >= 1 => jobs = v,
                    _ => {
                        eprintln!("error: --jobs needs a positive integer");
                        exit(1);
                    }
                }
            }
            other => {
                if !other.starts_with("--") {
                    paths.push(other.to_string());
                }
            }
        }
        i += 1;
    }
    if paths.is_empty() {
        println!("usage: slopbane [--json|--sarif|--score-only] [--baseline f] [--fail-over n] [--jobs n] [--cache f] <path>...");
        exit(1);
    }
    let files = match iter_files(&paths) {
        Ok(f) => f,
        Err(e) => {
            eprintln!("error: not found: {e}");
            exit(1);
        }
    };

    let mut cache = CacheFile::default();
    if !cache_path.is_empty() {
        if let Ok(data) = std::fs::read_to_string(&cache_path) {
            if let Ok(parsed) = serde_json::from_str::<CacheFile>(&data) {
                cache = parsed;
                if cache.rules_version != RULES_VERSION {
                    cache.entries.clear();
                }
            }
        }
    }
    let cache = Arc::new(Mutex::new(cache));
    let new_entries: Arc<Mutex<BTreeMap<String, CacheEntry>>> = Arc::new(Mutex::new(BTreeMap::new()));
    let cache_path_arc = Arc::new(cache_path.clone());

    let n = files.len();
    let results: Arc<Mutex<Vec<Option<FileResult>>>> = Arc::new(Mutex::new((0..n).map(|_| None).collect()));
    let (tx, rx) = mpsc::channel::<(usize, String)>();
    let rx = Arc::new(Mutex::new(rx));
    let mut handles = Vec::new();
    for _ in 0..jobs.max(1) {
        let rx = Arc::clone(&rx);
        let results = Arc::clone(&results);
        let cache = Arc::clone(&cache);
        let new_entries = Arc::clone(&new_entries);
        let cache_path_arc = Arc::clone(&cache_path_arc);
        handles.push(std::thread::spawn(move || loop {
            let job = {
                let guard = rx.lock().unwrap();
                guard.recv()
            };
            let (idx, path) = match job {
                Ok(j) => j,
                Err(_) => break,
            };
            let res = match std::fs::read(&path) {
                Err(e) => FileResult { path: path.clone(), error: e.to_string(), findings: Vec::new() },
                Ok(data) => {
                    if !cache_path_arc.is_empty() {
                        let h = sha256_hex(&data);
                        let cached = {
                            let guard = cache.lock().unwrap();
                            guard.entries.get(&path).filter(|ent| ent.hash == h).map(|ent| ent.findings.clone())
                        };
                        if let Some(findings) = cached {
                            FileResult { path: path.clone(), error: String::new(), findings }
                        } else {
                            let res = scan_file(&path, &data);
                            new_entries
                                .lock()
                                .unwrap()
                                .insert(path.clone(), CacheEntry { hash: h, findings: res.findings.clone() });
                            res
                        }
                    } else {
                        scan_file(&path, &data)
                    }
                }
            };
            results.lock().unwrap()[idx] = Some(res);
        }));
    }
    for (idx, f) in files.iter().enumerate() {
        let _ = tx.send((idx, f.clone()));
    }
    drop(tx);
    for h in handles {
        let _ = h.join();
    }
    let mut results: Vec<FileResult> = results
        .lock()
        .unwrap()
        .iter()
        .map(|r| r.clone().unwrap_or(FileResult { path: String::new(), error: "internal".into(), findings: Vec::new() }))
        .collect();

    if !cache_path.is_empty() {
        let mut guard = cache.lock().unwrap();
        for (k, v) in new_entries.lock().unwrap().iter() {
            guard.entries.insert(k.clone(), v.clone());
        }
        guard.rules_version = RULES_VERSION.to_string();
        if let Ok(data) = serde_json::to_string(&*guard) {
            let _ = std::fs::write(&cache_path, data);
        }
    }

    let mut new_only = false;
    if !baseline_path.is_empty() {
        let mut current: HashSet<String> = HashSet::new();
        for r in &results {
            for f in &r.findings {
                current.insert(key_of(&r.path, f));
            }
        }
        if !Path::new(&baseline_path).exists() {
            let mut keys: Vec<String> = current.into_iter().collect();
            keys.sort();
            let doc = serde_json::json!({ "keys": keys });
            let data = serde_json::to_string_pretty(&doc).unwrap();
            if let Err(e) = std::fs::write(&baseline_path, data) {
                eprintln!("error: cannot write baseline: {e}");
                exit(1);
            }
            println!("baseline written: {} ({} findings recorded)", baseline_path, doc["keys"].as_array().map(|a| a.len()).unwrap_or(0));
            return;
        }
        let data = match std::fs::read_to_string(&baseline_path) {
            Ok(d) => d,
            Err(e) => {
                eprintln!("error: cannot read baseline: {e}");
                exit(1);
            }
        };
        let base: serde_json::Value = match serde_json::from_str(&data) {
            Ok(v) => v,
            Err(e) => {
                eprintln!("error: cannot read baseline: {e}");
                exit(1);
            }
        };
        let base_set: HashSet<String> = base["keys"]
            .as_array()
            .map(|a| a.iter().filter_map(|v| v.as_str().map(|s| s.to_string())).collect())
            .unwrap_or_default();
        for r in results.iter_mut() {
            r.findings.retain(|f| !base_set.contains(&key_of(&r.path, f)));
        }
        new_only = true;
    }

    let (mut total, mut raw) = (0usize, 0i64);
    let mut by_sev: HashMap<&str, usize> = HashMap::new();
    let mut by_layer: HashMap<&str, usize> = HashMap::new();
    let mut blocking = false;
    for r in &results {
        for f in &r.findings {
            total += 1;
            raw += severity_weight(&f.severity);
            *by_sev.entry(f.severity.as_str()).or_insert(0) += 1;
            *by_layer.entry(f.layer.as_str()).or_insert(0) += 1;
            if f.severity == "hard" || f.severity == "purpose" {
                blocking = true;
            }
        }
    }
    let score = raw.min(100);
    if fail_over >= 0 && score > fail_over {
        blocking = true;
    }

    if as_json {
        let out = serde_json::json!({
            "score": score,
            "files": results.len(),
            "findings": total,
            "results": results,
        });
        println!("{}", serde_json::to_string_pretty(&out).unwrap());
    } else if as_sarif {
        println!("{}", build_sarif(&results));
    } else if score_only {
        println!("{score}");
    } else {
        for r in &results {
            if !r.error.is_empty() {
                println!("{}: ERROR {}", r.path, r.error);
                continue;
            }
            if r.findings.is_empty() {
                continue;
            }
            println!("\n{}", r.path);
            let mut sorted = r.findings.clone();
            sorted.sort_by_key(|f| f.line);
            let delivery: Vec<&Finding> = sorted.iter().filter(|f| f.severity == "hard" || f.severity == "purpose").collect();
            let style: Vec<&Finding> = sorted.iter().filter(|f| f.severity != "hard" && f.severity != "purpose").collect();
            if !delivery.is_empty() {
                println!("  Delivery artifacts (evidence the page was AI-delivered):");
                for f in &delivery {
                    println!("    L{} [{}] {}: {}\n        {}", f.line, f.severity, f.rule, f.message, f.snippet);
                }
            }
            if !style.is_empty() {
                println!("  Style warnings (reads as generated, justify or change):");
                for f in &style {
                    println!("    L{} [{}] {}: {}\n        {}", f.line, f.severity, f.rule, f.message, f.snippet);
                }
            }
        }
        let scope_note = if new_only { " new against baseline," } else { "" };
        println!(
            "\nSlop score: {}/100 across {} files,{} {} findings (hard {}, purpose {}, quality {}, advisory {}) [delivery {}, style {}]",
            score,
            results.len(),
            scope_note,
            total,
            by_sev.get("hard").copied().unwrap_or(0),
            by_sev.get("purpose").copied().unwrap_or(0),
            by_sev.get("quality").copied().unwrap_or(0),
            by_sev.get("advisory").copied().unwrap_or(0),
            by_layer.get("delivery").copied().unwrap_or(0),
            by_layer.get("style").copied().unwrap_or(0)
        );
        println!("A finding is not a verdict. Justify it in one line or change it.");
    }
    if blocking {
        exit(2);
    }
}

fn build_sarif(results: &[FileResult]) -> String {
    let level_of = |sev: &str| match sev {
        "hard" => "error",
        "purpose" => "warning",
        _ => "note",
    };
    let s_rules: Vec<serde_json::Value> = rules()
        .iter()
        .map(|r| {
            serde_json::json!({
                "id": r.id,
                "name": r.id,
                "shortDescription": { "text": r.message },
                "properties": { "category": r.category, "severity": r.severity, "layer": layer_of(r.severity) },
            })
        })
        .collect();
    let mut s_results: Vec<serde_json::Value> = Vec::new();
    for res in results {
        for f in &res.findings {
            s_results.push(serde_json::json!({
                "ruleId": f.rule,
                "level": level_of(&f.severity),
                "message": { "text": f.message },
                "locations": [{
                    "physicalLocation": {
                        "artifactLocation": { "uri": res.path },
                        "region": { "startLine": f.line },
                    }
                }],
            }));
        }
    }
    let doc = serde_json::json!({
        "$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": { "driver": { "name": "slopbane", "version": VERSION, "rules": s_rules } },
            "results": s_results,
        }],
    });
    serde_json::to_string_pretty(&doc).unwrap()
}

// WASM surface (wasm32-unknown-unknown): scan one in-memory file and
// return the same JSON shape as the CLI --json output. Build with
// scripts-rust/build-wasm.sh; load with scripts-rust/wasm/slopbane.js.
#[cfg(target_arch = "wasm32")]
mod wasm {
    use super::*;

    #[no_mangle]
    pub extern "C" fn slopbane_alloc(len: usize) -> *mut u8 {
        let mut buf = Vec::<u8>::with_capacity(len);
        let ptr = buf.as_mut_ptr();
        std::mem::forget(buf);
        ptr
    }

    #[no_mangle]
    pub extern "C" fn slopbane_free(ptr: *mut u8, len: usize) {
        if !ptr.is_null() && len > 0 {
            unsafe {
                let _ = Vec::from_raw_parts(ptr, 0, len);
            }
        }
    }

    // Returns a buffer: u32 LE JSON length, then JSON bytes.
    // Free it with slopbane_free(ptr, 4 + json_len).
    #[no_mangle]
    pub extern "C" fn slopbane_scan(
        name_ptr: *const u8,
        name_len: usize,
        text_ptr: *const u8,
        text_len: usize,
    ) -> *mut u8 {
        let name = unsafe {
            String::from_utf8_lossy(std::slice::from_raw_parts(name_ptr, name_len)).into_owned()
        };
        let data = unsafe { std::slice::from_raw_parts(text_ptr, text_len) };
        let res = scan_file(&name, data);
        let mut raw: i64 = 0;
        for f in &res.findings {
            raw += severity_weight(&f.severity);
        }
        let out = serde_json::json!({
            "score": raw.min(100),
            "files": 1,
            "findings": res.findings.len(),
            "results": [res],
        });
        let json = serde_json::to_string(&out).unwrap_or_else(|_| "{}".to_string());
        let mut buf = Vec::<u8>::with_capacity(4 + json.len());
        buf.extend_from_slice(&(json.len() as u32).to_le_bytes());
        buf.extend_from_slice(json.as_bytes());
        let ptr = buf.as_mut_ptr();
        std::mem::forget(buf);
        ptr
    }
}
