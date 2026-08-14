# Android (Native Kotlin) Integration

Self-contained walkthrough for this platform. Steps 0, 1, 2, and 4 (git safety, detection, use-case choice, verify/commit) live in the main command file; everything platform-specific is here. **Reward Users is fully supported on Android** (see Reward Moments below). If the Step 2 answer was Reward Users only, skip straight to the "Reward Users only" note under Configure and skip Subscription Manager entirely.

**Source of truth for every code sample below:** `https://docs.encorekit.com/publishers/android/`. Fetch the linked page and use its snippet verbatim (adapting only placement IDs, variable names, and which tab/branch applies to this app) rather than writing the call from memory: see the Operating Principles note in the main command file for why.

## Install: Maven Central

Fetch `https://docs.encorekit.com/publishers/android/quickstart/install` and follow it: add the dependency to the app-level `build.gradle.kts`, sync Gradle, and verify the import.

**If Gradle can't resolve the version the doc specifies, the release hasn't shipped yet.** Stop and tell the user: check `https://mvnrepository.com/artifact/com.encorekit/encore` for the current version, or ask whoever maintains this file whether the install instructions are ready to use yet. Do not silently fall back to an older major version; this file's API calls (`EncorePurchaseController`, `UnlockMode`) may not exist on it.

## Configure

**Ask the user for their Encore API key before writing any config code, as a plain conversational question, not a multiple-choice prompt.** The key is a free-form secret string, not a choice among options: asking "want to paste your key?" as a selectable option just forces a second round-trip to get the actual value. Ask directly ("What's your Encore API key? Format `pk_live_...` or `pk_test_...`.") so the user can type or paste it straight into their next message. Do not invent a placeholder; if the user doesn't have one yet, pause and direct them to dashboard.encorekit.com first.

Hold onto the key: the actual `configure()` call happens at the end of the Subscription Manager section below, once the purchase controller (or the decision that none is needed) exists. `configure()` runs once per process (a second call logs a warning and is ignored), so there is nothing to gain from calling it twice.

**Reward Users only (from Step 2):** skip the Subscription Manager section below entirely, since a reward claim never leads to a purchase, so there's no controller to build. Jump straight to the `configure()` call at the end of that section, omitting the purchase controller argument, then continue to Reward Moments.

Fetch `https://docs.encorekit.com/publishers/android/quickstart/configure` for the `Application.onCreate()` call shape and the `AndroidManifest.xml` registration for a custom `Application` subclass.

**Entitlement timing: don't ask.** Omit the `unlock`/`UnlockMode` argument entirely and let the SDK's own default (optimistic: grant access immediately, before the advertiser confirms the purchase) apply. This is cheap to change later (one line, a redeploy), so it isn't worth an upfront interruption; mention the default in the Remaining Tasks checklist below instead, with the one-line switch to `UnlockMode.Strict` for a developer who wants to wait for confirmation before granting access.

## Subscription Manager

**Skip this entire section if the Step 2 answer was Reward Users only.** Only Reduce Churn can lead to a purchase.

Detect what subscription/billing manager the project uses. Search for: `RevenueCat`/`Purchases.sharedInstance`, `Adapty`, `Qonversion`, or `BillingClient`/`com.android.billingclient` (native).

- If **multiple managers** are found, ask the user which one Encore should route purchases through.
- If **none** is found, ask which one they use, or whether they'll write their own Play Billing controller.

**The current surface uses a single `EncorePurchaseController` interface, registered once at `configure()`, with real purchase code: not a TODO, and not a separate closure-based passthrough registration.** With no controller registered, a configured product resolves `PublisherOutcome.NotAttempted` and nothing is ever charged. A `show()` call's returned `PresentationResult` already tells the caller whether a purchase happened, so passthrough-style "resume my own flow" logic reads that result at the call site (Paywall Dismissal, below) rather than a global handler here.

Fetch `https://docs.encorekit.com/publishers/android/sdk-reference/purchase-controller`: it has the interface definition plus implementations for RevenueCat and a "your own billing stack" shape. **That page has no Adapty or Qonversion tab.** For those managers, adapt the "your own billing stack" shape (call the manager's own purchase API, map its cancel/pending/success outcomes onto `EncorePurchaseResult`), treating any Adapty/Qonversion snippet as unverified against a doc, and read the manager's own SDK reference for its exact call signature before writing the mapping. For native Play Billing, follow [Google's Play Billing integration guide](https://developer.android.com/google/play/billing/integrate) for the connection/launch/acknowledge steps; the purchase-controller doc's contract section covers everything Encore itself requires of the controller.

**Now call `configure()`** (same quickstart page as above), in a custom `Application` subclass's `onCreate()`, passing the purchase controller instance (omit it if none was needed) and leaving `unlock` at its default.

## Paywall Dismissal (churn-intervention, the default)

**Skip this section if the Step 2 answer was Reward Users only.**

This is the core integration point for Encore's default use case. Encore should be triggered when a user dismisses their paywall (taps the X, swipes down, or otherwise closes it without purchasing). Every placement is `churn-intervention` unless a `useCase` is set explicitly, so nothing here changes if the developer also wants the reward moment below.

Search for paywall-related code: a screen named `*Paywall*`/`*Subscription*`/`*Premium*`/`*Upgrade*`/`*Upsell*` with a close/dismiss handler, or the subscription manager's own paywall UI dismissal callback.

Fetch `https://docs.encorekit.com/publishers/android/quickstart/present-offers` for the exact call shape: `show()` is a suspend function (call it from a coroutine scope, e.g. `lifecycleScope.launch { }`) with a callback overload (`show { result -> }`) for call sites that aren't coroutines. Read the result at the call site to resume the user's normal flow when nothing was claimed or purchased.

**If no paywall is found**, ask the user: "I couldn't find a paywall or subscription screen in your project. Where is your paywall located? I need to know so I can trigger Encore when the user dismisses it. Please point me to the file/screen and the close/dismiss button or gesture handler."

## Reward Moments

**Do this section if the Step 2 answer was Reward Users or both; skip to User Identification if it was Reduce Churn only.** (Step 2 already determined this, by detection or by asking; don't ask again here.)

**Fully supported on Android.** Find where the app detects the reward moment (a purchase success handler, a streak-completion check, a milestone callback) and call `show()` on a placement with the reward use case set, following the pattern in `https://docs.encorekit.com/publishers/android/quickstart/present-offers` and the `.useCase()` builder method documented in `https://docs.encorekit.com/publishers/android/sdk-reference/placement`. Headline/subheadline overrides are optional per-call; without them the copy comes from the Encore dashboard.

**Important:** `post-action-reward` needs nothing turned on, it's granted automatically at app creation from whatever the project declared under Settings → Outcomes, so it works the moment this code ships. Don't tell the user to contact Encore or flip a dashboard toggle; there's nothing to do beyond what's written here.

## User Identification (optional but recommended)

Search for the app's authentication/login flow. Fetch `https://docs.encorekit.com/publishers/android/quickstart/user-management` for the `identify()`/`reset()`/`setUserAttributes()` call shapes, and add the login-time `identify()` call and the logout-time `reset()` call at the corresponding points in the app's auth flow.

## Build Check

`./gradlew assembleDebug`. Must complete with zero new warnings or errors vs. the pre-integration baseline.

## Remaining Tasks

When assembling Step 2's checklist (see the main command file), this platform contributes:

- [ ] **Replace the API key**: go to dashboard.encorekit.com, create your app, and replace `<USER_API_KEY>` with your actual API key (starts with `pk_live_` for production or `pk_test_` for testing)
- [ ] **Set log level to `LogLevel.NONE`** before shipping to production
- [ ] **Identify users**: call `identify()` after login with the user's ID and attributes for better offer targeting; call `reset()` on logout
- [ ] **Configure Google Real-Time Developer Notifications**: set up RTDN in Google Play Console pointing to `https://api.encorekit.com/encore/webhooks/google` for analytics
- [ ] **Test the integration**: use a `pk_test_` API key during development to bypass geo-filtering
- [ ] **(Optional) Switch entitlement timing to strict**: we left `unlock` at its default (`UnlockMode.Optimistic`, grants access immediately). Pass `UnlockMode.Strict` if you'd rather wait for the advertiser to confirm the purchase before granting access.

Do not include an "Enable Reward Users" item; `post-action-reward` is automatic, with nothing to turn on.
