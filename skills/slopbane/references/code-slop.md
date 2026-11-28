# Code slop: making source read like a person on this team wrote it

Comment-only checks are necessary and not enough: generated code also betrays itself in shape, naming, structure and defaults. This file extends the same purpose test to the code itself. Detector ids in backticks map to `scripts/slopbane.py`.

## Principle

Code slop is code whose every decision is the statistical average: same scaffolding, same helper names, same error handling, same comment on every line, regardless of the domain. The fix is not obfuscation. Never rename things to look human, never add fake imperfections, never imitate a specific person. The fix is specificity: names from the domain, structure from the actual problem, comments only where the code cannot speak.

## Comments (keep the upstream discipline)

Remove:

- Decorative banners (`banner-comment`): repeated equals, dashes, box drawing, ALL CAPS section headers.
- Restating the obvious: a comment that repeats the next line, the declaration or the signature.
- Workflow narration (`step-narration`): Step 1, Step 2, First, Next, Finally over visible control flow.
- Empty labels (`empty-label-comment`): Main logic, Helper function, Error handling with nothing behind them.
- Vague TODOs (`vague-todo`): Improve this, Add more validation. Keep a TODO only when it names a specific task with context to act on.
- Decorative emoji in comments and end markers such as end if.
- Over-explained blocks: a one-line fact padded into a paragraph with a reasoning chain, issue numbers and version history. Cut to the constraint alone, one line, two at most.
- Line-by-line narration (`comment-density`): one concise note per logical block, or none.

Preserve, always: business rules, architectural decisions, security considerations, performance trade-offs, concurrency behavior, protocol details, API contracts, workarounds, edge cases, licensing. A comment earns its place when it explains why, a constraint, or a non-obvious behavior. Value is not length: an important note is still one line.

Good comments are short, sentence case, in a natural developer voice. When editing comments only, never touch executable code, identifiers, imports or formatting.

## AI text in code: the removal pass

Generated code carries a voice that is not the team's. Run the
removal pass on any file the detector flags (`ai-comment`,
`commented-code`, `emoji-comment`, `placeholder-identity`) and use
`scripts/ai_text_scan.py <project>` for the full worklist:

- **Narration comments** ("This function handles...", "Here we
  fetch...", "Finally, we return..."): delete. The code says what;
  a surviving comment must say why, in one line.
- **Commented-out code**: delete. Git is the archive.
- **Emoji in comments, log lines and error strings**: remove.
  Decoration where a reason belongs.
- **Placeholder identities** (stock fake person names, example
  domains, generic business names): replace with the real names
  from PRODUCT.md, or label sample data as sample where users
  can see it.
- **AI-voiced strings**: "Oops! Something went wrong", "Welcome
  back!", "Great job!": rewrite to name the entity, the state
  and the next action ("Invoice 1042 failed to send: SMTP
  timeout. Retry or check the mail server.").
- **Section banners and end markers** (`// =====`, `// end if`):
  delete; structure comes from the code shape itself.

The pass is surgical: comments and strings only, never logic,
identifiers or formatting in the same edit. Every removal is
reported in the gate report with file and line count, so the
cleanup is auditable, not silent.

## Naming

- Names come from the domain, not from the type system. `invoiceTotalIdr`, `retryAfterSeconds`, `tunnelPort` beat `data`, `item`, `value`, `result`, `obj`, `temp` (`generic-name`).
- Ban the generic quartet as architecture: `utils`, `helpers`, `manager`, `handler` modules that collect unrelated functions. Name the module for the job it owns.
- Functions are verbs with objects: `chargeCard`, `renderInvoice`, `parseTunnelConfig`. Not `processData`, `handleStuff`, `doWork`.
- Booleans read as questions: `isPaid`, `hasTunnel`, `canRetry`.
- Consistency inside the repo beats personal style. Match the naming already present in neighboring files before inventing a new convention.
- Never rename to disguise generated origin. Renaming for clarity is good, renaming for camouflage is dishonest and usually breaks consistency.

## Structure and shape

- No template scaffolding the problem did not ask for: a service layer, repository layer, factory and DTO set for a 40-line script is slop. Add a layer when a second caller, a test seam or a real boundary needs it, and write that reason down.
- No copy-paste blocks (`duplicate-block`). Extract on the third occurrence, name the extracted piece for its domain job.
- No monolith by default (`long-file`). Split by responsibility when a file passes roughly 600 lines or mixes two jobs. Splitting by line count alone into part1, part2 is also slop.
- No uniform function length or uniform file shape across a project. Real codebases have a 6-line function next to a 60-line one because the problems differ.
- Delete dead code, commented-out code and unused imports. Generated code leaves all three. Version control is the archive.
- One obvious place per concern. Config in one place, constants named once, no magic numbers scattered (`86400` becomes `SECONDS_PER_DAY` only when the meaning is not obvious from context).
- Match the project stack and idioms already in use. Importing a new pattern, library or folder convention for one feature is a template move. Ask before adding a dependency.

## Error handling and honesty

- No empty catch (`empty-catch`). Handle, log with context, or rethrow. Swallowing an error to make the demo pass is a defect.
- No catch-all around everything. Catch where you can act, let the rest propagate to one boundary handler.
- No fake success: returning hardcoded data, mock data wired as real (`mock-in-prod`), placeholder implementations that look finished, or a TODO hidden behind a plausible return value. Label stubs as stubs in code and in the report.
- No debug output (`console-log`) in shipped code. Use the project logger at the right level, or nothing.
- No `any` escape hatches (`any-type`) where a real type is knowable. A narrow unknown plus a check beats any.
- Validate at boundaries, trust inside. Re-validating the same input in every layer is generated caution, not safety.
- Secrets never in code, comments, fixtures or examples. Read them from the approved store, name the variable, never the value.

## Tests and verification

- Tests assert behavior with domain names, not `test1`, `should work`, or a snapshot of whatever the code currently prints.
- No test that only mirrors the implementation line by line. Test the contract, the edge case and the failure mode.
- Run the build, the linter and the tests before claiming done. Report the actual output summary, never an invented pass.

## The AI code fingerprint (2026-11-28)

Beyond single tells, generated code has a fingerprint a reviewer recognizes in seconds. Hunt the whole pattern, not just the parts:

- **Scaffolding nobody asked for**: every script opens with the same argparse + `logging.basicConfig` + `main()` + `if __name__` ceremony, every project ships a kitchen-sink `.gitignore`, a badge-row README with Features/Installation/Usage/Contributing sections, and dependencies nothing imports. Write the smallest entry point the problem needs; delete unused imports and deps.
- **Uniformity**: every function the same length, every file the same shape, a docstring on every function including the trivial ones (deep_scan: docstring carpet, metronome functions), type hints on locals, formatting so perfect the file has no idiosyncrasy at all. Real code is uneven because the problems are uneven. Keep the unevenness that comes from the problem; never fake it.
- **Over-defense**: try/except carpet (deep_scan flags more try blocks than functions), re-validating the same input in every layer, None checks on values the caller just built, `isinstance` guards inside trusted code. Validate at the boundary, then trust.
- **Idiom tells**: explicit `return None` at the end of every function, `else:` after a `return`, `dict()`/`list()` constructors where literals belong, f-strings with nothing interpolated, comprehensions where a loop reads clearer (and vice versa), `pass  # TODO: implement` stubs shipped as finished (`stub-implementation`).
- **Voice in comments**: buzzwords in comments and docstrings (leverage, robust, seamless, utilize, delve, streamline: `buzzword-comment`), narration verbs at comment start ("Initialize the...", "Fetch the...", "Handle the...": `ai-comment`), decorative `print("=" * 40)` console banners (`print-banner`). A comment says why, in the team's plain words, or it goes.
- **Demo-data realism**: fake users, round numbers, "John Doe" fixtures and plausible-looking stub returns wired as if real. Sample data is labeled sample where a user can see it; stubs say stub.

## Write like the team, checklist before delivery

1. Read two neighboring files first. Match their idiom, naming, comment density and error style before applying any personal preference. Consistency with the repo beats every rule in this file.
2. Names from the domain, structure from the problem, scaffolding only what the problem asked for.
3. Comments: why only, one line, plain words. Delete narration, banners, buzzwords.
4. Run the detector and `deep_scan.py` on the touched files. Zero hard findings; advisory findings fixed or justified in the gate report.
5. Swap test (below), then the reviewer test: read the diff cold and ask "would I guess a model wrote this?" If yes, find the fingerprint item that gives it away and fix that, not the formatting.

## The swap test for code

If the domain nouns were swapped out, would this file still read as written for this product? If yes, it is generic. Rewrite the names, the structure or the comments until the domain is visible, without changing behavior.
