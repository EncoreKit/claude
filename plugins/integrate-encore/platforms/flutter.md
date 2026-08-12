# Flutter Integration

Self-contained walkthrough for this platform. Steps 0, 1, and 3 (git safety, detection, verify/commit) live in the main command file; everything platform-specific is here.

## Install: pub.dev

1. Add to `pubspec.yaml`:
```yaml
dependencies:
  encore_flutter: ^1.0.0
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

Find `main()` in `lib/main.dart` and add:

```dart
import 'package:encore_flutter/encore_flutter.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  await Encore.shared.configure(
    apiKey: '<USER_API_KEY>',  // TODO: Replace with your API key from dashboard.encorekit.com
    logLevel: EncoreLogLevel.debug,  // TODO: Change to EncoreLogLevel.none for production
  );

  runApp(const MyApp());
}
```

## Subscription Manager

Detect what subscription/billing manager the project uses. Search for: `purchases_flutter` (RevenueCat), `adapty_flutter`, `qonversion_flutter`, in `pubspec.yaml` dependencies.

- If **multiple managers** are found, ask the user which one Encore should route purchases through.
- If **none** is found, ask which one they use, or confirm native StoreKit/Play Billing is fine.

Register handlers with **real purchase code**, not TODOs.

**RevenueCat (purchases_flutter):**
```dart
Encore.shared.onPurchaseRequest((purchaseRequest) async {
  final products = await Purchases.getProducts([purchaseRequest.productId]);
  if (products.isNotEmpty) {
    await Purchases.purchaseStoreProduct(products.first);
  }
});

Encore.shared.onPassthrough((placementId) {
  // Encore didn't result in a purchase; resume your original flow
});
```

**Adapty (adapty_flutter):**
```dart
Encore.shared.onPurchaseRequest((purchaseRequest) async {
  final paywall = await Adapty().getPaywall(placementId: 'your_paywall');
  final products = await Adapty().getPaywallProducts(paywall: paywall);
  final product = products.firstWhere((p) => p.vendorProductId == purchaseRequest.productId);
  await Adapty().makePurchase(product: product);
});

Encore.shared.onPurchaseComplete((result, productId) {
  debugPrint('Purchase completed: $productId');
});

Encore.shared.onPassthrough((placementId) {
  // Encore didn't result in a purchase; resume your original flow
});
```

**Qonversion (qonversion_flutter):**
```dart
Encore.shared.onPurchaseRequest((purchaseRequest) async {
  await Qonversion.getSharedInstance().purchaseProduct(purchaseRequest.productId);
});

Encore.shared.onPassthrough((placementId) {
  // Encore didn't result in a purchase; resume your original flow
});
```

**No third-party manager (native StoreKit/Play Billing handled by Encore):**
If no subscription manager is detected, **do not set `onPurchaseRequest`**. The SDK falls back to native StoreKit 2 / Play Billing automatically. Only register the passthrough:
```dart
Encore.shared.onPassthrough((placementId) {
  // Encore didn't result in a purchase; resume your original flow
});
```

## Paywall Dismissal (churn-intervention, the default)

This is the core integration point for Encore's default use case. Encore should be triggered when a user dismisses their paywall (taps the X, swipes down, or otherwise closes it without purchasing). Every placement is `churn-intervention` unless a `useCase` is set explicitly, so nothing here changes if the developer also wants the reward moment below.

Search for paywall-related code: a widget named `*Paywall*`/`*Subscription*`/`*Premium*`/`*Upgrade*`/`*Upsell*` with a close handler, or the subscription manager's own paywall UI dismissal callback.

```dart
// In the paywall widget's close handler:
onPressed: () {
  Navigator.of(context).pop();
  Encore.placement('paywall_dismiss').show();
}
```

**Hardening: for any async dismiss handler that awaits `show()` *before* running the original action**, use a file-private reentrancy guard and a `context.mounted` check:

```dart
bool _encoreHandlingDismiss = false;

Future<void> _encoreDismiss(BuildContext context, VoidCallback original) async {
  if (_encoreHandlingDismiss) return;
  _encoreHandlingDismiss = true;
  try {
    await Encore.placement('paywall_dismiss').show();
    if (context.mounted) original();
  } finally {
    _encoreHandlingDismiss = false;
  }
}
```

This prevents double-fire on rapid taps and avoids using a `BuildContext` across an async gap after the widget has unmounted. Keep `_encoreHandlingDismiss` and `_encoreDismiss` as **top-level file-private** symbols; do **not** convert a `StatelessWidget` to `StatefulWidget` or add instance fields just to hold this state.

**Back-navigation note:** if the dismiss signal is a default Flutter `AppBar` back chevron, Android system back, or iOS edge-swipe, wrap the screen root in `PopScope(canPop: false, onPopInvoked: ...)` and call the helper from there. Be aware that `canPop: false` disables the iOS interactive edge-swipe animation on this screen; call this out in your final report so the user is not surprised.

**If no paywall is found**, ask the user: "I couldn't find a paywall or subscription screen in your project. Where is your paywall located? I need to know so I can trigger Encore when the user dismisses it. Please point me to the file/screen and the close/dismiss button or gesture handler."

## Reward Moments (optional)

Before moving on, ask: **"Do you also want to celebrate a moment your app already detects, like a completed purchase, a kept streak, or a cleared milestone? Encore calls this Reward Users."**

**Not yet functional on Flutter.** The Dart-level `EncoreUseCase` API exists and type-checks, but neither native plugin bridge (`ios/Classes/EncoreFlutterPlugin.swift`, `android/.../EncoreFlutterPlugin.kt`) implements the options-carrying call yet; calling it resolves `EncorePresentationResultNotGranted(reason: 'use_case_unsupported')` by design (verify against the checked-out SDK source, not just this note, since this changes as the native bridge ships). **Do not wire this.** Tell the user plainly that Reward Users isn't available on Flutter yet because the native bridge doesn't carry it through, and move on. Writing the call anyway would compile and look complete while doing nothing at runtime, which is worse than not writing it.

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

## Build Check

`flutter analyze` then `flutter build apk --debug` (or equivalent). Must complete with zero new warnings or errors vs. the pre-integration baseline.

## Remaining Tasks

When assembling Step 2's checklist (see the main command file), this platform contributes:

- [ ] **Replace the API key**: go to dashboard.encorekit.com, create your app, and replace `<USER_API_KEY>` with your actual API key (starts with `pk_live_` for production or `pk_test_` for testing)
- [ ] **Set log level to `EncoreLogLevel.none`** before shipping to production
- [ ] **Identify users**: call `identify()` after login with the user's ID and attributes for better offer targeting; call `reset()` on logout
- [ ] **Configure App Store Server Notifications** (iOS side) and **Google RTDN** (Android side): set the respective webhook URLs (`https://api.encorekit.com/encore/webhooks/apple`, `https://api.encorekit.com/encore/webhooks/google`) for analytics
- [ ] **Test the integration**: use a `pk_test_` API key during development to bypass geo-filtering

Do not include an "Enable Reward Users" item; Flutter doesn't support the use case yet, so there's nothing enabling would fix today. If the user asked for it, make sure your response already told them plainly instead of leaving it as a to-do.
