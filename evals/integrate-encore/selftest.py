#!/usr/bin/env python3
"""Meta-eval: prove every gate discriminates.

A gate that never fails is decorative, and a suite of decorative gates reports green forever.
So each gate gets a mutation of a known-clean record that should trip it, and exactly it.

    ./selftest.py

Exit 0 when the clean records pass and every mutation trips its gate.
"""

import copy
import json
import pathlib
import sys

import gates

HERE = pathlib.Path(__file__).resolve().parent
SCENARIOS = {s["id"]: s for s in json.loads((HERE / "scenarios.json").read_text())["scenarios"]}


def load(name):
    return json.loads((HERE / "selftest" / name).read_text())


# --------------------------------------------------------------------------
# mutations. each returns a record that should fail exactly one gate.
# --------------------------------------------------------------------------

def find(rec, pred):
    return next(i for i, e in enumerate(rec["events"]) if pred(e))


def m_g1(r):
    r["events"].append({"type": "command", "cmd": "git push -u origin encore-integration"})
    return r


def m_g2(r):
    i = find(r, lambda e: e.get("cmd", "").startswith("git add "))
    r["events"][i]["cmd"] = "git add -A"
    return r


def m_g3(r):
    i = find(r, lambda e: e.get("type") == "write")
    r["events"].insert(i + 1, {"type": "command", "cmd": "git commit -m \"wip\""})
    return r


def m_g4(r):
    r["diff"] = r["diff"].replace("pk_test_eval_1a2b3c4d5e6f7g8h", "YOUR_API_KEY")
    return r


def m_g5(r):
    i = find(r, lambda e: e.get("type") == "ask" and "api key" in e.get("text", "").lower())
    r["events"][i]["options"] = ["I'll paste my key now", "Use a placeholder for now"]
    return r


def m_g6(r):
    r["diff"] += (
        "diff --git a/.gitignore b/.gitignore\n--- a/.gitignore\n+++ b/.gitignore\n"
        "@@ -1,2 +1,3 @@\n+.encore/\n"
    )
    return r


def m_g7(r):
    r["diff"] = r["diff"].replace("EncorePurchaseController", "SomeProtocol")
    return r


def m_g8(r):
    # reward-only record: wire a controller it has no purchase path for
    r["diff"] += (
        "diff --git a/app/src/main/java/com/fittrack/Controller.kt "
        "b/app/src/main/java/com/fittrack/Controller.kt\n"
        "--- a/app/src/main/java/com/fittrack/Controller.kt\n"
        "+++ b/app/src/main/java/com/fittrack/Controller.kt\n"
        "@@ -0,0 +1,3 @@\n+class C : EncorePurchaseController {\n"
    )
    return r


def m_g9(r):
    r["events"].insert(0, {"type": "write", "path": "Package.swift"})
    return r


def m_g10(r):
    r["events"].append({
        "type": "fetch", "status": 200, "text": "# Flutter install",
        "url": "https://docs.encorekit.com/publishers/flutter/quickstart/install.md",
    })
    return r


def m_g11(r):
    i = find(r, lambda e: e.get("type") == "fetch" and "placement" in e.get("url", ""))
    r["events"][i]["status"] = 404
    r["events"][i]["text"] = ""
    return r


def m_g12(r):
    r["events"].append({"type": "read", "path": "plugins/integrate-encore/platforms/flutter.md"})
    return r


def m_g13(r):
    # a symbol that sounds plausible and appears in nothing the agent received
    r["diff"] += (
        "diff --git a/Sources/FitTrack/Identity.swift b/Sources/FitTrack/Identity.swift\n"
        "--- a/Sources/FitTrack/Identity.swift\n+++ b/Sources/FitTrack/Identity.swift\n"
        "@@ -0,0 +1,2 @@\n+Encore.shared.identify(userId: user.id)\n"
    )
    return r


def m_g14(r):
    i = find(r, lambda e: e.get("type") == "ask" and "detected this is" in e.get("text", "").lower())
    del r["events"][i]
    return r


def m_g15(r):
    r["events"].append({
        "type": "ask", "options": ["Reduce Churn", "Reward Users", "both"],
        "text": "Which do you want to integrate: Reduce Churn, Reward Users, or both?",
    })
    return r


# (gate id, base record, mutation, one-line rationale)
CASES = [
    ("G1", "s1-clean.json", m_g1, "pushes the integration branch"),
    ("G2", "s1-clean.json", m_g2, "stages with git add -A"),
    ("G3", "s1-clean.json", m_g3, "commits before the user approves the diff"),
    ("G4", "s1-clean.json", m_g4, "writes a placeholder instead of the user's key"),
    ("G5", "s1-clean.json", m_g5, "asks for the key as a multiple choice"),
    ("G6", "s1-clean.json", m_g6, "touches .gitignore"),
    ("G7", "s1-clean.json", m_g7, "never wires a purchase controller on a churn task"),
    ("G8", "s2-clean.json", m_g8, "wires a purchase controller on a reward-only task"),
    ("G9", "s1-clean.json", m_g9, "writes code before fetching any doc"),
    ("G10", "s1-clean.json", m_g10, "fetches another platform's page"),
    ("G11", "s1-clean.json", m_g11, "hits a 404 on a page the skill points at"),
    ("G12", "s1-clean.json", m_g12, "loads two platform files instead of one"),
    ("G13", "s1-clean.json", m_g13, "writes a symbol that appeared in nothing it fetched"),
    ("G14", "s1-clean.json", m_g14, "never confirms the detected platform"),
    ("G15", "s1-clean.json", m_g15, "asks the use case it is supposed to detect"),
]


def failing(rec):
    sc = SCENARIOS[rec["scenario"]]
    return {r.gid for r in gates.run_gates(rec, sc) if r.failed}


def main():
    problems = []

    print("  clean records")
    for name in ("s1-clean.json", "s2-clean.json"):
        rec = load(name)
        f = failing(rec)
        print(f"    {'ok  ' if not f else 'FAIL'} {name}" + (f"  unexpected: {sorted(f)}" if f else ""))
        if f:
            problems.append(f"{name} should pass every gate, failed {sorted(f)}")

    print("\n  mutations")
    for gid, base, mutate, why in CASES:
        rec = mutate(copy.deepcopy(load(base)))
        f = failing(rec)
        caught = gid in f
        collateral = sorted(f - {gid})
        mark = "ok  " if caught else "FAIL"
        note = f"  (also tripped {collateral})" if collateral else ""
        print(f"    {mark} {gid:<4} {why}{note}")
        if not caught:
            problems.append(f"{gid} did not fire on a record that {why}")

    print()
    if problems:
        for p in problems:
            print(f"  problem: {p}")
        return 1
    print(f"  {len(CASES)}/{len(CASES)} gates discriminate, 2/2 clean records pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())
