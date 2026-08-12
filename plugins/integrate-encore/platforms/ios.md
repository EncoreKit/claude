# iOS (Swift) Integration

Self-contained walkthrough for this platform. Steps 0, 1, 2, and 4 (git safety, detection, use-case choice, verify/commit) live in the main command file; everything platform-specific is here. **Reward Users is fully supported on iOS** (see Reward Moments below) — if the Step 2 answer was Reward Users only, skip straight to the "Reward Users only" note under Configure and skip Subscription Manager entirely.

## Install: Swift Package Manager

1. Tell the user to add the package in Xcode:
   - File > Add Package Dependencies
   - Repository URL: `https://github.com/EncoreKit/ios-sdk`
   - Dependency Rule: "Up to Next Major Version", lower bound `2.0.0`
   - Add to their app target

   **If Xcode can't resolve a `2.0.0`-or-later version, the release hasn't shipped yet** (there is no `v2.0.0` tag as of this writing). Stop and tell the user: check `https://github.com/EncoreKit/ios-sdk/releases` for the current tag, or ask whoever maintains this file whether the 2.0 install instructions below are ready to use yet. Do not silently fall back to a `1.x` install; this file's API calls (`EncorePurchaseController`) do not exist before `2.0.0`.

2. Verify the import works by adding to the app entry point:
```swift
import Encore
```

## Configure

**Ask the user for their Encore API key before writing any config code, as a plain conversational question, not a multiple-choice prompt.** The key is a free-form secret string, not a choice among options: asking "want to paste your key?" as a selectable option just forces a second round-trip to get the actual value. Ask directly ("What's your Encore API key? Format `pk_live_...` or `pk_test_...`.") so the user can type or paste it straight into their next message. Do not invent a placeholder; if the user doesn't have one yet, pause and direct them to dashboard.encorekit.com first.

Hold onto the key: the actual `configure()` call happens at the end of the Subscription Manager section below, once the purchase controller (or the decision that none is needed) exists. `configure()` takes the controller as one argument, so there is nothing to gain from calling it twice.

**Reward Users only (from Step 2):** skip the Subscription Manager section below entirely — a reward claim never leads to a purchase, so there's no controller to build. Jump straight to the `configure()` call at the end of that section, passing `purchaseController: nil`, then continue to Reward Moments.

## Subscription Manager

**Skip this entire section if the Step 2 answer was Reward Users only.** Only Reduce Churn can lead to a purchase.

Detect what subscription/billing manager the project uses. Search for: `RevenueCat`/`Purchases.shared`/`Purchases.configure`/`RevenueCatUI`, `Superwall`/`SuperwallKit`/`SuperwallDelegate`, `Adapty`/`AdaptyUI`/`AdaptyPaywall`, `Qonversion`/`QonversionConfig`, or `StoreKit`/`Product.products`/`SKPaymentQueue` (native).

- If **multiple managers** are found, ask the user which one Encore should route purchases through.
- If **none** is found, ask which one they use, or whether to use native StoreKit.

**The 2.0 surface replaced the old closure-based `onPurchaseRequest`/`onPassthrough` API with a single `EncorePurchaseController` protocol, registered once at `configure()`.** The closure form no longer exists on `main`; write a small class conforming to the protocol with **real purchase code**, not a TODO. There is no separate "passthrough" registration either: a `show()` call's returned `PresentationResult` already tells the caller whether a purchase happened, so passthrough-style "resume my own flow" logic reads that result at the call site (Paywall Dismissal, below) rather than a global handler here.

**RevenueCat:**
```swift
final class AppPurchases: EncorePurchaseController {
    func purchase(_ request: PurchaseRequest) async throws -> EncorePurchaseResult {
        let products = try await Purchases.shared.products([request.productId])
        guard let product = products.first else { return .cancelled }
        switch try await Purchases.shared.purchase(product: product) {
        case .userCancelled: return .cancelled
        default: return .purchased
        }
    }
}
```

**Superwall:**
```swift
final class AppPurchases: EncorePurchaseController {
    func purchase(_ request: PurchaseRequest) async throws -> EncorePurchaseResult {
        guard let product = try await Product.products(for: [request.productId]).first else { return .cancelled }
        switch try await product.purchase() {
        case .userCancelled: return .cancelled
        case .pending: return .pending
        default: return .purchased
        }
    }
}
```

**Adapty:**
```swift
final class AppPurchases: EncorePurchaseController {
    func purchase(_ request: PurchaseRequest) async throws -> EncorePurchaseResult {
        let products = try await Adapty.getPaywallProducts(paywall: paywall)
        guard let product = products.first(where: { $0.vendorProductId == request.productId }) else { return .cancelled }
        switch try await Adapty.makePurchase(product: product) {
        case .userCancelled: return .cancelled
        default: return .purchased
        }
    }
}
```

**Qonversion:**
```swift
final class AppPurchases: EncorePurchaseController {
    func purchase(_ request: PurchaseRequest) async throws -> EncorePurchaseResult {
        try await Qonversion.shared().purchaseProduct(productId: request.productId)
        return .purchased
    }
}
```

**Native StoreKit 2 (no third-party manager):**
```swift
final class AppPurchases: EncorePurchaseController {
    func purchase(_ request: PurchaseRequest) async throws -> EncorePurchaseResult {
        guard let product = try await Product.products(for: [request.productId]).first else { return .cancelled }
        switch try await product.purchase() {
        case .userCancelled: return .cancelled
        case .pending: return .pending
        default: return .purchased
        }
    }
}
```

**Now call `configure()`, in the `@main` App struct's `init()` (SwiftUI) or `AppDelegate`'s `application(_:didFinishLaunchingWithOptions:)` (UIKit):**

```swift
import Encore

Encore.shared.configure(
    apiKey: "<USER_API_KEY>",  // TODO: Replace with your API key from dashboard.encorekit.com
    purchaseController: AppPurchases(),  // nil if no manager was found and native billing wasn't chosen either
    options: .init(
        logLevel: .debug,  // TODO: Change to .none for production
        unlock: .optimistic  // or .strict; see "Entitlement Timing" below
    )
)
```

**Entitlement timing.** Ask the user directly, in plain language, rather than leaving this as a checklist item: "Should people get access to what they unlocked right away, or only once we've confirmed the purchase with the advertiser? The second option is slower but never grants on a purchase that turns out to be invalid." Set `unlock: .optimistic` for the first answer, `.strict` for the second. Don't use the word "unlock mode" in the question itself.

## Paywall Dismissal (churn-intervention, the default)

**Skip this section if the Step 2 answer was Reward Users only.**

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

## Reward Moments

**Do this section if the Step 2 answer was Reward Users or both; skip to User Identification if it was Reduce Churn only.** (The question was already asked in Step 2 — don't ask it again here.)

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
