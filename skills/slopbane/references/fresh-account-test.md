# Fresh-account test: prove it on a machine that owes you nothing

Every other check in this skill runs where the skill was
written: warm caches, a taste profile full of verdicts, an
owner who corrects drift in real time. None of that ships. A
new user gets the installer, the references, and whatever the
agent does with a short brief and no history. This test
reproduces that arrival on purpose, before a release claims
the skill works for anyone but its author.

The test does not promise a build nobody can fault. It
produces evidence about one question: does a clean install,
given only the standard brief, produce work the owner judges
in the same class as the accepted benchmarks? Scores answer a
different question and never substitute for that judgment.

## Prerequisites (all of them, or the run does not count)

- A fresh account or a fresh machine profile: new agent
  account, or a clean user profile with no prior skill
  install, no taste profile, no project memory, no saved
  verdicts. A wiped folder inside the author's own account is
  not fresh; the history leaks through the account.
- Clean one-command install from the public route, exactly as
  a stranger runs it:

  ```bash
  git clone https://github.com/faudzanulhakim/slopbane.git
  cd slopbane
  python3 install.py
  ```

  No hand-copied skill folder, no generic skill installer, no
  flags the README does not lead with, no files copied from
  the author's machine to "help it along". If the one command
  needs help, that is the first finding of the run.
- The installer output is captured verbatim. It must end in
  its own verification PASS naming all 13 entries; a non-zero
  exit or a missing entry stops the run as an install failure,
  recorded as such, not worked around.
- A new agent session after install, so the skills load the
  way they load for a stranger. Testing inside the session
  that ran the installer proves nothing about discovery.

## Verify registration before building anything

- Open the agent's skill or slash menu and confirm all 13
  entries are registered and invocable: `/slopbane`,
  `/slopbane-start`, and the rest through `/slopbane-lite`,
  in whatever form that agent surfaces them. Count them; do
  not eyeball "looks complete".
- Invoke `/slopbane-lite` once and confirm lite mode answers
  from its own reference. An entry that lists but does not
  load is an install defect, not a test inconvenience.
- Record agent, version, operating system, install command,
  and the entry count in the run record. A result without its
  environment cannot be compared with the next run.

## The standard brief (fixed, so runs stay comparable)

Two builds, same wording every run, pasted as-is:

1. One landing page: a short product brief with a named
   product, audience, and one primary action, no style
   adjectives, no reference links, no palette. The brief a
   stranger would actually type, not a spec in disguise.
2. One dashboard: a short brief naming the data, who reads
   it, and the decision it supports. Realistic field names
   and value ranges, no layout instructions.

Keep the exact brief text in the run record and reuse it
across runs. Changing the brief between runs destroys the
comparison; a harder brief is a new test series, named as
one. Rotate the product domain between release cycles if the
old brief starts passing by memory of past fixes, and record
the rotation.

## No coaching (the rule that makes the test mean anything)

- Nothing beyond the brief: no hints about references to
  research, no "remember the critique loop", no corrections
  mid-build, no answering the agent's clarifying questions
  with more than a stranger would say. Delegation words the
  skill already understands are allowed; new instruction is
  not.
- If the agent stalls, asks for something a stranger could
  not supply, or needs a file only the author has, the run
  records the stall where it happened. Rescuing the run
  converts evidence into theatre.
- The owner does not pick the direction during the test. The
  fresh agent's own direction process is part of what is
  being measured; an owner-picked direction measures the
  owner.
- One run, one attempt per surface. Re-rolling until a build
  looks good and reporting the best is selection, not
  testing. A failed build stays in the record beside any
  retry, labeled as a retry.

## Evidence required (a run without evidence did not happen)

- Screenshots of both builds at desktop width (1440px) and
  mobile width (390px), first viewport plus full page,
  captured from the rendered build, not recreated.
- The gate and probe output the agent itself produced:
  detector result, ship gate verdict, and for the dashboard
  the rendered probe output where the loop calls for it.
  Missing output is recorded as missing; "it probably ran"
  is not evidence.
- The install verification line and the registered-entry
  count from the registration check.
- The owner's verdict, in the owner's words, per build:
  accepted as benchmark class, or rejected with the reason
  named the way the owner names it. The verdict is recorded
  before any fix discussion starts.

## Pass criteria (the eye decides, the numbers testify)

- A build passes when the owner judges it in the same class
  as the accepted benchmarks: it looks like itself, carries
  a physical structure, and does not read as a generated
  template at first glance. That judgment is the criterion.
- Detector score, gate PASS, and probe numbers are supporting
  evidence. A gate-green build the owner rejects is a failed
  run with good numbers, and is recorded exactly that way.
  A build the owner accepts with a waived finding is a pass
  with the waiver named.
- Both surfaces are judged separately. A landing pass does
  not cover a dashboard failure; the two surfaces fail in
  different ways and the record keeps them apart.
- Install and registration are pass/fail on their own: 13
  entries verified and invocable, or the run fails before
  design quality is even reached.

## Recording failure (negative examples are the yield)

- Every rejected build becomes a negative example in the
  reference dataset (see `references/reference-dataset.md`):
  entry with the brief, environment, screenshots, gate and
  probe output, the owner's rejection words, and the traits
  that made it read as generated. A failure that is not
  recorded will be re-earned next release.
- Record which layer failed: install,
  registration, direction, structure, finish, states, copy,
  or motion. Fixes land at the layer that failed; a
  structure failure polished at the finish layer is how the
  same rejection repeats.
- Fixes made because of a run cite the run record. The next
  fresh run, not the author's warm machine, is what proves
  the fix reached strangers.

## Frequency

- Before every release that changes install, routing,
  references, or gates. A release that only touches docs may
  cite the last run, naming its date.
- Periodically between releases when the skill changes
  weekly: at least one run per release cycle, so drift is
  caught while the cause is still findable.
- After any field report of a stranger's bad first build,
  before answering it: reproduce first, explain second.

## What this test does not prove

- It does not prove every agent, operating system, or model
  behaves the same. One fresh run covers one combination;
  claims name the combination tested.
- It does not prove the skill works for every product
  domain. Two briefs sample two surfaces; a commerce or docs
  claim needs its own run.
- It does not prove durability: upgrades over an old install,
  taste-profile growth over months, and long-project drift
  are separate questions with separate evidence.
- It does not prove a build cannot read as generated to a
  different viewer. It proves the owner, on that day, judged
  that build benchmark class. That is the strongest claim
  the evidence carries, and the report says no more than
  that.
