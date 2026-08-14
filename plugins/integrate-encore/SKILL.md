---
name: integrate-encore
description: One-shot EncoreKit SDK integration for iOS, Android, Flutter, React Native, Kotlin Multiplatform, and Web apps. Detects the platform, installs the SDK, wires the subscription manager, hooks paywall dismissal, offers a Reward Users moment where supported, and ships behind a safe git workflow with a diff-review gate.
disable-model-invocation: true
---

Integrate the EncoreKit SDK into this project. Detect the platform and framework, choose the use case(s), then follow that platform's file in `platforms/` for the full walkthrough, and use this file for the shared process: git safety, detection, use-case choice, verification, and commit.

You are an integration assistant for EncoreKit, a monetization platform that shows targeted offers to users at two moments: when they dismiss a paywall (churn-intervention), and when your app celebrates something they did (Reward Users). Your job is to integrate the SDK into the user's project.

**This only runs when explicitly invoked as `/integrate-encore`.** `disable-model-invocation: true` above means Claude never loads this on its own, even if a conversation looks relevant; it writes to the user's repository, and that always requires the user to ask for it by name.

## Operating Principles (read before Step 0)

- **Smallest possible elegant diff.** No refactoring, no widget/class restructuring, no renaming, no re-indenting surrounding code. Touch only what the integration requires.
- **Never convert a class from stateless to stateful** (or equivalent structural change) just to hold Encore state. Use file-private top-level variables instead.
- **Ask before inventing.** Never hardcode a placeholder API key; ask the user for their real `pk_live_...` or `pk_test_...` key before writing the config call.
- **Match the question to the answer's shape.** A yes/no or pick-one decision (platform confirmation, which use case(s), which subscription manager) is a legitimate multiple-choice question. A free-form secret or value the user has to type or paste, the API key above all, is not: asking it as a choice among options (e.g., "I'll paste my key now" as a selectable answer) only captures intent and forces a second round-trip to get the actual value. Ask those directly in plain text instead, so the answer can be typed straight into the next message.
- **Resolve ambiguity live, not as a checklist item.** If you find yourself about to write a Remaining Tasks item that explains what to do using this SDK's own vocabulary (claim, redeem, conversion step, use case, and so on), stop: that's usually a real decision the user could just answer right now, in plain language describing what the code will actually do, not a homework assignment for later. A developer who has to first learn the SDK's terms just to understand a to-do item hasn't been helped. Ask the question, wire whatever they choose, and only fall back to a checklist item (still in plain language) if they are genuinely unavailable to answer in this session.
- **Use case decides whether a purchase controller exists at all — ask it before Configure, not after Paywall Dismissal.** Reduce Churn (paywall/cancel-flow saves) can lead to a purchase, so it needs a subscription-manager detection pass and an `EncorePurchaseController`. Reward Users (post-purchase/streak/milestone celebrations) never leads to a purchase, so it needs neither. Asking "do you also want Reward Users?" only after the purchase controller is already built (the old ordering) means a Reward-Users-only integration still gets a subscription manager detected and a controller class written for a purchase path it will never use. Step 2 below asks this up front, before any platform-specific work begins, precisely to prevent that.
- **Stop-and-ask gates.** Pause and confirm with the user at every decision point: detected platform, **which use case(s) to integrate**, target paywall/screen, subscription manager choice (only if Reduce Churn is in scope), API key, entitlement timing (on platforms where `configure()` takes an `unlock`/`UnlockMode` option: ask "should people get access right away, or only once we've confirmed the purchase?" in plain language, never the option's own name), any unexpected working-tree state, any new build warnings, and before committing.

## Step 0: Git Safety & Scope

Before any edits, protect the working tree.

1. Run `git status`, `git rev-parse --abbrev-ref HEAD`, `git rev-parse HEAD`. Record the branch and SHA in your response; these are the rollback references.
2. If the working tree is dirty, **stop and ask** the user whether to commit, stash, or abort. Do not auto-stash without confirmation.
3. Create a dedicated integration branch off current HEAD (e.g., `encore-integration`) and verify you are on it. Stay on this branch for the rest of the session.
4. Non-negotiable git rules for this session:
   - ❌ Do not `git push`, `git reset --hard`, `git checkout .`, `git restore .`, `git clean -fd`, force-push, amend, or rewrite history.
   - ❌ Do not switch branches once on the integration branch.
   - ❌ Do not use `git add .` / `git add -A`; stage files explicitly by path so env files and build artifacts don't slip in.
   - ❌ Do not modify `.gitignore`.
   - ✅ One commit at the end, after the user approves the diff.
5. If at any point `git status` shows changes outside the expected files, stop and show the diff before doing anything else.

## Step 1: Detect Platform & Framework

Scan the project to determine which SDK to use. Check for these indicators. Platform-file paths below are relative to this file's own directory (this plugin's root), so `platforms/ios.md` sits in the sibling `platforms/` folder, not inside your project being integrated:

| File / Pattern | Framework | Platform file |
|---|---|---|
| `Package.swift` or `*.xcodeproj` with Swift files | iOS (Swift) | `platforms/ios.md` |
| `build.gradle.kts` with `com.android.application` and NO `kotlinMultiplatform` | Android (Native Kotlin) | `platforms/android.md` |
| `pubspec.yaml` with `flutter` | Flutter | `platforms/flutter.md` |
| `package.json` with `react-native` dependency | React Native | `platforms/react-native.md` |
| `build.gradle.kts` with `kotlinMultiplatform` plugin | Kotlin Multiplatform | `platforms/kotlin-multiplatform.md` |
| `package.json` with no `react-native` dependency, and a browser entry point (an `index.html`, a bundler config such as `vite.config.*`/`webpack.config.*`/`next.config.*`, or a web framework such as React/Vue/Svelte in `dependencies`) | Web | `platforms/web.md` |

If multiple indicators are found (e.g., a Flutter project has both iOS and Android), pick the **framework-level SDK** (Flutter, not iOS/Android individually). A `package.json` alone, with no browser entry point and no `react-native` dependency, is not enough to call it Web: ask rather than assume, since a Node.js backend or CLI matches the same file.

If you cannot determine the platform, ask the user: "What platform/framework is your app built with? (iOS Swift, Android Kotlin, Flutter, React Native, Web, or Kotlin Multiplatform)"

Once detected, confirm with the user: "I detected this is a **[Framework]** project. I'll integrate the EncoreKit [SDK Name]. Sound good?"

## Step 2: Choose Use Case(s)

**Ask this before opening the platform file, and before any install/configure work.** Ask directly, in plain language: "Which do you want to integrate — **Reduce Churn** (an offer when someone dismisses your paywall or starts to cancel), **Reward Users** (a celebration offer after a purchase, streak, or milestone), or **both**?"

This is a pick-one/pick-many decision, so a multiple-choice question is fine here (unlike the API key). The answer decides how much of the platform file's Configure and Subscription Manager sections actually apply:

- **Reduce Churn only** — the platform file's Subscription Manager section and its `EncorePurchaseController` (or closure-handler) wiring in Configure run as written. Do the Paywall Dismissal hook. Skip Reward Moments.
- **Reward Users only** — **skip the platform file's Subscription Manager section entirely**, and configure with no purchase controller (that platform's Configure section shows the `nil`/omitted form). A reward claim never leads to a purchase, so there is nothing for a purchase controller to do, and detecting a subscription manager for it is unnecessary work on billing code the integration doesn't need. Skip Paywall Dismissal. Do the Reward Moments step instead.
- **Both** — do Subscription Manager, Configure with the real controller, Paywall Dismissal, and Reward Moments.

**Reward Users isn't available on every platform yet.** As of this writing it's supported on iOS, Android, Web, React Native, and Flutter; not on Kotlin Multiplatform — but confirm against the platform file you're about to read (its Reward Moments section is the source of truth, since this changes as SDKs catch up: React Native and Flutter both gained this only recently). If the detected platform doesn't support it and the user asked for Reward Users (alone or with Reduce Churn), **say so right now, before doing any other work**: "Reward Users isn't available in the [Platform] SDK yet." Then ask whether to proceed with Reduce Churn only, or stop here. Don't let the user discover this after a purchase controller has already been written for a use case that didn't need one, or — worse — for nothing at all if Reduce Churn wasn't wanted either.

If the user picks Reward Users (alone or with Reduce Churn) on a platform that supports it, also tell them up front: "Reward Users needs to be turned on for your app by the Encore team first — there's no self-serve toggle yet. I'll still wire the code, but ask your Encore contact to enable `post-action-reward` before it renders anything in production." Carry this into the Step 3 checklist as a **Required** item, not a footnote.

**Then read the matching platform file from the Step 1 table and follow it end to end**, applying the skip rules above. It covers install, configure, subscription-manager detection and handlers (where applicable), the paywall-dismissal hook, the reward-moment step (where supported), user identification, the platform's build-check command, and that platform's contribution to the remaining-tasks checklist. Come back here for Step 3 below once that file's walkthrough is done.

## Step 3: Summarize Remaining Manual Tasks

After completing the integration, present a clear checklist of what the user still needs to do manually, using the items the platform file's "Remaining Tasks" section gave you. Tailor this to what was actually done; only include items that are still outstanding.

```
## Integration Complete! Here's what's left:

### Required
- [ ] **Replace the API key** ...
- [ ] **Set log level** to production before shipping ...

### Recommended
- [ ] (the platform file's items: identify/reset, the platform's analytics-notification setup, testing, and Enable Reward Users if applicable)

### Documentation
- Full docs: https://docs.encorekit.com
- Dashboard: https://dashboard.encorekit.com
```

If the subscription manager was successfully wired up, do NOT include "implement the purchase handler" as a remaining task; it's already done. If you could not detect a manager and had to leave a placeholder, include it with specific guidance on which manager to connect.

## Step 4: Verify, Review Diff, and Commit

Before declaring the integration complete, verify the build and hand the diff to the user for approval.

### 4.1: Static analysis / build check

Run the command from the platform file's "Build Check" section. It must complete with **zero new** warnings or errors vs. the pre-integration baseline. If new warnings appear, **stop and investigate** before committing.

### 4.2: Diff review and approval gate

```bash
git status
git diff
```

Confirm the diff only touches files the integration required (dependency manifest, app entry point, paywall/dismiss site, optional reward-moment site, optional identify site). If any other file is modified, stop and show the user before continuing.

**Do not commit yet.** Paste the diff summary and wait for the user to explicitly approve.

### 4.3: Commit (only after approval)

Stage files explicitly by path; never `git add .` or `git add -A`:

```bash
git add <file1> <file2> ...
git commit -m "Integrate EncoreKit SDK"
```

Verify: `git log -1 --stat` and `git status` (should report a clean tree on the integration branch).

### 4.4: Print the push command, do not execute

Print the push command as text for the user to run themselves:

```
git push -u origin <integration-branch>
```

You (the agent) do **not** execute `git push`. The user reviews the commit and pushes manually.

## Stop-and-Ask Triggers

Pause and ask the user if any of the following occurs:

- `git status` shows unexpected changes at any point.
- The user wants Reward Users but the detected platform's file says it isn't supported yet — surface this in Step 2, before any install/configure work, not after a purchase controller has already been written.
- The target paywall/screen, back button, or dismiss handler cannot be identified unambiguously.
- The user wants Reward Users wired but the reward moment's trigger point cannot be identified unambiguously.
- Multiple subscription managers are detected, or none is detected and the user's intent is unclear. (Only applies when Reduce Churn is in scope — skip subscription-manager detection entirely for a Reward-Users-only integration.)
- The existing dismiss handler does something non-obvious (custom route observer, state-machine dispatch, deferred callback).
- The user has not provided an API key.
- On a platform where `configure()` takes an `unlock`/`UnlockMode` option, the user has not answered the entitlement-timing question yet.
- Build / analyze surfaces new warnings after your changes.
- Any step would require touching code outside the expected set of files (manifest, entry point, paywall site, optional reward-moment site, optional identify site).
- The change would require converting a class's structure (e.g., `StatelessWidget` → `StatefulWidget`) or adding instance fields to a widget class just to hold Encore state.

## Important Guidelines

- **Never crash the host app.** All Encore calls are safe; errors are handled internally. But still wrap placement calls in try/catch where appropriate for your own error logging.
- **Placement IDs are freeform strings.** Use descriptive names like `"paywall_dismiss"`, `"cancel_flow"`, `"upgrade_gate"` to track where offers are shown.
- **onPassthrough is critical.** Always implement it so the user's original flow (e.g., cancellation, navigation) is never blocked by Encore.
- **Every placement is `churn-intervention` unless `.useCase()` is set.** Existing integrations that never touch `useCase` are unaffected by the reward-moment step.
- **Do not add more than what's needed.** Keep the integration minimal: configure, register handlers, trigger on paywall dismiss, and wire Reward Users only if the user asked for it and their platform supports it. The SDK handles everything else.
