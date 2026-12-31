# Flutter Integration

Self-contained walkthrough for this platform. Steps 0 to 5 (git safety, detection, use-case choice, placement plan, verify/commit) live in `SKILL.md`, and where each component goes lives in `placement-and-timing.md`; everything platform-specific is here. **Reward Users is fully supported on Flutter** (see Reward Moments below). If the Step 2 answer was Reward Users only, skip straight to the "Reward Users only" note under Configure and skip Subscription Manager entirely.

**Source of truth for every code sample below:** `https://docs.encorekit.com/publishers/flutter/`. Fetch the linked page and use its snippet verbatim (adapting only placement IDs, variable names, and which branch applies to this app) rather than writing the call from memory: see the Operating Principles note in the main command file for why.

## Install: pub.dev

Fetch `https://docs.encorekit.com/publishers/flutter/quickstart/install` and follow it: add the package to `pubspec.yaml`, run `flutter pub get`, set the iOS `Podfile` deployment target and Android `minSdk` to the values the doc specifies, then verify the import.

**If the doc's version can't be resolved, the release hasn't shipped yet.** Stop and tell the user: check pub.dev for the current version, or ask whoever maintains this file whether the install instructions are ready to use yet. Do not silently fall back to an older major version; this file's API calls may not exist on it.

## Configure

**API key:** follow the key rule in `SKILL.md`: the `pk_test_...` key in debug builds and the `pk_live_...` key in release builds, taken from the portal context when it gave them, otherwise asked for in plain text (not as a multiple-choice prompt). Never write a placeholder; if the user has no key yet, pause and direct them to dashboard.encorekit.com first.

Hold onto the key: the actual `configure()` call happens at the end of the Subscription Manager section below, once the purchase controller (or the decision that none is needed) exists. Both native SDKs bind the controller inside `configure` and expose no setter afterwards, so there's nothing to gain from configuring twice.

**Reward Users only (from Step 2):** skip the Subscription Manager section below entirely, since a reward claim never leads to a purchase, so there's no controller to build. Call `configure()` with no `purchaseController` argument, then continue to Reward Moments.

Fetch `https://docs.encorekit.com/publishers/flutter/quickstart/configure` for the exact `configure()` call shape in `main()`, including the logging option.

**Entitlement timing: don't ask.** Omit the `unlock` argument entirely and let the SDK's own default (optimistic: grant access immediately, before the advertiser confirms the purchase) apply. This is cheap to change later (one line, a redeploy), so it isn't worth an upfront interruption, and most apps keep the default. Don't suggest strict mode in the Remaining Tasks checklist. If the developer asks for `EncoreUnlockMode.strict`, fetch `https://docs.encorekit.com/publishers/concepts/strict-unlock` and tell them the costs it lists for their platform before you set it, and set it only if they still want it.

## Subscription Manager

**Skip this entire section if the Step 2 answer was Reward Users only.** Only Reduce Churn can lead to a purchase.

Detect what subscription/billing manager the project uses. Search for: `purchases_flutter` (RevenueCat) in `pubspec.yaml` dependencies.

- If **multiple managers** are found, ask in the Build Plan which one Encore should route purchases through.
- If **none** is found, ask in the Build Plan which one they use, or confirm native StoreKit/Play Billing is fine.

**The SDK has no built-in billing and never runs purchase code you didn't write.** Implement `EncorePurchaseController` with **real purchase code**, not a TODO, and pass the instance to `configure`. The result type is three-valued (`purchased`/`cancelled`/`pending`): map a deferred store transaction (Ask to Buy on iOS, SCA or a pending Play transaction on Android) to `pending`, never `cancelled`, since the latter silently misreports a sale still in flight as a decline. Throw only for a real failure.

Fetch `https://docs.encorekit.com/publishers/flutter/quickstart/configure` (the "Register a purchase controller" section) for the controller's exact shape. **The doc's example calls through a generic `mySubscriptionManager`, not a named third-party SDK.** If RevenueCat is the detected manager, adapt the shape using `purchases_flutter`'s own purchase API (map its user-cancelled and payment-pending errors the same way), and treat that mapping as unverified against a doc page rather than a copied snippet. If no manager was found, write your own controller directly against `in_app_purchase` or the billing library the user names; ask rather than leave a placeholder.

**Now register the controller at `configure()`, in `main()`** (same doc page as above), leaving `unlock` at its default.

## Paywall Dismissal (Reduce Churn, only when asked for)

**Skip this section if the Step 2 answer was Reward Users only.**

Do this section only when Step 2 put Reduce Churn in scope. Encore is triggered when a user dismisses their paywall (taps the X, swipes down, or otherwise closes it without purchasing). Every placement is `churn-intervention` unless a `useCase` is set explicitly, so nothing here changes if the developer also wants the reward moment below.

Search for paywall-related code: a widget named `*Paywall*`/`*Subscription*`/`*Premium*`/`*Upgrade*`/`*Upsell*` with a close handler, or the subscription manager's own paywall UI dismissal callback.

Fetch `https://docs.encorekit.com/publishers/flutter/quickstart/present-offers` for the exact `show()` call and result-reading shape (`show()` never throws; there are no global handlers to register, so read the result at the call site).

**Hardening: guard reentrancy on rapid taps**, since `show()` is async and the widget may unmount before it resolves. This guard is this skill's own defensive-coding pattern, not part of the SDK's documented contract: wrap the doc's call in something like:

```dart
bool _encoreHandlingDismiss = false;

Future<void> _encoreDismiss(BuildContext context, VoidCallback original) async {
  if (_encoreHandlingDismiss) return;
  _encoreHandlingDismiss = true;
  try {
    final result = await Encore.placement('paywall_dismiss').show();
    final converted = result.claim != null ||
        result.publisher == EncorePublisherOutcome.purchased;
    if (context.mounted && !converted) original();
  } finally {
    _encoreHandlingDismiss = false;
  }
}
```

This prevents double-fire on rapid taps and avoids using a `BuildContext` across an async gap after the widget has unmounted. Keep `_encoreHandlingDismiss` and `_encoreDismiss` as **top-level file-private** symbols; do **not** convert a `StatelessWidget` to `StatefulWidget` or add instance fields just to hold this state.

**Back-navigation note:** if the dismiss signal is a default Flutter `AppBar` back chevron, Android system back, or iOS edge-swipe, wrap the screen root in `PopScope(canPop: false, onPopInvoked: ...)` and call the helper from there. Be aware that `canPop: false` disables the iOS interactive edge-swipe animation on this screen; call this out in your final report so the user is not surprised.

**If no paywall is found**, ask in the Build Plan: "I couldn't find a paywall or subscription screen in your project. Where is your paywall located? I need to know so I can trigger Encore when the user dismisses it. Please point me to the file/screen and the close/dismiss button or gesture handler."

## Reward Moments

**Do this section if the Step 2 answer was Reward Users or both; skip to User Identification if it was Reduce Churn only.** (Step 2 already determined this, by detection or by asking; don't ask again here.)

**Fully supported on Flutter.** Find where the app detects the reward moment (a purchase success handler, a streak-completion check, a milestone callback) and call `show()` on a placement with the reward use case set, following the `.useCase()` builder pattern in `https://docs.encorekit.com/publishers/flutter/quickstart/present-offers` ("Select a use case" section). `.headline()`/`.subheadline()` are optional per-call overrides; without them the copy comes from the Encore dashboard.

**Where `show()` goes comes from the Step 3 placement plan.** A milestone moment that has a screen to hold a Gifts Button gets the button (Trigger Components, below), not a `show()`. Keep `show()` only for a moment with no such screen (rule I4), with a headline that names the moment (MM5). Pass the moment with `.moment(...)` on every reward placement: fetch `https://docs.encorekit.com/publishers/guides/moments` for this platform's moment types and its minimum SDK version, and raise the dependency if the project pins an older one.

**Important:** `post-action-reward` needs nothing turned on: it's granted automatically at app creation from whatever the project declared under Settings → Outcomes, so it works the moment this code ships. Don't tell the user to contact Encore or flip a dashboard toggle; there's nothing to do beyond what's written here.

## Trigger Components (Gifts Button and Claim Reminder)

**Do this section whenever Reward Users is in scope.** Every Reward Users integration gets the Gifts Buttons the Step 3 placement plan names; they are how most users find their gifts. Skip it only for a Reduce-Churn-only integration, and say so in the Remaining Tasks checklist.

Fetch `https://docs.encorekit.com/publishers/triggers/quickstart` and use its Flutter tab verbatim. The components are `EncoreGiftsButton` / `EncoreClaimReminder` from `package:encore_flutter/encore_flutter.dart`; the only required argument is `placement`.

1. **A Gifts Button on each screen the Step 3 placement plan names**: each celebration screen (C1), the rewards center (C2) or the home screen when the app has none (I3) if the developer accepted it, and any waiting screen (C8, inline below the status). Give each its own placement ID and the plan's `moment` (the moments page names the minimum SDK version for it). It replaces that moment's `show()` call: when the moment has a screen to hold the button, remove the `show()` you wired there. **Never keep both at one moment** (C5), or the user can get two sheets.
2. **A Claim Reminder only where the plan uses rule C3**: the home screen of an app whose rewards center is somewhere else and hard to reach. Never on a screen that already holds a Gifts Button (C4).
3. **Brand it with the app's accent color** (`placement-and-timing.md`, section 4): `appearance` with the app's own `accentColor`, no other colors unless the developer asks, and copy only to name the moment (section 4 lists the fields).
4. Don't give any of them a fixed height and don't hide it yourself: the height comes from the SDK. Give them a bounded width, as inside a `Column` or `ListView`. They render on iOS 17+ and Android API 24+ only.

**Requires SDK 2.4.0 or later.** If the project pins an older SDK, raise the dependency to the current release before adding these.

## User Identification and User Data (required)

Search for the app's authentication/login flow. Fetch `https://docs.encorekit.com/publishers/flutter/quickstart/user-management` for the `identify()`/`reset()`/`setUserAttributes()` call shapes, and add the login-time `identify()` call and the logout-time `reset()` call at the corresponding points in the app's auth flow.

- Call `identify()` at login **and** at launch for an already-signed-in user, before the first `show()` or trigger component appears: claims and completions are matched to this ID. Use the app's own stable user ID, never an email address. Call `reset()` on logout.
- **Send the user data the app already has**, with `identify()`'s attributes or `setUserAttributes()`, following the "Send what you know about the user" section of `https://docs.encorekit.com/publishers/guides/integration-checklist`. Search the app's user model for a birth date, an age, a gender, and a country:
  - **Age**: pass `dateOfBirth` (`YYYY-MM-DD`) when the app stores a birth date, otherwise `age` in whole years, set on **every launch** (age isn't saved between launches). An age range sends its lowest end. Age decides what a user is served: under 13 gets no offers, 13 to 17 gets age-appropriate offers with no personalization.
  - **Never invent an age.** If the app doesn't know it, omit the field. Never send a placeholder (`13`, `18`, `99`) or a default, and never put the age in `custom`.
  - **Gender**: only if the app asks the user for it, and only the answer the user chose, when it is exactly `female`, `male`, or `undisclosed`. Omit any other answer (never map it onto one of the three), and never infer gender from a name, title, pronoun, or photo.
  - **Country**: `countryCode` (ISO alpha-2) when the app knows the user's real country.
  - **Never send names, email addresses, phone numbers, or data about a person's health**, not in `custom` either. The attribute type has fields for some of these; leave them empty. Other app facts go in `custom` as strings.
- If the app has none of these fields, send no attributes and add a Remaining Tasks item instead; don't ask the user for data the app doesn't hold.

## Observing outcomes globally (optional)

For analytics forwarding, app-owned state, or a debug overlay, `Encore.shared.outcomes` is a multicast stream of every presentation outcome, plus late strict-unlock verifications (see the "Observe outcomes globally" section of the present-offers doc above). Additive, not a replacement for reading `show()`'s result: mention it only if the developer's app has a natural place for centralized outcome logging, don't wire it unprompted.

## Build Check

`flutter analyze` then `flutter build apk --debug` (or equivalent). Must complete with zero new warnings or errors vs. the pre-integration baseline.

## Remaining Tasks

When assembling Step 4's checklist (see the main command file), this platform contributes:

- [ ] **Check the API keys**: the `pk_test_` key in debug builds and the `pk_live_` key in release builds (only if one of them was not available during the integration)
- [ ] **Set the log level to `EncoreLogLevel.none`** before shipping, if you set a debug level
- [ ] **Check identify and user data**: `identify()` runs at login and launch before the first offer, `reset()` on logout, and attributes carry a real age or birth date (never a placeholder) where the app has one. If the app holds no age or birth date, list that here so the developer can decide whether to collect one
- [ ] **Check the trigger components**: in a debug build (test key), each Gifts Button in the placement plan shows and opens the sheet with test offers; after claiming a test offer and leaving, the Gifts Button on the rewards center or home screen usually turns into a reminder for it (Encore decides, see `https://docs.encorekit.com/publishers/triggers/gifts-button`)
- [ ] **Configure analytics**: forward subscription events to Encore so the dashboard can measure offer impact. Follow `https://docs.encorekit.com/publishers/ios/quickstart/configure-analytics` for the App Store side and `https://docs.encorekit.com/publishers/android/quickstart/configure-analytics` for the Google Play side.
- [ ] **Test the integration** in a debug build, which uses the test key and its test offers

Do not include an "Enable Reward Users" item; `post-action-reward` is automatic, with nothing to turn on.
