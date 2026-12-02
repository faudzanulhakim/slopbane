// slopbane-deep: Rust port of scripts/deep_scan.py.
//
// Ports tokens, structure, copy, the JS/TS code analysis and the PNG
// screenshot analysis (incl. centroid detection) with the same
// subscores, findings text and JSON shape. The Python-AST code
// analysis stays in deep_scan.py (Python files contribute no code
// subscore here).
//
// Usage: slopbane-deep <path...> [--json] [--fail-over N] [--score-only]
// Exit codes: 0 pass, 2 over threshold, 1 usage error.

use regex::Regex;
use std::collections::{BTreeSet, HashMap, HashSet};
use std::path::Path;
use std::process::exit;
use std::sync::OnceLock;

const SKIP_DIRS: &[&str] = &[
    ".git", "node_modules", ".next", "dist", "build", "__pycache__",
    ".slopbane", ".untemplated", ".anti-slop", "vendor", ".venv",
];
const TEXT_EXTS: &[&str] = &[
    ".html", ".htm", ".css", ".scss", ".js", ".jsx", ".ts", ".tsx",
    ".vue", ".svelte", ".py", ".md", ".txt",
];
const CODE_EXTS: &[&str] = &[".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".py"];

const TW_COLORS: &[&str] = &[
    "amber", "blue", "cyan", "emerald", "fuchsia", "gray", "green", "indigo",
    "lime", "neutral", "orange", "pink", "purple", "red", "rose", "sky",
    "slate", "stone", "teal", "violet", "yellow", "zinc",
];

const BUZZWORDS: &[&str] = &[
    "seamless", "seamlessly", "leverage", "leveraging", "unlock", "elevate",
    "empower", "empowering", "revolutionize", "revolutionary", "cutting-edge",
    "state-of-the-art", "next-generation", "game-changer", "game-changing",
    "robust", "scalable", "intuitive", "streamline", "streamlined",
    "effortless", "effortlessly", "supercharge", "turbocharge", "delightful",
    "world-class", "best-in-class", "industry-leading", "innovative",
    "innovation", "transform", "transformative", "harness", "synergy",
    "holistic", "comprehensive", "powerful", "simply", "just", "easily",
    "beautiful", "stunning", "amazing", "incredible", "ultimate", "perfect",
    "solution", "solutions", "platform", "ecosystem", "journey", "experience",
];

const AI_OPENERS: &[&str] = &[
    "in today's fast-paced", "in today's digital", "in a world where",
    "whether you're", "whether you are", "say goodbye to", "say hello to",
    "unlock the power", "unlock the full potential", "take your",
    "to the next level", "look no further", "we've got you covered",
    "has never been easier", "at your fingertips", "designed with you in mind",
    "built for teams", "built for modern", "the future of", "reimagine",
    "reimagining", "welcome to the future", "everything you need",
    "all in one place", "one platform", "stop wasting", "tired of",
];

const GENERIC_NAMES: &[&str] = &[
    "data", "item", "items", "temp", "tmp", "result", "results", "value",
    "values", "obj", "object", "thing", "stuff", "info", "content", "text",
    "name", "title", "description", "helper", "helpers", "util", "utils",
    "manager", "handler", "service", "processor", "wrapper", "component",
    "element", "container", "foo", "bar", "test", "sample",
    "example", "demo", "placeholder", "mydata", "my_data", "res", "req",
    "props", "state", "config", "options", "params", "args", "input",
    "output", "response", "request", "user", "users", "list", "array",
];

fn rx(pat: &str) -> Regex {
    Regex::new(pat).expect("valid regex")
}

macro_rules! cached {
    ($name:ident, $pat:expr) => {
        fn $name() -> &'static Regex {
            static R: OnceLock<Regex> = OnceLock::new();
            R.get_or_init(|| rx($pat))
        }
    };
}

cached!(hex_rx, r"#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b");
cached!(rgb_rx, r"\brgba?\(([^)]+)\)");
cached!(spacing_rx, r"(?:padding|margin|gap|top|left|right|bottom|inset|width|height|min-width|max-width|min-height|max-height)\s*:\s*([0-9.]+)(px|rem|em)\b");
cached!(radius_rx, r"border-radius\s*:\s*([^;}{]+)");
cached!(shadow_rx, r"box-shadow\s*:\s*([^;}{]+)");
cached!(font_rx, r"font-family\s*:\s*([^;}{]+)");
cached!(fontsize_rx, r"font-size\s*:\s*([0-9.]+)(px|rem|em)\b");
cached!(tw_spacing_rx, r"\b(?:p|m|px|py|pt|pb|pl|pr|mx|my|mt|mb|ml|mr|gap|space-x|space-y|w|h|min-w|max-w|min-h|max-h)-(\d+(?:\.\d+)?)\b");
cached!(tw_radius_rx, r"\brounded(?:-(?:sm|md|lg|xl|2xl|3xl|full|none))?\b");
cached!(tw_shadow_rx, r"\bshadow(?:-(?:sm|md|lg|xl|2xl|inner|none))?\b");
cached!(card_class_rx, r#"(?i)class="([^"]*\bcard\b[^"]*)""#);
cached!(tag_rx, r"</?([a-zA-Z][a-zA-Z0-9-]*)");
cached!(section_pad_rx, r#"<section[^>]*class="[^"]*?\b(py-\d+|p-\d+|pt-\d+)\b"#);
cached!(interactive_rx, r"<button|<a\s|onclick|addEventListener|@click|onClick");
cached!(js_interactive_rx, r"addEventListener|onclick|@click|onClick");
cached!(feedback_rx, r":hover|:focus|hover:");
cached!(motion_rx, r"(?i)transition|animation|@keyframes|prefers-reduced-motion");
cached!(breakout_rx, r"(?i)rotate\(|margin[^:]*:\s*-|position\s*:\s*absolute|translate\(");
cached!(word_rx, r"[A-Za-z][A-Za-z'-]*");
cached!(number_rx, r"\b\d[\d,.]*\b");
cached!(proper_rx, r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b");
cached!(section_rx, r"(?is)<section[^>]*>(.*?)</section>");
cached!(triad_rx, r"\b\w+,\s+\w+,\s+and\s+\w+\b");
cached!(sentence_split_rx, r"[.!?]+");
cached!(grad_purple_rx, r"gradient[^;{}]*(#6366f1|#8b5cf6|#7c3aed)");
cached!(grad_blue_rx, r"gradient[^;{}]*(#3b82f6|#2563eb|#06b6d4)");
cached!(class_attr_rx, r#"class="([^"]{12,})""#);
cached!(pad_val_rx, r"(?i)section[^{]*\{[^}]*padding\s*:\s*(\d+(?:\.\d+)?)(px|rem)");
cached!(sec_bg_rx, r"(?i)section[^{]*\{[^}]*background(?:-color)?\s*:\s*([^;}]+)");
cached!(sec_pad_rx, r"(?i)section[^{]*\{[^}]*padding\s*:\s*([^;}]+)");
cached!(stamped_rx, r#"(?is)class="[^"]*(label|eyebrow|kicker|badge|cue)[^"]*"[\s\S]{0,120}?<h2"#);
cached!(panel_rx, r#"(?i)class="([^"]*(?:panel|card|tile|widget)[^"]*)""#);
cached!(border_rx, r"(?i)border\s*:\s*1px");
cached!(container_rx, r"(?i)<(?:div|section|article|li)\b");
cached!(chart_line_rx, r#"(?i)<polyline|<path[^>]*\bd="M"#);
cached!(chart_bar_rx, r#"(?i)<rect[^>]*(?:width|height)=""#);
cached!(chart_donut_rx, r"(?i)<circle[^>]*stroke-dasharray");
cached!(size_rx, r"(?i)font-size\s*:\s*([0-9.]+(?:px|rem|em))");
cached!(emoji_rx, r"[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]");
cached!(ui_chunk_rx, r"(?is)<(?:nav|button|a|h[1-4])\b[^>]*>(.*?)</(?:nav|button|a|h[1-4])>");
cached!(stroke_rx, r#"(?i)stroke-width\s*[:=]\s*"?([0-9.]+)"#);
cached!(heading_rx, r"(?i)<h[1-4][^>]*>([^<]+)</h[1-4]>");
cached!(script_strip_rx, r"(?is)<script.*?</script>");
cached!(style_strip_rx, r"(?is)<style.*?</style>");
cached!(tag_strip_rx, r"<[^>]+>");
cached!(ws_rx, r"\s+");
cached!(ident_rx, r"\b(?:const|let|var|function)\s+([A-Za-z_$][\w$]*)");
cached!(any_rx, r":\s*any\b|<any>|\bany\[\]");
cached!(idx_key_rx, r"key=\{\s*(?:index|i|idx)\s*\}");
cached!(inline_style_rx, r"style=\{\{");

fn tw_color_rx() -> &'static Regex {
    static R: OnceLock<Regex> = OnceLock::new();
    R.get_or_init(|| {
        rx(&format!(
            r"\b(?:bg|text|border|ring|from|via|to|fill|stroke|divide|placeholder|outline|decoration|accent|caret|shadow)-({})-(\d{{2,3}})\b",
            TW_COLORS.join("|")
        ))
    })
}

fn clamp(x: f64) -> i64 {
    // Python round() is round-half-even; match it for score parity.
    (x.round_ties_even() as i64).clamp(0, 100)
}

// Ordered counter: preserves first-seen order like Python's Counter.
struct OCounter {
    order: Vec<String>,
    map: HashMap<String, usize>,
}
impl OCounter {
    fn new() -> Self {
        OCounter { order: Vec::new(), map: HashMap::new() }
    }
    fn add(&mut self, key: &str) {
        if !self.map.contains_key(key) {
            self.order.push(key.to_string());
        }
        *self.map.entry(key.to_string()).or_insert(0) += 1;
    }
    fn len(&self) -> usize {
        self.map.len()
    }
    fn get(&self, key: &str) -> usize {
        self.map.get(key).copied().unwrap_or(0)
    }
    fn most_common(&self) -> Option<(String, usize)> {
        let mut best: Option<(String, usize)> = None;
        for k in &self.order {
            let c = self.map[k];
            if best.as_ref().map(|(_, bc)| c > *bc).unwrap_or(true) {
                best = Some((k.clone(), c));
            }
        }
        best
    }
}

fn sha1_hex(data: &[u8]) -> String {
    let mut h: [u32; 5] = [0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0];
    let bit_len = (data.len() as u64) * 8;
    let mut msg = data.to_vec();
    msg.push(0x80);
    while msg.len() % 64 != 56 {
        msg.push(0);
    }
    msg.extend_from_slice(&bit_len.to_be_bytes());
    for chunk in msg.chunks_exact(64) {
        let mut w = [0u32; 80];
        for i in 0..16 {
            w[i] = u32::from_be_bytes([chunk[4 * i], chunk[4 * i + 1], chunk[4 * i + 2], chunk[4 * i + 3]]);
        }
        for i in 16..80 {
            w[i] = (w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16]).rotate_left(1);
        }
        let (mut a, mut b, mut c, mut d, mut e) = (h[0], h[1], h[2], h[3], h[4]);
        for i in 0..80 {
            let (f, k) = match i {
                0..=19 => ((b & c) | ((!b) & d), 0x5A827999u32),
                20..=39 => (b ^ c ^ d, 0x6ED9EBA1),
                40..=59 => ((b & c) | (b & d) | (c & d), 0x8F1BBCDC),
                _ => (b ^ c ^ d, 0xCA62C1D6),
            };
            let tmp = a
                .rotate_left(5)
                .wrapping_add(f)
                .wrapping_add(e)
                .wrapping_add(k)
                .wrapping_add(w[i]);
            e = d;
            d = c;
            c = b.rotate_left(30);
            b = a;
            a = tmp;
        }
        h[0] = h[0].wrapping_add(a);
        h[1] = h[1].wrapping_add(b);
        h[2] = h[2].wrapping_add(c);
        h[3] = h[3].wrapping_add(d);
        h[4] = h[4].wrapping_add(e);
    }
    h.iter().map(|x| format!("{x:08x}")).collect()
}

fn ext_of(path: &str) -> String {
    Path::new(path)
        .extension()
        .map(|e| format!(".{}", e.to_string_lossy().to_lowercase()))
        .unwrap_or_default()
}

fn base_of(path: &str) -> String {
    Path::new(path)
        .file_name()
        .map(|n| n.to_string_lossy().into_owned())
        .unwrap_or_else(|| path.to_string())
}

fn iter_files(paths: &[String]) -> Vec<String> {
    let mut out = Vec::new();
    for p in paths {
        let path = Path::new(p);
        if path.is_file() {
            out.push(p.clone());
        } else if path.is_dir() {
            walk(path, &mut out);
        }
    }
    out
}

fn walk(dir: &Path, out: &mut Vec<String>) {
    let mut entries: Vec<_> = match std::fs::read_dir(dir) {
        Ok(rd) => rd.flatten().collect(),
        Err(_) => return,
    };
    entries.sort_by_key(|e| e.file_name());
    for e in entries {
        let p = e.path();
        let name = e.file_name().to_string_lossy().into_owned();
        if p.is_dir() {
            if !SKIP_DIRS.contains(&name.as_str()) {
                walk(&p, out);
            }
        } else if p.is_file() {
            out.push(p.to_string_lossy().into_owned());
        }
    }
}

// Tokens
fn analyze_tokens(texts: &[(String, String)]) -> (i64, Vec<String>, serde_json::Value) {
    let mut findings = Vec::new();
    let mut colors = OCounter::new();
    let mut tw_total = 0usize;
    let mut spacing_vals: Vec<f64> = Vec::new();
    let mut radii = OCounter::new();
    let mut shadows = OCounter::new();
    let mut fonts = OCounter::new();
    let mut sizes: Vec<f64> = Vec::new();
    for (_, text) in texts {
        for m in hex_rx().find_iter(text) {
            colors.add(&m.as_str().to_lowercase());
        }
        for cap in rgb_rx().captures_iter(text) {
            colors.add(&format!("rgb({})", cap[1].trim()));
        }
        for cap in tw_color_rx().captures_iter(text) {
            tw_total += 1;
            colors.add(&format!("tw:{}-{}", &cap[1], &cap[2]));
        }
        for cap in spacing_rx().captures_iter(text) {
            let mut v: f64 = cap[1].parse().unwrap_or(0.0);
            if &cap[2] == "rem" || &cap[2] == "em" {
                v *= 16.0;
            }
            spacing_vals.push(v);
        }
        for cap in tw_spacing_rx().captures_iter(text) {
            spacing_vals.push(cap[1].parse::<f64>().unwrap_or(0.0) * 4.0);
        }
        for cap in radius_rx().captures_iter(text) {
            radii.add(cap[1].trim());
        }
        for m in tw_radius_rx().find_iter(text) {
            radii.add(m.as_str());
        }
        for cap in shadow_rx().captures_iter(text) {
            shadows.add(cap[1].trim());
        }
        for m in tw_shadow_rx().find_iter(text) {
            shadows.add(m.as_str());
        }
        for cap in font_rx().captures_iter(text) {
            let fam = cap[1]
                .split(',')
                .next()
                .unwrap_or("")
                .trim()
                .trim_matches(|c| c == '\'' || c == '"')
                .to_lowercase();
            if !fam.is_empty() {
                fonts.add(&fam);
            }
        }
        for cap in fontsize_rx().captures_iter(text) {
            let mut v: f64 = cap[1].parse().unwrap_or(0.0);
            if &cap[2] == "rem" || &cap[2] == "em" {
                v *= 16.0;
            }
            sizes.push(v);
        }
    }
    let mut score = 0i64;
    let uniq_colors = colors.len();
    if uniq_colors > 24 {
        score += 30;
        findings.push(format!("token sprawl: {uniq_colors} unique colors (a disciplined palette stays under ~12)"));
    } else if uniq_colors > 14 {
        score += 18;
        findings.push(format!("palette is loose: {uniq_colors} unique colors"));
    }
    // Hue dose: a palette commits to 2-3 core hues plus one accent.
    // Count 30-degree hue sectors that hold at least one saturated color.
    let mut sectors = std::collections::HashSet::new();
    for c in &colors.order {
        let hex = match c.strip_prefix('#') {
            Some(h) if h.len() == 6 && h.chars().all(|ch| ch.is_ascii_hexdigit()) => h,
            _ => continue,
        };
        let chan = |i: usize| u8::from_str_radix(&hex[i..i + 2], 16).unwrap_or(0) as f64 / 255.0;
        let (r, g, b) = (chan(0), chan(2), chan(4));
        let mx = r.max(g).max(b);
        let mn = r.min(g).min(b);
        if mx == mn {
            continue;
        }
        let light = (mx + mn) / 2.0;
        let sat = (mx - mn) / (1.0 - (2.0 * light - 1.0).abs());
        if sat <= 0.35 || !(0.15..=0.85).contains(&light) {
            continue;
        }
        let hue = if mx == r {
            (60.0 * ((g - b) / (mx - mn)) + 360.0) % 360.0
        } else if mx == g {
            60.0 * ((b - r) / (mx - mn)) + 120.0
        } else {
            60.0 * ((r - g) / (mx - mn)) + 240.0
        };
        sectors.insert((hue / 30.0) as i64);
    }
    if sectors.len() > 4 {
        score += 10;
        findings.push(format!("hue sprawl: {} saturated hues (a palette commits to 2-3 core hues + 1 accent; the rest is noise)", sectors.len()));
    }
    if tw_total >= 8 {
        score += 25;
        findings.push(format!("default Tailwind palette dominates: {tw_total} stock color utilities, no brand palette in sight"));
    }
    if !spacing_vals.is_empty() {
        let on_scale = spacing_vals
            .iter()
            .filter(|v| *v % 4.0 == 0.0 || [2.0, 6.0, 10.0, 14.0].contains(v))
            .count();
        let off = 100 - (100.0 * on_scale as f64 / spacing_vals.len() as f64).round_ties_even() as i64;
        if off > 35 {
            score += 18;
            findings.push(format!("spacing off-scale: {off}% of {} spacing values are not on a 4/8pt scale", spacing_vals.len()));
        } else if off > 20 {
            score += 8;
            findings.push(format!("spacing drifts off-scale: {off}% of values"));
        }
    }
    if radii.len() > 5 {
        score += 10;
        findings.push(format!("radius sprawl: {} distinct border radii", radii.len()));
    }
    let total_radii: usize = radii.map.values().sum();
    if total_radii >= 10 && radii.len() == 1 {
        score += 8;
        findings.push(format!("radius monoculture: one radius value on {total_radii} surfaces - a system has a family (controls, panels, media), not one stamp"));
    }
    if shadows.len() > 5 {
        score += 10;
        findings.push(format!("shadow sprawl: {} distinct shadows", shadows.len()));
    }
    let big_radius: usize = ["rounded-2xl", "rounded-3xl", "rounded-full"].iter().map(|r| radii.get(r)).sum();
    let big_shadow: usize = ["shadow-lg", "shadow-xl", "shadow-2xl"].iter().map(|s| shadows.get(s)).sum();
    if big_radius >= 6 && big_shadow >= 4 {
        score += 12;
        findings.push(format!("the generated card reflex: {big_radius} big-radius surfaces with {big_shadow} large soft shadows"));
    }
    let real_fonts: Vec<&String> = fonts
        .order
        .iter()
        .filter(|f| !["inherit", "initial", "unset"].contains(&f.as_str()))
        .collect();
    if real_fonts.len() > 3 {
        score += 10;
        let mut names: Vec<&str> = real_fonts.iter().map(|s| s.as_str()).collect();
        names.sort();
        findings.push(format!("font sprawl: {} families ({})", real_fonts.len(), names[..5.min(names.len())].join(", ")));
    }
    let mut sorted_fonts: Vec<&str> = real_fonts.iter().map(|s| s.as_str()).collect();
    sorted_fonts.sort();
    let font_names = sorted_fonts.join(" ");
    let stock_pairs = [
        ("archivo", "ibm plex mono"), ("space grotesk", "inter"),
        ("poppins", "inter"), ("plus jakarta sans", "inter"),
        ("playfair display", "inter"), ("montserrat", "open sans"),
        ("sora", "inter"), ("manrope", "inter"),
    ];
    for (fa, fb) in stock_pairs {
        if font_names.contains(fa) && font_names.contains(fb) {
            score += 12;
            findings.push(format!("stock font pairing: {fa} + {fb} (the default AI 'technical' duo, not a chosen type system)"));
            break;
        }
    }
    let all_text_low = texts.iter().map(|(_, t)| t.to_lowercase()).collect::<Vec<_>>().join(" ");
    let cream = ["#f7f5ef", "#f5f1e8", "#faf7f0", "#f6f1e7", "#f8f5ee", "#fff8ec"].iter().any(|h| all_text_low.contains(h));
    let ink = ["#1a1a18", "#111111", "#171717", "#1a1a1a", "#000000"].iter().any(|h| all_text_low.contains(h));
    let red = ["#c1271b", "#dc2626", "#e11d48", "#ff3b30", "#d92b2b"].iter().any(|h| all_text_low.contains(h));
    if cream && ink && red {
        score += 15;
        findings.push("familiar palette: paper cream + ink black + single red (the stock anti-slop look, itself a template now)".to_string());
    } else {
        if grad_purple_rx().is_match(&all_text_low) && grad_blue_rx().is_match(&all_text_low) {
            score += 15;
            findings.push("familiar palette: purple-to-blue gradient (the stock SaaS look)".to_string());
        }
    }
    // Second-wave tells: what agents produce when told to avoid the first wave.
    let terracotta = ["#d97757", "#c96f4a", "#cc785c", "#d2691e", "#c2410c"].iter().any(|h| all_text_low.contains(h));
    if cream && terracotta {
        score += 15;
        findings.push("familiar palette (wave 2): warm cream + terracotta accent (the 'less AI' default agents fall back to)".to_string());
    }
    let near_black = ["#0a0a0a", "#0d0d0d", "#111111", "#0f0f0f"].iter().any(|h| all_text_low.contains(h));
    let acid = ["#a3e635", "#84cc16", "#bef264", "#d9f99d", "#65a30d"].iter().any(|h| all_text_low.contains(h));
    if near_black && acid {
        score += 15;
        findings.push("familiar palette (wave 2): near-black + acid-green highlight (the second 'less AI' default)".to_string());
    }
    let uniq_sizes: BTreeSet<String> = sizes.iter().map(|v| v.to_string()).collect();
    if !sizes.is_empty() && uniq_sizes.len() > 10 {
        score += 8;
        findings.push(format!("type scale sprawl: {} distinct font sizes", uniq_sizes.len()));
    }
    let meta = serde_json::json!({
        "unique_colors": uniq_colors,
        "tailwind_color_uses": tw_total,
        "spacing_values": spacing_vals.len(),
        "radii": radii.len(),
        "shadows": shadows.len(),
        "font_families": real_fonts.len(),
        "font_sizes": uniq_sizes.len(),
    });
    (clamp(score as f64), findings, meta)
}

// Structure
const TEMPLATE_SKELETONS: &[(&str, &[&str])] = &[
    ("saas-landing", &["hero", "logos", "features", "testimonials", "pricing", "faq", "cta"]),
    ("agency", &["hero", "services", "work", "about", "testimonials", "cta"]),
    ("portfolio", &["hero", "work", "about", "services", "contact"]),
    ("product", &["hero", "features", "how", "testimonials", "pricing", "cta"]),
];

fn section_kinds(text: &str) -> Vec<String> {
    let mut kinds = Vec::new();
    let low = text.to_lowercase();
    for cap in section_rx().captures_iter(&low) {
        let body = &cap[1];
        let kind = if body.contains("pricing") || body.contains("per month") || body.contains("/mo") {
            "pricing"
        } else if body.contains("testimonial") || body.contains("what our") || body.contains("customers say") {
            "testimonials"
        } else if body.contains("frequently asked") || body.contains("faq") {
            "faq"
        } else if body.contains("feature") {
            "features"
        } else if body.contains("how it works") || body.contains("how-it-works") {
            "how"
        } else if body.contains("trusted by") || body.contains("logos") {
            "logos"
        } else if body.contains("get started") || body.contains("start free") || body.contains("ready to") {
            "cta"
        } else if body.contains("our work") || body.contains("portfolio") || body.contains("projects") {
            "work"
        } else if body.contains("about") {
            "about"
        } else if body.contains("service") {
            "services"
        } else if body.contains("contact") {
            "contact"
        } else {
            "section"
        };
        kinds.push(kind.to_string());
    }
    if !kinds.is_empty() {
        kinds.insert(0, "hero".to_string());
    }
    kinds
}

fn skeleton_match(kinds: &[String]) -> (f64, Option<&'static str>) {
    let mut best = (0.0f64, None);
    for (name, skel) in TEMPLATE_SKELETONS {
        if kinds.is_empty() {
            break;
        }
        let common = skel.iter().filter(|k| kinds.iter().any(|x| x == *k)).count();
        let in_skel: Vec<&String> = kinds.iter().filter(|k| skel.contains(&k.as_str())).collect();
        let mut sorted = in_skel.clone();
        sorted.sort_by_key(|k| skel.iter().position(|s| s == &k.as_str()).unwrap_or(0));
        let order_ok = in_skel == sorted;
        let mut ratio = common as f64 / skel.len() as f64;
        if order_ok {
            ratio = (ratio + 0.15).min(1.0);
        }
        if ratio > best.0 {
            best = (ratio, Some(*name));
        }
    }
    best
}

fn analyze_genericness(texts: &[(String, String)]) -> (i64, Vec<String>) {
    const STOCK_KINDS: [&str; 8] = ["hero", "features", "testimonials", "pricing", "faq", "cta", "logos", "how"];
    let mut total = 0usize;
    let mut stock = 0usize;
    let mut findings = Vec::new();
    for (path, text) in texts {
        let kinds = section_kinds(text);
        if kinds.len() < 3 {
            continue;
        }
        let s = kinds.iter().filter(|k| STOCK_KINDS.contains(&k.as_str())).count();
        total += kinds.len();
        stock += s;
        if s >= 3 {
            let base = Path::new(path).file_name().map(|n| n.to_string_lossy().to_string()).unwrap_or_else(|| path.clone());
            findings.push(format!(
                "{base}: {s}/{} sections are stock kinds ({}); rename or replace generic sections with product-specific ones",
                kinds.len(),
                kinds.join(" -> ")
            ));
        }
    }
    let score = if total > 0 { (100.0 * stock as f64 / total as f64).round() as i64 } else { 0 };
    (score, findings)
}

fn analyze_structure(texts: &[(String, String)]) -> (i64, Vec<String>) {
    let mut findings = Vec::new();
    let mut score = 0i64;
    for (path, text) in texts {
        let ext = ext_of(path);
        if ![".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte"].contains(&ext.as_str()) {
            continue;
        }
        let base = base_of(path);
        let kinds = section_kinds(text);
        let (ratio, name) = skeleton_match(&kinds);
        if ratio >= 0.7 {
            score += 30;
            findings.push(format!("{base}: section order matches the {} template skeleton ({}%): {}", name.unwrap_or(""), (ratio * 100.0) as i64, kinds.join(" -> ")));
        } else if ratio >= 0.5 {
            score += 15;
            findings.push(format!("{base}: section order leans on the {} skeleton ({}%)", name.unwrap_or(""), (ratio * 100.0) as i64));
        }
        let cards = card_class_rx().find_iter(text).count();
        if cards >= 6 {
            score += 15;
            findings.push(format!("{base}: {cards} card blocks - the grid-of-cards reflex"));
        }
        let mut class_attrs = OCounter::new();
        for cap in class_attr_rx().captures_iter(text) {
            class_attrs.add(cap[1].trim());
        }
        let repeated: Vec<(&String, usize)> = class_attrs
            .order
            .iter()
            .filter(|c| class_attrs.get(c) >= 4)
            .map(|c| (c, class_attrs.get(c)))
            .collect();
        if let Some((top_c, top_n)) = repeated.iter().max_by_key(|(_, n)| *n) {
            score += 15;
            let shown: String = top_c.chars().take(60).collect();
            findings.push(format!("{base}: identical class string repeated {top_n}x (\"{shown}...\") - stamped-out blocks, not composed ones"));
        }
        let low = text.to_lowercase();
        if low.contains("text-center") && (low.contains("justify-center") || low.contains("items-center")) && low.contains("<h1") {
            score += 10;
            findings.push(format!("{base}: centered hero (centered headline + centered buttons) - the default generated hero"));
        }
        let section_pads: Vec<String> = section_pad_rx().captures_iter(text).map(|c| c[1].to_string()).collect();
        if section_pads.len() >= 4 && section_pads.iter().all(|p| p == &section_pads[0]) {
            score += 10;
            findings.push(format!("{base}: metronome sections - {} sections share one padding value ({}); hand-made pages breathe by content", section_pads.len(), section_pads[0]));
        }
        let tags: Vec<String> = tag_rx().captures_iter(text).map(|c| c[1].to_string()).collect();
        if !tags.is_empty() {
            let divs = tags.iter().filter(|t| t.to_lowercase() == "div").count();
            let ratio_div = divs as f64 / tags.len() as f64;
            if ratio_div > 0.45 && tags.len() > 40 {
                score += 10;
                findings.push(format!("{base}: div soup ({}% of tags are div, no semantic landmarks)", (ratio_div * 100.0) as i64));
            }
        }
        // Gallery spacing: huge uniform section padding, sparse content.
        let mut pad_vals: Vec<f64> = pad_val_rx()
            .captures_iter(text)
            .map(|c| {
                let v: f64 = c[1].parse().unwrap_or(0.0);
                if c[2].to_lowercase() == "rem" { v * 16.0 } else { v }
            })
            .collect();
        if pad_vals.len() >= 3 {
            pad_vals.sort_by(|a, b| a.partial_cmp(b).unwrap());
            let median_pad = pad_vals[pad_vals.len() / 2];
            if median_pad >= 100.0 {
                score += 6;
                findings.push(format!("{base}: gallery spacing (median section padding {}px) - marketing air on a working surface", median_pad as i64));
            }
        }
        // Flat background: many sections, one background color.
        let sec_bgs: Vec<String> = sec_bg_rx().captures_iter(text).map(|c| c[1].trim().to_lowercase()).collect();
        if sec_bgs.len() >= 5 && sec_bgs.iter().collect::<HashSet<_>>().len() == 1 {
            score += 6;
            findings.push(format!("{base}: flat background ({} sections share one background) - no surface rhythm", sec_bgs.len()));
        }
        let sec_pads: Vec<String> = sec_pad_rx().captures_iter(text).map(|c| c[1].trim().to_string()).collect();
        if sec_pads.len() >= 3 {
            let mut pad_counts = OCounter::new();
            for p in &sec_pads {
                pad_counts.add(p);
            }
            if let Some((top_pad, top_pad_n)) = pad_counts.most_common() {
                if top_pad_n >= 3 && top_pad_n as f64 / sec_pads.len() as f64 >= 0.7 {
                    score += 10;
                    findings.push(format!("{base}: uniform section rhythm ({top_pad_n} sections share padding '{top_pad}') - stacked template blocks, no density contrast"));
                }
            }
        }
        let stamped = stamped_rx().find_iter(text).count();
        if stamped >= 4 {
            score += 12;
            findings.push(format!("{base}: stamped section headers ({stamped}x small label + h2 pattern) - one header template repeated, not composed per section"));
        }
        let panel_classes: Vec<String> = panel_rx().captures_iter(text).map(|c| c[1].to_string()).collect();
        if panel_classes.len() >= 8 {
            let mut pc = OCounter::new();
            for p in &panel_classes {
                pc.add(p);
            }
            if let Some((_, top_n)) = pc.most_common() {
                if top_n as f64 / panel_classes.len() as f64 >= 0.8 {
                    score += 10;
                    findings.push(format!("{base}: uniform panel grid ({top_n} of {} panels share one class) - tile sizes ignore importance, the AI dashboard template", panel_classes.len()));
                }
            }
        }
        let borders = border_rx().find_iter(text).count();
        let containers = container_rx().find_iter(text).count();
        if borders >= 10 && containers > 0 && borders as f64 / containers.max(1) as f64 > 0.35 {
            score += 8;
            findings.push(format!("{base}: box-everything ({borders} 1px borders over {containers} containers) - separators and whitespace should group first"));
        }
        let chart_kinds = [
            ("line", chart_line_rx().find_iter(text).count()),
            ("bar", chart_bar_rx().find_iter(text).count()),
            ("donut", chart_donut_rx().find_iter(text).count()),
        ];
        let total_charts: usize = chart_kinds.iter().map(|(_, n)| n).sum();
        if total_charts >= 4 {
            let (top_kind, top_n) = chart_kinds.iter().max_by_key(|(_, n)| *n).unwrap();
            if *top_n as f64 / total_charts as f64 >= 0.85 {
                score += 8;
                findings.push(format!("{base}: chart monoculture ({top_n} of {total_charts} chart marks are '{top_kind}') - pick the encoding per data shape"));
            }
        }
        let sizes: HashSet<String> = size_rx().captures_iter(text).map(|c| c[1].to_string()).collect();
        if sizes.len() >= 9 {
            score += 6;
            findings.push(format!("{base}: type scale sprawl ({} distinct font sizes) - one ladder of at most 7 steps", sizes.len()));
        }
        let emoji_icons: usize = ui_chunk_rx()
            .captures_iter(text)
            .map(|c| emoji_rx().find_iter(&c[1]).count())
            .sum();
        if emoji_icons >= 2 {
            score += 8;
            findings.push(format!("{base}: emoji as icons ({emoji_icons} in nav/buttons/headings) - draw one SVG icon family instead"));
        }
        let strokes: Vec<String> = stroke_rx().captures_iter(text).map(|c| c[1].to_string()).collect();
        let uniq_strokes: BTreeSet<&String> = strokes.iter().collect();
        if strokes.len() >= 4 && uniq_strokes.len() >= 3 {
            score += 6;
            let joined = uniq_strokes.iter().map(|s| s.as_str()).collect::<Vec<_>>().join(", ");
            findings.push(format!("{base}: mixed icon stroke widths ({joined}) - one set, one stroke weight"));
        }
        let generic_labels = ["overview", "details", "status keseluruhan", "welcome", "information", "summary", "dashboard", "general"];
        let heading_text = heading_rx()
            .captures_iter(text)
            .map(|c| c[1].to_string())
            .collect::<Vec<_>>()
            .join(" ")
            .to_lowercase();
        let hits: Vec<&str> = generic_labels
            .iter()
            .filter(|g| rx(&format!(r"\b{}\b", regex::escape(g))).is_match(&heading_text))
            .copied()
            .collect();
        if hits.len() >= 2 {
            score += 8;
            findings.push(format!("{base}: generic UI labels in headings ({}) - name the entity and measurement instead", hits.join(", ")));
        }
        let joined_tags = tags.iter().take(400).map(|t| t.to_lowercase()).collect::<Vec<_>>().join(" ");
        let skel_hash = &sha1_hex(joined_tags.as_bytes())[..10];
        // Rigidity flags (findings only; the detector rules carry the score).
        let interactive = interactive_rx().find_iter(text).count();
        if interactive >= 3 && low.contains("<style") && !feedback_rx().is_match(text) {
            findings.push(format!("{base}: rigid - {interactive} interactive elements with no hover/focus feedback; controls must answer the pointer"));
        }
        if js_interactive_rx().is_match(text) && !motion_rx().is_match(text) {
            findings.push(format!("{base}: rigid - JS interactivity with zero transition/animation; state changes snap, nothing moves"));
        }
        if kinds.len() >= 4 && !breakout_rx().is_match(text) {
            findings.push(format!("{base}: rigid - no element breaks the grid (no overlap, rotation, negative margin or offset); one deliberate breakout keeps a page alive"));
        }
        findings.push(format!("{base}: skeleton fingerprint {skel_hash} ({} tags, {} sections)", tags.len(), kinds.len()));
    }
    (clamp(score as f64), findings)
}

// Copy
fn visible_text(html: &str) -> String {
    let t = script_strip_rx().replace_all(html, " ");
    let t = style_strip_rx().replace_all(&t, " ");
    let t = tag_strip_rx().replace_all(&t, " ");
    ws_rx().replace_all(&t, " ").trim().to_string()
}

fn proper_count(body: &str) -> usize {
    // Python: (?<![.!?]\s)\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b
    // Rust regex has no lookbehind; filter on the two preceding chars.
    let bytes = body.as_bytes();
    let mut n = 0;
    for m in proper_rx().find_iter(body) {
        let s = m.start();
        if s >= 2 {
            let p = bytes[s - 2] as char;
            let sp = bytes[s - 1] as char;
            if (p == '.' || p == '!' || p == '?') && sp.is_whitespace() {
                continue;
            }
        }
        n += 1;
    }
    n
}

fn analyze_copy(texts: &[(String, String)]) -> (i64, Vec<String>, serde_json::Value) {
    let mut findings = Vec::new();
    let mut score = 0i64;
    let mut total_words = 0usize;
    let mut buzz = 0usize;
    let mut numbers = 0usize;
    let mut propers = 0usize;
    let mut openers: Vec<String> = Vec::new();
    let mut triads = 0usize;
    let mut sentences: Vec<String> = Vec::new();
    let buzz_set: HashSet<&str> = BUZZWORDS.iter().copied().collect();
    for (path, text) in texts {
        let ext = ext_of(path);
        if ![".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".md", ".txt"].contains(&ext.as_str()) {
            continue;
        }
        let body = if text.contains('<') { visible_text(text) } else { text.clone() };
        let words: Vec<&str> = word_rx().find_iter(&body).map(|m| m.as_str()).collect();
        total_words += words.len();
        buzz += words.iter().filter(|w| buzz_set.contains(w.to_lowercase().as_str())).count();
        numbers += number_rx().find_iter(&body).count();
        propers += proper_count(&body);
        let low = body.to_lowercase();
        for op in AI_OPENERS {
            if low.contains(op) {
                openers.push(op.to_string());
            }
        }
        triads += triad_rx().find_iter(&body).count();
        for s in sentence_split_rx().split(&body) {
            let s = s.trim();
            if s.chars().count() > 12 {
                sentences.push(s.to_string());
            }
        }
    }
    if total_words < 40 {
        return (0, findings, serde_json::json!({"words": total_words}));
    }
    const ADVERBS: &[&str] = &[
        "really", "just", "simply", "actually", "basically", "literally", "truly",
        "seamlessly", "effortlessly", "incredibly", "amazingly", "perfectly",
        "completely", "totally", "absolutely", "definitely", "certainly",
        "clearly", "obviously", "naturally", "essentially", "ultimately",
        "finally", "easily", "quickly", "instantly", "automatically",
    ];
    let adverbs: usize = texts
        .iter()
        .filter(|(path, _)| {
            let p = path.to_lowercase();
            [".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".md", ".txt"].iter().any(|e| p.ends_with(e))
        })
        .map(|(_, text)| {
            let body = if text.contains('<') { visible_text(text) } else { text.clone() };
            word_rx().find_iter(&body).filter(|m| ADVERBS.contains(&m.as_str().to_lowercase().as_str())).count()
        })
        .sum();
    let adv_ratio = adverbs as f64 / total_words as f64;
    if adv_ratio > 0.02 {
        score += 10;
        findings.push(format!("adverb density {:.1}% ({adverbs} softeners/intensifiers): prose padded with -ly words instead of facts", adv_ratio * 100.0));
    }
    let buzz_density = buzz as f64 / total_words as f64;
    if buzz_density > 0.03 {
        score += 30;
        findings.push(format!("buzzword density {:.1}% ({buzz} buzzwords in {total_words} words) - marketing fog, no claims", buzz_density * 100.0));
    } else if buzz_density > 0.015 {
        score += 15;
        findings.push(format!("buzzword density {:.1}% is high", buzz_density * 100.0));
    }
    let specificity = (numbers + propers) as f64 / total_words as f64;
    if specificity < 0.01 {
        score += 25;
        findings.push(format!("specificity near zero: {numbers} numbers and {propers} proper nouns in {total_words} words - copy that could describe anything"));
    } else if specificity < 0.02 {
        score += 10;
        findings.push("specificity is thin: few numbers or named things".to_string());
    }
    if !openers.is_empty() {
        let uniq: BTreeSet<&String> = openers.iter().collect();
        score += (6 * uniq.len() as i64).min(20);
        let shown: Vec<&str> = uniq.iter().take(4).map(|s| s.as_str()).collect();
        findings.push(format!("AI sentence openers: {}", shown.join(", ")));
    }
    if triads >= 4 {
        score += 10;
        findings.push(format!("{triads} adjective triads (fast, simple, and powerful) - the generated cadence"));
    }
    if sentences.len() >= 6 {
        let lens: Vec<f64> = sentences.iter().map(|s| s.split_whitespace().count() as f64).collect();
        let mean = lens.iter().sum::<f64>() / lens.len() as f64;
        let var = lens.iter().map(|x| (x - mean).powi(2)).sum::<f64>() / lens.len() as f64;
        let sd = var.sqrt();
        if sd < 3.5 {
            score += 10;
            findings.push(format!("sentence lengths barely vary (sd {sd:.1} words) - metronome cadence"));
        }
    }
    // Repeated container text is a UI tell: count per markup file, not
    // corpus-wide (docs repeat instructions; footers repeat across pages).
    let mut repeated_files = 0usize;
    for (path, text) in texts {
        let lower = path.to_lowercase();
        if !(lower.ends_with(".html") || lower.ends_with(".htm") || lower.ends_with(".jsx")
            || lower.ends_with(".tsx") || lower.ends_with(".vue") || lower.ends_with(".svelte")) {
            continue;
        }
        let body = if text.contains('<') { visible_text(text) } else { text.clone() };
        let mut counts: std::collections::HashMap<String, usize> = std::collections::HashMap::new();
        for s in sentence_split_rx().split(&body) {
            let s = s.trim();
            if s.len() > 12 {
                let norm = s.to_lowercase().split_whitespace().collect::<Vec<_>>().join(" ");
                *counts.entry(norm).or_insert(0) += 1;
            }
        }
        if counts.values().any(|n| *n >= 3) {
            repeated_files += 1;
        }
    }
    if repeated_files > 0 {
        score += 10;
        findings.push(format!("repeated container text: the same sentence ships verbatim 3+ times in {repeated_files} markup file(s) - filler pasted into every card"));
    }
    let uniq_openers: BTreeSet<&String> = openers.iter().collect();
    let meta = serde_json::json!({
        "words": total_words,
        "buzzword_density": (buzz_density * 10000.0).round() / 10000.0,
        "specificity": (specificity * 10000.0).round() / 10000.0,
        "ai_openers": uniq_openers.iter().map(|s| s.as_str()).collect::<Vec<_>>(),
    });
    (clamp(score as f64), findings, meta)
}

// Code (JS/TS only; Python AST analysis stays in deep_scan.py)
fn js_analysis(path: &str, text: &str) -> (i64, Vec<String>) {
    let mut findings = Vec::new();
    let mut score = 0i64;
    let base = base_of(path);
    let idents: Vec<String> = ident_rx().captures_iter(text).map(|c| c[1].to_string()).collect();
    if !idents.is_empty() {
        let generic_set: HashSet<&str> = GENERIC_NAMES.iter().copied().collect();
        let generic = idents.iter().filter(|n| generic_set.contains(n.to_lowercase().as_str())).count();
        let ratio = generic as f64 / idents.len() as f64;
        if ratio > 0.3 {
            score += 18;
            findings.push(format!("{base}: {}% generic identifiers ({generic}/{})", (ratio * 100.0) as i64, idents.len()));
        }
    }
    let lines: Vec<String> = text
        .lines()
        .filter(|ln| ln.trim().chars().count() > 12)
        .map(|ln| ws_rx().replace_all(ln.trim(), " ").into_owned())
        .collect();
    let mut blocks = OCounter::new();
    if lines.len() > 5 {
        for i in 0..lines.len() - 5 {
            blocks.add(&sha1_hex(lines[i..i + 6].join("\n").as_bytes()));
        }
    }
    let dupes: usize = blocks.order.iter().map(|k| blocks.get(k)).filter(|c| *c > 1).map(|c| c - 1).sum();
    if dupes > 0 {
        score += (5 * dupes as i64).min(18);
        findings.push(format!("{base}: {dupes} repeated 6-line blocks - copy-paste components"));
    }
    let any_count = any_rx().find_iter(text).count();
    if any_count >= 5 {
        score += 10;
        findings.push(format!("{base}: {any_count} any escapes - types given up on"));
    }
    let idx_keys = idx_key_rx().find_iter(text).count();
    if idx_keys > 0 {
        score += (3 * idx_keys as i64).min(10);
        findings.push(format!("{base}: {idx_keys} index-as-key in lists"));
    }
    let inline_styles = inline_style_rx().find_iter(text).count();
    if inline_styles >= 6 {
        score += 8;
        findings.push(format!("{base}: {inline_styles} inline style objects - no design system"));
    }
    if !idents.is_empty() {
        let verbose = idents
            .iter()
            .filter(|n| n.chars().count() > 26 || n.chars().filter(|c| c.is_ascii_uppercase()).count() >= 4)
            .count();
        let vratio = verbose as f64 / idents.len() as f64;
        if vratio > 0.25 {
            score += 10;
            findings.push(format!("{base}: {}% dictionary-length identifiers - names written like legal contracts, not code", (vratio * 100.0) as i64));
        }
    }
    (clamp(score as f64), findings)
}

const LIB_JOBS: &[(&str, &[&str])] = &[
    ("http client", &["axios", "got", "ky", "node-fetch", "superagent", "undici"]),
    ("date library", &["moment", "dayjs", "date-fns", "luxon", "date-fns-tz"]),
    ("state store", &["zustand", "redux", "@reduxjs/toolkit", "mobx", "jotai", "recoil"]),
    ("css-in-js", &["styled-components", "@emotion/react", "@emotion/styled", "styled-jsx"]),
];

fn analyze_code(texts: &[(String, String)]) -> (i64, Vec<String>) {
    let mut findings = Vec::new();
    let mut scores: Vec<i64> = Vec::new();
    let all_text = texts.iter().map(|(_, t)| t.as_str()).collect::<Vec<_>>().join("\n");
    for (job, libs) in LIB_JOBS {
        let found: Vec<&str> = libs
            .iter()
            .filter(|lib| {
                rx(&format!(r#"(?:from|require\()\s*['"]{}['"]"#, regex::escape(lib))).is_match(&all_text)
            })
            .copied()
            .collect();
        if found.len() >= 2 {
            findings.push(format!("same job, multiple libraries ({job}: {}) - every prompt session picked its own favorite", found.join(", ")));
        }
    }
    for (path, text) in texts {
        let ext = ext_of(path);
        if ext == ".py" {
            continue; // Python AST analysis stays in deep_scan.py
        }
        if !CODE_EXTS.contains(&ext.as_str()) {
            continue;
        }
        let (s, f) = js_analysis(path, text);
        if s != 0 || !f.is_empty() {
            scores.push(s);
            findings.extend(f);
        }
    }
    let avg = if scores.is_empty() {
        0
    } else {
        clamp(scores.iter().sum::<i64>() as f64 / scores.len() as f64)
    };
    let lib_jobs = findings.iter().filter(|f| f.starts_with("same job, multiple libraries")).count() as i64;
    (clamp((avg + 6 * lib_jobs) as f64), findings)
}

// PNG screenshot analysis (port of deep_scan.py decode_png/analyze_shot).

struct PngImage {
    width: usize,
    height: usize,
    channels: usize,
    colortype: u8,
    palette: Vec<(u8, u8, u8)>,
    rows: Vec<Vec<u8>>,
}

fn decode_png(path: &str) -> Result<PngImage, String> {
    use std::io::Read;
    let data = std::fs::read(path).map_err(|e| e.to_string())?;
    if data.len() < 8 || &data[..8] != b"\x89PNG\r\n\x1a\n" {
        return Err("not a PNG".to_string());
    }
    let mut pos = 8usize;
    let mut idat: Vec<u8> = Vec::new();
    let (mut width, mut height, mut bitdepth, mut colortype) = (0usize, 0usize, 0u8, 0u8);
    let mut palette: Vec<(u8, u8, u8)> = Vec::new();
    while pos + 8 <= data.len() {
        let length = u32::from_be_bytes(data[pos..pos + 4].try_into().unwrap()) as usize;
        let ctype = &data[pos + 4..pos + 8];
        let chunk = &data[pos + 8..(pos + 8 + length).min(data.len())];
        match ctype {
            b"IHDR" => {
                width = u32::from_be_bytes(chunk[0..4].try_into().unwrap()) as usize;
                height = u32::from_be_bytes(chunk[4..8].try_into().unwrap()) as usize;
                bitdepth = chunk[8];
                colortype = chunk[9];
            }
            b"PLTE" => {
                for i in (0..chunk.len()).step_by(3) {
                    if i + 2 < chunk.len() {
                        palette.push((chunk[i], chunk[i + 1], chunk[i + 2]));
                    }
                }
            }
            b"IDAT" => idat.extend_from_slice(chunk),
            b"IEND" => break,
            _ => {}
        }
        pos += 12 + length;
    }
    if bitdepth != 8 || !matches!(colortype, 0 | 2 | 3 | 6) {
        return Err(format!("unsupported PNG (bitdepth={bitdepth} colortype={colortype})"));
    }
    let channels = match colortype {
        0 | 3 => 1,
        2 => 3,
        _ => 4,
    };
    let mut raw: Vec<u8> = Vec::new();
    flate2::read::ZlibDecoder::new(&idat[..])
        .read_to_end(&mut raw)
        .map_err(|e| e.to_string())?;
    let stride = width * channels;
    let mut rows: Vec<Vec<u8>> = Vec::with_capacity(height);
    let mut prev = vec![0u8; stride];
    let mut i = 0usize;
    for _ in 0..height {
        if i >= raw.len() {
            break;
        }
        let ftype = raw[i];
        i += 1;
        let mut line = raw[i..(i + stride).min(raw.len())].to_vec();
        line.resize(stride, 0);
        i += stride;
        match ftype {
            1 => {
                for x in channels..stride {
                    line[x] = line[x].wrapping_add(line[x - channels]);
                }
            }
            2 => {
                for x in 0..stride {
                    line[x] = line[x].wrapping_add(prev[x]);
                }
            }
            3 => {
                for x in 0..stride {
                    let a = if x >= channels { line[x - channels] } else { 0 };
                    line[x] = line[x].wrapping_add(((a as u16 + prev[x] as u16) >> 1) as u8);
                }
            }
            4 => {
                for x in 0..stride {
                    let a = if x >= channels { line[x - channels] } else { 0 } as i32;
                    let b = prev[x] as i32;
                    let c = if x >= channels { prev[x - channels] } else { 0 } as i32;
                    let p = a + b - c;
                    let (pa, pb, pc) = ((p - a).abs(), (p - b).abs(), (p - c).abs());
                    let pred = if pa <= pb && pa <= pc { a } else if pb <= pc { b } else { c };
                    line[x] = line[x].wrapping_add(pred as u8);
                }
            }
            _ => {}
        }
        prev = line.clone();
        rows.push(line);
    }
    Ok(PngImage { width, height, channels, colortype, palette, rows })
}

fn pct(x: f64) -> String {
    format!("{:.0}%", x * 100.0)
}

fn round3(x: f64) -> f64 {
    (x * 1000.0).round_ties_even() / 1000.0
}

fn analyze_shot(path: &str) -> (i64, Vec<String>, serde_json::Value) {
    let mut findings: Vec<String> = Vec::new();
    let mut score: i64 = 0;
    let img = match decode_png(path) {
        Ok(v) => v,
        Err(e) => {
            let base = Path::new(path).file_name().map(|s| s.to_string_lossy().to_string()).unwrap_or_default();
            return (0, vec![format!("shot: cannot decode {base} ({e})")], serde_json::json!({}));
        }
    };
    let step = ((img.width * img.height) / 200000).max(1);
    let mut counts: HashMap<(u8, u8, u8), i64> = HashMap::new();
    let (mut total, mut seen) = (0i64, 0usize);
    for row in &img.rows {
        for x in 0..img.width {
            seen += 1;
            if seen % step != 0 {
                continue;
            }
            let off = x * img.channels;
            if off >= row.len() {
                continue;
            }
            let rgb: (u8, u8, u8) = match img.colortype {
                3 => img.palette.get(row[off] as usize).copied().unwrap_or((row[off], row[off], row[off])),
                0 => (row[off], row[off], row[off]),
                _ => (row[off], *row.get(off + 1).unwrap_or(&0), *row.get(off + 2).unwrap_or(&0)),
            };
            *counts.entry((rgb.0 / 16, rgb.1 / 16, rgb.2 / 16)).or_default() += 1;
            total += 1;
        }
    }
    if total == 0 {
        return (0, findings, serde_json::json!({}));
    }
    let dominant = counts.values().max().copied().unwrap_or(0);
    let dominant_share = dominant as f64 / total as f64;
    let unique_buckets = counts.len();
    findings.push(format!(
        "shot: {}x{}, {} color buckets, dominant color covers {} of pixels",
        img.width, img.height, unique_buckets, pct(dominant_share)
    ));
    if dominant_share < 0.15 && unique_buckets > 900 {
        score += 15;
        findings.push("shot: palette is noisy - no dominant surface color, everything shouts at once".to_string());
    }
    let grays: i64 = counts.iter().filter(|((r, g, b), _)| (*r as i32 - *g as i32).abs() <= 1 && (*g as i32 - *b as i32).abs() <= 1).map(|(_, c)| *c).sum();
    let gray_share = grays as f64 / total as f64;
    if gray_share > 0.75 {
        score += 15;
        findings.push(format!("shot: {} near-gray pixels - the washed-out generated look, no committed color", pct(gray_share)));
    }
    let mut neon: i64 = 0;
    for ((r, g, b), c) in &counts {
        let mx = (*r).max(*g).max(*b);
        let mn = (*r).min(*g).min(*b);
        if mx == 0 {
            continue;
        }
        let sat = (mx - mn) as f64 / mx as f64;
        let light = mx as f64 / 15.0;
        if sat > 0.85 && light >= 0.8 && (*c as f64 / total as f64) > 0.01 {
            neon += c;
        }
    }
    let neon_share = neon as f64 / total as f64;
    if neon_share > 0.02 {
        score += 15;
        findings.push(format!("shot: {} flat neon-saturated surface in the render - saturation doing identity's job", pct(neon_share)));
    }
    // automated centroid test (visual-verify): glow vs washed
    let (mut dark, mut violet, mut saturated) = (0i64, 0i64, 0i64);
    for ((r, g, b), c) in &counts {
        let mx = (*r).max(*g).max(*b);
        let mn = (*r).min(*g).min(*b);
        if mx <= 4 {
            dark += c;
        }
        if mx > 0 && (mx - mn) as f64 / mx as f64 > 0.5 {
            saturated += c;
            if *b >= 8 && *r >= 5 && (*g as i32) <= (*b as i32) - 3 && (*g as i32) <= (*r as i32) - 2 {
                violet += c;
            }
        }
    }
    let dark_share = dark as f64 / total as f64;
    let violet_share = violet as f64 / total as f64;
    let sat_share = saturated as f64 / total as f64;
    let mut centroid: Option<&str> = None;
    if dark_share > 0.55 && violet_share > 0.03 {
        score += 15;
        centroid = Some("glow");
        findings.push(format!(
            "shot: GLOW CENTROID - {} dark pixels with {} violet/fuchsia; the dark+violet generated look",
            pct(dark_share), pct(violet_share)
        ));
    }
    if gray_share > 0.75 && sat_share < 0.02 {
        score += 10;
        centroid = Some("washed");
        findings.push("shot: WASHED CENTROID - near-gray render with almost no committed color; restraint without identity".to_string());
    }
    let mean_lightness: f64 = counts.iter().map(|((r, g, b), c)| ((*r as f64 + *g as f64 + *b as f64) / 3.0 / 15.0) * (*c as f64)).sum::<f64>() / total as f64;
    let dom_bucket = counts.iter().max_by(|a, b| a.1.cmp(b.1).then(b.0.cmp(a.0))).map(|(k, _)| *k).unwrap_or((0, 0, 0));
    let meta = serde_json::json!({
        "unique_buckets": unique_buckets,
        "dominant_share": round3(dominant_share),
        "dominant_rgb": [dom_bucket.0 as i64 * 16 + 8, dom_bucket.1 as i64 * 16 + 8, dom_bucket.2 as i64 * 16 + 8],
        "mean_lightness": round3(mean_lightness),
        "gray_share": round3(gray_share),
        "neon_share": round3(neon_share),
        "centroid": centroid,
    });
    (clamp(score as f64), findings, meta)
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let mut paths: Vec<String> = Vec::new();
    let mut as_json = false;
    let mut score_only = false;
    let mut fail_over: i64 = 40;
    let mut shot_path: Option<String> = None;
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--json" => as_json = true,
            "--score-only" => score_only = true,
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
            "--shot" => {
                i += 1;
                match args.get(i) {
                    Some(v) => shot_path = Some(v.clone()),
                    None => {
                        eprintln!("error: --shot needs a PNG path");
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
        eprintln!("usage: slopbane-deep <path...> [--json] [--fail-over N] [--score-only]");
        exit(1);
    }
    let files: Vec<String> = iter_files(&paths)
        .into_iter()
        .filter(|p| TEXT_EXTS.contains(&ext_of(p).as_str()))
        .collect();
    if files.is_empty() {
        eprintln!("error: no scannable files");
        exit(1);
    }
    let texts: Vec<(String, String)> = files
        .iter()
        .map(|p| (p.clone(), std::fs::read_to_string(p).unwrap_or_default()))
        .collect();

    let (tok_score, tok_f, tok_meta) = analyze_tokens(&texts);
    let (str_score, str_f) = analyze_structure(&texts);
    let (copy_score, copy_f, copy_meta) = analyze_copy(&texts);
    let (code_score, code_f) = analyze_code(&texts);
    let (gen_score, gen_f) = analyze_genericness(&texts);
    let (shot_score, shot_f, shot_meta) = match &shot_path {
        Some(p) => analyze_shot(p),
        None => (0, Vec::new(), serde_json::json!({})),
    };

    let vibe = if shot_path.is_some() {
        clamp(
            tok_score as f64 * 0.22 + str_score as f64 * 0.18 + copy_score as f64 * 0.18 + code_score as f64 * 0.18 + shot_score as f64 * 0.14 + gen_score as f64 * 0.10,
        )
    } else {
        clamp(
            tok_score as f64 * 0.27 + str_score as f64 * 0.22 + copy_score as f64 * 0.22 + code_score as f64 * 0.18 + gen_score as f64 * 0.11,
        )
    };

    if score_only {
        println!("{vibe}");
    } else if as_json {
        let mut subscores = serde_json::json!({"tokens": tok_score, "structure": str_score, "copy": copy_score, "code": code_score, "genericness": gen_score});
        if shot_path.is_some() {
            subscores["shot"] = serde_json::json!(shot_score);
        }
        let result = serde_json::json!({
            "vibe_score": vibe,
            "subscores": subscores,
            "files_scanned": files.len(),
            "tokens_meta": tok_meta,
            "copy_meta": copy_meta,
            "shot_meta": shot_meta,
            "findings": {"tokens": tok_f, "structure": str_f, "copy": copy_f, "code": code_f, "shot": shot_f, "genericness": gen_f},
        });
        println!("{}", serde_json::to_string_pretty(&result).unwrap());
    } else {
        println!("deep scan: {} files", files.len());
        if shot_path.is_some() {
            println!("vibe score: {vibe}/100  (tokens {tok_score}, structure {str_score}, copy {copy_score}, code {code_score}, genericness {gen_score}, shot {shot_score})");
        } else {
            println!("vibe score: {vibe}/100  (tokens {tok_score}, structure {str_score}, copy {copy_score}, code {code_score}, genericness {gen_score})");
        }
        for (name, list) in [("tokens", &tok_f), ("structure", &str_f), ("copy", &copy_f), ("code", &code_f), ("genericness", &gen_f), ("shot", &shot_f)] {
            for f in list {
                println!("  [{name}] {f}");
            }
        }
    }
    let centroid_hit = if shot_path.is_some() {
        shot_meta.get("centroid").and_then(|v| v.as_str())
    } else {
        None
    };
    if let Some(c) = centroid_hit {
        if !score_only && !as_json {
            println!("CENTROID FAIL: render sits on the {c} centroid; change the direction, not the tint");
        }
    }
    let generic_hit = gen_score >= 60;
    if generic_hit && !score_only && !as_json {
        println!("GENERIC FAIL: {gen_score}% of sections are stock template kinds; replace generic sections with product-specific ones, do not reskin them");
    }
    exit(if vibe > fail_over || centroid_hit.is_some() || generic_hit { 2 } else { 0 });
}
