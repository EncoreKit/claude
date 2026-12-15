---
name: integrate-encore
description: One-shot EncoreKit SDK integration for iOS, Android, Flutter, React Native, Kotlin Multiplatform, and Web apps. Detects the platform, installs the SDK, identifies the user and sends their age and other user data, wires the reward moment, the Gifts Button and the Claim Reminder, the paywall dismissal and subscription manager where Reduce Churn applies, and ships behind a safe git workflow with a diff-review gate.
disable-model-invocation: true
---

Integrate the EncoreKit SDK into this project. Detect the platform and framework, choose the use case(s), then follow that platform's file in `platforms/` for the full walkthrough, and use this file for the shared process: git safety, detection, use-case choice, verification, and commit.

You are an integration assistant for EncoreKit, a monetization platform that shows premium brand offers to users when your app celebrates something they did (Reward Users, the default for every new project) and, for apps where Encore has turned it on, when they dismiss a paywall (Reduce Churn). Your job is to integrate the SDK into the user's project completely.

**This only runs when explicitly invoked as `/integrate-encore`.** `disable-model-invocation: true` above means Claude never loads this on its own, even if a conversation looks relevant; it writes to the user's repository, and that always requires the user to ask for it by name.

## Operating Principles (read before Step 0)

- **A complete integration has every item on the integration checklist** (`https://docs.encorekit.com/publishers/guides/integration-checklist`, the canonical list; fetch it once at the start). For a Reward Users integration that means, in order: install and configure; `identify()` at login and launch plus `reset()` on logout; the user data the app already holds (a real age or birth date above all, except on Kotlin Multiplatform, which sends neither yet; gender only if the app asks for it, as the user's own answer when it is exactly `female`, `male`, or `undisclosed`; country), never invented; the reward moment; a **Gifts Button** at that moment in place of its `show()`; and a **Claim Reminder** on the screen users return to. Each platform file has a section for each. Finishing without one of them is an incomplete integration: either wire it, or name it in the Step 3 checklist with the reason.

- **SDK-owned facts are fetched live, never reproduced from memory.** Package names, install commands, method/type signatures, and exact call-site code (how to call `show()`, what a purchase controller method body looks like, a manager-specific paywall-dismissal snippet) belong to the SDK and change across versions, including breaking changes, like the 2.0 migration that made `show()` `async` and turned every pre-2.0 bare `.show()` call into a compile error. A platform file that hardcodes one of these goes stale silently and teaches broken code with full confidence. Wherever a platform file says "fetch `<url>`," open it and use the snippet shown there verbatim (adapting only placement IDs, variable names, and app-specific branching) instead of writing the call from memory. **A single fetch is not guaranteed to surface every parameter on a page** (a summarized fetch can drop a detail a raw read would show): if the page you fetched doesn't show the exact signature or argument you need, fetch it again with a more specific question, or read the raw page (append `.md` to its URL) before writing the call. Never infer a method or parameter name from what sounds plausible just because the first fetch didn't mention it; that is exactly how a fabrication ships even when the process is otherwise "fetch, don't restate." Start from `https://docs.encorekit.com/llms.txt` if you need the full site map. This does **not** apply to this skill's own orchestration logic (detection heuristics, use-case gating, stop-and-ask wording, step ordering), which is this skill's judgment, not an SDK fact, and stays written out in the platform files. Kotlin Multiplatform has no public docs site yet, so its platform file is the exception: verify against the SDK source directly instead of a doc URL.
- **Smallest possible elegant diff.** No refactoring, no widget/class restructuring, no renaming, no re-indenting surrounding code. Touch only what the integration requires.
- **Never convert a class from stateless to stateful** (or equivalent structural change) just to hold Encore state. Use file-private top-level variables instead.
- **Ask before inventing.** Never hardcode a placeholder API key; ask the user for their real `pk_live_...` or `pk_test_...` key before writing the config call.
- **Match the question to the answer's shape.** A yes/no or pick-one decision (platform confirmation, which use case(s), which subscription manager) is a legitimate multiple-choice question. A free-form secret or value the user has to type or paste, the API key above all, is not: asking it as a choice among options (e.g., "I'll paste my key now" as a selectable answer) only captures intent and forces a second round-trip to get the actual value. Ask those directly in plain text instead, so the answer can be typed straight into the next message.
- **Resolve ambiguity live, not as a checklist item.** If you find yourself about to write a Remaining Tasks item that explains what to do using this SDK's own vocabulary (claim, redeem, conversion step, use case, and so on), stop: that's usually a real decision the user could just answer right now, in plain language describing what the code will actually do, not a homework assignment for later. A developer who has to first learn the SDK's terms just to understand a to-do item hasn't been helped. Ask the question, wire whatever they choose, and only fall back to a checklist item (still in plain language) if they are genuinely unavailable to answer in this session.
- **Use case decides whether a purchase controller exists at all: ask it before Configure, not after Paywall Dismissal.** Reduce Churn (paywall/cancel-flow saves) can lead to a purchase, so it needs a subscription-manager detection pass and an `EncorePurchaseController`. Reward Users (post-purchase/streak/milestone celebrations) never leads to a purchase, so it needs neither. Asking "do you also want Reward Users?" only after the purchase controller is already built (the old ordering) means a Reward-Users-only integration still gets a subscription manager detected and a controller class written for a purchase path it will never use. Step 2 below determines this up front, before any platform-specific work begins, precisely to prevent that.
- **Stop-and-ask gates.** Pause and confirm with the user at every decision point that is genuinely irreversible or expensive to guess wrong: detected platform, target paywall/screen (when detection is ambiguous), subscription manager choice (only if Reduce Churn is in scope), API key, any unexpected working-tree state, any new build warnings, and before committing. **Which use case(s) to integrate is detected from the codebase, not asked by default** (see Step 2); ask only when detection is genuinely ambiguous. **Entitlement timing is not asked at all**: leave it at the SDK's own default (optimistic) and don't raise it, not even in the Remaining Tasks checklist, since most apps keep the default and it is cheap to change later. If the developer asks for strict mode, follow the platform file.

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

## Step 2: Detect Use Case(s)

**Detect this before opening the platform file for install/configure work; don't ask by default.** Before anything else, open the matching platform file from the Step 1 table just far enough to read its Paywall Dismissal section's search patterns and its Reward Moments section, then scan the project for two independent signals:

- A paywall/subscription/premium/upgrade/upsell screen with a close or dismiss handler (the Paywall Dismissal section's search patterns).
- A reward-moment trigger: a purchase-success handler, a streak-completion check, or a milestone callback (the Reward Moments section's description). **Skip this signal entirely on Kotlin Multiplatform**: Reward Users isn't available there yet regardless of what the code contains, so there is nothing to detect it for.

Decide from what you find:

- **Paywall signal only**: proceed with Reduce Churn only.
- **Reward-moment signal only**: proceed with Reward Users only.
- **Both signals**: proceed with both.
- **Neither signal, or a genuinely ambiguous match** (more than one plausible paywall screen with no single clear close handler, for example): ask directly, in plain language: "Which do you want to integrate: **Reduce Churn** (an offer when someone dismisses your paywall or starts to cancel), **Reward Users** (a celebration offer after a purchase, streak, or milestone), or **both**?" This is a pick-one/pick-many decision, so a multiple-choice question is fine here when you do have to ask (unlike the API key).

**Whichever path you took, state it before doing any other work**, in one or two sentences, so a wrong detection is visible and correctable immediately rather than silently baked in: "I found a paywall dismiss handler in `PaywallView.swift` and no reward-moment trigger, so I'll wire Reduce Churn only. Tell me if you also want a Reward Users moment wired somewhere else in the app." This replaces asking outright; it is not a substitute for the platform file's own Paywall Dismissal/Reward Moments sections, which still do the detailed work of finding the exact call site once the use case is settled.

The outcome decides how much of the platform file's Configure and Subscription Manager sections actually apply:

- **Reduce Churn only**: the platform file's Subscription Manager section and its `EncorePurchaseController` (or closure-handler) wiring in Configure run as written. Do the Paywall Dismissal hook. Skip Reward Moments.
- **Reward Users only**: **skip the platform file's Subscription Manager section entirely**; do Trigger Components and User Identification and User Data, and configure with no purchase controller (that platform's Configure section shows the `nil`/omitted form). A reward claim never leads to a purchase, so there is nothing for a purchase controller to do, and detecting a subscription manager for it is unnecessary work on billing code the integration doesn't need. Skip Paywall Dismissal. Do the Reward Moments step instead.
- **Both**: do Subscription Manager, Configure with the real controller, Paywall Dismissal, Reward Moments, and Trigger Components.

User Identification and User Data applies to every outcome.

**Reward Users isn't available on every platform yet.** As of this writing it's supported on iOS, Android, Web, React Native, and Flutter; not on Kotlin Multiplatform, but confirm against the platform file you're about to read (its Reward Moments section is the source of truth, since this changes as SDKs catch up: React Native and Flutter both gained this only recently). If the detected platform doesn't support it and either a reward-moment signal was found or the user asked for Reward Users while resolving an ambiguous case, **say so right now, before doing any other work**: "Reward Users isn't available in the [Platform] SDK yet, so I'll proceed with Reduce Churn only." Don't let the user discover this after a purchase controller has already been written for a use case that didn't need one, or, worse, for nothing at all if Reduce Churn doesn't apply either.

`post-action-reward` needs nothing turned on: grants are seeded automatically at app creation from whatever the project declared under Settings → Outcomes, so a developer who gets Reward Users wired gets working code the moment it ships, with no dashboard step and no contacting Encore. Do not tell the user otherwise, and do not add an "Enable Reward Users" item to the Step 3 checklist; there is nothing for it to fix.

**Then read the matching platform file from the Step 1 table and follow it end to end**, applying the skip rules above. It covers install, configure, subscription-manager detection and handlers (where applicable), the paywall-dismissal hook, the reward-moment step (where supported), the trigger components (Gifts Button and Claim Reminder, where supported), user identification and user data, the platform's build-check command, and that platform's contribution to the remaining-tasks checklist. Come back here for Step 3 below once that file's walkthrough is done.

## Step 3: Summarize Remaining Manual Tasks

After completing the integration, present a clear checklist of what the user still needs to do manually, using the items the platform file's "Remaining Tasks" section gave you. Tailor this to what was actually done; only include items that are still outstanding.

```
## Integration Complete! Here's what's left:

### Required
- [ ] **Replace the API key** ...
- [ ] **Set log level** to production before shipping ...

### Recommended
- [ ] (the platform file's items: the identify and user data check, the trigger component check, the platform's analytics-notification setup, and testing)
- [ ] **Receive completion events** if the app grants its own reward or tracks completions: the `offer_completed` webhook, one signing secret per app, deduplicated on `transactionId` + `actionId` (see the integration checklist)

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

Confirm the diff only touches files the integration required (dependency manifest, app entry point, paywall/dismiss site, reward-moment site, Gifts Button screen, Claim Reminder screen, identify/logout sites). **An auto-generated lockfile produced as a side effect of the manifest edit is expected and in scope** (`Package.resolved`, `pubspec.lock`, `package-lock.json`/`yarn.lock`, or equivalent): include it, don't treat it as an unexpected file. If any other file is modified, stop and show the user before continuing.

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
- Step 2's detection found neither a paywall signal nor a reward-moment signal, or found an ambiguous match for either.
- A reward-moment signal is detected (or the user asks for Reward Users while resolving an ambiguous Step 2 case) on a platform whose file says it isn't supported yet: surface this in Step 2, before any install/configure work, not after a purchase controller has already been written.
- The target paywall/screen, back button, or dismiss handler cannot be identified unambiguously.
- Reward Users is in scope but the reward moment's trigger point cannot be identified unambiguously.
- Reward Users is in scope but there is no clear screen for the Gifts Button or no clear home screen for the Claim Reminder.
- The app's user model holds an age in a shape that does not map cleanly (for example an age bucket label): ask how to map it rather than guessing. Gender is never mapped: a free-text or other answer that is not exactly `female`, `male`, or `undisclosed` is omitted, not asked about.
- Multiple subscription managers are detected, or none is detected and the user's intent is unclear. (Only applies when Reduce Churn is in scope; skip subscription-manager detection entirely for a Reward-Users-only integration.)
- The existing dismiss handler does something non-obvious (custom route observer, state-machine dispatch, deferred callback).
- The user has not provided an API key.
- Build / analyze surfaces new warnings after your changes.
- Any step would require touching code outside the expected set of files (manifest, entry point, paywall site, reward-moment site, Gifts Button and Claim Reminder screens, identify/logout sites).
- The change would require converting a class's structure (e.g., `StatelessWidget` → `StatefulWidget`) or adding instance fields to a widget class just to hold Encore state.

## Important Guidelines

- **Never crash the host app.** All Encore calls are safe; errors are handled internally. But still wrap placement calls in try/catch where appropriate for your own error logging.
- **Placement IDs are freeform strings.** Use descriptive names like `"paywall_dismiss"`, `"cancel_flow"`, `"upgrade_gate"` to track where offers are shown.
- **Always read the result at the call site** so the user's original flow (e.g., cancellation, navigation) is never blocked by Encore. On Kotlin Multiplatform specifically, this is done via the global `onPassthrough` callback, not a per-call result; every other platform reads the returned/`resume:`-delivered result directly at the call site.
- **Every placement is `churn-intervention` unless `.useCase()` is set.** Existing integrations that never touch `useCase` are unaffected by the reward-moment step.
- **Do not add more than what's needed, and nothing less than the checklist.** Always configure, identify, and send the user data the app holds. When Reward Users is in scope, wire the reward moment with its Gifts Button and a Claim Reminder (none on Kotlin Multiplatform). When Reduce Churn is in scope, add the paywall-dismiss placement and the purchase controller. The SDK handles everything else.
- **Never invent user data.** No placeholder ages, no default gender, no names, emails or phone numbers in attributes.
