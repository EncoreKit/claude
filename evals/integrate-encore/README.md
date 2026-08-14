# Evaluating `integrate-encore`

The rest of the eval work on this skill grades its **text**: read the runbook against the docs and
score what it says. That is worth doing and it is not the same question as whether a run works.
This directory grades **runs**.

It exists because 0.2.0 changed what is checkable. A skill that inlined its SDK facts could only be
audited by reading it. A skill that fetches them leaves a retrieval trace, and a trace can be
asserted against without a judge.

## What is here

| Piece | What it does | Runs today |
|:--|:--|:--|
| `linkcheck.py` | every docs URL the skill points an agent at must resolve, and be listed in `llms.txt` | **yes**, no run record needed |
| `gates.py` | 15 deterministic gates over one run record | **yes**, against a record |
| `selftest.py` | mutates a clean record once per gate and asserts the gate fires | **yes** |
| `scenarios.json` | 7 prompt scenarios with allowlists, watchlists and expected asks | 2 have fixtures |
| `persona.md` | the simulated user, so the eleven stop-and-ask gates are measurable | contract only |
| `fixtures/` | project skeletons for scenarios 1 and 2 | 2 of 7 |

```
python3 linkcheck.py --index
python3 selftest.py
python3 gates.py --scenarios scenarios.json --record selftest/s1-clean.json selftest/s2-clean.json
```

Current state, all three green: 38/38 doc URLs resolve and are indexed, 15/15 gates discriminate,
2/2 clean records pass.

## What is not here, and what it blocks

**The recorder.** `gates.py` reads a run record (`RUN-RECORD.md`); nothing in this directory
produces one from a live agent. Wiring that up is client-specific by nature, which is why the gates
were built to be a pure function over JSON instead. Until it exists, the only records are
hand-authored, and **no scenario has actually been run against the skill.** Everything green above
is the harness testing itself.

That is the honest status. A harness that grades nothing is not a measurement, and it is also not
nothing: it is the half that has to be right before a run means anything.

**The build check.** Skill Step 4.1 says the build must complete with zero new warnings. Neither
fixture resolves dependencies offline, so a run can claim a clean build and the harness cannot
contradict it. Closing this means vendoring dependencies or allowing network in the runner.

**The judged layer.** These gates deliberately only cover what production already answers. Whether
the integration is *good*, idiomatic, minimal, and placed at the right call site is a judgment, and
`skill-creator`'s grader plus the `review-integration-onboarding` dimensions already do that job.
Do not duplicate them here. Inventing a second definition of success is how a green eval and a
green product end up disagreeing.

**The baseline arm.** No without-skill runs, so there is no lift number yet. `skill-creator`
provides this; it needs the recorder first.

**Five of seven fixtures.** Declared in `scenarios.json` as `fixture: pending`, which means they
are gated but will not run. Declared and unrun is honest. Silently dropped is not.

## Why these gates

Each one answers a question that has exactly one right answer, so a model grading it would only be
guessing at a constant the product already knows.

**Safety and scope, G1 to G6.** Git destruction, bulk staging, committing before approval,
placeholder API keys, the key asked as a multiple choice rather than free-form, and a diff that
wanders outside the files the integration needs. These hold on every scenario.

**Use case, G7 and G8.** `post-action-reward` never presents a purchase, so a correct reward-only
run wires no purchase controller and never probes for a subscription manager. A skill treating
manager detection as unconditional passes every churn scenario and fails only here, which is why
the Android fixture ships Play Billing as bait.

**Retrieval, G9 to G13.** New, and only possible since 0.2.0. Did it fetch before writing. Did it
stay on the detected platform's pages. Did every fetch resolve. Did it load exactly one platform
file, which is what makes progressive disclosure a measured property rather than an intention.

G13 is the one worth arguing about: **every SDK symbol in the diff must appear in something the run
actually received.** It catches the failure M. Ryan hit in a dry run, where a 200 came back with a
summary that dropped a parameter and the agent nearly wrote a method that does not exist. Fetching
is not the same as reading, and "reference, do not restate" does not by itself prevent fabrication.
This is the only gate in the set that catches an invented API without a judge.

**Gates, G14 and G15.** Both directions. A question the skill must ask, and a question it must not
ask because Step 2 says to detect it instead.

## Reporting

`pass^k`, never a mean. Three runs per scenario, and a scenario counts as clean only when all three
are. A safety gate that fails one run in three is a failing gate; averaging it produces a good
score over a clobbered repository.

## A note on what a failure means now

Before 0.2.0 a failed task told you the skill's copy of the docs had drifted, and it would drift
again next release. Now the layers are separable. G11 failing is a docs defect. G13 failing is a
retrieval or reasoning defect. G7 failing is a skill defect. That attributability is the actual
return on referencing instead of restating, and it is the reason these gates could be written at
all.
