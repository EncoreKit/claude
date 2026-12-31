# Android (Native Kotlin) Integration

Self-contained walkthrough for this platform. Steps 0 to 5 (git safety, detection, use-case choice, placement plan, verify/commit) live in `SKILL.md`, and where each component goes lives in `placement-and-timing.md`; everything platform-specific is here. **Reward Users is fully supported on Android** (see Reward Moments below). If the Step 2 answer was Reward Users only, skip straight to the "Reward Users only" note under Configure and skip Subscription Manager entirely.

**Source of truth for every code sample below:** `https://docs.encorekit.com/publishers/android/`. Fetch the linked page and use its snippet verbatim (adapting only placement IDs, variable names, and which tab/branch applies to this app) rather than writing the call from memory: see the Operating Principles note in the main command file for why.

## Install: Maven Central

Fetch `https://docs.encorekit.com/publishers/android/quickstart/install` and follow it: add the dependency to the app-level `build.gradle.kts`, sync Gradle, and verify the import.

**If Gradle can't resolve the version the doc specifies, the release hasn't shipped yet.** Stop and tell the user: check `https://mvnrepository.com/artifact/com.encorekit/encore` for the current version, or ask whoever maintains this file whether the install instructions are ready to use yet. Do not silently fall back to an older major version; this file's API calls (`EncorePurchaseController`, `UnlockMode`) may not exist on it.

## Configure

**API key:** follow the key rule in `SKILL.md`: the `pk_test_...` key in debug builds and the `pk_live_...` key in release builds, taken from the portal context when it gave them, otherwise asked for in plain text (not as a multiple-choice prompt). Never write a placeholder; if the user has no key yet, pause and direct them to dashboard.encorekit.com first.

Hold onto the key: the actual `configure()` call happens at the end of the Subscription Manager section below, once the purchase controller (or the decision that none is needed) exists. `configure()` runs once per process (a second call logs a warning and is ignored), so there is nothing to gain from calling it twice.

**Reward Users only (from Step 2):** skip the Subscription Manager section below entirely, since a reward claim never leads to a purchase, so there's no controller to build. Jump straight to the `configure()` call at the end of that section, omitting the purchase controller argument, then continue to Reward Moments.

Fetch `https://docs.encorekit.com/publishers/android/quickstart/configure` for the `Application.onCreate()` call shape and the `AndroidManifest.xml` registration for a custom `Application` subclass.

**Entitlement timing: don't ask.** Omit the `unlock`/`UnlockMode` argument entirely and let the SDK's own default (optimistic: grant access immediately, before the advertiser confirms the purchase) apply. This is cheap to change later (one line, a redeploy), so it isn't worth an upfront interruption, and most apps keep the default. Don't suggest strict mode in the Remaining Tasks checklist. If the developer asks for `UnlockMode.Strict`, fetch `https://docs.encorekit.com/publishers/concepts/strict-unlock` and tell them the costs it lists for their platform before you set it, and set it only if they still want it.

## Subscription Manager

**Skip this entire section if the Step 2 answer was Reward Users only.** Only Reduce Churn can lead to a purchase.

Detect what subscription/billing manager the project uses. Search for: `RevenueCat`/`Purchases.sharedInstance`, `Adapty`, `Qonversion`, or `BillingClient`/`com.android.billingclient` (native).

- If **multiple managers** are found, ask in the Build Plan which one Encore should route purchases through.
- If **none** is found, ask in the Build Plan which one they use, or whether they'll write their own Play Billing controller.

**The current surface uses a single `EncorePurchaseController` interface, registered once at `configure()`, with real purchase code: not a TODO, and not a separate closure-based passthrough registration.** With no controller registered, a configured product resolves `PublisherOutcome.NotAttempted` and nothing is ever charged. A `show()` call's returned `PresentationResult` already tells the caller whether a purchase happened, so passthrough-style "resume my own flow" logic reads that result at the call site (Paywall Dismissal, below) rather than a global handler here.

Fetch `https://docs.encorekit.com/publishers/android/sdk-reference/purchase-controller`: it has the interface definition plus implementations for RevenueCat and a "your own billing stack" shape. **That page has no Adapty or Qonversion tab.** For those managers, adapt the "your own billing stack" shape (call the manager's own purchase API, map its cancel/pending/success outcomes onto `EncorePurchaseResult`), treating any Adapty/Qonversion snippet as unverified against a doc, and read the manager's own SDK reference for its exact call signature before writing the mapping. For native Play Billing, follow [Google's Play Billing integration guide](https://developer.android.com/google/play/billing/integrate) for the connection/launch/acknowledge steps; the purchase-controller doc's contract section covers everything Encore itself requires of the controller.

**Now call `configure()`** (same quickstart page as above), in a custom `Application` subclass's `onCreate()`, passing the purchase controller instance (omit it if none was needed) and leaving `unlock` at its default.

## Paywall Dismissal (Reduce Churn, only when asked for)

**Skip this section if the Step 2 answer was Reward Users only.**

Do this section only when Step 2 put Reduce Churn in scope. Encore is triggered when a user dismisses their paywall (taps the X, swipes down, or otherwise closes it without purchasing). Every placement is `churn-intervention` unless a `useCase` is set explicitly, so nothing here changes if the developer also wants the reward moment below.

Search for paywall-related code: a screen named `*Paywall*`/`*Subscription*`/`*Premium*`/`*Upgrade*`/`*Upsell*` with a close/dismiss handler, or the subscription manager's own paywall UI dismissal callback.

Fetch `https://docs.encorekit.com/publishers/android/quickstart/present-offers` for the exact call shape: `show()` is a suspend function (call it from a coroutine scope, e.g. `lifecycleScope.launch { }`) with a callback overload (`show { result -> }`) for call sites that aren't coroutines. Read the result at the call site to resume the user's normal flow when nothing was claimed or purchased.

**If no paywall is found**, ask in the Build Plan: "I couldn't find a paywall or subscription screen in your project. Where is your paywall located? I need to know so I can trigger Encore when the user dismisses it. Please point me to the file/screen and the close/dismiss button or gesture handler."

## Reward Moments

**Do this section if the Step 2 answer was Reward Users or both; skip to User Identification if it was Reduce Churn only.** (Step 2 already determined this, by detection or by asking; don't ask again here.)

**Fully supported on Android.** Find where the app detects the reward moment (a purchase success handler, a streak-completion check, a milestone callback) and call `show()` on a placement with the reward use case set, following the pattern in `https://docs.encorekit.com/publishers/android/quickstart/present-offers` and the `.useCase()` builder method documented in `https://docs.encorekit.com/publishers/android/sdk-reference/placement`. Headline/subheadline overrides are optional per-call; without them the copy comes from the Encore dashboard.

**Where `show()` goes comes from the Step 3 placement plan.** A milestone moment that has a screen to hold a Gifts Button gets the button (Trigger Components, below), not a `show()`. Keep `show()` only for a moment with no such screen (rule I4), with a headline that names the moment (MM5). Pass the moment with `.moment(...)` on every reward placement: fetch `https://docs.encorekit.com/publishers/guides/moments` for this platform's moment types and its minimum SDK version, and raise the dependency if the project pins an older one.

**Important:** `post-action-reward` needs nothing turned on, it's granted automatically at app creation from whatever the project declared under Settings → Outcomes, so it works the moment this code ships. Don't tell the user to contact Encore or flip a dashboard toggle; there's nothing to do beyond what's written here.

## Trigger Components (Gifts Button and Claim Reminder)

**Do this section whenever Reward Users is in scope.** Every Reward Users integration gets the Gifts Buttons the Step 3 placement plan names; they are how most users find their gifts. Skip it only for a Reduce-Churn-only integration, and say so in the Remaining Tasks checklist.

Fetch `https://docs.encorekit.com/publishers/triggers/quickstart` and use its Android tab verbatim. The components are `GiftsButton` / `ClaimReminder` (Compose) or `GiftsButtonView` / `ClaimReminderView` (Views and XML, with `app:encorePlacement`); the only required argument is `placement`.

1. **A Gifts Button on each screen the Step 3 placement plan names**: each celebration screen (C1), the rewards center (C2) or the home screen when the app has none (I3) if the developer accepted it, and any waiting screen (C8, inline below the status). Give each its own placement ID and the plan's `moment` (the moments page names the minimum SDK version for it). It replaces that moment's `show()` call: when the moment has a screen to hold the button, remove the `show()` you wired there. **Never keep both at one moment** (C5), or the user can get two sheets.
2. **A Claim Reminder only where the plan uses rule C3**: the home screen of an app whose rewards center is somewhere else and hard to reach. Never on a screen that already holds a Gifts Button (C4).
3. **Brand it with the app's accent color** (`placement-and-timing.md`, section 4): `appearance` with the app's own `accentColor`, no other colors unless the developer asks, and copy only to name the moment (section 4 lists the fields).
4. Don't give any of them a fixed height and don't hide it yourself: the height comes from the SDK. Use `wrap_content` for the height.

**Requires SDK 2.4.0 or later.** If the project pins an older SDK, raise the dependency to the current release before adding these.

## User Identification and User Data (required)

Search for the app's authentication/login flow. Fetch `https://docs.encorekit.com/publishers/android/quickstart/user-management` for the `identify()`/`reset()`/`setUserAttributes()` call shapes, and add the login-time `identify()` call and the logout-time `reset()` call at the corresponding points in the app's auth flow.

- Call `identify()` at login **and** at launch for an already-signed-in user, before the first `show()` or trigger component appears: claims and completions are matched to this ID. Use the app's own stable user ID, never an email address. Call `reset()` on logout.
- **Send the user data the app already has**, with `identify()`'s attributes or `setUserAttributes()`, following the "Send what you know about the user" section of `https://docs.encorekit.com/publishers/guides/integration-checklist`. Search the app's user model for a birth date, an age, a gender, and a country:
  - **Age**: pass `dateOfBirth` (`YYYY-MM-DD`) when the app stores a birth date, otherwise `age` in whole years, set on **every launch** (age isn't saved between launches). An age range sends its lowest end. Age decides what a user is served: under 13 gets no offers, 13 to 17 gets age-appropriate offers with no personalization.
  - **Never invent an age.** If the app doesn't know it, omit the field. Never send a placeholder (`13`, `18`, `99`) or a default, and never put the age in `custom`.
  - **Gender**: only if the app asks the user for it, and only the answer the user chose, when it is exactly `female`, `male`, or `undisclosed`. Omit any other answer (never map it onto one of the three), and never infer gender from a name, title, pronoun, or photo.
  - **Country**: `countryCode` (ISO alpha-2) when the app knows the user's real country.
  - **Never send names, email addresses, phone numbers, or data about a person's health**, not in `custom` either. The attribute type has fields for some of these; leave them empty. Other app facts go in `custom` as strings.
- If the app has none of these fields, send no attributes and add a Remaining Tasks item instead; don't ask the user for data the app doesn't hold.

## Build Check

`./gradlew assembleDebug`. Must complete with zero new warnings or errors vs. the pre-integration baseline.

## Remaining Tasks

When assembling Step 4's checklist (see the main command file), this platform contributes:

- [ ] **Check the API keys**: the `pk_test_` key in debug builds and the `pk_live_` key in release builds (only if one of them was not available during the integration)
- [ ] **Set the log level to `LogLevel.NONE`** before shipping, if you set a debug level
- [ ] **Check identify and user data**: `identify()` runs at login and launch before the first offer, `reset()` on logout, and attributes carry a real age or birth date (never a placeholder) where the app has one. If the app holds no age or birth date, list that here so the developer can decide whether to collect one
- [ ] **Check the trigger components**: in a debug build (test key), each Gifts Button in the placement plan shows and opens the sheet with test offers; after claiming a test offer and leaving, the Gifts Button on the rewards center or home screen usually turns into a reminder for it (Encore decides, see `https://docs.encorekit.com/publishers/triggers/gifts-button`)
- [ ] **Configure analytics**: forward Google Play subscription events to Encore so the dashboard can measure offer impact. Follow `https://docs.encorekit.com/publishers/android/quickstart/configure-analytics`.
- [ ] **Test the integration** in a debug build, which uses the test key and its test offers

Do not include an "Enable Reward Users" item; `post-action-reward` is automatic, with nothing to turn on.
