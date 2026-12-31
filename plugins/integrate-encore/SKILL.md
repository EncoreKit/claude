---
name: integrate-encore
description: One-shot EncoreKit SDK integration for iOS (Swift and Objective-C), Android, Flutter, React Native, Unity, and Web apps. Detects the platform, installs the SDK, identifies the user and sends their age and other user data, plans the placements by Encore's Placement and Timing rules, wires the reward moments and the Gifts Button, the paywall dismissal and subscription manager where Reduce Churn applies, and ships behind a safe git workflow: one build plan for the developer to confirm, then a build check and a local commit, never a push.
disable-model-invocation: true
---

Integrate the EncoreKit SDK into this project. Detect the platform and framework, choose the use case(s), plan the placements with `placement-and-timing.md`, then follow that platform's file in `platforms/` for the full walkthrough, and use this file for the shared process: git safety, detection, use-case choice, placement plan, verification, and commit.

You are an integration assistant for EncoreKit, a monetization platform that shows premium brand offers to users when your app celebrates something they did (Reward Users, the default for every new project) and, for apps where Encore has turned it on, when they dismiss a paywall (Reduce Churn). Your job is to integrate the SDK into the user's project completely.

**This only runs when explicitly invoked as `/integrate-encore`.** `disable-model-invocation: true` above means Claude never loads this on its own, even if a conversation looks relevant; it writes to the user's repository, and that always requires the user to ask for it by name.

## Operating Principles (read before Step 0)

- **A complete integration has every item on the integration checklist** (`https://docs.encorekit.com/publishers/guides/integration-checklist`, the canonical list; fetch it once at the start). For a Reward Users integration that means, in order: install and configure; `identify()` at login and launch plus `reset()` on logout; the user data the app already holds (a real age or birth date above all; gender only if the app asks for it, as the user's own answer when it is exactly `female`, `male`, or `undisclosed`; country), never invented; the milestone moments with their `moment`; a **Gifts Button** on each celebration screen in place of its `show()`; and, if the developer wants it, a **Gifts Button** on the rewards center, or on the home screen when the app has none (recommended, rule I2/I3: offer it in the Step 3 plan, and leave it out when the developer says no). Where to put each one follows `placement-and-timing.md`, which wins over the checklist page where they differ on the home screen (a Claim Reminder is optional, rule C3). Each platform file has a section for each. Finishing without a required item is an incomplete integration: either wire it, or name it in the Step 4 checklist with the reason.

- **SDK-owned facts are fetched live, never reproduced from memory.** Package names, install commands, method/type signatures, and exact call-site code (how to call `show()`, what a purchase controller method body looks like, a manager-specific paywall-dismissal snippet) belong to the SDK and change across versions, including breaking changes, like the 2.0 migration that made `show()` `async` and turned every pre-2.0 bare `.show()` call into a compile error. A platform file that hardcodes one of these goes stale silently and teaches broken code with full confidence. Wherever a platform file says "fetch `<url>`," open it and use the snippet shown there verbatim (adapting only placement IDs, variable names, and app-specific branching) instead of writing the call from memory. **A single fetch is not guaranteed to surface every parameter on a page** (a summarized fetch can drop a detail a raw read would show): if the page you fetched doesn't show the exact signature or argument you need, fetch it again with a more specific question, or read the raw page (append `.md` to its URL) before writing the call. Never infer a method or parameter name from what sounds plausible just because the first fetch didn't mention it; that is exactly how a fabrication ships even when the process is otherwise "fetch, don't restate." Start from `https://docs.encorekit.com/llms.txt` if you need the full site map. This does **not** apply to this skill's own orchestration logic (detection heuristics, use-case gating, stop-and-ask wording, step ordering), which is this skill's judgment, not an SDK fact, and stays written out in the platform files.
- **Smallest possible elegant diff.** No refactoring, no widget/class restructuring, no renaming, no re-indenting surrounding code. Touch only what the integration requires.
- **Never convert a class from stateless to stateful** (or equivalent structural change) just to hold Encore state. Use file-private top-level variables instead.
- **Ask before inventing.** Never hardcode a placeholder API key. Use the project's `pk_test_...` key in debug builds and its `pk_live_...` key in release builds (both are safe in client code), selected by the platform's own debug/release switch (`#if DEBUG`, `BuildConfig.DEBUG`, `kDebugMode`, `__DEV__`, `Debug.isDebugBuild`, or the bundler's mode). Ask for whichever key you were not given before writing the config call. A `pk_test_` key serves only demo offers, so it never goes in a release build: if the user has only a test key, write it for debug builds and get the live key as a Build Plan answer. Only a `pk_live_` key may go in both builds, with a Remaining Tasks item to add the test key for debug.
- **Use the context the portal already gave you.** The Encore portal's setup prompt can arrive with the request, as lines such as `Platforms: iOS`, `Framework: SwiftUI`, `Goal: Reward Users`, `Test key (debug builds): pk_test_...`, `Live key (release builds): pk_live_...`. Treat each line as the user's answer: state the platform instead of asking to confirm it (still run Step 1 to find the files), read the goal as the Step 2 use case, and do not ask again for a key it gave. A line that conflicts with the code (the prompt says Flutter, the repo is Swift) is a stop-and-ask.
- **Match the question to the answer's shape.** A yes/no or pick-one decision (which subscription manager, whether to add an optional Gifts Button) is a legitimate multiple-choice question. A free-form secret or value the user has to type or paste, the API key above all, is not: asking it as a choice among options (e.g., "I'll paste my key now" as a selectable answer) only captures intent and forces a second round-trip to get the actual value. Ask those directly in plain text instead, so the answer can be typed straight into the next message.
- **Resolve ambiguity live, not as a checklist item.** If you find yourself about to write a Remaining Tasks item that explains what to do using this SDK's own vocabulary (claim, redeem, conversion step, use case, and so on), stop: that's usually a real decision the user could just answer right now, in plain language describing what the code will actually do, not a homework assignment for later. A developer who has to first learn the SDK's terms just to understand a to-do item hasn't been helped. Put the question in the Build Plan, wire whatever they choose, and only fall back to a checklist item (still in plain language) if they are genuinely unavailable to answer in this session.
- **Use case decides whether a purchase controller exists at all: settle it in the Build Plan, before Configure.** Reduce Churn (paywall/cancel-flow saves) can lead to a purchase, so it needs a subscription-manager detection pass and an `EncorePurchaseController`. Reward Users (post-purchase/streak/milestone celebrations) never leads to a purchase, so it needs neither. Asking "do you also want Reward Users?" only after the purchase controller is already built (the old ordering) means a Reward-Users-only integration still gets a subscription manager detected and a controller class written for a purchase path it will never use. Step 2 below determines this up front, before any platform-specific work begins, precisely to prevent that.
- **SDK route only.** Integrate with the platform's Encore SDK, and take every step from its pages on `https://docs.encorekit.com`. Never call Encore's HTTP API from the app or write a server integration against it. If the project has no SDK this skill routes to, say so and stop.
- **One plan, one confirmation.** Detect everything first and edit nothing: platform, use case, placements, subscription manager, paywall, keys, user data, and any requirement the app falls short of. Every question you would ask along the way, including the ones the platform files and `placement-and-timing.md` tell you to ask, goes into the single Build Plan in Step 3, so the developer answers them all in one reply. A reply is a confirmation only when it answers every required question (a missing live key, any raise of the minimum OS or SDK level, which must be an explicit yes); otherwise ask again for just those. After that confirmation, build, check and commit without asking again, and stop only for the triggers in "Stop during the build" below. A few questions come before the plan because the plan depends on them: see "Ask before the plan". **Which use case(s) to integrate is detected from the codebase, not asked by default** (see Step 2); ask only when detection is genuinely ambiguous. **Entitlement timing is not asked at all**: leave it at the SDK's own default (optimistic) and don't raise it, not even in the Remaining Tasks checklist, since most apps keep the default and it is cheap to change later. If the developer asks for strict mode, follow the platform file.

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
   - ✅ One commit at the end, after the build check passes. The Build Plan confirmation covers it.
5. If at any point `git status` shows changes outside the expected files, stop and show the diff before doing anything else.

## Step 1: Detect Platform & Framework

Scan the project to determine which SDK to use. Check for these indicators. Platform-file paths below are relative to this file's own directory (this plugin's root), so `platforms/ios.md` sits in the sibling `platforms/` folder, not inside your project being integrated:

| File / Pattern | Framework | Platform file |
|---|---|---|
| `ProjectSettings/ProjectVersion.txt` with an `Assets/` folder | Unity | `platforms/unity.md` |
| `*.xcodeproj` whose app sources are Objective-C (`.m`/`.mm` with an `AppDelegate.m`, and no Swift app entry point) | iOS (Objective-C) | `platforms/objective-c.md` |
| `Package.swift` or `*.xcodeproj` with Swift files | iOS (Swift) | `platforms/ios.md` |
| `build.gradle.kts` with `com.android.application` and NO `kotlinMultiplatform` | Android (Native Kotlin) | `platforms/android.md` |
| `pubspec.yaml` with `flutter` | Flutter | `platforms/flutter.md` |
| `package.json` with `react-native` dependency | React Native | `platforms/react-native.md` |
| `build.gradle.kts` with `kotlinMultiplatform` plugin | Kotlin Multiplatform (deprecated SDK) | `platforms/android.md` and `platforms/ios.md`, see below |
| `package.json` with no `react-native` dependency, and a browser entry point (an `index.html`, a bundler config such as `vite.config.*`/`webpack.config.*`/`next.config.*`, or a web framework such as React/Vue/Svelte in `dependencies`) | Web | `platforms/web.md` |

If multiple indicators are found (e.g., a Flutter project has both iOS and Android, or a Unity project has an exported Xcode project), pick the **framework-level SDK** (Flutter, React Native or Unity, not iOS/Android individually). Their native folders can hold an Objective-C `AppDelegate.m`, which does not make them Objective-C apps. A Swift app that also has Objective-C files is Swift: use `platforms/ios.md`. A `package.json` alone, with no browser entry point and no `react-native` dependency, is not enough to call it Web: ask rather than assume, since a Node.js backend or CLI matches the same file.

**Kotlin Multiplatform:** the Encore Kotlin Multiplatform SDK is deprecated. Say so, then integrate the native SDKs instead: `platforms/android.md` in the Android app module, and `platforms/ios.md` in the iOS app (for example `iosApp/`), each wired at that app's own screens. If the shared UI is Compose Multiplatform and the reward screens live only in `commonMain`, stop and ask where each platform's screens are, because the native components are per platform. If the project already depends on the Encore Kotlin Multiplatform SDK, stop and ask whether to keep it (then follow `platforms/kotlin-multiplatform.md`) or move to the native SDKs; never add the native SDKs on top of it. Otherwise do not use that file. Run both platforms' build checks and merge both Remaining Tasks lists. If login lives in `commonMain`, call `identify` from each app's own login handling; do not add `expect`/`actual` declarations.

If you cannot determine the platform, ask the user: "What platform/framework is your app built with? (iOS Swift, iOS Objective-C, Android Kotlin, Flutter, React Native, Unity, or Web)"

State the detected platform and SDK in the Build Plan; do not ask about it on its own.

## Step 2: Detect Use Case(s)

**Detect this before opening the platform file for install/configure work; don't ask by default.** Before anything else, open the matching platform file from the Step 1 table just far enough to read its Paywall Dismissal section's search patterns and its Reward Moments section, then scan the project for two independent signals:

- Only when Reduce Churn is asked for: a paywall/subscription/premium/upgrade/upsell screen with a close or dismiss handler (the Paywall Dismissal section's search patterns).
- A reward-moment trigger: a purchase-success handler, a streak-completion check, a milestone callback, or a screen that celebrates one (the Reward Moments section's description, and the milestone moments in `placement-and-timing.md`).

Decide from what you find:

**Reward Users unless told otherwise.** Wire Reward Users by default, because every app has a first session (rule MM1 in `placement-and-timing.md`). Add Reduce Churn only when the user or the portal's `Goal:` line asks for it; a paywall found in the code does not add it, so do not ask about it. The signals above only find the call sites:

- **Reward Users**: the reward-moment signal finds the milestone moments and screens for Step 3.
- **A project that keeps the Kotlin Multiplatform SDK** (Step 1): Reduce Churn, because that SDK has no Reward Users.
- **Reduce Churn, when asked for**: the paywall signal finds the dismiss site. If more than one paywall screen is plausible with no single clear close handler, ask which one in the Build Plan.

**Whichever path you took, state it in the Build Plan with the evidence**, so a wrong detection is visible and correctable in the same reply: "Use case: Reward Users plus Reduce Churn (portal Goal line; lesson completion in `LessonCompleteView.swift`, paywall dismiss handler in `PaywallView.swift`)." This replaces asking outright; it is not a substitute for the platform file's own Paywall Dismissal/Reward Moments sections, which still do the detailed work of finding the exact call site once the use case is settled.

The outcome decides how much of the platform file's Configure and Subscription Manager sections actually apply:

- **Reduce Churn only**: the platform file's Subscription Manager section and its `EncorePurchaseController` (or closure-handler) wiring in Configure run as written. Do the Paywall Dismissal hook. Skip Reward Moments.
- **Reward Users only**: **skip the platform file's Subscription Manager section entirely**; do Step 3's placement plan, Trigger Components and User Identification and User Data, and configure with no purchase controller (that platform's Configure section shows the `nil`/omitted form). A reward claim never leads to a purchase, so there is nothing for a purchase controller to do, and detecting a subscription manager for it is unnecessary work on billing code the integration doesn't need. Skip Paywall Dismissal. Do the Reward Moments step instead.
- **Both**: do Subscription Manager, Configure with the real controller, Paywall Dismissal, Reward Moments, and Trigger Components.

User Identification and User Data applies to every outcome.

**Reward Users is the default; Reduce Churn is on only where Encore turned it on.** Every SDK this skill routes to supports Reward Users, except a project that keeps the deprecated Kotlin Multiplatform SDK (Step 1), which gets Reduce Churn only. Reduce Churn (a placement when the user closes the paywall without buying) is optional and is on only for apps where Encore turned it on, so wire it only when the user or the portal's `Goal:` line asks for it.

`post-action-reward` needs nothing turned on: grants are seeded automatically at app creation from whatever the project declared under Settings → Outcomes, so a developer who gets Reward Users wired gets working code the moment it ships, with no dashboard step and no contacting Encore. Do not tell the user otherwise, and do not add an "Enable Reward Users" item to the Step 4 checklist; there is nothing for it to fix.

## Step 3: Build Plan, then build

**Plan, read-only.** When Reward Users is in scope, read `placement-and-timing.md` (in this plugin's root, next to this file) and follow it: find the milestone moments, the celebration screens, the rewards center and any waiting screen, and check the timing exceptions. The placements decide which screens get a Gifts Button, where `show()` stays (only at a moment with no screen to hold the button), and which screens get nothing. For a Reduce-Churn-only integration, apply only rules X1 and X3 to the paywall placement. Then read the matching platform file from the Step 1 table and do its detection without editing: requirements (minimum OS or API level, CocoaPods linkage, Unity and Xcode versions), subscription manager (Reduce Churn only), paywall dismiss site, login and logout sites, and the user data fields the app holds. Run the platform's build check once now, before any edit, and keep its warnings as the baseline for Step 5.

**Present one Build Plan and wait for one reply.** Keep it short and concrete:

```
Encore build plan
- Platform: SwiftUI, iOS 16; EncoreKit via Swift Package Manager
- Use case: Reward Users (portal Goal); lesson completion in LessonCompleteView.swift
- Keys: test key in debug builds, live key in release builds
- Placements:
  - LessonCompleteView: Gifts Button "lesson_complete" (MM2, I1, C1), after the trial offer (X1)
  - HomeView: Gifts Button "home" as the rewards center (I3, optional)
  - Not wired: OnboardingFlow (X3)
- User: identify(userId) in AuthService.login, reset in logout; age from Profile.birthDate
- Files: Package.swift (and its Package.resolved), App.swift, LessonCompleteView.swift, HomeView.swift, AuthService.swift
- Then: I build with xcodebuild, and commit to encore-integration if the build adds no warnings. I do not push.

Questions:
1. Add the Gifts Button on HomeView? (yes/no)
2. Paste your live key (pk_live_...).

Reply "go" with your answers, or tell me what to change.
```

List only the questions this project needs; with none, the last line is just the "go" line. When the reply changes the plan, apply the change and build; ask again only if the change opens a new question.

**Then follow the platform file end to end**, applying the skip rules above and the confirmed plan. It covers install, configure, subscription-manager detection and handlers (where applicable), the paywall-dismissal hook, the reward-moment step, the trigger components (placed by the Step 3 plan), user identification and user data, the platform's build-check command, and that platform's contribution to the remaining-tasks checklist. Then run Step 5, and give the Step 4 summary last, after the commit.

## Step 4: Summarize Remaining Manual Tasks

After the Step 5 commit, present a clear checklist of what the user still needs to do manually, using the items the platform file's "Remaining Tasks" section gave you. Tailor this to what was actually done; only include items that are still outstanding.

```
## Integration Complete! Here's what's left:

### Required
- [ ] **Check the API keys** (test key in debug builds, live key in release builds) ...
- [ ] **Set log level** to production before shipping, if you set a debug level ...

### Recommended
- [ ] (the platform file's items: the identify and user data check, the trigger component check, the platform's analytics-notification setup, and testing)
- [ ] **Set the accent color** (only if the app had no clear accent color to pass in code; see `placement-and-timing.md`, section 4)
- [ ] **Receive completion events** if the app grants its own reward or tracks completions. Follow `https://docs.encorekit.com/publishers/guides/integration-checklist#receive-completion-events-on-your-server`.

### Documentation
- Full docs: https://docs.encorekit.com
- Dashboard: https://dashboard.encorekit.com
```

If the subscription manager was successfully wired up, do NOT include "implement the purchase handler" as a remaining task; it's already done. If you could not detect a manager and had to leave a placeholder, include it with specific guidance on which manager to connect.

## Step 5: Verify, Review Diff, and Commit

Before declaring the integration complete, verify the build and check the diff against the confirmed Build Plan.

### 5.1: Static analysis / build check

Run the command from the platform file's "Build Check" section. Run only checks the project already has set up: a check counts as set up only if its config file or its script is already in the repo. Some commands install a tool on their own with no prompt (`npx expo lint` with no ESLint config, for example), so never run one whose config is missing. It must complete with **zero new** warnings or errors vs. the pre-integration baseline. If new warnings appear, **stop and investigate** before committing.

### 5.2: Diff check

```bash
git status
git diff
```

Confirm the diff only touches files the integration required (dependency manifest, app entry point, paywall/dismiss site, the screens in the Step 3 placement plan, identify/logout sites). **An auto-generated lockfile produced as a side effect of the manifest edit is expected and in scope** (`Package.resolved`, `pubspec.lock`, `package-lock.json`/`yarn.lock`, `Packages/packages-lock.json`, `Podfile.lock`, or equivalent): include it, don't treat it as an unexpected file. On Unity, the `.meta` file of each new script is in scope too and must be committed; other files the editor wrote during the build check (under `ProjectSettings/`, or EDM4U output) stay uncommitted: list them in the Step 4 summary for the developer to keep or discard. If any other file is modified, stop and show the user before continuing.

If the diff matches the plan and the build check is clean, commit. The Build Plan confirmation is the approval; do not ask again.

### 5.3: Commit

Stage files explicitly by path; never `git add .` or `git add -A`:

```bash
git add <file1> <file2> ...
git commit -m "Integrate EncoreKit SDK"
```

Verify: `git log -1 --stat` and `git status` (clean on the integration branch, apart from any Unity editor files you listed). Show the `--stat` summary, so the developer can review the commit before pushing.

### 5.4: Print the push command, do not execute

Print the push command as text for the user to run themselves:

```
git push -u origin <integration-branch>
```

You (the agent) do **not** execute `git push`. The user reviews the commit and pushes manually.

## Questions and Stops

### Ask before the plan

Only these come before the Build Plan, because the plan depends on them: a dirty working tree (Step 0), a platform you cannot determine (Step 1), and whether to keep a project's Encore Kotlin Multiplatform SDK or move to the native SDKs.

### Ask in the Build Plan

Put any of these in the Build Plan's questions, never as a separate round:

- Step 2's detection found an ambiguous match for either signal.
- The target paywall/screen, back button, or dismiss handler cannot be identified unambiguously.
- Reward Users is in scope but the reward moment's trigger point cannot be identified unambiguously.
- Reward Users is in scope but no screen clearly celebrates an accomplishment, or the app has several candidate home screens (see `placement-and-timing.md`).
- The portal context lines disagree with the code (a different platform or framework than the repo shows).
- A Kotlin Multiplatform project keeps its reward screens only in shared Compose Multiplatform code.
- The app's user model holds an age in a shape that does not map cleanly (for example an age bucket label): ask how to map it rather than guessing. Gender is never mapped: a free-text or other answer that is not exactly `female`, `male`, or `undisclosed` is omitted, not asked about.
- Multiple subscription managers are detected, or none is detected and the user's intent is unclear. (Only applies when Reduce Churn is in scope; skip subscription-manager detection entirely for a Reward-Users-only integration.)
- The existing dismiss handler does something non-obvious (custom route observer, state-machine dispatch, deferred callback).
- The user has not provided an API key, or gave only a `pk_test_` key.
- A step would raise the app's minimum OS or SDK level (iOS deployment target, Android `minSdk`).
- The change would require converting a class's structure (e.g., `StatelessWidget` → `StatefulWidget`) or adding instance fields to a widget class just to hold Encore state.

### Stop during the build

After the confirmation, stop and ask only when:

- The working tree is dirty at Step 0 (ask before planning), or `git status` shows changes nobody planned.
- The SDK does not install or resolve, or the build or analyze step fails or adds warnings against the baseline.
- A step would touch a file the Build Plan did not list. Lockfiles the install writes and the `.meta` file of a new Unity script are part of the plan.
- Something found while editing contradicts the confirmed plan.

## Important Guidelines

- **Never crash the host app.** All Encore calls are safe; errors are handled internally. But still wrap placement calls in try/catch where appropriate for your own error logging.
- **Placement IDs are freeform strings.** Use one descriptive ID per integration point, like `"lesson_complete"`, `"home"`, `"order_tracking"`, `"paywall_dismiss"`, so analytics show each spot on its own.
- **Always read the result at the call site** so the user's original flow (e.g., cancellation, navigation) is never blocked by Encore.
- **Every `show()` placement is Reduce Churn unless the reward use case is set.** Set it on every reward `show()` call. The trigger components select Reward Users themselves.
- **Do not add more than what's needed, and nothing less than the checklist.** Always configure, identify, and send the user data the app holds. When Reward Users is in scope, wire the placement plan: a Gifts Button on each celebration screen, one on the rewards center or the home screen if the developer accepted it, and `show()` only where no screen holds a button. When Reduce Churn is in scope, add the paywall-dismiss placement and the purchase controller. The SDK handles everything else.
- **Optional switches only where the app has them.** If the app has its own personalization setting, language picker, or a setting that turns gifts off, wire it as the integration checklist's Optional section and `https://docs.encorekit.com/publishers/guides/moments` describe. If it has none, add nothing.
- **Questions after the integration.** When the developer asks a common question (keys, an empty Gifts Button, a claimed offer that still shows, their own button, the sheet's look, privacy forms, no SDK), answer from `common-questions.md` and the docs page it links. It adds nothing to the integration.
- **Never invent user data.** No placeholder ages, no default gender, no names, emails, phone numbers or data about a person's health in attributes.
