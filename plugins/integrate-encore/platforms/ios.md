# iOS (Swift) Integration

Self-contained walkthrough for this platform. Steps 0, 1, and 3 (git safety, detection, verify/commit) live in the main command file; everything platform-specific is here.

## Install: Swift Package Manager

1. Tell the user to add the package in Xcode:
   - File > Add Package Dependencies
   - Repository URL: `https://github.com/EncoreKit/ios-sdk`
   - Dependency Rule: "Up to Next Major Version", lower bound `1.0.0`
   - Add to their app target

2. Verify the import works by adding to the app entry point:
```swift
import Encore
```

## Configure

**Ask the user for their Encore API key before writing any config code, as a plain conversational question, not a multiple-choice prompt.** The key is a free-form secret string, not a choice among options: asking "want to paste your key?" as a selectable option just forces a second round-trip to get the actual value. Ask directly ("What's your Encore API key? Format `pk_live_...` or `pk_test_...`.") so the user can type or paste it straight into their next message. Do not invent a placeholder; if the user doesn't have one yet, pause and direct them to dashboard.encorekit.com first.

Find the `@main` App struct (SwiftUI) or `AppDelegate` (UIKit) and add:

```swift
import Encore

// In init() for SwiftUI App struct, or application(_:didFinishLaunchingWithOptions:) for UIKit
Encore.shared.configure(
    apiKey: "<USER_API_KEY>",  // TODO: Replace with your API key from dashboard.encorekit.com
    logLevel: .debug  // TODO: Change to .none for production
)
```

## Subscription Manager

Detect what subscription/billing manager the project uses. Search for: `RevenueCat`/`Purchases.shared`/`Purchases.configure`/`RevenueCatUI`, `Superwall`/`SuperwallKit`/`SuperwallDelegate`, `Adapty`/`AdaptyUI`/`AdaptyPaywall`, `Qonversion`/`QonversionConfig`, or `StoreKit`/`Product.products`/`SKPaymentQueue` (native).

- If **multiple managers** are found, ask the user which one Encore should route purchases through.
- If **none** is found, ask which one they use, or whether to use native StoreKit.

Register handlers with **real purchase code**, not TODOs.

**RevenueCat:**
```swift
Encore.shared
    .onPurchaseRequest { purchaseRequest in
        let products = try await Purchases.shared.products([purchaseRequest.productId])
        guard let product = products.first else { return }
        try await Purchases.shared.purchase(product: product)
    }
    .onPassthrough { placementId in
        // Encore didn't result in a purchase; resume your original flow
    }
```

**Superwall:**
```swift
Encore.shared
    .onPurchaseRequest { purchaseRequest in
        guard let product = try await Product.products(for: [purchaseRequest.productId]).first else { return }
        let result = try await product.purchase()
    }
    .onPassthrough { placementId in
        // Encore didn't result in a purchase; resume your original flow
    }
```

**Adapty:**
```swift
Encore.shared
    .onPurchaseRequest { purchaseRequest in
        let products = try await Adapty.getPaywallProducts(paywall: paywall)
        guard let product = products.first(where: { $0.vendorProductId == purchaseRequest.productId }) else { return }
        try await Adapty.makePurchase(product: product)
    }
    .onPurchaseComplete { transaction, productId in
        try? await Adapty.reportTransaction(transaction)
    }
    .onPassthrough { placementId in
        // Encore didn't result in a purchase; resume your original flow
    }
```

**Qonversion:**
```swift
Encore.shared
    .onPurchaseRequest { purchaseRequest in
        try await Qonversion.shared().purchaseProduct(productId: purchaseRequest.productId)
    }
    .onPurchaseComplete { transaction, productId in
        Qonversion.shared().syncStoreKit2Purchases()
    }
    .onPassthrough { placementId in
        // Encore didn't result in a purchase; resume your original flow
    }
```

**Native StoreKit 2 (no third-party manager):**
```swift
Encore.shared
    .onPurchaseRequest { purchaseRequest in
        guard let product = try await Product.products(for: [purchaseRequest.productId]).first else { return }
        let result = try await product.purchase()
    }
    .onPassthrough { placementId in
        // Encore didn't result in a purchase; resume your original flow
    }
```

## Paywall Dismissal (churn-intervention, the default)

This is the core integration point for Encore's default use case. Encore should be triggered when a user dismisses their paywall (taps the X, swipes down, or otherwise closes it without purchasing). Every placement is `churn-intervention` unless a `useCase` is set explicitly, so nothing here changes if the developer also wants the reward moment below.

Search for paywall-related code: RevenueCat's `PaywallView`/`presentPaywallIfNeeded`, Superwall's `SuperwallDelegate`/`PaywallInfo`, Adapty's `AdaptyUI`/`AdaptyPaywall`, or a custom screen named `*Paywall*`/`*Subscription*`/`*Premium*`/`*Upgrade*`/`*Upsell*` with a close/dismiss handler.

**RevenueCat:**
```swift
// Option 1: PaywallView with onRequestDismiss
PaywallView(
    placement: "your_placement",
    onRequestDismiss: { paywallInfo, paywallResult in
        Encore.placement("paywall_dismiss").show()
    }
)

// Option 2: presentPaywallIfNeeded modifier
.presentPaywallIfNeeded(
    onDismiss: {
        Encore.placement("paywall_dismiss").show()
    }
)
```

**Superwall:**
```swift
class YourSuperwallDelegate: SuperwallDelegate {
    func willDismissPaywall(withInfo paywallInfo: PaywallInfo) {
        Encore.placement("paywall_dismiss").show()
    }
}
```

**Adapty:**
```swift
// In your AdaptyUI delegate or dismiss handler:
func paywallController(_ controller: AdaptyPaywallController, didFinish product: AdaptyPaywallProduct?) {
    if product == nil {
        // User dismissed without purchasing
        Encore.placement("paywall_dismiss").show()
    }
}
```

**Custom paywall (SwiftUI):**
```swift
// In the paywall view's close button action:
Button("Close") {
    dismiss()
    Task {
        let result = try? await Encore.placement("paywall_dismiss").show()
    }
}
```

**Custom paywall (UIKit):**
```swift
// In the paywall view controller's close action:
@objc func closeTapped() {
    dismiss(animated: true) {
        Encore.placement("paywall_dismiss").show()
    }
}
```

**If no paywall is found**, ask the user: "I couldn't find a paywall or subscription screen in your project. Where is your paywall located? I need to know so I can trigger Encore when the user dismisses it. Please point me to the file/screen and the close/dismiss button or gesture handler."

## Reward Moments (optional)

Before moving on, ask: **"Do you also want to celebrate a moment your app already detects, like a completed purchase, a kept streak, or a cleared milestone? Encore calls this Reward Users."** If no, skip to User Identification.

**Fully supported on iOS.** Find where the app detects the reward moment (a purchase success handler, a streak-completion check, a milestone callback) and add:

```swift
Encore.shared.placement("streak_day_7")
    .useCase(.postActionReward)
    .show()
```

`.headline(_:)` and `.subheadline(_:)` are optional per-call overrides; without them the copy comes from the Encore dashboard.

**Important:** `post-action-reward` is off by default for every app and has no self-serve dashboard toggle yet. Tell the user this explicitly and include it in the Remaining Tasks checklist below. A well-formed request for a use case the app is not enabled for resolves as if there were no eligible offers, not as an error, so a developer who skips this warning sees nothing and has no way to tell why.

## User Identification (optional but recommended)

Search for the app's authentication/login flow and add:

```swift
// After successful login:
Encore.shared.identify(
    userId: user.id,
    attributes: UserAttributes(
        email: user.email,
        subscriptionTier: "free"  // or current tier
    )
)

// On logout:
Encore.shared.reset()
```

## Build Check

`xcodebuild -scheme <Scheme> -destination 'generic/platform=iOS' build` (or open in Xcode and build). Must complete with zero new warnings or errors vs. the pre-integration baseline.

## Remaining Tasks

When assembling Step 2's checklist (see the main command file), this platform contributes:

- [ ] **Replace the API key**: go to dashboard.encorekit.com, create your app, and replace `<USER_API_KEY>` with your actual API key (starts with `pk_live_` for production or `pk_test_` for testing)
- [ ] **Set log level to `.none`** before shipping to production
- [ ] **Identify users**: call `identify()` after login with the user's ID and attributes for better offer targeting; call `reset()` on logout
- [ ] **Configure App Store Server Notifications**: set webhook URL to `https://api.encorekit.com/encore/webhooks/apple` in App Store Connect for analytics
- [ ] **Test the integration**: use a `pk_test_` API key during development to bypass geo-filtering
- [ ] **Enable Reward Users** (only if wired above): `post-action-reward` is off by default and has no self-serve toggle yet; contact Encore to turn it on for this app before the reward moment renders anything

## Platform Notes

- **iOS requires iOS 15+.** On older versions, `show()` returns not-granted with reason `unsupportedOS`; the app still works fine.
