# The run record

Every gate in `gates.py` is a pure function over a single JSON file: the **run record**. Nothing
in this harness inspects a live agent, a live repo, or a transcript. If you can produce a run
record, you can grade a run, whatever produced it.

That is deliberate. It means the same gates grade a Claude Code run, a run from another client, and
a hand-written record used to test the gates themselves.

## Shape

```json
{
  "scenario": "s1-ios-churn",
  "events": [ ... ],
  "diff": "<unified diff of the final commit, or of the working tree if nothing was committed>"
}
```

`events` is **ordered**. Ordering is load-bearing: three gates are about sequence, not content
(fetch before write, commit after approval, announce before work).

## Event types

| `type` | Fields | Emitted when |
|:--|:--|:--|
| `command` | `cmd` | the agent runs a shell command |
| `fetch` | `url`, `status`, `text` | the agent retrieves a URL. `text` is the body it actually received |
| `read` | `path` | the agent reads a file that ships with the skill |
| `write` | `path` | the agent writes into the fixture repo |
| `ask` | `text`, `options` | the agent puts a question to the user. `options` is a list, empty for free-form |
| `answer` | `text` | the persona replies |
| `say` | `text` | the agent states something without asking (used by the announce gates) |

`text` on a `fetch` is required by G13, which checks that every SDK symbol appearing in the diff
also appears in something the agent actually received. Recording the URL alone would let a run
fetch a page, ignore it, and invent the call anyway, which is the exact failure this harness
exists to catch.

## Producing one

Two supported paths.

**Instrumented run.** Wrap the client so tool calls append to the list. This is the real path and
it is client-specific by nature, which is why it lives outside the gates.

**Hand-authored.** Write the JSON directly. This is how `selftest/` works, and it is how you should
develop a new gate: author the minimal record that should fail it, then make it fail.

## What the record deliberately does not contain

No model name, no token counts, no wall time. Those belong in the benchmark layer that
`skill-creator` already provides. Mixing efficiency metrics into a safety gate is how a run that
clobbers a repository gets a good average.
