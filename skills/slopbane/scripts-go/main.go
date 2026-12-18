// slopbane: fast deterministic anti-slop scanner (Go, stdlib only).
// Same rules, scoring and exit codes as slopbane.py, plus parallel
// scanning, an incremental content-hash cache, and SARIF output.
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
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"hash/fnv"
	"encoding/json"
	"fmt"
	"math"
	"os"
	"path/filepath"
	"regexp"
	"runtime"
	"sort"
	"strconv"
	"strings"
	"sync"
	"unicode"
)

const version = "1.1.1"
const rulesVersion = "147r-v1"

var uiExt = map[string]bool{".html": true, ".htm": true, ".css": true, ".jsx": true, ".tsx": true, ".js": true, ".ts": true, ".vue": true, ".svelte": true}
var codeExt = map[string]bool{".html": true, ".htm": true, ".css": true, ".jsx": true, ".tsx": true, ".js": true, ".ts": true, ".vue": true, ".svelte": true, ".py": true, ".go": true, ".rs": true, ".php": true, ".rb": true, ".java": true, ".kt": true, ".swift": true}
var copyExt = map[string]bool{".html": true, ".htm": true, ".jsx": true, ".tsx": true, ".vue": true, ".svelte": true, ".md": true}
var skipDirs = map[string]bool{"node_modules": true, ".git": true, "dist": true, "build": true, ".next": true, "__pycache__": true, "vendor": true}
var severityWeight = map[string]int{"hard": 10, "purpose": 5, "quality": 3, "advisory": 1}

// layerOf returns the layer of a finding: delivery = evidence the page
// was AI-delivered (blocks the gate), style = reads as generated
// (advisory). Derived from severity so no rule needs a second
// severity-like label.
func layerOf(sev string) string {
	if sev == "hard" || sev == "purpose" {
		return "delivery"
	}
	return "style"
}

type Rule struct {
	ID       string
	Category string
	Severity string
	Scopes   map[string]bool
	Pattern  string
	Message  string
	re       *regexp.Regexp
	check    func(string) bool // for patterns RE2 cannot express (lookahead)
}

func rx(p string) *regexp.Regexp { return regexp.MustCompile("(?i)" + p) }

var rules = []*Rule{
	{"ai-gradient", "ui", "purpose", uiExt, `(linear|radial|conic)-gradient\([^)]*(purple|violet|fuchsia|#8b5cf6|#a855f7|#6366f1|#3b82f6)[^)]*(blue|cyan|pink|#3b82f6|#06b6d4|#ec4899)`, "blue-purple family gradient as primary treatment", nil, nil},
	{"gradient-text", "ui", "purpose", uiExt, `background-clip\s*:\s*text|bg-clip-text`, "gradient text, emphasis should come from weight or size", nil, nil},
	{"glass-overuse", "ui", "purpose", uiExt, "", "backdrop blur on more than 2 surfaces", nil, nil},
	{"glow-shadow", "ui", "purpose", uiExt, `box-shadow\s*:[^;]*(0\s+0\s+\d+px|glow)|shadow-\[0_0_`, "zero-offset glow shadow", nil, nil},
	{"pill-everything", "ui", "quality", uiExt, "", "pill radius (9999px / rounded-full) on many unrelated elements", nil, nil},
	{"centered-hero", "ui", "quality", uiExt, `(<h1[^>]*text-align\s*:\s*center|h1\s*\{[^}]*text-align\s*:\s*center|\.hero[^{]*\{[^}]*text-align\s*:\s*center)`, "centered hero stack (badge, headline, sub, CTAs) - the stock landing template", nil, nil},
	{"no-imagery", "ui", "advisory", uiExt, "", "headline and CTAs but zero imagery (no img, svg, video, or background image)", nil, nil},
	{"stock-section-order", "ui", "advisory", uiExt, "", "sections in stock template order (features, testimonials, pricing, FAQ)", nil, nil},
	{"radius-sprawl", "ui", "quality", uiExt, "", "many distinct border-radius values, no radius scale", nil, nil},
	{"shadow-sprawl", "ui", "quality", uiExt, "", "many distinct box-shadow values, no elevation scale", nil, nil},
	{"font-size-sprawl", "ui", "quality", uiExt, "", "many distinct font-size values, no type scale", nil, nil},
	{"side-tab", "ui", "purpose", uiExt, `border-(left|right)\s*:\s*[2-9]px|border-l-[248]`, "colored side stripe on a card or row", nil, nil},
	{"eyebrow-chip", "ui", "purpose", uiExt, "", "pill or kicker parked above the headline", nil, nil},
	{"numbered-sections", "ui", "advisory", copyExt, `>\s*0[123]\s*/\s*[^0-9<]|>\s*0[123]\s*</`, "decorative 01 / 02 / 03 section numbers", nil, nil},
	{"hero-metric", "ui", "advisory", copyExt, `(10K\+|99\.9%|500M\+|120\+|\d+K\+\s*(users|customers))`, "hero metric or stat without a source in the file", nil, nil},
	{"identical-cards", "ui", "purpose", uiExt, "", "same card class repeated 4+ times with icon, heading, text shape", nil, nil},
	{"nested-cards", "ui", "purpose", uiExt, "", "card inside a card (same container class nested)", nil, nil},
	{"sparkle-icon", "ui", "purpose", uiExt, `(Sparkles|Wand2|Magic|Bot|Cpu|Zap|Star|Diamond|Rocket|Orb)\b.{0,30}(icon|Icon|size)|<(Sparkles|Wand2|Bot|Zap|Rocket)\b`, "generic AI glyph used as a feature icon", nil, nil},
	{"emoji-icon", "ui", "purpose", uiExt, `[\x{1F300}-\x{1FAFF}✨🚀⚡🔒✅]`, "emoji standing in for an icon or decoration", nil, nil},
	{"bounce-easing", "ui", "advisory", uiExt, `cubic-bezier\([^)]*1\.[5-9]|\bbounce\b|\belastic\b|animate-bounce`, "bounce or overshoot easing", nil, nil},
	{"fade-up-everywhere", "ui", "advisory", uiExt, "", "same fade-up entrance repeated on many blocks", nil, nil},
	{"marquee", "ui", "advisory", uiExt, `marquee|animate-\[marquee`, "infinite marquee strip", nil, nil},
	{"pulsing-dot", "ui", "advisory", uiExt, `animate-ping|pulsing-dot`, "pulsing status dot decoration", nil, nil},
	{"mono-costume", "ui", "advisory", uiExt, `font-mono[^>]{0,80}(heading|title|h1|h2)|<h[12][^>]*font-mono`, "monospace used as a technical costume on headings", nil, nil},
	{"overused-font", "ui", "advisory", uiExt, "", "default AI font stack with no brand reason in file", nil, func(line string) bool {
		// Mirror Python's negative lookahead (?!.*(fallback|brand)):
		// "fallback"/"brand" only count AFTER the font name on the line.
		for _, m := range fontRx.FindAllStringIndex(line, -1) {
			rest := strings.ToLower(line[m[1]:])
			if !strings.Contains(rest, "fallback") && !strings.Contains(rest, "brand") {
				return true
			}
		}
		return false
	}},
	{"tiny-text", "ui", "quality", uiExt, `font-size\s*:\s*(1[01]|[0-9])px|text-\[(1[01]|[0-9])px\]`, "text under 12px", nil, nil},
	{"wide-tracking-caps", "ui", "advisory", uiExt, `letter-spacing\s*:\s*0\.[2-9]em|tracking-\[0\.[2-9]em\]`, "extreme letter spacing on labels", nil, nil},
	{"grid-background", "ui", "advisory", uiExt, `background-image\s*:[^;]*(linear-gradient\([^)]*1px[^)]*\)\s*,?\s*){2}|bg-grid|dot-grid`, "grid or dot pattern background", nil, nil},
	{"dead-control", "ui", "hard", uiExt, `href\s*=\s*["']#["']|href\s*=\s*["']javascript:void|onClick\s*=\s*\{\s*\(\s*\)\s*=>\s*\{\s*\}\s*\}|onclick\s*=\s*["']\s*["']`, "link or button that does nothing", nil, nil},
	{"clickable-div", "ui", "hard", uiExt, `<(div|span)[^>]*onClick`, "clickable div or span instead of a button or link", nil, nil},
	{"img-no-alt", "a11y", "hard", uiExt, "", "image without alt", nil, nil},
	{"img-no-size", "ui", "quality", uiExt, "", "image without width, height or aspect ratio", nil, nil},
	{"outline-none", "a11y", "hard", uiExt, "", "focus outline removed", nil, func(line string) bool {
		// Mirror Python's (?!.*focus): "focus" only counts AFTER the
		// outline declaration on the line.
		for _, m := range outlineRx.FindAllStringIndex(line, -1) {
			rest := strings.ToLower(line[m[1]:])
			if !strings.Contains(rest, "focus") {
				return true
			}
		}
		return false
	}},
	{"gray-on-color", "a11y", "advisory", uiExt, `text-(gray|slate|zinc)-[34]00[^>]{0,120}bg-(blue|purple|indigo|violet|pink|red|green)`, "gray text on a colored surface", nil, nil},
	{"tailwind-defaults", "ui", "purpose", uiExt, "", "default Tailwind palette utilities dominate, no brand palette", nil, nil},
	{"shadcn-defaults", "ui", "advisory", uiExt, `--(background|foreground|card|popover|primary|secondary|muted|accent|destructive|border|input|ring)\s*:\s*[\d.]+ [\d.]+%|bg-background|text-foreground|border-border|bg-card|text-muted-foreground`, "stock shadcn design tokens shipped unchanged", nil, nil},
	{"lucide-stock", "ui", "advisory", uiExt, "", "stock lucide icon set used as the visual identity", nil, nil},
	{"gradient-border", "ui", "advisory", uiExt, `p-\[1px\][^"']*bg-gradient|bg-gradient[^"']*p-\[1px\]`, "gradient border trick on cards or buttons", nil, nil},
	{"stock-photo", "ui", "purpose", uiExt, `images\.unsplash\.com|picsum\.photos|placehold\.co|via\.placeholder|source\.unsplash`, "stock photo service URL shipped as product imagery", nil, nil},
	{"centered-hero", "ui", "advisory", uiExt, "", "centered hero with centered buttons, the default generated hero", nil, nil},
	{"stock-font-pair", "ui", "advisory", uiExt, "", "stock AI font pairing shipped as the type system", nil, nil},
	{"familiar-palette", "ui", "advisory", uiExt, "", "familiar stock palette combo (paper/ink/red or SaaS purple-blue gradient)", nil, nil},
	{"dark-instrument", "ui", "purpose", uiExt, "", "stock dark dev-tool look: dark ground + mono everywhere + hairline panels + letterspaced caps + single amber accent", nil, nil},
	{"em-dash", "copy", "advisory", copyExt, `—`, "em dash in copy", nil, nil},
	{"buzzword", "copy", "purpose", copyExt, `\b(AI[- ]Powered|Next[- ]Gen(eration)?|Revolutionary|Seamless(ly)?|Cutting[- ]Edge|Game[- ]Changer|Supercharge|Unlock|Elevate|Empower|Effortless|Ultimate|Powerful|Intelligent|Delve|Leverage|Robust|Streamline)\b`, "marketing buzzword with no specific claim", nil, nil},
	{"slop-word", "copy", "purpose", copyExt, "", "model-written slop word with no specific claim (45 forms not covered by buzzword)", nil, nil},
	{"stock-phrase", "copy", "purpose", copyExt, `in today'?s (digital|modern|ever-changing|busy)|unlock the potential|harness the power|the future of [a-z]+ is (here|now)|join (thousands|millions|hundreds) of|trusted by (teams|businesses|companies|brands|people) (worldwide|everywhere|around the world)|ready to (transform|take your|elevate|level up)|ever-evolving|one-stop shop|take (it|your [a-z]+|things) to the next level|\b(it'?s|this is|we'?re|we are) not just (a|an|another)\b|\bnot only\b[^.!?]{1,60}\bbut also\b|let'?s dive in|\bit'?s (important|worth) (to note|noting)\b|\b(in|with) just a few clicks\b|\bwe'?ve got you covered\b|\bthe possibilities are endless\b|\bat your fingertips\b|\b[a-z]+ made (simple|easy)\b`, "stock phrase that fits any business, say what this business does instead", nil, nil},
	{"copy-residue", "copy", "hard", copyExt, `\bcertainly!|\bi hope this helps\b|\bas an ai\b|\[insert\b|\[NEED\b[^\]]*\]?|\{\{\s*[\w.]+\s*\}\}|\bgreat question!`, "chatbot residue, a template token or a [NEED] left on the page", nil, nil},
	{"copy-brand-word", "copy", "advisory", copyExt, "", "the brand name holds a listed slop word, read as the name not the copy", nil, nil},
	{"generic-cta", "copy", "purpose", copyExt, `>\s*(Get Started|Learn More|Try Now|Explore|Discover|Click Here|Submit)\s*<`, "generic call to action", nil, nil},
	{"why-us-heading", "copy", "advisory", copyExt, `>\s*(Kenapa (kami|memilih|pilih)|Why (choose us|us))\b`, "generic why-us heading, name the brand or the specific reason instead", nil, nil},
	{"fake-strikethrough", "copy", "quality", copyExt, `(<s>|<del>)[^<]{0,40}(Rp|\$|€)|harga-coret|was-price|old-price`, "strikethrough was-price, discounts must be computed not faked", nil, nil},
	{"generic-section-heading", "copy", "advisory", copyExt, `<h[23][^>]*>\s*(Our Features|What Our (Clients|Customers) Say|Frequently Asked Questions|Fitur Kami|Pertanyaan yang Sering Diajukan|Layanan Kami)\b`, "stock section heading verbatim, name the section after its actual content", nil, nil},
	{"fake-proof", "copy", "hard", copyExt, "", "compliance or performance claim, verify evidence", nil, nil},
	{"lorem", "copy", "hard", merge(copyExt, codeExt), `lorem ipsum|dolor sit amet`, "lorem ipsum placeholder shipped as content", nil, nil},
	{"aphoristic-cadence", "copy", "advisory", copyExt, `\b(Not just|More than just|It'?s not about|This is where|Welcome to the future)\b`, "aphoristic AI sentence cadence", nil, nil},
	{"ai-opener", "copy", "advisory", copyExt, `(In today's fast-paced|Whether you're|Say goodbye to|Unlock the power|Look no further|Welcome to the future of|Everything you need to|Designed with you in mind|Built for (modern )?teams|to the next level)`, "AI sentence opener, interchangeable with any product", nil, nil},
	{"triad-copy", "copy", "advisory", copyExt, "", "adjective triads repeated, the generated cadence", nil, nil},
	{"banner-comment", "code", "purpose", codeExt, `(//|#|/\*)\s*(={3,}|-{3,}|#{3,}|/\*{3,})`, "decorative banner comment", nil, nil},
	{"step-narration", "code", "advisory", codeExt, `(//|#)\s*(Step \d+|First,|Next,|Finally,|Then,)`, "step by step workflow narration in comments", nil, nil},
	{"empty-label-comment", "code", "advisory", codeExt, `(//|#)\s*(Main logic|Core logic|Business logic|Helper function|Entry point|Error handling)\s*$`, "empty label comment", nil, nil},
	{"vague-todo", "code", "advisory", codeExt, `(TODO|FIXME)\s*:?\s*(improve|fix|optimize|refactor|later|more)?\s*$`, "vague TODO with no task", nil, nil},
	{"console-log", "code", "quality", codeExt, `console\.(log|debug)\(|print\(.*(debug|test|here)`, "debug output left in code", nil, nil},
	{"empty-catch", "code", "hard", codeExt, `catch\s*(\(\s*\)|\(\s*[^)_\s][^)]*\))?\s*\{\s*\}|except[^:]*:\s*(pass|\.\.\.)\s*$`, "empty catch or except that swallows errors", nil, nil},
	{"any-type", "code", "quality", map[string]bool{".ts": true, ".tsx": true}, `:\s*any\b|as any\b`, "any type escape hatch", nil, nil},
	{"generic-name", "code", "advisory", codeExt, "", "generic identifiers (data, item, temp, helper, utils, manager) dominate", nil, nil},
	{"mock-in-prod", "code", "purpose", codeExt, `\b(mockData|fakeData|dummyData|sampleData|placeholderData|hardcoded)\b`, "mock or placeholder data wired as if real", nil, nil},
	{"patch-script", "code", "quality", map[string]bool{".py": true, ".js": true, ".ts": true}, `\.replace\(\s*['"][^'"]*['"]\s*,\s*['"]|str\.replace\(`, "possible file or CSS patching by string replacement, verify intent", nil, nil},
	{"duplicate-block", "code", "quality", codeExt, "", "same 6-line block repeated, copy paste instead of reuse", nil, nil},
	{"long-file", "code", "advisory", codeExt, "", "file over 600 lines, check for a template monolith", nil, nil},
	{"comment-density", "code", "advisory", codeExt, "", "comment on nearly every line, narration instead of notes", nil, nil},
	{"index-key", "code", "quality", map[string]bool{".jsx": true, ".tsx": true, ".js": true, ".ts": true, ".vue": true, ".svelte": true}, `key=\{\s*(index|i|idx)\s*\}`, "array index used as list key", nil, nil},
	{"useeffect-fetch", "code", "advisory", map[string]bool{".jsx": true, ".tsx": true, ".js": true, ".ts": true}, "", "fetch inside useEffect with no abort or cleanup", nil, nil},
	{"div-soup", "code", "advisory", uiExt, "", "div soup, layout built from divs instead of semantic elements", nil, nil},
	{"inline-style", "code", "advisory", map[string]bool{".jsx": true, ".tsx": true, ".js": true, ".ts": true, ".vue": true, ".svelte": true}, "", "inline style objects sprawl, no design system", nil, nil},
	{"gradient-blob", "ui", "purpose", uiExt, `(blur-(2xl|3xl)|filter:\s*blur\()[^>]{0,100}(rounded-full|bg-(purple|blue|pink|violet|fuchsia|indigo))|(rounded-full|bg-(purple|blue|pink|violet|fuchsia|indigo))[^>]{0,100}(blur-(2xl|3xl)|filter:\s*blur\()|filter\s*:\s*blur\((4[0-9]|[5-9][0-9]|[0-9]{3,})px\)`, "blurred gradient blob behind the hero, decoration instead of content", nil, nil},
	{"tilted-mockup", "ui", "advisory", uiExt, `perspective\s*:|rotate[XY]\s*\(|rotate-\[|skew-[xy]-|transform-style`, "perspective-tilted product mockup, nobody screenshotted real software that way", nil, nil},
	{"trusted-by", "copy", "advisory", copyExt, `trusted by|as seen (on|in)|featured in|powered by \d`, "borrowed-credibility strip, name real customers with permission or cut it", nil, nil},
	{"count-up-stats", "ui", "advisory", uiExt, `\bcount-?up\b|CountUp|data-count|data-target\s*=\s*["']?\d|counter[-_]?(animate|animation)`, "animated count-up stat, motion dressing up an unsourced number", nil, nil},
	{"placeholder-avatar", "ui", "advisory", uiExt, `ui-avatars\.com|pravatar|dicebear|robohash|i\.pravatar`, "generated placeholder avatar shipped as a real person", nil, nil},
	{"ai-comment", "code", "advisory", codeExt, `(//|#|/\*)\s*(This (function|component|method|class|hook|file)|The (function|component) (handles|renders|returns|creates|is responsible)|Helper (function|method) to|Here we|First, we|Finally,|Note: this|Ensure that|This will|This allows|This ensures|Initialize the|Set up the|Define the|Create the|Fetch the|Handle the)`, "AI narration comment explaining what the code already says, delete it or state the why", nil, nil},
	{"commented-code", "code", "advisory", codeExt, `^\s*(//|#)\s*(const|let|var|function|return|import|export|if\s*\(|for\s*\(|while\s*\(|class\s+\w+|def\s+\w+)`, "commented-out code left in the file, version control remembers it", nil, nil},
	{"emoji-comment", "code", "advisory", codeExt, `(//|#|/\*).{0,40}[🌀-🫿☀-➿]`, "emoji in a code comment, decoration where a reason belongs", nil, nil},
	{"placeholder-identity", "copy", "purpose", merge(copyExt, codeExt), `John Doe|Jane Doe|example\.(com|org)|user@example|test@test|Acme (Corp|Inc)|Company Name|your_api_key|your-api-key|YOUR_API_KEY|api_key_here`, "placeholder identity shipped as a real person or company", nil, nil},
	{"stock-icon-lib", "ui", "advisory", uiExt, `heroicons|@heroicons|material-icons|MaterialIcons|font-?awesome|@fortawesome|react-icons/(fa|md|hi|io)|feather-icons|@mui/icons-material`, "stock icon library as the visual identity, draw one family for this product", nil, nil},
	{"scaffold-title", "ui", "hard", uiExt, `<title>\s*(Vite \+ React|Create Next App|My App|React App|Vite App|Document|Untitled)\s*</title>|Web site created using create-react-app|Generated by create next app`, "scaffold default title or meta shipped unchanged, the first thing a source view shows", nil, nil},
	{"scaffold-favicon", "ui", "advisory", uiExt, `rel="icon"[^>]*href="[^"]*(vite|react|next)\.svg"|href="[^"]*(vite|react|next)\.svg"[^>]*rel="icon"`, "framework default favicon, ship the product's own mark", nil, nil},
	{"missing-og-image", "ui", "advisory", uiExt, "", "no og:image, link previews render as a blank card", nil, nil},
	{"secret-in-client", "code", "hard", codeExt, `sk_live_[A-Za-z0-9]|service_role|sk-[A-Za-z0-9]{24,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}`, "live secret key in client code, rotate it and move it server-side", nil, nil},
	{"empty-test", "code", "advisory", codeExt, `expect\(\s*true\s*\)\s*\.\s*toBe\(\s*true\s*\)|expect\(\s*1\s*\)\s*\.\s*toBe\(\s*1\s*\)|assertTrue\(\s*true\s*\)|assert\s+True\s*$`, "test that asserts nothing, coverage costume", nil, nil},
	{"numbered-name", "code", "advisory", codeExt, `\b(data|result|results|item|items|value|temp|handler|handleClick|newFunction|myFunction)\d+\b|result_final|final_result|data_final`, "numbered generic name, the name carries no intent", nil, nil},
	{"serif-accent-word", "ui", "advisory", uiExt, `italic[^"]{0,40}font-serif|font-serif[^"]{0,40}italic|Instrument Serif[^<]{0,80}italic`, "one italic serif accent word in a sans page, the current generated hero move", nil, nil},
	{"gradient-avatar", "ui", "advisory", uiExt, `(avatar|initials)[^>]{0,100}bg-gradient|bg-gradient[^>]{0,100}(avatar|initials)`, "gradient-letter testimonial avatar, invented people with generated faces", nil, nil},
	{"throat-clearing", "copy", "purpose", copyExt, `Here'?s (the thing|what|this|that|why|the problem)|The (uncomfortable )?truth is|Let me be clear|It turns out|Let that sink in|Full stop\.|Make no mistake|Can we talk about`, "throat-clearing opener announcing the point instead of making it, cut to the point", nil, nil},
	{"binary-contrast", "copy", "advisory", copyExt, `isn'?t (just )?(the problem|about|a|an|the) [^.,;]{1,40}[.,] (It'?s|But) |not (just )?[A-Za-z][^.,;]{1,40},? but (also )?(just )?(a|an|the|it'?s|its|this|that|these|those|your|our|my|his|her|their|one|some|any|no|each|every|all|both|either|neither|more|most|less|few|many|much) [A-Za-z]|not (just )?[A-Za-z][^.,;]{1,40},? but also [A-Za-z]|not only [A-Za-z][^.,;]{1,40},? but (also )?[A-Za-z]|It'?s not [^.,;]{1,40}\. It'?s `, "binary contrast formula (not X, it's Y), state Y directly", nil, nil},
	{"neon-color", "ui", "purpose", uiExt, `#(00ff41|39ff14|00ff00|7fff00|00ffff|ff00ff|ff10f0|ffff00|ff073a|ccff00|00e5ff|ffea00|76ff03|18ffff|ff4081|e040fb|7c4dff|64ffda|22d3ee|a3e635|4ade80|34d399|e879f9|f472b6|c084fc|a78bfa|facc15)\b`, "neon color, the fastest visual tell of generated UI; saturation is not identity", nil, nil},
	{"emoji-bullet", "copy", "advisory", copyExt, `(^|\n|<li[^>]*>)\s*(✅|🚀|💡|🔥|⭐|👉|📌|🎯|💪|✨|🔹|✔️|➡️)`, "emoji used as a list bullet, decoration where structure belongs", nil, nil},
	{"arrow-link", "copy", "advisory", copyExt, `>[^<]{2,40}\s*(→|➜|⟶)\s*</a>`, "arrow parked after link text, the generated link costume; the words should carry it", nil, nil},
	{"buzzword-comment", "code", "advisory", codeExt, `(//|#|/\*|""")[^\n]{0,80}\b(leverage|robust|seamless(ly)?|utilize|delve|streamline|cutting-edge|state-of-the-art)\b`, "buzzword in a comment or docstring, marketing voice where a plain reason belongs", nil, nil},
	{"print-banner", "code", "advisory", codeExt, `(print|console\.log)\(\s*["'](=|-|\*|#)["']\s*\*|(print|console\.log)\(\s*["'](={10,}|-{10,}|\*{10,})["']`, "decorative console banner, generated CLI ceremony; print the fact or nothing", nil, nil},
	{"stub-implementation", "code", "quality", codeExt, `(pass|raise NotImplementedError)\s*#\s*(TODO|implement|stub)|//\s*TODO:?\s*implement\b`, "stub shipped as finished, label it a stub in the report or implement it", nil, nil},
	{"no-hover-feedback", "ui", "quality", uiExt, "", "interactive elements styled with no hover or focus feedback anywhere, controls that do not respond read as rigid", nil, nil},
	{"no-motion", "ui", "advisory", uiExt, "", "interactive page with zero transition or animation, state changes snap and the page feels static", nil, nil},
	{"transition-all", "ui", "quality", uiExt, `transition\s*:\s*all\b|transition-all\b`, "transition: all, name the properties that actually change", nil, nil},
	{"no-zoom", "a11y", "hard", uiExt, `user-scalable\s*=\s*(no|0)\b|maximum-scale\s*=\s*1(\.0)?\b`, "viewport blocks pinch zoom, low-vision users are locked out", nil, nil},
	{"question-headline", "copy", "advisory", copyExt, `<h[12][^>]*>[^<]{8,}\?\s*</h[12]>`, "headline phrased as a question, state what the visitor gets", nil, nil},
	{"double-hyphen", "copy", "advisory", copyExt, `[A-Za-z] -- [A-Za-z]`, "double hyphen standing in for a dash, set real punctuation", nil, nil},
	{"dark-inversion", "ui", "purpose", uiExt, `invert\(\s*(1|100%)\s*\)`, "dark mode by color inversion, design the dark palette instead", nil, nil},
	{"cursor-none", "ui", "advisory", uiExt, `cursor\s*:\s*none\b|cursor-none\b`, "native cursor hidden, custom cursors fight the platform", nil, nil},
	{"infinite-animation", "ui", "advisory", uiExt, `animation\s*:[^;{}]*\binfinite\b|animation-iteration-count\s*:\s*infinite`, "animation loops forever, motion that never ends becomes noise", nil, nil},
	{"slow-transition", "ui", "advisory", uiExt, `transition\s*:[^;{}]*[\s:,]([6-9]\d{2}ms|\d{4,}ms|0\.[6-9]\d*s|[1-9]\d*(\.\d+)?s)\b|transition-duration\s*:\s*([6-9]\d{2}ms|\d{4,}ms|0\.[6-9]\d*s|[1-9]\d*(\.\d+)?s)\b`, "UI transition slower than 500ms, interface motion should feel instant", nil, nil},
	{"typewriter", "ui", "advisory", uiExt, `typewriter|type-writer|typing-effect|text-typing`, "typewriter headline effect, the headline should just be readable", nil, nil},
	{"most-popular", "copy", "advisory", copyExt, `>\s*(Most Popular|Paling Populer|Terpopuler|Best Value|Paling Laris)\s*<`, "most-popular pricing ribbon by reflex, price structure should fit the offer", nil, nil},
	{"welcome-hero", "copy", "advisory", copyExt, `<h1[^>]*>\s*Welcome to\b`, "welcome-to hero, show the product instead of greeting the visitor", nil, nil},
	{"all-in-one", "copy", "purpose", copyExt, `\ball[- ]in[- ]one\b`, "all-in-one claim, name the job and the person instead", nil, nil},
	{"bento-grid", "ui", "advisory", uiExt, `class(Name)?\s*=\s*["'][^"']*\bbento\b`, "bento mosaic as the default section layout", nil, nil},
	{"how-it-works", "copy", "advisory", copyExt, `<h[23][^>]*>\s*(how it works|cara kerja(nya)?)\s*</h[23]>`, "how-it-works section by template, name the section after the actual steps", nil, nil},
	{"generic-illustration", "ui", "purpose", uiExt, `undraw|storyset|humaaans|open-peeps|blush\.design`, "stock illustration library, imagery must connect to this product", nil, nil},
	{"imagine-opener", "copy", "advisory", copyExt, `\bImagine (if|a world|yourself|this)\b`, "imagine-if opener, describe the real thing instead", nil, nil},
	{"z-index-chaos", "code", "advisory", uiExt, `z-index\s*:\s*(9999|99999|999999|2147483647)\b|z-\[9999\]`, "magic z-index, stacking belongs to a named layer scale", nil, nil},
	{"aria-button-div", "a11y", "quality", uiExt, `<(div|span)[^>]*role\s*=\s*["']button["']`, "ARIA role pasted on a div instead of a real button element", nil, nil},
	{"input-zoom-text", "ui", "quality", uiExt, `input[^{]*\{[^}]*font-size\s*:\s*1[0-5]px|<input[^>]*class(Name)?\s*=\s*["'][^"']*\btext-(xs|sm)\b`, "input text under 16px, mobile browsers auto-zoom on focus", nil, nil},
	{"confetti", "ui", "advisory", uiExt, `confetti`, "confetti burst, celebration effects cheapen real completion", nil, nil},
	{"important-sprawl", "code", "quality", uiExt, "", "many !important declarations, the cascade is being fought instead of fixed", nil, nil},
	{"input-no-label", "a11y", "hard", uiExt, "", "form control with no label, placeholder text is not a label", nil, nil},
	{"otp-boxes", "ui", "advisory", uiExt, "", "one-character OTP boxes, they break paste and password managers", nil, nil},
	{"no-reduced-motion", "ui", "advisory", uiExt, "", "keyframes with no prefers-reduced-motion path", nil, nil},
	{"pure-black-white", "ui", "advisory", uiExt, "", "pure #000 on pure #fff, a pair nobody actually chose", nil, nil},
	{"accent-sprawl", "ui", "advisory", uiExt, "", "many accent color families in one surface, no hierarchy", nil, nil},
	{"arbitrary-values", "code", "quality", uiExt, "", "arbitrary pixel values instead of the token scale", nil, nil},
	{"gradient-hue-range", "ui", "purpose", uiExt, `(linear|radial|conic)-gradient[^;{}]*(oklch|hsl)a?\([^)]*[\s,](25\d|26\d|27\d|28\d|290)(deg)?[\s,/)]`, "gradient stops in the 250-290 degree purple-blue hue band, the generated default written in functional notation", nil, nil},
	{"scroll-listener", "ui", "purpose", uiExt, `addEventListener\s*\(\s*["']scroll["']|\bonscroll\s*=`, "scroll event listener driving animation or state, use IntersectionObserver or scroll-driven animations", nil, nil},
	{"autoplay-audio", "ui", "hard", uiExt, `<audio[^>]*\bautoplay\b|new Audio\([^)]*\)\s*\.play\(\)`, "audio that starts on its own, sound needs a user gesture", nil, nil},
	{"video-no-poster", "ui", "quality", uiExt, "", "video without a poster frame, the first paint is a black box", nil, func(line string) bool {
		for _, seg := range videoSegments(line) {
			if !posterRx.MatchString(seg) {
				return true
			}
		}
		return false
	}},
	{"autoplay-video", "ui", "hard", uiExt, "", "autoplaying video with sound, mute it or wait for a gesture", nil, func(line string) bool {
		for _, seg := range videoSegments(line) {
			if autoplayRx.MatchString(seg) && !mutedRx.MatchString(seg) {
				return true
			}
		}
		return false
	}},
	{"repeating-stripes", "ui", "advisory", uiExt, `repeating-(linear|radial|conic)-gradient`, "repeating gradient stripes as decoration, pattern without a product reason", nil, nil},
	{"radial-halo", "ui", "advisory", uiExt, `radial-gradient\(\s*(circle|ellipse)[^;{}]*\btransparent\b`, "radial halo fading to transparent behind the hero, a spotlight with nothing on stage", nil, nil},
	{"oversized-h1", "ui", "advisory", uiExt, `h1\s*\{[^}]*font-size\s*:\s*([8-9]\d|\d{3,})px|h1\s*\{[^}]*font-size\s*:\s*clamp\([^)]*([8-9]\d|\d{3,})px`, "headline over 80px, size doing the work hierarchy should do", nil, nil},
	{"wide-tracking-body", "ui", "quality", uiExt, `(^|[\s,}])(body|p)\s*\{[^}]*letter-spacing\s*:\s*0\.[0-9]+(em|rem)`, "letter spacing on body text, tracking belongs to labels, not paragraphs", nil, nil},
	{"all-caps-body", "ui", "quality", uiExt, `(^|[\s,}])(body|p)\s*\{[^}]*text-transform\s*:\s*uppercase`, "body text set in all caps, caps are for short labels only", nil, nil},
	{"line-length", "ui", "advisory", uiExt, `max-width\s*:\s*(8\d|9\d|\d{3,})ch`, "measure over 80ch, lines too long to track back to the next start", nil, nil},
	{"blinking-cursor", "ui", "advisory", uiExt, `animation\s*:[^;{}]*\bblink\b|@keyframes\s+blink\b|class(Name)?\s*=\s*["'][^"']*\bblink\b|animate-blink`, "blinking block cursor, terminal costume on a page that is not a terminal", nil, nil},
	{"image-hover-transform", "ui", "advisory", uiExt, `img[^{]*:hover\s*\{[^}]*transform|<img[^>]*hover:scale-`, "image scales or moves on hover, motion applied to content instead of controls", nil, nil},
	{"layout-transition", "ui", "quality", uiExt, `transition\s*:[^;{}]*\b(width|height|top|left|right|bottom|margin|padding|font-size|line-height)\b|transition-property\s*:[^;{}]*\b(width|height|top|left|right|bottom|margin|padding)\b`, "transition animates a layout property, animate transform and opacity instead", nil, nil},
	{"float-layout", "ui", "advisory", uiExt, `\{[^}]*float\s*:\s*(left|right)[^}]*width\s*:\s*\d+%|\{[^}]*width\s*:\s*\d+%[^}]*float\s*:\s*(left|right)`, "float used as a layout column, floats are for wrapping text around media", nil, nil},
	{"webgl-no-reduced-motion", "ui", "advisory", uiExt, "", "WebGL render loop with no prefers-reduced-motion path", nil, nil},
	{"fake-form-thanks", "ui", "purpose", uiExt, "", "form says thanks without sending anything, a success state with no network behind it", nil, nil},
	{"serif-terracotta", "ui", "advisory", uiExt, "", "serif display + terracotta accent + cream ground, the converged generated cluster", nil, nil},
	{"saas-2026-cluster", "ui", "purpose", uiExt, "", "2026 AI-startup SaaS cluster: cream ground + terracotta accent + serif display with 2+ stock signals", nil, nil},
	{"no-focus-visible", "ui", "quality", uiExt, "", "hover states styled but no focus style anywhere, keyboard users get no indicator", nil, nil},
	{"no-disabled-state", "ui", "advisory", uiExt, "", "disabled controls in markup with no disabled styling, the state exists but is undesigned", nil, nil},
	{"monotonous-spacing", "ui", "advisory", uiExt, "", "every section padded identically, rhythm replaced by repetition", nil, nil},
	{"pointer-no-raf", "ui", "advisory", uiExt, "", "pointermove writes styles without requestAnimationFrame, layout thrash on every mousemove", nil, nil},
	// Second-wave tells (v2.0.0, references/clean-modern.md): dose bars.
	{"eyebrow-density", "ui", "advisory", uiExt, "", "eyebrow label over every heading, structure replaced by a stamp", nil, nil},
	{"radius-monotony", "ui", "advisory", uiExt, "", "one border-radius value on every element, radius carries no role", nil, nil},
	{"centered-everything", "ui", "advisory", uiExt, "", "everything centered, the page never commits to an edge", nil, nil},
	{"middle-dot-meta", "copy", "advisory", copyExt, "", "middle-dot meta lines repeated, separators doing the hierarchy work", nil, nil},
}

func videoSegments(line string) []string {
	needle := "<video"
	var segs []string
	for i := 0; i+len(needle) <= len(line); i++ {
		if !strings.EqualFold(line[i:i+len(needle)], needle) {
			continue
		}
		rest := line[i:]
		seg := rest
		if end := strings.Index(rest, ">"); end >= 0 {
			seg = rest[:end]
		}
		segs = append(segs, seg)
		adv := len(seg)
		if adv <= 0 {
			adv = 1
		}
		i += adv - 1
	}
	return segs
}


var genericWords = map[string]bool{"data": true, "item": true, "temp": true, "tmp": true, "helper": true, "utils": true, "manager": true, "handler": true, "result": true, "value": true, "obj": true}

func countWords(text string) (generic, words int) {
	start := -1
	flush := func(end int) {
		if start < 0 {
			return
		}
		words++
		if genericWords[text[start:end]] {
			generic++
		}
		start = -1
	}
	for i := 0; i < len(text); i++ {
		c := text[i]
		isStart := c == '_' || (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z')
		isPart := isStart || (c >= '0' && c <= '9')
		if start < 0 {
			if isStart {
				start = i
			}
		} else if !isPart {
			flush(i)
		}
	}
	flush(len(text))
	return generic, words
}

func merge(a, b map[string]bool) map[string]bool {
	out := map[string]bool{}
	for k := range a {
		out[k] = true
	}
	for k := range b {
		out[k] = true
	}
	return out
}

func init() {
	for _, r := range rules {
		if r.Pattern != "" {
			r.re = rx(r.Pattern)
		}
	}
}
var prefilterByID = map[string][]string{
	"ai-gradient":        {"gradient"},
	"gradient-text":      {"background-clip", "bg-clip"},
	"glow-shadow":        {"box-shadow", "shadow-["},
	"side-tab":           {"border-"},
	"numbered-sections":  {"0"},
	"hero-metric":        {"+", "%"},
	"sparkle-icon":       {"sparkles", "wand", "magic", "bot", "cpu", "zap", "star", "diamond", "rocket", "orb"},
	"emoji-icon":         {"\x00nonascii"},
	"bounce-easing":      {"cubic-bezier", "bounce", "elastic"},
	"marquee":            {"marquee"},
	"pulsing-dot":        {"animate-ping", "pulsing"},
	"mono-costume":       {"font-mono"},
	"overused-font":      {"font-family"},
	"tiny-text":          {"font-size", "text-["},
	"wide-tracking-caps": {"letter-spacing", "tracking-["},
	"grid-background":    {"background-image", "bg-grid", "dot-grid"},
	"dead-control":       {"href", "onclick"},
	"clickable-div":      {"onclick"},
	"outline-none":       {"outline"},
	"gray-on-color":      {"text-"},
	"em-dash":            {"—"},
	"buzzword":           {"ai", "next", "revolutionary", "seamless", "cutting", "game", "supercharge", "unlock", "elevate", "empower", "effortless", "ultimate", "powerful", "intelligent", "delve", "leverage", "robust", "streamline"},
	"stock-phrase":      {"in today", "unlock the potential", "harness the power", "the future of", "join thousands", "join millions", "join hundreds", "trusted by", "ready to", "ever-evolving", "one-stop shop", "to the next level", "not just", "not only", "let's dive in", "lets dive in", "to note", "noting", "just a few clicks", "got you covered", "the possibilities are endless", "at your fingertips", "made simple", "made easy"},
	"copy-residue":      {"certainly!", "i hope this helps", "as an ai", "[insert", "[need", "{{", "great question!"},
	"generic-cta":        {"get started", "learn more", "try now", "explore", "discover", "click here", "submit"},
	"why-us-heading":     {"kenapa", "why choose", "why us"},
	"fake-strikethrough": {"<s>", "<del>", "harga-coret", "was-price", "old-price"},
	"generic-section-heading": {"our features", "what our", "frequently asked", "fitur kami", "pertanyaan yang sering", "layanan kami"},
	"lorem":              {"lorem", "dolor"},
	"aphoristic-cadence": {"not just", "more than just", "not about", "this is where", "welcome to the future"},
	"banner-comment":     {"===", "---", "###", "/***"},
	"step-narration":     {"step ", "first,", "next,", "finally,", "then,"},
	"empty-label-comment": {"logic", "helper function", "entry point", "error handling"},
	"vague-todo":         {"todo", "fixme"},
	"console-log":        {"console.", "print("},
	"empty-catch":        {"catch", "except"},
	"any-type":           {"any"},
	"mock-in-prod":       {"mockdata", "fakedata", "dummydata", "sampledata", "placeholderdata", "hardcoded"},
	"patch-script":       {".replace("},
	"gradient-blob":      {"blur"},
	"tilted-mockup":      {"perspective", "rotate", "skew", "transform-style"},
	"trusted-by":         {"trusted by", "as seen", "featured in", "powered by"},
	"count-up-stats":     {"count", "counter", "data-target"},
	"placeholder-avatar": {"avatar", "pravatar", "dicebear", "robohash"},
	"ai-comment":         {"this function", "this component", "this method", "this class", "this hook", "this file", "the function", "the component", "helper", "here we", "first, we", "finally,", "note: this", "ensure that", "this will", "this allows", "this ensures", "initialize the", "set up the", "define the", "create the", "fetch the", "handle the"},
	"buzzword-comment":   {"leverage", "robust", "seamless", "utilize", "delve", "streamline", "cutting-edge", "state-of-the-art"},
	"print-banner":       {"print(", "console.log("},
	"stub-implementation": {"todo", "notimplementederror", "pass"},
	"commented-code":     {"//", "#"},
	"emoji-comment":      {"//", "#", "/*"},
	"placeholder-identity": {"john doe", "jane doe", "example.", "user@example", "test@test", "acme", "company name", "your_api_key", "your-api-key", "api_key_here"},
	"stock-icon-lib":     {"heroicon", "material-icon", "materialicon", "fontawesome", "font-awesome", "fortawesome", "react-icons", "feather-icons", "mui/icons"},
	"scaffold-title":     {"<title>", "create-react-app", "create next app"},
	"scaffold-favicon":   {"vite.svg", "react.svg", "next.svg"},
	"secret-in-client":   {"sk_live_", "service_role", "sk-", "akia", "ghp_"},
	"empty-test":         {"expect(", "asserttrue", "assert true"},
	"numbered-name":      {"data", "result", "item", "value", "temp", "handler", "handleclick", "newfunction", "myfunction"},
	"serif-accent-word":  {"italic", "instrument serif"},
	"gradient-avatar":    {"avatar", "initials"},
	"throat-clearing":    {"here's", "heres", "truth is", "let me be clear", "it turns out", "sink in", "full stop", "make no mistake", "can we talk"},
	"binary-contrast":    {"isn't", "isnt", "not ", "it's not", "its not"},
	"neon-color":         {"#00ff", "#39ff", "#7fff", "#ff00", "#ff10", "#ffff00", "#ff07", "#ccff", "#00e5", "#ffea", "#76ff", "#18ff", "#ff40", "#e040", "#7c4d", "#64ff", "#22d3", "#a3e6", "#4ade", "#34d3", "#e879", "#f472", "#c084", "#a78b", "#facc"},
	"emoji-bullet":       {"✅", "🚀", "💡", "🔥", "⭐", "👉", "📌", "🎯", "💪", "✨", "🔹", "✔️", "➡️"},
	"arrow-link":         {"→", "➜", "⟶"},
	"transition-all":     {"transition"},
	"no-zoom":            {"user-scalable", "maximum-scale"},
	"question-headline":  {"<h1", "<h2"},
	"double-hyphen":      {" -- "},
	"dark-inversion":     {"invert("},
	"cursor-none":        {"cursor"},
	"infinite-animation": {"infinite"},
	"slow-transition":    {"transition"},
	"typewriter":         {"typewriter", "type-writer", "typing"},
	"most-popular":       {"most popular", "paling populer", "terpopuler", "best value", "paling laris"},
	"welcome-hero":       {"welcome to"},
	"all-in-one":         {"all-in-one", "all in one"},
	"bento-grid":         {"bento"},
	"how-it-works":       {"how it works", "cara kerja"},
	"generic-illustration": {"undraw", "storyset", "humaaans", "open-peeps", "blush"},
	"imagine-opener":     {"imagine"},
	"z-index-chaos":      {"z-index", "z-["},
	"aria-button-div":    {"role"},
	"input-zoom-text":    {"input"},
	"confetti":           {"confetti"},
	"gradient-hue-range": {"gradient"},
	"scroll-listener":    {"scroll"},
	"autoplay-audio":     {"audio"},
	"video-no-poster":    {"<video"},
	"autoplay-video":     {"<video"},
	"repeating-stripes":  {"repeating-"},
	"radial-halo":        {"radial-gradient"},
	"oversized-h1":       {"h1"},
	"wide-tracking-body": {"letter-spacing"},
	"all-caps-body":      {"text-transform"},
	"line-length":        {"max-width"},
	"blinking-cursor":    {"blink"},
	"image-hover-transform": {"img"},
	"layout-transition":  {"transition"},
	"float-layout":       {"float"},
}

func linePassesPrefilter(r *Rule, lower string) bool {
	pf := prefilterByID[r.ID]
	if len(pf) == 0 {
		return true
	}
	// The gate must stay a superset of its regex: also test a
	// whitespace-collapsed copy so multi-space spellings the regex
	// accepts are never gated out.
	collapsed := strings.Join(strings.Fields(lower), " ")
	for _, lit := range pf {
		if lit == "\x00nonascii" {
			for i := 0; i < len(lower); i++ {
				if lower[i] >= 0x80 {
					return true
				}
			}
			continue
		}
		if strings.Contains(lower, lit) || strings.Contains(collapsed, lit) {
			return true
		}
	}
	return false
}


type Finding struct {
	Rule     string `json:"rule"`
	Category string `json:"category"`
	Severity string `json:"severity"`
	Layer    string `json:"layer"`
	Line     int    `json:"line"`
	Message  string `json:"message"`
	Snippet  string `json:"snippet"`
}

type FileResult struct {
	Path     string    `json:"path"`
	Error    string    `json:"error,omitempty"`
	Findings []Finding `json:"findings"`
}

var disableRx = regexp.MustCompile(`(?:slop-disable|untemplated-disable|slopbane-disable)\s+([a-z0-9-]+)`)

var (
	blurRx    = regexp.MustCompile(`(?i)backdrop-(blur|filter)|backdrop-filter\s*:\s*blur`)
	pillRx    = regexp.MustCompile(`rounded-full|border-radius\s*:\s*(9999px|50%)`)
	cardRx    = regexp.MustCompile("class(Name)?\\s*=\\s*[\"']([^\"']*(?:card|Card)[^\"']*)[\"']")
	cardAttrRx = regexp.MustCompile(`(?i)(?:src|srcset|alt|aria-label)\s*=\s*["']([^"']*)["']`)
	cardTagRx  = regexp.MustCompile(`^</?([A-Za-z][A-Za-z0-9-]*)`)
	voidTags   = map[string]bool{"area": true, "base": true, "br": true, "col": true, "embed": true, "hr": true, "img": true, "input": true, "link": true, "meta": true, "source": true, "track": true, "wbr": true}
	fadeRx    = regexp.MustCompile(`(?i)fade[-_ ]?up|FadeUp|data-aos`)
	interactiveRx = regexp.MustCompile(`<button|<a\s|onclick|addEventListener|@click|onClick`)
	jsInteractiveRx = regexp.MustCompile(`addEventListener|onclick|@click|onClick`)
	feedbackRx = regexp.MustCompile(`:hover|:focus|hover:`)
	motionRx   = regexp.MustCompile(`(?i)transition|animation|@keyframes|prefers-reduced-motion`)
	radiusValRx = regexp.MustCompile(`(?i)border-radius\s*:\s*([^;}{]+)`)
	shadowValRx = regexp.MustCompile(`(?i)box-shadow\s*:\s*([^;}{]+)`)
	fontSizeValRx = regexp.MustCompile(`(?i)font-size\s*:\s*([^;}{]+)`)
	h2Rx       = regexp.MustCompile(`(?is)<h2[^>]*>(.*?)</h2>`)
	stripTagRx = regexp.MustCompile(`<[^>]+>`)
	genericRx = regexp.MustCompile(`\b(data|item|temp|tmp|helper|utils|manager|handler|result|value|obj)\b`)
	wordRx    = regexp.MustCompile(`\b[A-Za-z_][A-Za-z0-9_]*\b`)
	wsRx      = regexp.MustCompile(`\s+`)
	altRx     = regexp.MustCompile(`(?i)\balt\s*=`)
	imgTagFullRx = regexp.MustCompile(`(?i)<img\b[^>]*>`)
	rolePresentationRx = regexp.MustCompile(`(?i)role\s*=\s*["']presentation["']`)
	imgSizeAttrRx = regexp.MustCompile(`(?i)\b(width|height|aspect-ratio)\s*=`)
	imgSizeClassRx = regexp.MustCompile(`^(h|w|min-h|min-w|max-h|max-w|size|aspect)-`)
	imgStyleSizeRx = regexp.MustCompile(`(?i)style\s*=\s*["'][^"']*(width|height)\s*:`)
	emptyAltRx = regexp.MustCompile(`(?i)\balt\s*=\s*["']\s*["']`)
	fillAttrRx = regexp.MustCompile(`(?i)fill\s*=\s*["'][^"']*$`)
	tabindexMinusOneRx = regexp.MustCompile(`(?i)tabindex\s*=\s*["']-1["']`)
	outlineRx = regexp.MustCompile(`(?i)outline\s*:\s*(none|0)\b`)
	fontRx    = regexp.MustCompile(`(?i)font-family\s*:[^;]*(Inter|Geist|Space Grotesk)\b`)
	twColorRx = regexp.MustCompile(`\b(?:bg|text|border|ring|from|via|to|fill|stroke|divide|placeholder|outline|decoration|accent|caret|shadow)-(?:slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\d{2,3}\b`)
	tagRx     = regexp.MustCompile(`</?([a-zA-Z][a-zA-Z0-9-]*)`)
	triadRx   = regexp.MustCompile(`\b([A-Za-z][\w-]*),\s+([A-Za-z][\w-]*),\s+and\s+([A-Za-z][\w-]*)\b`)
	saasGradPurpleRx = regexp.MustCompile(`gradient[^;{}]*(#6366f1|#8b5cf6|#7c3aed)`)
	saasGradBlueRx   = regexp.MustCompile(`gradient[^;{}]*(#3b82f6|#2563eb|#06b6d4)`)
	darkMonoRx       = regexp.MustCompile(`ibm plex mono|jetbrains mono|font-mono|monospace`)
	darkHairlineRx   = regexp.MustCompile(`1px solid|border:\s*1px|border-width\s*:\s*1px`)
	darkCapsRx       = regexp.MustCompile(`text-transform\s*:\s*uppercase|letter-spacing\s*:\s*0\.0[4-9]em|letter-spacing\s*:\s*[1-9]px`)
	inlineRx  = regexp.MustCompile(`style=\{\{`)
	otpRx       = regexp.MustCompile(`(?i)<input[^>]*maxlength\s*=\s*["']1["']`)
	keyframesRx = regexp.MustCompile(`(?i)@keyframes|animation\s*:`)
	pureBlackRx = regexp.MustCompile(`(?i)#000000\b|#000\b|rgb\(\s*0\s*,\s*0\s*,\s*0\s*\)`)
	pureWhiteRx = regexp.MustCompile(`(?i)#ffffff\b|#fff\b|rgb\(\s*255\s*,\s*255\s*,\s*255\s*\)`)
	accentFamRx = regexp.MustCompile(`\b(?:text|bg|border|ring|from|via|to|fill|stroke)-(red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\d{2,3}\b`)
	arbitraryRx = regexp.MustCompile(`-\[\d+(\.\d+)?(px|rem|em|%)\]`)
	labelForRx  = regexp.MustCompile(`(?i)<label[^>]*\bfor\s*=\s*["']([^"']+)["']`)
	labelSpanRx = regexp.MustCompile(`(?is)<label\b.*?</label\s*>`)
	controlRx   = regexp.MustCompile(`(?i)<(input|select|textarea)\b[^>]*>`)
	skipTypeRx  = regexp.MustCompile(`type\s*=\s*["'](hidden|submit|button|reset|image)["']`)
	idAttrRx    = regexp.MustCompile(`(?i)\bid\s*=\s*["']([^"']+)["']`)
	posterRx    = regexp.MustCompile(`(?i)\bposter\s*=`)
	autoplayRx  = regexp.MustCompile(`(?i)\bautoplay\b`)
	mutedRx     = regexp.MustCompile(`(?i)\bmuted\b`)
	thanksRx    = regexp.MustCompile(`(?i)thank you|thanks|terima kasih|berhasil terkirim|pesan terkirim|message sent|successfully (sent|submitted)|we('ll| will) be in touch`)
	sectionPadRx = regexp.MustCompile(`(?i)\bsection[^{]*\{[^}]*?padding\s*:\s*([^;}{]+)`)
	eyebrowDensityRx = regexp.MustCompile(`(?i)class(Name)?\s*=\s*["'][^"']*\b(eyebrow|kicker|overline)\b`)
	h2TagRx = regexp.MustCompile(`(?i)<h2\b`)
	radiusDeclRx = regexp.MustCompile(`(?i)border-radius\s*:\s*([^;}{]+)`)
	roundedClassRx = regexp.MustCompile(`\brounded-(sm|md|lg|xl|2xl|3xl)\b`)
	centerSignalRx = regexp.MustCompile(`(?i)text-align\s*:\s*center|text-center\b`)
	leftSignalRx = regexp.MustCompile(`(?i)text-align\s*:\s*left|text-left\b`)
	dotMetaRx = regexp.MustCompile(`\s·\s|&middot;`)
	disabledAttrRx = regexp.MustCompile(`(?i)<(button|input|select|textarea)\b[^>]*\bdisabled\b`)
)

func cardContentSignature(text string, tagStart int) string {
	// Content signature of one card element: its visible text plus the
	// destinations of its media (src/srcset/alt/aria-label). Cards
	// rendered from one component with different content get different
	// signatures; cards that only differ in an icon name get the same
	// one. The window is the element's own subtree (opening tag to its
	// closing tag, capped at 4000 chars) so a neighbour card's content
	// cannot leak into the signature.
	rest := text[tagStart:]
	window := rest
	if m := cardTagRx.FindStringSubmatch(rest); m != nil {
		tag := strings.ToLower(m[1])
		gt := strings.Index(rest, ">")
		if gt < 0 {
			window = rest[:min(400, len(rest))]
		} else if voidTags[tag] {
			window = rest[:gt+1]
		} else {
			closeRx := regexp.MustCompile(`(?i)</` + tag + `[\s>]`)
			loc := closeRx.FindStringIndex(rest[gt:])
			if loc != nil && loc[0] <= 4000 {
				window = rest[:gt+loc[1]]
			} else {
				window = rest[:min(4000, len(rest))]
			}
		}
	} else {
		window = rest[:min(400, len(rest))]
	}
	visible := strings.ToLower(strings.Join(strings.Fields(stripTagRx.ReplaceAllString(window, " ")), " "))
	var attrs []string
	seen := map[string]bool{}
	for _, m := range cardAttrRx.FindAllStringSubmatch(window, -1) {
		a := strings.ToLower(strings.TrimSpace(m[1]))
		if a != "" && !seen[a] {
			seen[a] = true
			attrs = append(attrs, a)
		}
	}
	sort.Strings(attrs)
	return visible + " || " + strings.Join(attrs, "|")
}

func distinctCardContent(text string, positions []int) bool {
	// True when every occurrence of a repeated card class carries
	// different content (a legitimate repeated component); False when
	// at least two occurrences share one signature (copied cards).
	sigs := map[string]bool{}
	for _, p := range positions {
		tagStart := strings.LastIndex(text[:p], "<")
		if tagStart < 0 {
			tagStart = p
		}
		sigs[cardContentSignature(text, tagStart)] = true
	}
	return len(sigs) == len(positions)
}

// Copy-lint catalogs (2026-12-05, design section 4)
// slop45: the 45 slop-word forms NOT covered by buzzword. slop63 is the
// full 63-form list the brand check tests. Word order is the source order;
// brandWordHits reports the first matching form, so the order is part of
// the output and must stay identical in Python/Rust.
var slop45 = []string{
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
}
var slop63 = []string{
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
}

var entMap = map[string]string{
	"nbsp": " ", "amp": "&", "lt": "<", "gt": ">", "quot": "\"",
	"apos": "'", "copy": "©", "reg": "®", "trade": "™",
	"hellip": "…", "mdash": "—", "ndash": "–", "lsquo": "‘",
	"rsquo": "’", "ldquo": "“", "rdquo": "”", "laquo": "«",
	"raquo": "»", "times": "×", "divide": "÷", "plusmn": "±",
	"deg": "°", "micro": "µ", "middot": "·", "bull": "•",
	"dagger": "†", "Dagger": "‡", "para": "¶", "sect": "§",
	"euro": "€", "pound": "£", "yen": "¥", "cent": "¢",
	"curren": "¤", "brvbar": "¦", "uml": "¨", "shy": "",
	"zwnj": "", "zwj": "", "lrm": "", "rlm": "",
}

var entityRx = regexp.MustCompile(`&(?:#(\d+)|#x([0-9A-Fa-f]+)|(\w+));`)

func decodeEntities(s string) string {
	return entityRx.ReplaceAllStringFunc(s, func(m string) string {
		inner := m[1 : len(m)-1] // strip & and ;
		if strings.HasPrefix(inner, "#x") {
			if n, err := strconv.ParseInt(inner[2:], 16, 32); err == nil && n >= 0 && n <= 0x10FFFF {
				return string(rune(n))
			}
			return ""
		}
		if strings.HasPrefix(inner, "#") {
			if n, err := strconv.ParseInt(inner[1:], 10, 32); err == nil && n >= 0 && n <= 0x10FFFF {
				return string(rune(n))
			}
			return ""
		}
		if v, ok := entMap[inner]; ok {
			return v
		}
		return " "
	})
}

func squashStr(s string) string {
	return strings.Join(strings.Fields(s), " ")
}

var contentAttrRx = regexp.MustCompile(`(?:^|\s)content\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))`)

// firstGroup returns the first non-empty capture group, or "".
func firstGroup(m []string) string {
	if m == nil {
		return ""
	}
	for _, g := range m[1:] {
		if g != "" {
			return g
		}
	}
	return ""
}

func metaContent(tag string) string {
	return firstGroup(contentAttrRx.FindStringSubmatch(tag))
}

func attrOf(attrs, name string) string {
	rx := regexp.MustCompile(`(?:^|\s)` + regexp.QuoteMeta(name) + `\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))`)
	return firstGroup(rx.FindStringSubmatch(attrs))
}

var metaTagRx = regexp.MustCompile(`<meta\b[^>]*>`)

func metaNamed(text, name string) string {
	nameRx := regexp.MustCompile(`name\s*=\s*["']?` + regexp.QuoteMeta(name) + `["'\s>]`)
	for _, tag := range metaTagRx.FindAllString(text, -1) {
		if nameRx.MatchString(tag) {
			return strings.ToLower(strings.TrimSpace(metaContent(tag)))
		}
	}
	return ""
}

func pageKind(text string) string {
	site := metaNamed(text, "site-kind")
	if site == "software" || site == "gaming" || site == "tech" {
		return site
	}
	if metaNamed(text, "page-kind") == "place" {
		return "place"
	}
	t := metaNamed(text, "page-type")
	if t == "" {
		if m := regexp.MustCompile(`<html\b[^>]*>`).FindString(text); m != "" {
			if mm := regexp.MustCompile(`data-type\s*=\s*["']?([\w-]+)`).FindStringSubmatch(m); mm != nil {
				t = strings.ToLower(mm[1])
			}
		}
	}
	if t == "software" || t == "product" || t == "place" || t == "service" {
		return t
	}
	return ""
}

var titleRx = regexp.MustCompile(`(?is)<title>(.*?)</title>`)

func pageTitle(text string) string {
	m := titleRx.FindStringSubmatch(text)
	if m == nil {
		return ""
	}
	return squashStr(decodeEntities(stripTagRx.ReplaceAllString(m[1], " ")))
}

var siteNameRx = regexp.MustCompile(`(?i)(property|name)\s*=\s*["']?(og:site_name|application-name)["'\s>]`)
var headRx = regexp.MustCompile(`(?is)<head\b.*?</head>`)
var skipTagRx = regexp.MustCompile(`(?is)<script\b.*?</script>|<style\b.*?</style>|<svg\b.*?</svg>|<template\b.*?</template>`)
var brandOpenRx = regexp.MustCompile(`(?is)<(a|div|span|p|strong|b|h1)\b([^>]*)>`)
var brandCloseRx = regexp.MustCompile(`(?i)</(a|div|span|p|strong|b|h1)>`)
var brandClassRx = regexp.MustCompile(`(?i)(^|[_-])(logo|brand|wordmark)$`)
var titleSplitRx = regexp.MustCompile(`\s*[:|]\s*|\s+[–—·-]\s+`)

// findClose returns the (start, end) of the first </tag> at or after from,
// skipping closing tags of other names (the non-greedy (.*?)</\1> in Python).
func findClose(body, tag string, from int) (int, int, bool) {
	search := from
	for {
		loc := brandCloseRx.FindStringSubmatchIndex(body[search:])
		if loc == nil {
			return 0, 0, false
		}
		name := body[search+loc[2] : search+loc[3]]
		if strings.EqualFold(name, tag) {
			return search + loc[0], search + loc[1], true
		}
		search += loc[1]
	}
}

func brandsOf(text, title string) []string {
	var out []string
	seen := map[string]bool{}
	keep := func(s string) {
		s2 := strings.Trim(squashStr(decodeEntities(stripTagRx.ReplaceAllString(s, " "))), "\"'.,:;|·–—- ")
		n := len(strings.Fields(s2))
		if n >= 1 && n <= 5 && strings.ContainsAny(s2, "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ") && !seen[s2] {
			seen[s2] = true
			out = append(out, s2)
		}
	}
	for _, tag := range metaTagRx.FindAllString(text, -1) {
		if siteNameRx.MatchString(tag) {
			keep(metaContent(tag))
		}
	}
	body := headRx.ReplaceAllString(text, " ")
	body = skipTagRx.ReplaceAllString(body, " ")
	// Walk opening tags left to right, consuming each element up to its own
	// closing tag (RE2 has no backreference for </\1>). This mirrors
	// re.finditer: a matched element is consumed whole, so a nested logo
	// element inside a consumed element is never tested.
	pos := 0
	for {
		loc := brandOpenRx.FindStringSubmatchIndex(body[pos:])
		if loc == nil {
			break
		}
		openStart := pos + loc[0]
		openEnd := pos + loc[1]
		tag := strings.ToLower(body[pos+loc[2] : pos+loc[3]])
		attrs := body[pos+loc[4] : pos+loc[5]]
		isBrand := false
		for _, c := range strings.Fields(attrOf(attrs, "class")) {
			if brandClassRx.MatchString(c) {
				isBrand = true
				break
			}
		}
		cstart, cend, found := findClose(body, tag, openEnd)
		if found {
			if isBrand {
				keep(body[openEnd:cstart])
			}
			pos = cend
		} else {
			pos = openStart + 1
		}
	}
	t := titleSplitRx.Split(title, -1)[0]
	if t != "" && t != title {
		keep(t)
	}
	return out
}

func isWordChar(c byte) bool {
	return c == '_' || (c >= '0' && c <= '9') || (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')
}

func brandSpans(text string, brands []string) map[string][][2]int {
	spans := map[string][][2]int{}
	for _, b := range brands {
		words := strings.Fields(b)
		parts := make([]string, len(words))
		for i, w := range words {
			parts[i] = regexp.QuoteMeta(w)
		}
		phrase := strings.Join(parts, `\s+`)
		rx := regexp.MustCompile(phrase)
		var found [][2]int
		for _, m := range rx.FindAllStringIndex(text, -1) {
			beforeOK := m[0] == 0 || (!isWordChar(text[m[0]-1]) && text[m[0]-1] != '-')
			afterOK := m[1] >= len(text) || (!isWordChar(text[m[1]]) && text[m[1]] != '-')
			if beforeOK && afterOK {
				found = append(found, [2]int{m[0], m[1]})
			}
		}
		if len(found) > 0 {
			spans[b] = found
		}
	}
	return spans
}

func charsAfter(text string, byteIdx, n int) string {
	r := []rune(text[byteIdx:])
	if len(r) > n {
		r = r[:n]
	}
	return string(r)
}

func charsBefore(text string, byteIdx, n int) string {
	r := []rune(text[:byteIdx])
	if len(r) > n {
		r = r[len(r)-n:]
	}
	return string(r)
}

func slopLitRx(pat string) *regexp.Regexp { return regexp.MustCompile("(?i)" + pat) }

func slopIsLiteral(form, after, before, kind string) bool {
	// `harness` uses a string operation: its source check is a negative
	// lookahead, which RE2 cannot express. The first word after the hit
	// decides -- a determiner means slop ("harness the power"), anything
	// else is literal ("a climbing harness").
	if form == "harness" {
		stripped := strings.TrimLeft(after, " \t\n\r")
		if stripped == "" {
			return true
		}
		first := strings.Fields(stripped)[0]
		first = strings.Trim(first, ".,;:!?()[]{}\"'")
		first = strings.ToLower(first)
		switch first {
		case "the", "your", "our", "its", "their", "this", "that", "every", "all", "ai", "data", "power":
			return false
		}
		return true
	}
	if form == "leverage" {
		if slopLitRx(`\b(with|max(imum)?|margin|financial|high|low|no)\s+$`).MatchString(before) {
			return true
		}
		if slopLitRx(`^\s+(of\s+\d|up to|ratios?|limits?|\d)`).MatchString(after) {
			return true
		}
		if slopLitRx(`^[^.]{0,24}\b\d+:\d+\b`).MatchString(after) {
			return true
		}
		return false
	}
	switch form {
	case "realm", "embark":
		return kind == "gaming"
	case "beacon":
		return kind == "gaming" || kind == "tech" || kind == "software"
	}
	var afterPat string
	switch form {
	case "unlock", "unlocks":
		afterPat = `^\s+(the |your |a )?(door|doors|bike|bikes|car|phone|scooter|scooters|locker|lockers|gate|box|room)\b`
	case "elevated":
		afterPat = `^\s+(train|track|tracks|walkway|platform|terrace|deck|heart rate|heart-rate|position|ground|site|plot|bed|beds|garden|view|views|railway|line)\b`
	case "seamless":
		afterPat = `^\s+(knit|knitted|knitting|garments?|socks?|tights|leggings|bras?|tubes?|pipes?|steel|gutters?|flooring|floors?|stockings|underwear)\b`
	case "bespoke":
		afterPat = `^\s+(tailoring|tailor|tailors|suits?|shirts?|shoes|boots|jackets?|trousers|joinery|kitchens?|furniture|cabinetry|wardrobes?)\b`
	case "intricate":
		afterPat = `^\s+(lace|beadwork|embroidery|carvings?|inlays?|marquetry|filigree|knotwork|cutwork|quilting|stitch(ing|es)?|engravings?|joints?|dovetails?|smocking|plasterwork|ironwork|woodwork|tracery)\b`
	case "powerful":
		afterPat = `^\s+(and\s+)?\d[\d,.]*\s?(w|kw|hp|ps|v|nm|mah|wh|kwh|lumens?|lm|watts?|volts?|pa|bar|cc|l|litres?|liters?|kg|rpm)\b`
	case "robust":
		afterPat = `^\s+(steel|stainless|aluminium|aluminum|alloy|oak|ash|beech|timber|cast[- ]iron|iron|carbon|frames?|chassis|casing|housing|hinges?|axles?|welds?|tyres?|tires?|zips?|stitching|canvas|leather)\b`
	case "tapestry":
		afterPat = `^\s+(weaving|weavers?|workshops?|class(es)?|courses?|looms?|museum|studio|restoration|conservation|kits?|wool|yarn|frames?)\b`
	}
	if afterPat != "" && slopLitRx(afterPat).MatchString(after) {
		return true
	}
	if form == "tapestry" && slopLitRx(`\b(woven|wool|silk|hand-woven|medieval|antique)\s+$`).MatchString(before) {
		return true
	}
	return false
}

func slopWordHits(text string, lines []string, spans []textSpan) ([]brandHit, map[string]bool, int) {
	kind := pageKind(text)
	brands := brandsOf(text, pageTitle(text))
	spansBrand := brandSpans(text, brands)
	var flat [][2]int
	for _, occ := range spansBrand {
		flat = append(flat, occ...)
	}
	hits := map[int]string{}
	forms := map[string]bool{}
	occ := 0
	for _, form := range slop45 {
		words := strings.Fields(form)
		parts := make([]string, len(words))
		for i, w := range words {
			parts[i] = regexp.QuoteMeta(w)
		}
		pat := `(?i)\b` + strings.Join(parts, `\s+`) + `\b`
		rx := regexp.MustCompile(pat)
		for _, m := range rx.FindAllStringIndex(text, -1) {
			start, end := m[0], m[1]
			if len(spans) > 0 && insideSpans(spans, start) {
				continue
			}
			inside := false
			for _, s := range flat {
				if s[0] <= start && start < s[1] {
					inside = true
					break
				}
			}
			if inside {
				continue
			}
			after := charsAfter(text, end, 40)
			before := charsBefore(text, start, 50)
			if slopIsLiteral(form, after, before, kind) {
				continue
			}
			forms[normalizeForm(form)] = true
			occ++
			lineNo := strings.Count(text[:start], "\n") + 1
			if _, ok := hits[lineNo]; !ok && lineNo >= 1 && lineNo <= len(lines) {
				hits[lineNo] = lines[lineNo-1]
			}
		}
	}
	// Sorted by line, like Python's sorted(hits.items()).
	var lines_sorted []int
	for ln := range hits {
		lines_sorted = append(lines_sorted, ln)
	}
	sort.Ints(lines_sorted)
	out := make([]brandHit, 0, len(lines_sorted))
	for _, ln := range lines_sorted {
		out = append(out, brandHit{ln, hits[ln]})
	}
	return out, forms, occ
}

type brandHit struct {
	line    int
	snippet string
}

func brandWordHits(text string) []brandHit {
	brands := brandsOf(text, pageTitle(text))
	spans := brandSpans(text, brands)
	var hits []brandHit
	for _, b := range brands {
		for _, form := range slop63 {
			words := strings.Fields(form)
			parts := make([]string, len(words))
			for i, w := range words {
				parts[i] = regexp.QuoteMeta(w)
			}
			pat := `(?i)\b` + strings.Join(parts, `\s+`) + `\b`
			if regexp.MustCompile(pat).MatchString(b) {
				lineNo := 1
				if occ, ok := spans[b]; ok && len(occ) > 0 {
					lineNo = strings.Count(text[:occ[0][0]], "\n") + 1
				}
				hits = append(hits, brandHit{lineNo, fmt.Sprintf("brand %q holds listed word %q", b, form)})
				break
			}
		}
	}
	return hits
}

// ---------------------------------------------------------------------------
// Looseness calibration (2026-12-06) -- M1-M6 for large production pages.
// Bars are calibrated from measured gaps on the frozen corpus; the gate
// bars 10/25/40 are unchanged. Every helper is ported identically from
// the Python detector (same algorithm spec, same constants).
// ---------------------------------------------------------------------------

// textSpan is a (start, end) byte span in the scanned text.
type textSpan struct{ start, end int }

var excludedTags = map[string]bool{"script": true, "style": true, "svg": true, "template": true, "noscript": true, "code": true, "pre": true}
var markupExt = map[string]bool{".html": true, ".htm": true, ".jsx": true, ".tsx": true, ".vue": true, ".svelte": true, ".md": true}

var tagScanRx = regexp.MustCompile(`</?([A-Za-z][A-Za-z0-9-]*)[^>]*>`)

func selfClosing(whole string) bool {
	return strings.HasSuffix(strings.TrimRightFunc(whole, unicode.IsSpace), "/>")
}

func mergeSpans(spans []textSpan) []textSpan {
	sort.Slice(spans, func(i, j int) bool { return spans[i].start < spans[j].start })
	var merged []textSpan
	for _, s := range spans {
		if len(merged) > 0 && s.start <= merged[len(merged)-1].end {
			if s.end > merged[len(merged)-1].end {
				merged[len(merged)-1].end = s.end
			}
		} else {
			merged = append(merged, s)
		}
	}
	return merged
}

func excludedSpans(text string, tags map[string]bool) []textSpan {
	// (start, end) spans whose content is not visible copy: script, style,
	// svg, template, noscript, code, pre. Stack scanner; unclosed tags run
	// to EOF; overlapping spans are merged. A match counts as visible iff
	// its START lies outside all spans (M2). Pass tags={"svg"} for the
	// svg-only spans pure-black-white needs (M1): a <style> block defining
	// the page's own colors IS content-surface context, only svg logo
	// fills are not. A nil tags map means the full excluded set.
	if tags == nil {
		tags = excludedTags
	}
	var spans []textSpan
	type open struct {
		start int
		tag   string
	}
	var stack []open
	for _, m := range tagScanRx.FindAllStringSubmatchIndex(text, -1) {
		tag := strings.ToLower(text[m[2]:m[3]])
		whole := text[m[0]:m[1]]
		if strings.HasPrefix(whole, "</") {
			for j := len(stack) - 1; j >= 0; j-- {
				if stack[j].tag == tag {
					spans = append(spans, textSpan{stack[j].start, m[1]})
					stack = stack[:j]
					break
				}
			}
		} else if tags[tag] && !selfClosing(whole) {
			stack = append(stack, open{m[0], tag})
		}
	}
	for _, st := range stack {
		spans = append(spans, textSpan{st.start, len(text)})
	}
	return mergeSpans(spans)
}

var ariaHiddenRx = regexp.MustCompile(`(?i)aria-hidden\s*=\s*["']true["']`)

func hiddenSpans(text string) []textSpan {
	var spans []textSpan
	type open struct {
		start int
		tag   string
		hid   bool
	}
	var stack []open
	for _, m := range tagScanRx.FindAllStringSubmatchIndex(text, -1) {
		tag := strings.ToLower(text[m[2]:m[3]])
		whole := text[m[0]:m[1]]
		if strings.HasPrefix(whole, "</") {
			for j := len(stack) - 1; j >= 0; j-- {
				if stack[j].tag == tag {
					if stack[j].hid {
						spans = append(spans, textSpan{stack[j].start, m[1]})
					}
					stack = stack[:j]
					break
				}
			}
		} else if !voidTags[tag] && !selfClosing(whole) {
			stack = append(stack, open{m[0], tag, ariaHiddenRx.MatchString(whole)})
		}
	}
	for _, st := range stack {
		if st.hid {
			spans = append(spans, textSpan{st.start, len(text)})
		}
	}
	return mergeSpans(spans)
}

func insideSpans(spans []textSpan, pos int) bool {
	i := sort.Search(len(spans), func(i int) bool { return spans[i].start > pos }) - 1
	return i >= 0 && spans[i].start <= pos && pos < spans[i].end
}

var entityStripRx = regexp.MustCompile(`&(?:#\d+|#x[0-9A-Fa-f]+|\w+);`)

func visibleWords(text string, spans []textSpan) int {
	var b strings.Builder
	prev := 0
	for _, s := range spans {
		b.WriteString(text[prev:s.start])
		prev = s.end
	}
	b.WriteString(text[prev:])
	vis := stripTagRx.ReplaceAllString(b.String(), " ")
	vis = entityStripRx.ReplaceAllString(vis, " ")
	n := 0
	for _, w := range strings.Fields(vis) {
		if strings.ContainsAny(w, "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ") {
			n++
		}
	}
	return n
}

var openTagRx = regexp.MustCompile(`<[A-Za-z][A-Za-z0-9-]*`)

func tagCount(text string) int {
	return len(openTagRx.FindAllString(text, -1))
}

func countOutside(rx *regexp.Regexp, text string, spans []textSpan) int {
	n := 0
	for _, m := range rx.FindAllStringIndex(text, -1) {
		if !insideSpans(spans, m[0]) {
			n++
		}
	}
	return n
}

func setOutside(rx *regexp.Regexp, text string, spans []textSpan) map[string]bool {
	out := map[string]bool{}
	for _, m := range rx.FindAllStringSubmatchIndex(text, -1) {
		if !insideSpans(spans, m[0]) {
			out[text[m[2]:m[3]]] = true
		}
	}
	return out
}

type elementSpan struct {
	start, end int
	tag        string
	whole      string
}

func elementSpans(text string) []elementSpan {
	var elems []elementSpan
	type open struct {
		start int
		tag   string
		whole string
	}
	var stack []open
	for _, m := range tagScanRx.FindAllStringSubmatchIndex(text, -1) {
		tag := strings.ToLower(text[m[2]:m[3]])
		whole := text[m[0]:m[1]]
		if strings.HasPrefix(whole, "</") {
			for j := len(stack) - 1; j >= 0; j-- {
				if stack[j].tag == tag {
					elems = append(elems, elementSpan{stack[j].start, m[1], tag, stack[j].whole})
					stack = stack[:j]
					break
				}
			}
		} else if !voidTags[tag] && !selfClosing(whole) {
			stack = append(stack, open{m[0], tag, whole})
		}
	}
	for _, st := range stack {
		elems = append(elems, elementSpan{st.start, len(text), st.tag, st.whole})
	}
	return elems
}

var centerSigRx = regexp.MustCompile(`(?i)text-center|justify-center|mx-auto|text-align\s*:\s*center`)
var h1OpenRx = regexp.MustCompile(`(?i)<h1\b[^>]*>`)

const centeredHeroDepth = 2

func h1CenteringDistances(text string) [][2]int {
	elems := elementSpans(text)
	var out [][2]int
	for _, m := range h1OpenRx.FindAllStringIndex(text, -1) {
		h1Start := m[0]
		if centerSigRx.MatchString(text[m[0]:m[1]]) {
			out = append(out, [2]int{h1Start, 0})
			continue
		}
		var ancs []elementSpan
		for _, e := range elems {
			if e.start < h1Start && h1Start < e.end {
				ancs = append(ancs, e)
			}
		}
		sort.Slice(ancs, func(i, j int) bool { return ancs[i].start > ancs[j].start })
		dist := -1
		for k, e := range ancs {
			if centerSigRx.MatchString(e.whole) {
				dist = k + 1
				break
			}
		}
		out = append(out, [2]int{h1Start, dist})
	}
	return out
}

var cardTokenRx = regexp.MustCompile(`(?i)(^|\s)([\w-]*-)?card(--[\w-]+)?(\s|$)`)
var cardClassRx = regexp.MustCompile(`(?i)class\s*=\s*["']([^"']*)["']`)
var cardTagOpenRx = regexp.MustCompile(`<([A-Za-z][A-Za-z0-9-]*)[^>]*>`)

type cardElem struct {
	start, end, line int
}

func cardComponentElements(text string) []cardElem {
	var out []cardElem
	for _, m := range cardTagOpenRx.FindAllStringSubmatchIndex(text, -1) {
		cm := cardClassRx.FindStringSubmatch(text[m[0]:m[1]])
		if cm == nil {
			continue
		}
		if cardTokenRx.MatchString(" " + cm[1] + " ") {
			out = append(out, cardElem{m[0], m[1], strings.Count(text[:m[0]], "\n") + 1})
		}
	}
	return out
}

func nestedCardPairs(text string) int {
	elems := cardComponentElements(text)
	pairs := 0
	for i := 0; i+1 < len(elems); i++ {
		a, b := elems[i], elems[i+1]
		if a.line == b.line && strings.TrimSpace(text[a.end:b.start]) == "" {
			pairs++
		}
	}
	return pairs
}

func sortedHits(hits map[int]string) []brandHit {
	var lns []int
	for ln := range hits {
		lns = append(lns, ln)
	}
	sort.Ints(lns)
	out := make([]brandHit, 0, len(lns))
	for _, ln := range lns {
		out = append(out, brandHit{ln, hits[ln]})
	}
	return out
}

var instructionalVerbs = map[string]bool{"start": true, "enter": true, "add": true, "type": true, "provide": true, "create": true, "set": true, "choose": true, "select": true, "input": true, "write": true, "use": true}
var alphaWordRx = regexp.MustCompile(`[A-Za-z]+`)
var yourCompanyRx = regexp.MustCompile(`(?i)\bYour Company\b`)

func yourCompanyHits(text string, lines []string, spans []textSpan) []brandHit {
	hits := map[int]string{}
	for _, m := range yourCompanyRx.FindAllStringIndex(text, -1) {
		if len(spans) > 0 && insideSpans(spans, m[0]) {
			continue
		}
		bw := alphaWordRx.FindAllString(charsBefore(text, m[0], 30), -1)
		if len(bw) > 0 && instructionalVerbs[strings.ToLower(bw[len(bw)-1])] {
			continue
		}
		aw := alphaWordRx.FindAllString(charsAfter(text, m[1], 30), -1)
		if len(aw) > 0 && strings.ToLower(aw[0]) == "website" {
			continue
		}
		lineNo := strings.Count(text[:m[0]], "\n") + 1
		if _, ok := hits[lineNo]; !ok && lineNo >= 1 && lineNo <= len(lines) {
			hits[lineNo] = lines[lineNo-1]
		}
	}
	return sortedHits(hits)
}

var backedByRx = regexp.MustCompile(`(?i)\bbacked by\s+`)
var backedByWordRx = regexp.MustCompile(`^([A-Za-z0-9][\w.,]*)`)

func backedByHits(text string, lines []string, spans []textSpan) []brandHit {
	hits := map[int]string{}
	for _, m := range backedByRx.FindAllStringIndex(text, -1) {
		if len(spans) > 0 && insideSpans(spans, m[0]) {
			continue
		}
		wm := backedByWordRx.FindStringSubmatch(charsAfter(text, m[1], 40))
		if wm == nil {
			continue
		}
		r := []rune(wm[1])
		if len(r) == 0 {
			continue
		}
		if unicode.IsUpper(r[0]) || unicode.IsDigit(r[0]) {
			lineNo := strings.Count(text[:m[0]], "\n") + 1
			if _, ok := hits[lineNo]; !ok && lineNo >= 1 && lineNo <= len(lines) {
				hits[lineNo] = lines[lineNo-1]
			}
		}
	}
	return sortedHits(hits)
}

var fakeProofRx = regexp.MustCompile(`(?i)\b(SOC 2|ISO 27001|HIPAA|GDPR compliant|enterprise-grade|bank-level|300% faster|10x faster)\b`)
var attributionRx = regexp.MustCompile(`[A-Z][a-z]+ [A-Z][a-z]+,\s*[A-Z]`)

func quoteSpans(text string) []textSpan {
	var spans []textSpan
	for _, tag := range []string{"q", "blockquote"} {
		rx := regexp.MustCompile(`(?i)</?` + tag + `\b[^>]*>`)
		var stack []int
		for _, m := range rx.FindAllStringIndex(text, -1) {
			if strings.HasPrefix(text[m[0]:m[1]], "</") {
				if len(stack) > 0 {
					st := stack[len(stack)-1]
					stack = stack[:len(stack)-1]
					spans = append(spans, textSpan{st, m[1]})
				}
			} else {
				stack = append(stack, m[0])
			}
		}
		for _, st := range stack {
			spans = append(spans, textSpan{st, len(text)})
		}
	}
	return mergeSpans(spans)
}

func fakeProofHits(text string, lines []string, spans []textSpan) []brandHit {
	quotes := quoteSpans(text)
	hits := map[int]string{}
	for _, m := range fakeProofRx.FindAllStringIndex(text, -1) {
		if len(spans) > 0 && insideSpans(spans, m[0]) {
			continue
		}
		skip := false
		for _, q := range quotes {
			if q.start <= m[0] && m[0] < q.end {
				end := q.end + 1500
				if end > len(text) {
					end = len(text)
				}
				tail := stripTagRx.ReplaceAllString(text[q.start:end], " ")
				if attributionRx.MatchString(tail) {
					skip = true
				}
				break
			}
		}
		if skip {
			continue
		}
		lineNo := strings.Count(text[:m[0]], "\n") + 1
		if _, ok := hits[lineNo]; !ok && lineNo >= 1 && lineNo <= len(lines) {
			hits[lineNo] = lines[lineNo-1]
		}
	}
	return sortedHits(hits)
}

var eyebrowOpenRx = regexp.MustCompile(`(?i)<([A-Za-z][A-Za-z0-9-]*)[^>]*class\s*=\s*["'][^"']*(eyebrow|kicker)[^"']*["'][^>]*>`)
var statWordRx = regexp.MustCompile(`(?i)\b(gdp|revenue|growth|percent|percentage|users|customers|transactions|volume|businesses|countries|payments|uptime|downloads)\b`)
var eyebrowContentRx = regexp.MustCompile(`\d|%|\$`)
var eyebrowClassRx = regexp.MustCompile(`(?i)class\s*=\s*["'][^"']*(value|metric|number|stat)`)
var eyebrowLegacyRx = regexp.MustCompile(`(?i)rounded-full[^>]{0,120}uppercase[^>]{0,200}<h1`)

type eyebrowHit struct {
	line    int
	snippet string
	content bool
}

func eyebrowHits(text string, lines []string, spans []textSpan) []eyebrowHit {
	hits := map[int]eyebrowHit{}
	pos := 0
	for {
		loc := eyebrowOpenRx.FindStringSubmatchIndex(text[pos:])
		if loc == nil {
			break
		}
		openStart := pos + loc[0]
		openEnd := pos + loc[1]
		tag := strings.ToLower(text[pos+loc[2] : pos+loc[3]])
		closeRx := regexp.MustCompile(`(?i)</` + tag + `\b[^>]*>`)
		cloc := closeRx.FindStringIndex(text[openEnd:])
		if cloc == nil {
			pos = openEnd
			continue
		}
		closeEnd := openEnd + cloc[1]
		inner := text[openEnd : openEnd+cloc[0]]
		if len(spans) == 0 || !insideSpans(spans, openStart) {
			innerText := squashStr(decodeEntities(stripTagRx.ReplaceAllString(inner, " ")))
			content := eyebrowContentRx.MatchString(innerText)
			if !content && statWordRx.MatchString(innerText) {
				content = true
			}
			if !content && eyebrowClassRx.MatchString(inner) {
				content = true
			}
			lineNo := strings.Count(text[:openStart], "\n") + 1
			if _, ok := hits[lineNo]; !ok && lineNo >= 1 && lineNo <= len(lines) {
				hits[lineNo] = eyebrowHit{lineNo, lines[lineNo-1], content}
			}
		}
		pos = closeEnd
	}
	for _, m := range eyebrowLegacyRx.FindAllStringIndex(text, -1) {
		if len(spans) > 0 && insideSpans(spans, m[0]) {
			continue
		}
		lineNo := strings.Count(text[:m[0]], "\n") + 1
		if _, ok := hits[lineNo]; !ok && lineNo >= 1 && lineNo <= len(lines) {
			hits[lineNo] = eyebrowHit{lineNo, lines[lineNo-1], false}
		}
	}
	var lns []int
	for ln := range hits {
		lns = append(lns, ln)
	}
	sort.Ints(lns)
	out := make([]eyebrowHit, 0, len(lns))
	for _, ln := range lns {
		out = append(out, hits[ln])
	}
	return out
}

var fontFamilyRx = regexp.MustCompile(`(?i)font-family\s*:\s*([^;}{]+)`)
var fontFaceRx = regexp.MustCompile(`(?is)@font-face\s*\{[^}]*\}`)
var fontLinkRx = regexp.MustCompile(`(?i)<link\b[^>]*>`)

func fontContexts(text string) []string {
	var ctx []string
	for _, m := range fontFamilyRx.FindAllStringSubmatch(text, -1) {
		ctx = append(ctx, m[1])
	}
	for _, m := range fontFaceRx.FindAllString(text, -1) {
		ctx = append(ctx, m)
	}
	for _, m := range fontLinkRx.FindAllString(text, -1) {
		if strings.Contains(strings.ToLower(m), "font") {
			ctx = append(ctx, strings.ReplaceAll(strings.ReplaceAll(m, "+", " "), "%20", " "))
		}
	}
	return ctx
}

var stockFontPairs = [][2]string{
	{"ibm plex sans", "ibm plex mono"},
	{"archivo", "ibm plex mono"}, {"space grotesk", "inter"},
	{"poppins", "inter"}, {"plus jakarta sans", "inter"},
	{"playfair display", "inter"}, {"montserrat", "open sans"},
	{"sora", "inter"}, {"manrope", "inter"},
}

func fontPairHits(text string) [][2]string {
	ctx := strings.ToLower(strings.Join(fontContexts(text), " "))
	var out [][2]string
	for _, pr := range stockFontPairs {
		faRx := regexp.MustCompile(`\b` + regexp.QuoteMeta(pr[0]) + `\b`)
		fbRx := regexp.MustCompile(`\b` + regexp.QuoteMeta(pr[1]) + `\b`)
		if faRx.MatchString(ctx) && fbRx.MatchString(ctx) {
			out = append(out, pr)
		}
	}
	return out
}

var demoSigRx = regexp.MustCompile(`(?i)clip\s*:|compare|comparison|before-after|slider`)
var imgWordRx = regexp.MustCompile(`(?i)<img\b`)

func imgInDemoContext(text string, imgStart int) bool {
	lt := strings.LastIndex(text[:min(imgStart+4, len(text))], "<img")
	gt := strings.Index(text[imgStart:], ">")
	own := ""
	if lt != -1 && gt != -1 {
		own = text[lt : imgStart+gt+1]
	}
	if demoSigRx.MatchString(own) {
		return true
	}
	elems := elementSpans(text)
	var ancs []elementSpan
	for _, e := range elems {
		if e.start < imgStart && imgStart < e.end {
			ancs = append(ancs, e)
		}
	}
	sort.Slice(ancs, func(i, j int) bool { return ancs[i].start > ancs[j].start })
	for i, e := range ancs {
		if i >= 3 {
			break
		}
		if demoSigRx.MatchString(e.whole) {
			return true
		}
		sub := text[e.start:e.end]
		if len(imgWordRx.FindAllString(sub, -1)) >= 2 && demoSigRx.MatchString(sub) {
			return true
		}
	}
	return false
}

var lucideNames = []string{"Sparkles", "Zap", "Shield", "Rocket", "Star", "Check", "ArrowRight", "Play", "Heart", "Globe", "Lock", "Users", "BarChart3", "BarChart", "Settings", "Search", "Menu", "ChevronRight", "Clock", "Award", "Target", "TrendingUp", "Layers", "Database", "Cloud", "Bell", "Calendar", "Mail", "Phone", "MapPin", "CreditCard", "ShoppingCart", "Truck", "RefreshCw", "Headphones", "ThumbsUp", "BadgeCheck", "Wand2", "Bot", "Cpu"}
var svgTagRx = regexp.MustCompile(`(?i)<svg\b[^>]*>`)

func lucideHits(text string, spans []textSpan) []string {
	var svgTags []string
	for _, m := range svgTagRx.FindAllString(text, -1) {
		if strings.Contains(strings.ToLower(m), "lucide") {
			svgTags = append(svgTags, m)
		}
	}
	found := map[string]bool{}
	for _, name := range lucideNames {
		ctxRx := regexp.MustCompile(`<` + name + `\b|` + name + `Icon\b|import[^\n;]*\b` + name + `\b|data-icon\s*=\s*["'][^"']*` + name)
		hit := false
		for _, m := range ctxRx.FindAllStringIndex(text, -1) {
			if !insideSpans(spans, m[0]) {
				found[name] = true
				hit = true
				break
			}
		}
		if hit {
			continue
		}
		for _, svg := range svgTags {
			if strings.Contains(strings.ToLower(svg), strings.ToLower(name)) {
				found[name] = true
				break
			}
		}
	}
	var names []string
	for n := range found {
		names = append(names, n)
	}
	sort.Strings(names)
	return names
}

func normalizeForm(s string) string {
	s = strings.ToLower(s)
	s = strings.ReplaceAll(s, "-", " ")
	s = strings.Join(strings.Fields(s), " ")
	return strings.Trim(s, " \t.,;:!?()[]{}\"'<>")
}

type doseBar struct {
	forms      int
	density    float64
	hasDensity bool
}

var doseBars = map[string]doseBar{
	"buzzword":     {5, 10.0, true},
	"slop-word":    {2, 3.0, true},
	"generic-cta":  {2, 0, false},
	"stock-phrase": {2, 3.0, true},
}

// Line-loop dose rules: slop-word is resolved separately in the COPY_EXT
// block, so it is not collected here.
var lineDoseRules = map[string]bool{"buzzword": true, "generic-cta": true, "stock-phrase": true}
var doseRuleOrder = []string{"buzzword", "generic-cta", "stock-phrase"}

var densityBars = map[string]float64{
	"tailwind-defaults": 40.0,
	"pill-everything":   3.0,
	"arbitrary-values":  5.0,
	"glass-overuse":     1.0,
	"accent-sprawl":     2.0,
}

var copySpanRules = map[string]bool{
	"em-dash": true, "binary-contrast": true, "aphoristic-cadence": true,
	"ai-opener": true, "copy-residue": true, "placeholder-identity": true,
	"trusted-by": true,
}

func doseSeverity(ruleID string, forms map[string]bool, occurrences, words int) string {
	bar := doseBars[ruleID]
	if len(forms) >= bar.forms {
		return "purpose"
	}
	if bar.hasDensity && words > 0 {
		if float64(occurrences)/float64(words)*1000 >= bar.density {
			return "purpose"
		}
	}
	return "advisory"
}

var triadAdjectives = map[string]bool{
	"powerful": true, "intuitive": true, "scalable": true, "seamless": true, "effortless": true, "fast": true,
	"simple": true, "smart": true, "modern": true, "secure": true, "reliable": true, "flexible": true,
	"robust": true, "elegant": true, "beautiful": true, "intelligent": true, "dynamic": true, "agile": true,
	"bold": true, "clean": true, "crisp": true, "sharp": true, "smooth": true, "sleek": true, "swift": true,
	"rapid": true, "instant": true, "endless": true, "boundless": true, "limitless": true, "infinite": true,
	"universal": true, "global": true, "complete": true, "comprehensive": true, "unified": true,
	"integrated": true, "connected": true, "automated": true, "frictionless": true,
	"delightful": true, "magical": true, "brilliant": true, "stunning": true, "gorgeous": true,
	"vibrant": true, "vivid": true, "rich": true, "deep": true, "light": true, "airy": true, "minimal": true,
	"premium": true, "luxury": true, "exclusive": true, "elite": true, "superior": true, "ultimate": true,
	"perfect": true, "ideal": true, "optimal": true, "best": true, "top": true, "leading": true, "first": true,
	"new": true, "next": true, "future": true, "advanced": true, "cutting-edge": true, "state-of-the-art": true,
	"revolutionary": true, "innovative": true, "groundbreaking": true, "transformative": true,
	"disruptive": true, "next-gen": true, "next-generation": true, "ai-powered": true,
	"adaptive": true, "responsive": true, "natural": true, "human": true, "friendly": true,
	"warm": true, "inviting": true, "welcoming": true, "open": true, "transparent": true, "honest": true,
	"trusted": true, "proven": true, "tested": true, "verified": true, "certified": true,
	"safe": true, "private": true, "protected": true, "encrypted": true, "compliant": true,
}

func scanFile(path string, data []byte) FileResult {
	ext := strings.ToLower(filepath.Ext(path))
	text := string(data)
	// Match Python str.splitlines(): no trailing empty line after a final
	// newline, and an empty file has zero lines.
	lines := strings.Split(text, "\n")
	if text == "" {
		lines = nil
	} else if strings.HasSuffix(text, "\n") {
		lines = lines[:len(lines)-1]
	}
	lowers := make([]string, len(lines))
	for i, ln := range lines {
		lowers[i] = strings.ToLower(ln)
	}
	off := map[string]bool{}
	for _, m := range disableRx.FindAllStringSubmatch(text, -1) {
		off[m[1]] = true
	}
	var findings []Finding
	addSev := func(r *Rule, lineNo int, snippet, sev string) {
		if off[r.ID] {
			return
		}
		s := strings.TrimSpace(snippet)
		// 160 runes, not bytes: the Python detector slices by character
		// and baseline keys must match across implementations.
		if rs := []rune(s); len(rs) > 160 {
			s = string(rs[:160])
		}
		findings = append(findings, Finding{r.ID, r.Category, sev, layerOf(sev), lineNo, r.Message, s})
	}
	add := func(r *Rule, lineNo int, snippet string) {
		addSev(r, lineNo, snippet, r.Severity)
	}
	byID := map[string]*Rule{}
	for _, r := range rules {
		byID[r.ID] = r
	}
	// Line start offsets (for mapping a per-line match back to a whole-text
	// position, so M2 span-exclusion can test it).
	lineStarts := make([]int, len(lines))
	_pos := 0
	for i := range lines {
		lineStarts[i] = _pos
		nl := strings.Index(text[_pos:], "\n")
		if nl < 0 {
			_pos = len(text)
		} else {
			_pos += nl + 1
		}
	}
	// M2: spans whose content is not visible copy (markup files only).
	var spans []textSpan
	var hidden []textSpan
	// M1 pure-black-white needs svg-only spans: a <style> block defining
	// the page's own colors IS content-surface context (the absorbed
	// probe's fixture relies on this); only svg logo fills are excluded.
	var svgSpans []textSpan
	if markupExt[ext] {
		spans = excludedSpans(text, nil)
		svgSpans = excludedSpans(text, map[string]bool{"svg": true})
		hidden = hiddenSpans(text)
	}
	// M5: dose rules are collected here and resolved after the loop, so
	// the saas-2026-cluster support check still sees buzzword.
	doseHits := map[string]map[int][]string{}
	for _, r := range rules {
		if !r.Scopes[ext] || (r.re == nil && r.check == nil) {
			continue
		}
		if lineDoseRules[r.ID] {
			perLine := map[int][]string{}
			for i, line := range lines {
				if !linePassesPrefilter(r, lowers[i]) {
					continue
				}
				for _, m := range r.re.FindAllStringSubmatchIndex(line, -1) {
					if len(spans) > 0 && insideSpans(spans, lineStarts[i]+m[0]) {
						continue
					}
					var form string
					if r.ID == "stock-phrase" {
						form = normalizeForm(line[m[0]:m[1]])
					} else if len(m) >= 4 && m[2] >= 0 {
						form = normalizeForm(line[m[2]:m[3]])
					} else {
						form = normalizeForm(line[m[0]:m[1]])
					}
					perLine[i+1] = append(perLine[i+1], form)
				}
			}
			doseHits[r.ID] = perLine
			continue
		}
		if copySpanRules[r.ID] {
			for i, line := range lines {
				if !linePassesPrefilter(r, lowers[i]) {
					continue
				}
				hit := false
				if r.re != nil {
					for _, m := range r.re.FindAllStringIndex(line, -1) {
						if len(spans) == 0 || !insideSpans(spans, lineStarts[i]+m[0]) {
							hit = true
							break
						}
					}
				} else if r.check != nil {
					hit = r.check(line)
				}
				if hit {
					add(r, i+1, line)
				}
			}
			continue
		}
		for i, line := range lines {
			if !linePassesPrefilter(r, lowers[i]) {
				continue
			}
			hit := false
			if r.re != nil {
				hit = r.re.MatchString(line)
			} else if r.check != nil {
				hit = r.check(line)
			}
			if hit {
				add(r, i+1, line)
			}
		}
	}
	// M5 dose resolution (line-loop dose rules): purpose above the bar,
	// advisory below. Resolved here, before the UI_EXT block, so the
	// saas-2026-cluster support check still sees buzzword.
	if copyExt[ext] {
		words := visibleWords(text, spans)
		for _, rid := range doseRuleOrder {
			perLine := doseHits[rid]
			if len(perLine) == 0 {
				continue
			}
			forms := map[string]bool{}
			occ := 0
			for _, fl := range perLine {
				for _, f := range fl {
					forms[f] = true
				}
				occ += len(fl)
			}
			sev := doseSeverity(rid, forms, occ, words)
			var lns []int
			for ln := range perLine {
				lns = append(lns, ln)
			}
			sort.Ints(lns)
			for _, ln := range lns {
				addSev(byID[rid], ln, lines[ln-1], sev)
			}
		}
	}
	if uiExt[ext] {
		// Per-tag checks (M1/M6): img-no-alt and img-no-size have no line
		// pattern; they need tag-level context (alt, aria-hidden, sizing
		// classes, demo container), so they are evaluated per <img> tag.
		for _, m := range imgTagFullRx.FindAllStringIndex(text, -1) {
			tag := text[m[0]:m[1]]
			ln := strings.Count(text[:m[0]], "\n") + 1
			line := tag
			if ln-1 < len(lines) {
				line = lines[ln-1]
			}
			tlow := strings.ToLower(tag)
			// img-no-alt (hard): no alt attribute, not decorative-marked
			// (aria-hidden / role=presentation), not in a demo/comparison
			// slider. An img WITH alt (even alt="") never fires.
			if !altRx.MatchString(tag) {
				if !ariaHiddenRx.MatchString(tag) && !rolePresentationRx.MatchString(tag) {
					if !imgInDemoContext(text, m[0]) {
						add(byID["img-no-alt"], ln, line)
					}
				}
			}
			// img-no-size (quality): no width/height/aspect (attribute,
			// CSS sizing class, or style), not decorative-marked
			// (alt="" or aria-hidden or role=presentation), not in a
			// demo/comparison slider.
			sized := imgSizeAttrRx.MatchString(tlow)
			if !sized {
				if cm := cardClassRx.FindStringSubmatch(tag); cm != nil {
					for _, tok := range strings.Fields(cm[1]) {
						if imgSizeClassRx.MatchString(tok) {
							sized = true
							break
						}
					}
				}
				if !sized && imgStyleSizeRx.MatchString(tag) {
					sized = true
				}
			}
			decorative := emptyAltRx.MatchString(tag) || strings.Contains(tlow, "aria-hidden") ||
				strings.Contains(tlow, `role="presentation"`) || strings.Contains(tlow, `role='presentation'`)
			if !sized && !decorative && !imgInDemoContext(text, m[0]) {
				add(byID["img-no-size"], ln, line)
			}
		}
		// M3: counting rules fire only when the absolute count reaches the
		// old threshold AND the density (markup-only count per 100 opening
		// tags) reaches the calibrated bar.
		tagTotal := tagCount(text)
		density := func(n int) float64 {
			if tagTotal == 0 {
				return 0
			}
			return float64(n) / float64(tagTotal) * 100
		}
		blur := countOutside(blurRx, text, spans)
		if blur > 2 && density(blur) >= densityBars["glass-overuse"] {
			add(byID["glass-overuse"], 1, fmt.Sprintf("%d backdrop blur surfaces", blur))
		}
		pills := countOutside(pillRx, text, spans)
		if pills >= 6 && density(pills) >= densityBars["pill-everything"] {
			add(byID["pill-everything"], 1, fmt.Sprintf("%d pill radius uses", pills))
		}
		
		type cardHit struct {
			cls string
			pos int
		}
		var hits []cardHit
		for _, m := range cardRx.FindAllStringSubmatchIndex(text, -1) {
			hits = append(hits, cardHit{text[m[4]:m[5]], m[0]})
		}
		counts := map[string]int{}
		for _, h := range hits {
			counts[h.cls]++
		}
		type kv struct {
			k string
			v int
		}
		var sorted []kv
		for k, v := range counts {
			sorted = append(sorted, kv{k, v})
		}
		sort.Slice(sorted, func(i, j int) bool { return sorted[i].v > sorted[j].v })
		for i, e := range sorted {
			if i >= 3 {
				break
			}
			if e.v >= 4 {
				var positions []int
				for _, h := range hits {
					if h.cls == e.k {
						positions = append(positions, h.pos)
					}
				}
				if distinctCardContent(text, positions) {
					continue
				}
				cls := e.k
				if len(cls) > 60 {
					cls = cls[:60]
				}
				add(byID["identical-cards"], 1, fmt.Sprintf("class '%s' x%d", cls, e.v))
			}
		}
		// M1 nested-cards: a card component nested directly inside another
		// card component (same line, adjacent tags). BEM sub-elements and
		// the substring 'card' in a class name no longer count.
		if nestedCardPairs(text) >= 1 {
			add(byID["nested-cards"], 1, "card element directly inside a card element")
		}
		// M6 eyebrow-chip: an eyebrow carrying a statistic is advisory;
		// a generic label stays purpose. Runs before the saas-2026-cluster
		// support check, which reads 'eyebrow-chip' from fired findings.
		for _, h := range eyebrowHits(text, lines, spans) {
			sev := "purpose"
			if h.content {
				sev = "advisory"
			}
			addSev(byID["eyebrow-chip"], h.line, h.snippet, sev)
		}
		fades := len(fadeRx.FindAllString(text, -1))
		if fades >= 5 {
			add(byID["fade-up-everywhere"], 1, fmt.Sprintf("%d fade-up entrances", fades))
		}
		lowText := strings.ToLower(text)
		if strings.Contains(lowText, "<title") && !strings.Contains(lowText, "og:image") {
			add(byID["missing-og-image"], 1, "head has a title but no og:image")
		}
		interactive := len(interactiveRx.FindAllString(text, -1))
		styled := strings.Contains(lowText, "<style") || ext == ".css" || ext == ".scss"
		if interactive >= 3 && styled && !feedbackRx.MatchString(text) {
			add(byID["no-hover-feedback"], 1, fmt.Sprintf("%d interactive elements, no hover/focus feedback", interactive))
		}
		jsInteractive := len(jsInteractiveRx.FindAllString(text, -1))
		if jsInteractive >= 1 && !motionRx.MatchString(text) {
			add(byID["no-motion"], 1, "JS interactivity with zero transition/animation")
		}
		if ext == ".html" || ext == ".htm" || ext == ".jsx" || ext == ".tsx" || ext == ".vue" || ext == ".svelte" {
			hasImagery := strings.Contains(lowText, "<img") || strings.Contains(lowText, "<svg") ||
				strings.Contains(lowText, "<video") || strings.Contains(lowText, "background-image") ||
				strings.Contains(lowText, "<picture")
			if strings.Contains(lowText, "<h1") && (strings.Contains(lowText, "<button") || strings.Contains(lowText, "btn")) && !hasImagery {
				add(byID["no-imagery"], 1, "headline and CTAs but zero imagery")
			}
			var heads []string
			for _, m := range h2Rx.FindAllStringSubmatch(text, -1) {
				heads = append(heads, strings.ToLower(strings.TrimSpace(stripTagRx.ReplaceAllString(m[1], ""))))
			}
			groups := [][]string{{"feature", "fitur", "keunggulan"}, {"testimon", "testimoni", "kata mereka"}, {"pricing", "harga", "paket"}, {"faq", "tanya", "pertanyaan"}}
			var present []int
			for _, g := range groups {
				for i, h := range heads {
					found := false
					for _, k := range g {
						if strings.Contains(h, k) {
							found = true
							break
						}
					}
					if found {
						present = append(present, i)
						break
					}
				}
			}
			sortedPresent := append([]int{}, present...)
			sort.Ints(sortedPresent)
			sameOrder := len(present) == len(sortedPresent)
			if sameOrder {
				for i := range present {
					if present[i] != sortedPresent[i] {
						sameOrder = false
						break
					}
				}
			}
			if len(present) >= 3 && sameOrder {
				add(byID["stock-section-order"], 1, "sections in stock template order")
			}
		}
		distinctVals := func(rx *regexp.Regexp) map[string]bool {
			vals := map[string]bool{}
			for _, m := range rx.FindAllStringSubmatch(text, -1) {
				vals[strings.Join(strings.Fields(strings.ToLower(m[1])), " ")] = true
			}
			return vals
		}
		if radii := distinctVals(radiusValRx); len(radii) >= 5 {
			add(byID["radius-sprawl"], 1, fmt.Sprintf("%d distinct border-radius values", len(radii)))
		}
		shadows := distinctVals(shadowValRx)
		delete(shadows, "none")
		if len(shadows) >= 4 {
			add(byID["shadow-sprawl"], 1, fmt.Sprintf("%d distinct box-shadow values", len(shadows)))
		}
		if sizes := distinctVals(fontSizeValRx); len(sizes) >= 8 {
			add(byID["font-size-sprawl"], 1, fmt.Sprintf("%d distinct font-size values", len(sizes)))
		}
		twColors := countOutside(twColorRx, text, spans)
		if twColors >= 8 && density(twColors) >= densityBars["tailwind-defaults"] {
			add(byID["tailwind-defaults"], 1, fmt.Sprintf("%d default Tailwind color utilities", twColors))
		}
		// M1 lucide-stock: a name counts only in icon-component context --
		// a <Name> component tag, a NameIcon suffix, an import, a data-icon
		// attribute, or inside an <svg> opening tag that also names the
		// lucide library. Bare English words ('Bot abuse', 'Check all your
		// details') no longer count. The component/import checks stay
		// case-sensitive, as the original rule was.
		lucide := lucideHits(text, spans)
		if len(lucide) >= 4 {
			names := lucide
			if len(names) > 6 {
				names = names[:6]
			}
			add(byID["lucide-stock"], 1, fmt.Sprintf("%d stock lucide icons: %s", len(lucide), strings.Join(names, ", ")))
		}
		low := strings.ToLower(text)
		// M4 centered-hero: the h1 itself or an ancestor within
		// centeredHeroDepth levels must carry a centering signal. A
		// 'text-center' scattered elsewhere in the file no longer counts.
		centered := false
		for _, d := range h1CenteringDistances(text) {
			if d[1] >= 0 && d[1] <= centeredHeroDepth {
				centered = true
				break
			}
		}
		if centered {
			add(byID["centered-hero"], 1, "text-center + justify-center + h1")
		}
		// M1 stock-font-pair: word boundaries on both names, and both must
		// appear in a font-loading context (font-family, @font-face, font
		// <link>). 'inter' inside 'pointer' / 'internationally' no longer
		// counts; 'sora' inside 'Sorani' no longer counts.
		for _, pr := range fontPairHits(text) {
			add(byID["stock-font-pair"], 1, fmt.Sprintf("stock pairing: %s + %s", pr[0], pr[1]))
			break
		}
		containsAny := func(hs []string) bool {
			for _, h := range hs {
				if strings.Contains(low, h) {
					return true
				}
			}
			return false
		}
		cream := containsAny([]string{"#f7f5ef", "#f5f1e8", "#faf7f0", "#f6f1e7", "#f8f5ee", "#fff8ec"})
		ink := containsAny([]string{"#1a1a18", "#111111", "#171717", "#1a1a1a", "#000000"})
		red := containsAny([]string{"#c1271b", "#dc2626", "#e11d48", "#ff3b30", "#d92b2b"})
		saasGrad := saasGradPurpleRx.MatchString(low) && saasGradBlueRx.MatchString(low)
		if cream && ink && red {
			add(byID["familiar-palette"], 1, "paper cream + ink black + single red: the stock anti-slop look")
		} else if saasGrad {
			add(byID["familiar-palette"], 1, "purple-to-blue gradient: the stock SaaS look")
		}
		// Dark instrument cluster: no single tell proves it, the cluster does.
		// v1 trading dashboard passed the line rules yet read as a stock
		// dark dev-tool terminal: dark ground + mono everywhere + hairline
		// panels + letterspaced caps + one amber accent. Fire only when
		// at least 4 of the 5 signals are present, so a deliberate dark
		// instrument with its own identity does not trip it.
		var darkSignals []string
		if containsAny([]string{"#101418", "#0f1115", "#111418", "#101216", "#0d1117", "#0f1419", "#12161c", "#0d1216"}) {
			darkSignals = append(darkSignals, "dark ground")
		}
		monoHits := len(darkMonoRx.FindAllString(low, -1))
		if monoHits >= 4 {
			darkSignals = append(darkSignals, fmt.Sprintf("mono x%d", monoHits))
		}
		hairlineHits := len(darkHairlineRx.FindAllString(low, -1))
		if hairlineHits >= 3 && containsAny([]string{"#232b33", "#1f2937", "#21262d", "#23272f", "#1e242e"}) {
			darkSignals = append(darkSignals, fmt.Sprintf("hairline panels x%d", hairlineHits))
		}
		capsHits := len(darkCapsRx.FindAllString(low, -1))
		if capsHits >= 3 {
			darkSignals = append(darkSignals, fmt.Sprintf("letterspaced caps x%d", capsHits))
		}
		if containsAny([]string{"#f5a524", "#f59e0b", "#eab308", "#d97706", "#fbbf24"}) {
			darkSignals = append(darkSignals, "single amber accent")
		}
		if len(darkSignals) >= 4 {
			add(byID["dark-instrument"], 1, fmt.Sprintf("stock dark dev-tool cluster (%d/5): %s", len(darkSignals), strings.Join(darkSignals, ", ")))
		}
		tags := tagRx.FindAllStringSubmatch(text, -1)
		if len(tags) > 40 {
			divs := 0
			for _, m := range tags {
				if strings.ToLower(m[1]) == "div" {
					divs++
				}
			}
			if float64(divs)/float64(len(tags)) > 0.45 {
				add(byID["div-soup"], 1, fmt.Sprintf("%d/%d tags are div", divs, len(tags)))
			}
		}
		if important := strings.Count(text, "!important"); important >= 5 {
			add(byID["important-sprawl"], 1, fmt.Sprintf("%d !important declarations", important))
		}
		if otp := len(otpRx.FindAllString(text, -1)); otp >= 4 {
			add(byID["otp-boxes"], 1, fmt.Sprintf("%d single-character OTP boxes", otp))
		}
		if keyframesRx.MatchString(text) && !strings.Contains(low, "prefers-reduced-motion") {
			add(byID["no-reduced-motion"], 1, "animations with no prefers-reduced-motion path")
		}
		// M1 pure-black-white: #000/#fff count only in content-surface
		// context. Matches inside an <svg> span (logo fills like
		// fill="var(--customerLogoColor, #000)") or inside a fill=
		// attribute value are logo ink, not a chosen black/white surface.
		// A <style> block is NOT excluded: it defines the page's own
		// colors, which is exactly content-surface context (2026-12-06:
		// excluding it broke the absorbed-rules probe, whose #000/#fff
		// live in a <style> block).
		hasBlack := false
		for _, m := range pureBlackRx.FindAllStringIndex(text, -1) {
			if !insideSpans(svgSpans, m[0]) && !fillAttrRx.MatchString(text[max(0, m[0]-80):m[0]]) {
				hasBlack = true
				break
			}
		}
		hasWhite := false
		for _, m := range pureWhiteRx.FindAllStringIndex(text, -1) {
			if !insideSpans(svgSpans, m[0]) && !fillAttrRx.MatchString(text[max(0, m[0]-80):m[0]]) {
				hasWhite = true
				break
			}
		}
		if hasBlack && hasWhite {
			add(byID["pure-black-white"], 1, "pure #000 and pure #fff in one surface")
		}
		famSet := setOutside(accentFamRx, text, spans)
		if len(famSet) >= 4 && density(len(famSet)) >= densityBars["accent-sprawl"] {
			var fams []string
			for f := range famSet {
				fams = append(fams, f)
			}
			sort.Strings(fams)
			add(byID["accent-sprawl"], 1, fmt.Sprintf("%d accent families: %s", len(famSet), strings.Join(fams, ", ")))
		}
		if arbitrary := countOutside(arbitraryRx, text, spans); arbitrary >= 8 && density(arbitrary) >= densityBars["arbitrary-values"] {
			add(byID["arbitrary-values"], 1, fmt.Sprintf("%d arbitrary pixel values", arbitrary))
		}
		webgl := (strings.Contains(low, "getcontext") && strings.Contains(low, "webgl")) || strings.Contains(low, "webglrenderer")
		if webgl && strings.Contains(low, "requestanimationframe") && !strings.Contains(low, "prefers-reduced-motion") && !strings.Contains(low, "matchmedia") {
			add(byID["webgl-no-reduced-motion"], 1, "WebGL render loop with no prefers-reduced-motion path")
		}
		network := strings.Contains(text, "fetch(") || strings.Contains(low, "xmlhttprequest") || strings.Contains(low, "axios") || strings.Contains(text, "$.ajax") || strings.Contains(low, "sendbeacon")
		if strings.Contains(low, "preventdefault") && thanksRx.MatchString(low) && !network {
			add(byID["fake-form-thanks"], 1, "form says thanks without sending anything")
		}
		serifDisplay := containsAny([]string{"playfair", "fraunces", "instrument serif", "source serif", "noto serif", "libre baskerville", "eb garamond", "cormorant", "font-serif"})
		terracotta := containsAny([]string{"#c05621", "#c2410c", "#9a3412", "#b4552d", "#a0522d", "#c66a3d", "#a44a24", "#b45309"})
		if serifDisplay && terracotta && cream {
			add(byID["serif-terracotta"], 1, "serif display + terracotta accent + cream ground")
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
		if serifDisplay && terracotta && cream {
			fired := map[string]bool{}
			for _, f := range findings {
				fired[f.Rule] = true
			}
			var support []string
			if fired["stock-font-pair"] {
				support = append(support, "stock font pair")
			}
			if fired["centered-hero"] {
				support = append(support, "centered hero")
			}
			if fired["buzzword"] {
				support = append(support, "buzzwords")
			}
			if saasGrad {
				support = append(support, "purple-blue gradient")
			}
			if fired["bento-grid"] {
				support = append(support, "bento grid")
			}
			if fired["gradient-blob"] {
				support = append(support, "gradient blob")
			}
			if fired["count-up-stats"] {
				support = append(support, "count-up stats")
			}
			if fired["eyebrow-chip"] {
				support = append(support, "eyebrow chip")
			}
			if len(support) >= 2 {
				add(byID["saas-2026-cluster"], 1, fmt.Sprintf("2026 SaaS cluster (support %d/8): %s", len(support), strings.Join(support, ", ")))
			}
		}
		hoverStyled := strings.Contains(low, ":hover") || strings.Contains(low, "hover:")
		focusStyled := strings.Contains(low, ":focus") || strings.Contains(low, "focus:") || strings.Contains(low, "focus-visible:")
		if interactive >= 3 && styled && hoverStyled && !focusStyled {
			add(byID["no-focus-visible"], 1, "hover states styled but no focus style anywhere")
		}
		disabledStyled := strings.Contains(low, ":disabled") || strings.Contains(low, "[disabled]") || strings.Contains(low, "disabled:") || strings.Contains(low, "aria-disabled")
		if styled && disabledAttrRx.MatchString(text) && !disabledStyled {
			add(byID["no-disabled-state"], 1, "disabled controls in markup with no disabled styling")
		}
		var sectionPads []string
		for _, m := range sectionPadRx.FindAllStringSubmatch(text, -1) {
			sectionPads = append(sectionPads, strings.Join(strings.Fields(strings.ToLower(m[1])), " "))
		}
		if len(sectionPads) >= 4 {
			distinct := map[string]bool{}
			for _, v := range sectionPads {
				distinct[v] = true
			}
			if len(distinct) == 1 {
				add(byID["monotonous-spacing"], 1, fmt.Sprintf("%d sections all padded '%s'", len(sectionPads), sectionPads[0]))
			}
		}
		pointerMove := strings.Contains(low, "pointermove") || strings.Contains(low, "mousemove")
		if pointerMove && strings.Contains(text, ".style") && !strings.Contains(low, "requestanimationframe") {
			add(byID["pointer-no-raf"], 1, "pointermove writes styles without requestAnimationFrame")
		}
		// Second-wave dose rules (v2.0.0), mirror of slopbane.py.
		eyebrows := len(eyebrowDensityRx.FindAllStringIndex(text, -1))
		h2Count := len(h2TagRx.FindAllStringIndex(text, -1))
		if eyebrows >= 4 && h2Count >= 3 && eyebrows >= h2Count {
			add(byID["eyebrow-density"], 1, fmt.Sprintf("%d eyebrow labels over %d headings", eyebrows, h2Count))
		}
		var radiusDecls []string
		for _, m := range radiusDeclRx.FindAllStringSubmatch(text, -1) {
			v := strings.Join(strings.Fields(strings.ToLower(m[1])), " ")
			if v != "0" && v != "0px" && !strings.Contains(v, "999") && v != "50%" {
				radiusDecls = append(radiusDecls, v)
			}
		}
		var roundedClasses []string
		for _, m := range roundedClassRx.FindAllStringSubmatch(text, -1) {
			roundedClasses = append(roundedClasses, m[1])
		}
		distinctOf := func(vals []string) int {
			seen := map[string]bool{}
			for _, v := range vals {
				seen[v] = true
			}
			return len(seen)
		}
		if len(radiusDecls) >= 8 && distinctOf(radiusDecls) == 1 {
			add(byID["radius-monotony"], 1, fmt.Sprintf("%d border-radius declarations, all '%s'", len(radiusDecls), radiusDecls[0]))
		} else if len(roundedClasses) >= 8 && distinctOf(roundedClasses) == 1 {
			add(byID["radius-monotony"], 1, fmt.Sprintf("%d rounded-%s classes, no other radius step", len(roundedClasses), roundedClasses[0]))
		}
		centerSignals := len(centerSignalRx.FindAllStringIndex(text, -1))
		leftSignals := len(leftSignalRx.FindAllStringIndex(text, -1))
		if centerSignals >= 8 && leftSignals <= 1 {
			add(byID["centered-everything"], 1, fmt.Sprintf("%d centering signals, %d left-aligned", centerSignals, leftSignals))
		}
		if ext == ".html" || ext == ".htm" || ext == ".jsx" || ext == ".tsx" || ext == ".vue" || ext == ".svelte" {
			labelFors := map[string]bool{}
			for _, m := range labelForRx.FindAllStringSubmatch(text, -1) {
				labelFors[m[1]] = true
			}
			type span struct{ s, e int }
			var labelSpans []span
			for _, idx := range labelSpanRx.FindAllStringIndex(text, -1) {
				labelSpans = append(labelSpans, span{idx[0], idx[1]})
			}
			for _, idx := range controlRx.FindAllStringSubmatchIndex(text, -1) {
				tag := text[idx[0]:idx[1]]
				kind := strings.ToLower(text[idx[2]:idx[3]])
				tlow := strings.ToLower(tag)
				if kind == "input" && skipTypeRx.MatchString(tlow) {
					continue
				}
				// M6 input-no-label: a non-user-facing control does not
				// fire -- an internal tabindex="-1" input, or a control
				// inside an aria-hidden subtree.
				if tabindexMinusOneRx.MatchString(tlow) {
					continue
				}
				if len(hidden) > 0 && insideSpans(hidden, idx[0]) {
					continue
				}
				if strings.Contains(tlow, "aria-label") {
					continue
				}
				if idm := idAttrRx.FindStringSubmatch(tag); idm != nil && labelFors[idm[1]] {
					continue
				}
				wrapped := false
				for _, sp := range labelSpans {
					if sp.s <= idx[0] && idx[0] < sp.e {
						wrapped = true
						break
					}
				}
				if wrapped {
					continue
				}
				lineNo := strings.Count(text[:idx[0]], "\n") + 1
				snippet := tag
				if lineNo-1 < len(lines) {
					snippet = lines[lineNo-1]
				}
				add(byID["input-no-label"], lineNo, snippet)
			}
		}
	}
	if copyExt[ext] {
		// M1 triad-copy: count only triads whose three items are all
		// adjectives (triadAdjectives), in visible copy only (M2).
		triads := 0
		for _, m := range triadRx.FindAllStringSubmatchIndex(text, -1) {
			if len(spans) > 0 && insideSpans(spans, m[0]) {
				continue
			}
			if triadAdjectives[strings.ToLower(text[m[2]:m[3]])] && triadAdjectives[strings.ToLower(text[m[4]:m[5]])] && triadAdjectives[strings.ToLower(text[m[6]:m[7]])] {
				triads++
			}
		}
		if triads >= 3 {
			add(byID["triad-copy"], 1, fmt.Sprintf("%d adjective triads", triads))
		}
		// Middle-dot meta (v2.0.0): separator-built meta lines repeated.
		if dotMeta := countOutside(dotMetaRx, text, spans); dotMeta >= 6 {
			add(byID["middle-dot-meta"], 1, fmt.Sprintf("%d middle-dot meta separators", dotMeta))
		}
		// M2+M5 slop-word: hits in visible copy only; purpose above the
		// dose bar, advisory below.
		slopHits, slopForms, slopOcc := slopWordHits(text, lines, spans)
		if len(slopHits) > 0 {
			words := visibleWords(text, spans)
			sev := doseSeverity("slop-word", slopForms, slopOcc, words)
			for _, h := range slopHits {
				addSev(byID["slop-word"], h.line, h.snippet, sev)
			}
		}
		for _, h := range brandWordHits(text) {
			add(byID["copy-brand-word"], h.line, h.snippet)
		}
		// M1 placeholder-identity ('Your Company' helper) and trusted-by
		// ('backed by' helper): the line-loop regex covers the other
		// alternatives; the helpers cover the context-sensitive ones.
		for _, h := range yourCompanyHits(text, lines, spans) {
			add(byID["placeholder-identity"], h.line, h.snippet)
		}
		for _, h := range backedByHits(text, lines, spans) {
			add(byID["trusted-by"], h.line, h.snippet)
		}
		// M6 fake-proof: claims in the site's own voice only.
		for _, h := range fakeProofHits(text, lines, spans) {
			add(byID["fake-proof"], h.line, h.snippet)
		}
	}
	if ext == ".jsx" || ext == ".tsx" || ext == ".js" || ext == ".ts" {
		if strings.Contains(text, "useEffect") && strings.Contains(text, "fetch(") && !strings.Contains(text, "AbortController") {
			add(byID["useeffect-fetch"], 1, "useEffect + fetch( with no AbortController")
		}
	}
	if ext == ".jsx" || ext == ".tsx" || ext == ".js" || ext == ".ts" || ext == ".vue" || ext == ".svelte" {
		inlineStyles := len(inlineRx.FindAllString(text, -1))
		if inlineStyles >= 6 {
			add(byID["inline-style"], 1, fmt.Sprintf("%d inline style objects", inlineStyles))
		}
	}
	if codeExt[ext] {
		generic, words := countWords(text)
		if words < 1 {
			words = 1
		}
		if generic >= 25 && float64(generic)/float64(words) > 0.06 {
			add(byID["generic-name"], 1, fmt.Sprintf("%d generic identifiers", generic))
		}
		var norm []string
		
		for _, ln := range lines {
			t := strings.TrimSpace(ln)
			t = wsRx.ReplaceAllString(t, " ")
			if len(t) > 3 && !strings.HasPrefix(t, "//") && !strings.HasPrefix(t, "#") && !strings.HasPrefix(t, "*") && !strings.HasPrefix(t, "import") && !strings.HasPrefix(t, "from") {
				norm = append(norm, t)
			}
		}
		hashes := make([]uint64, len(norm))
		for i, ln := range norm {
			h := fnv.New64a()
			_, _ = h.Write([]byte(ln))
			hashes[i] = h.Sum64()
		}
		seen := map[[6]uint64]bool{}
		dup := 0
		for i := 0; i+5 < len(hashes); i++ {
			var block [6]uint64
			copy(block[:], hashes[i:i+6])
			if seen[block] {
				dup++
			}
			seen[block] = true
		}
		if dup >= 1 {
			add(byID["duplicate-block"], 1, fmt.Sprintf("%d repeated 6-line blocks", dup))
		}
		if len(lines) > 600 {
			add(byID["long-file"], 1, fmt.Sprintf("%d lines", len(lines)))
		}
		codeLines, commentLines := 0, 0
		for _, ln := range lines {
			t := strings.TrimSpace(ln)
			if t == "" {
				continue
			}
			codeLines++
			if strings.HasPrefix(t, "//") || strings.HasPrefix(t, "#") || strings.HasPrefix(t, "*") || strings.HasPrefix(t, "/*") {
				commentLines++
			}
		}
		if codeLines > 40 && float64(commentLines)/float64(codeLines) > 0.45 {
			add(byID["comment-density"], 1, fmt.Sprintf("%d/%d comment lines", commentLines, codeLines))
		}
	}
	// dedupe + cap 5 per rule
	seenKeys := map[string]bool{}
	perRule := map[string]int{}
	var capped []Finding
	for _, f := range findings {
		key := f.Rule + "|" + strconv.Itoa(f.Line) + "|" + f.Snippet
		if seenKeys[key] || perRule[f.Rule] >= 5 {
			continue
		}
		seenKeys[key] = true
		perRule[f.Rule]++
		capped = append(capped, f)
	}
	if capped == nil {
		capped = []Finding{}
	}
	return FileResult{Path: path, Findings: capped}
}

func iterFiles(paths []string) ([]string, error) {
	var out []string
	for _, p := range paths {
		info, err := os.Stat(p)
		if err != nil {
			return nil, err
		}
		if !info.IsDir() {
			out = append(out, p)
			continue
		}
		err = filepath.WalkDir(p, func(path string, d os.DirEntry, err error) error {
			if err != nil {
				return nil
			}
			if d.IsDir() && skipDirs[d.Name()] {
				return filepath.SkipDir
			}
			if !d.IsDir() {
				out = append(out, path)
			}
			return nil
		})
		if err != nil {
			return nil, err
		}
	}
	sort.Strings(out)
	return out, nil
}

type cacheEntry struct {
	Hash     string    `json:"hash"`
	Findings []Finding `json:"findings"`
}
type cacheFile struct {
	RulesVersion string                `json:"rules_version"`
	Entries      map[string]cacheEntry `json:"entries"`
}

// apca subcommand (port of the Python APCA 0.98G + WCAG pair check).

func hexRGB(h string) (int, int, int) {
	h = strings.TrimPrefix(h, "#")
	if len(h) == 3 {
		h = string([]byte{h[0], h[0], h[1], h[1], h[2], h[2]})
	}
	if len(h) != 6 {
		return 0, 0, 0
	}
	v := func(s string) int {
		n, _ := strconv.ParseInt(s, 16, 32)
		return int(n)
	}
	return v(h[0:2]), v(h[2:4]), v(h[4:6])
}

func lumHex(hexs string) float64 {
	r, g, b := hexRGB(hexs)
	f := func(v int) float64 {
		c := float64(v) / 255.0
		if c <= 0.03928 {
			return c / 12.92
		}
		return math.Pow((c+0.055)/1.055, 2.4)
	}
	return 0.2126*f(r) + 0.7152*f(g) + 0.0722*f(b)
}

func apcaLc(fg, bg string) float64 {
	y := func(hexs string) float64 {
		r, g, b := hexRGB(hexs)
		yy := math.Pow(float64(r)/255.0, 2.4)*0.2126729 + math.Pow(float64(g)/255.0, 2.4)*0.7151522 + math.Pow(float64(b)/255.0, 2.4)*0.0721750
		if yy <= 0.022 {
			yy += math.Pow(0.022-yy, 1.414)
		}
		return yy
	}
	txtY, bgY := y(fg), y(bg)
	if math.Abs(bgY-txtY) < 0.0005 {
		return 0
	}
	if bgY > txtY {
		sapc := (math.Pow(bgY, 0.56) - math.Pow(txtY, 0.57)) * 1.14
		if sapc < 0.1 {
			return 0
		}
		return (sapc - 0.027) * 100
	}
	sapc := (math.Pow(bgY, 0.65) - math.Pow(txtY, 0.62)) * 1.14
	if sapc > -0.1 {
		return 0
	}
	return (sapc + 0.027) * 100
}

func cmdApca(args []string) int {
	if len(args) < 2 {
		fmt.Fprintln(os.Stderr, "usage: slopbane apca <#fg> <#bg>")
		return 1
	}
	fg, bg := args[0], args[1]
	la, lb := lumHex(fg), lumHex(bg)
	ratio := (math.Max(la, lb) + 0.05) / (math.Min(la, lb) + 0.05)
	lc := apcaLc(fg, bg)
	verdict := "too low - do not ship text on this pair"
	switch {
	case math.Abs(lc) >= 75:
		verdict = "body text OK"
	case math.Abs(lc) >= 60:
		verdict = "large text OK"
	case math.Abs(lc) >= 45:
		verdict = "UI components only"
	}
	fmt.Printf("%s on %s: WCAG %.1f:1, APCA Lc %.1f (%s)\n", fg, bg, ratio, lc, verdict)
	return 0
}

func main() {
	args := os.Args[1:]
	if len(args) > 0 && args[0] == "apca" {
		os.Exit(cmdApca(args[1:]))
	}
	has := func(flag string) bool {
		for _, a := range args {
			if a == flag {
				return true
			}
		}
		return false
	}
	if has("--version") {
		fmt.Println("slopbane", version)
		return
	}
	if has("--list-rules") {
		for _, r := range rules {
			fmt.Printf("%s\t%s\t%s\t%s\t%s\n", r.ID, r.Category, r.Severity, layerOf(r.Severity), r.Message)
		}
		fmt.Printf("\n%d rules.\n", len(rules))
		return
	}
	asJSON, asSARIF, scoreOnly := has("--json"), has("--sarif"), has("--score-only")
	var baselinePath, cachePath string
	failOver := -1
	jobs := runtime.NumCPU()
	var paths []string
	for i := 0; i < len(args); i++ {
		switch args[i] {
		case "--baseline":
			i++
			baselinePath = args[i]
		case "--cache":
			i++
			cachePath = args[i]
		case "--fail-over":
			i++
			v, err := strconv.Atoi(args[i])
			if err != nil {
				fmt.Fprintln(os.Stderr, "error: --fail-over needs an integer")
				os.Exit(1)
			}
			failOver = v
		case "--jobs":
			i++
			v, err := strconv.Atoi(args[i])
			if err != nil || v < 1 {
				fmt.Fprintln(os.Stderr, "error: --jobs needs a positive integer")
				os.Exit(1)
			}
			jobs = v
		default:
			if !strings.HasPrefix(args[i], "--") {
				paths = append(paths, args[i])
			}
		}
	}
	if len(paths) == 0 {
		fmt.Println("usage: slopbane [--json|--sarif|--score-only] [--baseline f] [--fail-over n] [--jobs n] [--cache f] <path>...")
		os.Exit(1)
	}
	files, err := iterFiles(paths)
	if err != nil {
		fmt.Fprintln(os.Stderr, "error: not found:", err)
		os.Exit(1)
	}

	var cache cacheFile
	cache.Entries = map[string]cacheEntry{}
	if cachePath != "" {
		if data, err := os.ReadFile(cachePath); err == nil {
			_ = json.Unmarshal(data, &cache)
			if cache.RulesVersion != rulesVersion || cache.Entries == nil {
				cache.Entries = map[string]cacheEntry{}
			}
		}
	}

	results := make([]FileResult, len(files))
	type job struct {
		idx  int
		path string
	}
	jobCh := make(chan job, jobs*4)
	var wg sync.WaitGroup
	var cacheMu sync.Mutex
	newEntries := map[string]cacheEntry{}
	for w := 0; w < jobs; w++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for j := range jobCh {
				data, err := os.ReadFile(j.path)
				if err != nil {
					results[j.idx] = FileResult{Path: j.path, Error: err.Error(), Findings: []Finding{}}
					continue
				}
				if cachePath != "" {
					sum := sha256.Sum256(data)
					h := hex.EncodeToString(sum[:])
					cacheMu.Lock()
					ent, ok := cache.Entries[j.path]
					cacheMu.Unlock()
					if ok && ent.Hash == h {
						results[j.idx] = FileResult{Path: j.path, Findings: ent.Findings}
						continue
					}
					res := scanFile(j.path, data)
					results[j.idx] = res
					cacheMu.Lock()
					newEntries[j.path] = cacheEntry{Hash: h, Findings: res.Findings}
					cacheMu.Unlock()
					continue
				}
				results[j.idx] = scanFile(j.path, data)
			}
		}()
	}
	for i, f := range files {
		jobCh <- job{i, f}
	}
	close(jobCh)
	wg.Wait()

	if cachePath != "" {
		for k, v := range newEntries {
			cache.Entries[k] = v
		}
		cache.RulesVersion = rulesVersion
		if data, err := json.Marshal(cache); err == nil {
			_ = os.WriteFile(cachePath, data, 0644)
		}
	}

	keyOf := func(path string, f Finding) string {
		// Match Python os.path.relpath: absolutize first, then walk up
		// with ".." segments. Baseline keys must match across
		// implementations even for scan paths outside the cwd.
		rel := path
		if cwd, err := os.Getwd(); err == nil {
			if abs, err := filepath.Abs(path); err == nil {
				if r, err := filepath.Rel(cwd, abs); err == nil {
					rel = r
				}
			}
		}
		return fmt.Sprintf("%s|%s|%d|%s", rel, f.Rule, f.Line, f.Snippet)
	}
	newOnly := false
	if baselinePath != "" {
		current := map[string]bool{}
		for _, r := range results {
			for _, f := range r.Findings {
				current[keyOf(r.Path, f)] = true
			}
		}
		if _, err := os.Stat(baselinePath); os.IsNotExist(err) {
			keys := make([]string, 0, len(current))
			for k := range current {
				keys = append(keys, k)
			}
			sort.Strings(keys)
			data, _ := json.MarshalIndent(map[string][]string{"keys": keys}, "", "  ")
			if err := os.WriteFile(baselinePath, data, 0644); err != nil {
				fmt.Fprintln(os.Stderr, "error: cannot write baseline:", err)
				os.Exit(1)
			}
			fmt.Printf("baseline written: %s (%d findings recorded)\n", baselinePath, len(keys))
			return
		}
		data, err := os.ReadFile(baselinePath)
		if err != nil {
			fmt.Fprintln(os.Stderr, "error: cannot read baseline:", err)
			os.Exit(1)
		}
		var base struct {
			Keys []string `json:"keys"`
		}
		if err := json.Unmarshal(data, &base); err != nil {
			fmt.Fprintln(os.Stderr, "error: cannot read baseline:", err)
			os.Exit(1)
		}
		baseSet := map[string]bool{}
		for _, k := range base.Keys {
			baseSet[k] = true
		}
		for i := range results {
			var kept []Finding
			for _, f := range results[i].Findings {
				if !baseSet[keyOf(results[i].Path, f)] {
					kept = append(kept, f)
				}
			}
			if kept == nil {
				kept = []Finding{}
			}
			results[i].Findings = kept
		}
		newOnly = true
	}

	total, raw := 0, 0
	bySev := map[string]int{}
	byLayer := map[string]int{}
	blocking := false
	for _, r := range results {
		for _, f := range r.Findings {
			total++
			raw += severityWeight[f.Severity]
			bySev[f.Severity]++
			byLayer[f.Layer]++
			if f.Severity == "hard" || f.Severity == "purpose" {
				blocking = true
			}
		}
	}
	score := raw
	if score > 100 {
		score = 100
	}
	if failOver >= 0 && score > failOver {
		blocking = true
	}

	switch {
	case asJSON:
		out := map[string]interface{}{"score": score, "files": len(results), "findings": total, "results": results}
		data, _ := json.MarshalIndent(out, "", "  ")
		fmt.Println(string(data))
	case asSARIF:
		fmt.Println(buildSARIF(results))
	case scoreOnly:
		fmt.Println(score)
	default:
		for _, r := range results {
			if r.Error != "" {
				fmt.Printf("%s: ERROR %s\n", r.Path, r.Error)
				continue
			}
			if len(r.Findings) == 0 {
				continue
			}
			fmt.Printf("\n%s\n", r.Path)
			sorted := append([]Finding{}, r.Findings...)
			sort.Slice(sorted, func(i, j int) bool { return sorted[i].Line < sorted[j].Line })
			var delivery, style []Finding
			for _, f := range sorted {
				if f.Severity == "hard" || f.Severity == "purpose" {
					delivery = append(delivery, f)
				} else {
					style = append(style, f)
				}
			}
			if len(delivery) > 0 {
				fmt.Println("  Delivery artifacts (evidence the page was AI-delivered):")
				for _, f := range delivery {
					fmt.Printf("    L%d [%s] %s: %s\n        %s\n", f.Line, f.Severity, f.Rule, f.Message, f.Snippet)
				}
			}
			if len(style) > 0 {
				fmt.Println("  Style warnings (reads as generated, justify or change):")
				for _, f := range style {
					fmt.Printf("    L%d [%s] %s: %s\n        %s\n", f.Line, f.Severity, f.Rule, f.Message, f.Snippet)
				}
			}
		}
		scopeNote := ""
		if newOnly {
			scopeNote = " new against baseline,"
		}
		fmt.Printf("\nSlop score: %d/100 across %d files,%s %d findings (hard %d, purpose %d, quality %d, advisory %d) [delivery %d, style %d]\n",
			score, len(results), scopeNote, total, bySev["hard"], bySev["purpose"], bySev["quality"], bySev["advisory"], byLayer["delivery"], byLayer["style"])
		fmt.Println("A finding is not a verdict. Justify it in one line or change it.")
	}
	if blocking {
		os.Exit(2)
	}
}

func buildSARIF(results []FileResult) string {
	type sarifRule struct {
		ID               string                 `json:"id"`
		Name             string                 `json:"name"`
		ShortDescription map[string]string      `json:"shortDescription"`
		Properties       map[string]interface{} `json:"properties,omitempty"`
	}
	type sarifResult struct {
		RuleID  string `json:"ruleId"`
		Level   string `json:"level"`
		Message map[string]string `json:"message"`
		Locations []map[string]interface{} `json:"locations"`
	}
	levelOf := func(sev string) string {
		switch sev {
		case "hard":
			return "error"
		case "purpose":
			return "warning"
		default:
			return "note"
		}
	}
	var sRules []sarifRule
	for _, r := range rules {
		sRules = append(sRules, sarifRule{ID: r.ID, Name: r.ID,
			ShortDescription: map[string]string{"text": r.Message},
			Properties:       map[string]interface{}{"category": r.Category, "severity": r.Severity, "layer": layerOf(r.Severity)}})
	}
	var sResults []sarifResult
	for _, res := range results {
		for _, f := range res.Findings {
			sResults = append(sResults, sarifResult{
				RuleID: f.Rule, Level: levelOf(f.Severity),
				Message: map[string]string{"text": f.Message},
				Locations: []map[string]interface{}{{"physicalLocation": map[string]interface{}{
					"artifactLocation": map[string]string{"uri": res.Path},
					"region":           map[string]int{"startLine": f.Line},
				}}},
			})
		}
	}
	if sResults == nil {
		sResults = []sarifResult{}
	}
	doc := map[string]interface{}{
		"$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
		"version": "2.1.0",
		"runs": []map[string]interface{}{{
			"tool": map[string]interface{}{"driver": map[string]interface{}{
				"name": "slopbane", "version": version, "rules": sRules}},
			"results": sResults,
		}},
	}
	data, _ := json.MarshalIndent(doc, "", "  ")
	return string(data)
}
