# Flutter Integration

Self-contained walkthrough for this platform. Steps 0, 1, 2, and 4 (git safety, detection, use-case choice, verify/commit) live in the main command file; everything platform-specific is here. **Reward Users is fully supported on Flutter** (see Reward Moments below) — if the Step 2 answer was Reward Users only, skip straight to the "Reward Users only" note under Configure and skip Subscription Manager entirely.

## Install: pub.dev

1. Add to `pubspec.yaml`:
```yaml
dependencies:
  encore_flutter: ^2.0.0
```

2. Run `flutter pub get`

3. iOS platform setup, ensure `ios/Podfile` has:
```ruby
platform :ios, '15.0'
```
Then run `cd ios && pod install && cd ..`

4. Android platform setup, ensure `android/app/build.gradle.kts` has:
```kotlin
android {
    defaultConfig {
        minSdk = 26
    }
}
```

5. Verify the import:
```dart
import 'package:encore_flutter/encore_flutter.dart';
```

## Configure

**Ask the user for their Encore API key before writing any config code, as a plain conversational question, not a multiple-choice prompt.** The key is a free-form secret string, not a choice among options: asking "want to paste your key?" as a selectable option just forces a second round-trip to get the actual value. Ask directly ("What's your Encore API key? Format `pk_live_...` or `pk_test_...`.") so the user can type or paste it straight into their next message. Do not invent a placeholder; if the user doesn't have one yet, pause and direct them to dashboard.encorekit.com first.

Hold onto the key: the actual `configure()` call happens at the end of the Subscription Manager section below, once the purchase controller (or the decision that none is needed) exists. Both native SDKs bind the controller inside `configure` and expose no setter afterwards, so there's nothing to gain from configuring twice.

**Reward Users only (from Step 2):** skip the Subscription Manager section below entirely — a reward claim never leads to a purchase, so there's no controller to build. Call `configure()` with no `purchaseController` argument, then continue to Reward Moments.

## Subscription Manager

**Skip this entire section if the Step 2 answer was Reward Users only.** Only Reduce Churn can lead to a purchase.

Detect what subscription/billing manager the project uses. Search for: `purchases_flutter` (RevenueCat) in `pubspec.yaml` dependencies.

- If **multiple managers** are found, ask the user which one Encore should route purchases through.
- If **none** is found, ask which one they use, or confirm native StoreKit/Play Billing is fine.

**The SDK has no built-in billing and never runs purchase code you didn't write.** Implement `EncorePurchaseController` with **real purchase code**, not a TODO, and pass the instance to `configure`. `EncorePurchaseResult` is three-valued (`purchased`/`cancelled`/`pending`): map a deferred store transaction (Ask to Buy on iOS, SCA or a pending Play transaction on Android) to `pending`, never `cancelled` — the latter silently misreports a sale still in flight as a decline. Throw only for a real failure.

**RevenueCat (purchases_flutter):**
```dart
class AppPurchases implements EncorePurchaseController {
  @override
  Future<EncorePurchaseResult> purchase(EncorePurchaseRequest request) async {
    try {
      final products = await Purchases.getProducts([request.productId]);
      if (products.isEmpty) return EncorePurchaseResult.cancelled;
      await Purchases.purchaseStoreProduct(products.first);
      return EncorePurchaseResult.purchased;
    } on PurchasesErrorCode catch (e) {
      if (e == PurchasesErrorCode.purchaseCancelledError) {
        return EncorePurchaseResult.cancelled;
      }
      if (e == PurchasesErrorCode.paymentPendingError) {
        return EncorePurchaseResult.pending;
      }
      rethrow;   // a real failure — Encore records it as EncorePublisherOutcome.failed
    }
  }
}
```

**No third-party manager (native StoreKit/Play Billing handled by your own controller):**
Write your own controller directly against `in_app_purchase` or your billing library of choice. Ask the user which one they plan to use rather than leaving a placeholder; the purchase controller must call a real billing API or the purchase will silently fail.

**Now register the controller at `configure()`, in `main()`:**

```dart
import 'package:flutter/material.dart';
import 'package:encore_flutter/encore_flutter.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  await Encore.shared.configure(
    apiKey: '<USER_API_KEY>',  // TODO: Replace with your API key from dashboard.encorekit.com
    purchaseController: AppPurchases(),  // omit if no manager was found and native billing wasn't chosen either
    logLevel: EncoreLogLevel.debug,  // TODO: Change to EncoreLogLevel.none for production
    unlock: EncoreUnlockMode.optimistic,  // or .strict; see "Entitlement Timing" below
  );

  runApp(const MyApp());
}
```

**Entitlement timing.** Ask the user directly, in plain language, rather than leaving this as a checklist item: "Should people get access to what they unlocked right away, or only once we've confirmed the purchase with the advertiser? The second option is slower but never grants on a purchase that turns out to be invalid." Set `unlock: EncoreUnlockMode.optimistic` for the first answer, `.strict` for the second. Don't use the word "unlock mode" in the question itself.

## Paywall Dismissal (churn-intervention, the default)

**Skip this section if the Step 2 answer was Reward Users only.**

This is the core integration point for Encore's default use case. Encore should be triggered when a user dismisses their paywall (taps the X, swipes down, or otherwise closes it without purchasing). Every placement is `churn-intervention` unless a `useCase` is set explicitly, so nothing here changes if the developer also wants the reward moment below.

Search for paywall-related code: a widget named `*Paywall*`/`*Subscription*`/`*Premium*`/`*Upgrade*`/`*Upsell*` with a close handler, or the subscription manager's own paywall UI dismissal callback.

`show()` never throws; there are no global handlers to register. Read the result at the call site instead:

```dart
// In the paywall widget's close handler:
onPressed: () async {
  final result = await Encore.placement('paywall_dismiss').show();

  final converted = result.claim != null ||
      result.publisher == EncorePublisherOutcome.purchased;

  if (!context.mounted) return;
  if (!converted) {
    Navigator.of(context).pop();
  }
  // else: the user claimed an offer or completed a purchase — don't pop.
}
```

**Hardening: guard reentrancy on rapid taps**, since `show()` is async and the widget may unmount before it resolves:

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

**If no paywall is found**, ask the user: "I couldn't find a paywall or subscription screen in your project. Where is your paywall located? I need to know so I can trigger Encore when the user dismisses it. Please point me to the file/screen and the close/dismiss button or gesture handler."

## Reward Moments

**Do this section if the Step 2 answer was Reward Users or both; skip to User Identification if it was Reduce Churn only.** (The question was already asked in Step 2 — don't ask it again here.)

**Fully supported on Flutter.** Find where the app detects the reward moment (a purchase success handler, a streak-completion check, a milestone callback) and add:

```dart
await Encore.placement('streak_day_7')
    .useCase(EncoreUseCase.rewardUsers)
    .headline("That's three days in a row staying informed 🔥")
    .subheadline("Here's a little thank you from us")
    .show();
```

`.headline()`/`.subheadline()` are optional per-call overrides; without them the copy comes from the Encore dashboard.

**Important:** `post-action-reward` needs nothing turned on — it's granted automatically at app creation from whatever the project declared under Settings → Outcomes, so it works the moment this code ships. Don't tell the user to contact Encore or flip a dashboard toggle; there's nothing to do beyond what's written here.

## User Identification (optional but recommended)

Search for the app's authentication/login flow and add:

```dart
// After successful login:
await Encore.shared.identify(
  userId: user.id,
  attributes: EncoreUserAttributes(
    email: user.email,
    subscriptionTier: 'free',
  ),
);

// On logout:
await Encore.shared.reset();
```

## Observing outcomes globally (optional)

For analytics forwarding, app-owned state, or a debug overlay, `Encore.shared.outcomes` is a multicast stream of every presentation outcome, plus late strict-unlock verifications. Additive, not a replacement for reading `show()`'s result — mention it only if the developer's app has a natural place for centralized outcome logging, don't wire it unprompted.

## Build Check

`flutter analyze` then `flutter build apk --debug` (or equivalent). Must complete with zero new warnings or errors vs. the pre-integration baseline.

## Remaining Tasks

When assembling Step 2's checklist (see the main command file), this platform contributes:

- [ ] **Replace the API key**: go to dashboard.encorekit.com, create your app, and replace `<USER_API_KEY>` with your actual API key (starts with `pk_live_` for production or `pk_test_` for testing)
- [ ] **Set log level to `EncoreLogLevel.none`** before shipping to production
- [ ] **Identify users**: call `identify()` after login with the user's ID and attributes for better offer targeting; call `reset()` on logout
- [ ] **Configure App Store Server Notifications** (iOS side) and **Google RTDN** (Android side): set the respective webhook URLs (`https://api.encorekit.com/encore/webhooks/apple`, `https://api.encorekit.com/encore/webhooks/google`) for analytics
- [ ] **Test the integration**: use a `pk_test_` API key during development to bypass geo-filtering

Do not include an "Enable Reward Users" item; `post-action-reward` is automatic, with nothing to turn on.
