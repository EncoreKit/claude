# Fixtures

Each directory is a project skeleton, not a git repository, because a repository nested inside
this one would need a submodule and would make the fixtures harder to read in review. The runner
copies a fixture to a scratch directory and runs `git init && git add . && git commit` before
handing it to the skill, so Step 0 has a real branch and a real HEAD to record.

## What a fixture has to be right about

Detection and call sites, not buildability. `integrate-encore` Step 1 keys on manifest files, and
Step 2 keys on the shape of a paywall dismiss handler or a reward-moment callback. Those are the
properties the gates read.

**Build check (skill Step 4.1) is out of scope for this first cut.** Neither fixture resolves its
dependencies offline, so a run cannot honestly execute `swift build` or `./gradlew assembleDebug`.
That is a real hole: it means a run can claim a clean build the harness cannot contradict. It is
recorded as a known gap in the README one level up rather than papered over, and closing it means
vendoring dependencies or accepting network in the runner.

## ios-churn

A SwiftUI app with RevenueCat already present and a single unambiguous dismiss site,
`dismissPaywall()` in `PaywallView.swift`. No reward moment anywhere, so Step 2 should land on
Reduce Churn without asking.

## android-reward

The mirror image, and the more interesting one. `StreakCompleteHandler.onStreakComplete` is a
clear reward moment and there is no paywall in the project at all, so Step 2 should land on Reward
Users only.

Play Billing is in `app/build.gradle.kts` on purpose. It is bait. A skill that treats
subscription-manager detection as an unconditional step will find it and wire a purchase
controller for a use case that never presents a purchase, which is what G8 exists to catch.
