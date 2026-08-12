# Android (Native Kotlin) Integration

Self-contained walkthrough for this platform. Steps 0, 1, 2, and 4 (git safety, detection, use-case choice, verify/commit) live in the main command file; everything platform-specific is here. **Reward Users is fully supported on Android** (see Reward Moments below) — if the Step 2 answer was Reward Users only, skip straight to the "Reward Users only" note under Configure and skip Subscription Manager entirely.

## Install: Maven Central

1. Add the dependency to the app-level `build.gradle.kts`:
```kotlin
dependencies {
    implementation("com.encorekit:encore:2.+")
}
```

   **If Gradle can't resolve a `2.+` version, the release hasn't shipped yet.** Stop and tell the user: check `https://mvnrepository.com/artifact/com.encorekit/encore` for the current version, or ask whoever maintains this file whether the 2.0 install instructions below are ready to use yet. Do not silently fall back to `1.+`; this file's API calls (`EncorePurchaseController`, `UnlockMode`) do not exist before `2.0.0`.

2. Sync Gradle and verify the import:
```kotlin
import com.encorekit.encore.Encore
```

## Configure

**Ask the user for their Encore API key before writing any config code, as a plain conversational question, not a multiple-choice prompt.** The key is a free-form secret string, not a choice among options: asking "want to paste your key?" as a selectable option just forces a second round-trip to get the actual value. Ask directly ("What's your Encore API key? Format `pk_live_...` or `pk_test_...`.") so the user can type or paste it straight into their next message. Do not invent a placeholder; if the user doesn't have one yet, pause and direct them to dashboard.encorekit.com first.

Hold onto the key: the actual `configure()` call happens at the end of the Subscription Manager section below, once the purchase controller (or the decision that none is needed) exists. `configure()` takes the controller as one argument, so there is nothing to gain from calling it twice.

**Reward Users only (from Step 2):** skip the Subscription Manager section below entirely — a reward claim never leads to a purchase, so there's no controller to build. Jump straight to the `configure()` call at the end of that section, passing `purchaseController = null`, then continue to Reward Moments.

## Subscription Manager

**Skip this entire section if the Step 2 answer was Reward Users only.** Only Reduce Churn can lead to a purchase.

Detect what subscription/billing manager the project uses. Search for: `RevenueCat`/`Purchases.sharedInstance`, `Adapty`, `Qonversion`, or `BillingClient`/`com.android.billingclient` (native Play Billing).

- If **multiple managers** are found, ask the user which one Encore should route purchases through.
- If **none** is found, ask which one they use, or whether they'll write their own Play Billing controller.

**The 2.0 surface replaced the old closure-based `onPurchaseRequest`/`onPassthrough` API with a single `EncorePurchaseController` interface, registered once at `configure()`.** The closure form no longer exists, and there is no built-in billing fallback anymore either: with no controller registered, a configured product resolves `PublisherOutcome.NotAttempted` and nothing is ever charged. Write a small class implementing the interface with **real purchase code**, not a TODO. There is no separate "passthrough" registration either: a `show()` call's returned `PresentationResult` already tells the caller whether a purchase happened, so passthrough-style "resume my own flow" logic reads that result at the call site (Paywall Dismissal, below) rather than a global handler here.

**RevenueCat:**
```kotlin
class AppPurchases : EncorePurchaseController {
    override suspend fun purchase(activity: Activity, request: PurchaseRequest): EncorePurchaseResult {
        return try {
            val product = Purchases.sharedInstance
                .awaitGetProducts(listOf(request.productId))
                .firstOrNull() ?: return EncorePurchaseResult.Cancelled
            Purchases.sharedInstance.awaitPurchase(PurchaseParams.Builder(activity, product).build())
            EncorePurchaseResult.Purchased
        } catch (e: PurchasesTransactionException) {
            if (e.userCancelled) EncorePurchaseResult.Cancelled else throw e
        }
    }
}
```

**Adapty:**
```kotlin
class AppPurchases : EncorePurchaseController {
    override suspend fun purchase(activity: Activity, request: PurchaseRequest): EncorePurchaseResult {
        val paywall = Adapty.getPaywall("your_paywall_id")
        val products = Adapty.getPaywallProducts(paywall)
        val product = products.firstOrNull { it.vendorProductId == request.productId }
            ?: return EncorePurchaseResult.Cancelled
        Adapty.makePurchase(activity, product)
        return EncorePurchaseResult.Purchased
    }
}
```

**Qonversion:**
```kotlin
class AppPurchases : EncorePurchaseController {
    override suspend fun purchase(activity: Activity, request: PurchaseRequest): EncorePurchaseResult {
        Qonversion.shared().purchase(activity, request.productId)
        return EncorePurchaseResult.Purchased
    }
}
```

**Native Play Billing (no third-party manager):** write your own controller directly against `BillingClient`. Follow [Google's Play Billing integration guide](https://developer.android.com/google/play/billing/integrate) for the connection/launch/acknowledge steps; the shape below is everything Encore requires of it:
```kotlin
class AppPurchases(private val billing: MyBillingStack) : EncorePurchaseController {
    override suspend fun purchase(activity: Activity, request: PurchaseRequest): EncorePurchaseResult {
        return when (billing.purchase(activity, request.productId, request.promoOfferId)) {
            MyOutcome.Success -> EncorePurchaseResult.Purchased
            MyOutcome.Cancelled -> EncorePurchaseResult.Cancelled
            MyOutcome.Deferred -> EncorePurchaseResult.Pending  // parental approval / SCA
        }
    }
}
```

**Now call `configure()`, in a custom `Application` subclass's `onCreate()`:**

```kotlin
import com.encorekit.encore.Encore
import com.encorekit.encore.core.canonical.LogLevel
import com.encorekit.encore.UnlockMode

class YourApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        Encore.shared.configure(
            context = this,
            apiKey = "<USER_API_KEY>",  // TODO: Replace with your API key from dashboard.encorekit.com
            purchaseController = AppPurchases(),  // null if no manager was found and native billing wasn't chosen either
            unlock = UnlockMode.Optimistic,  // or .Strict; see "Entitlement Timing" below
            logLevel = LogLevel.DEBUG  // TODO: Change to LogLevel.NONE for production
        )
    }
}
```

If a custom Application class was created, register it in `AndroidManifest.xml`:
```xml
<application
    android:name=".YourApplication"
    ...>
```

**Entitlement timing.** Ask the user directly, in plain language, rather than leaving this as a checklist item: "Should people get access to what they unlocked right away, or only once we've confirmed the purchase with the advertiser? The second option is slower but never grants on a purchase that turns out to be invalid." Set `unlock = UnlockMode.Optimistic` for the first answer, `UnlockMode.Strict` for the second. Don't use the word "unlock mode" in the question itself.

## Paywall Dismissal (churn-intervention, the default)

**Skip this section if the Step 2 answer was Reward Users only.**

This is the core integration point for Encore's default use case. Encore should be triggered when a user dismisses their paywall (taps the X, swipes down, or otherwise closes it without purchasing). Every placement is `churn-intervention` unless a `useCase` is set explicitly, so nothing here changes if the developer also wants the reward moment below.

Search for paywall-related code: a screen named `*Paywall*`/`*Subscription*`/`*Premium*`/`*Upgrade*`/`*Upsell*` with a close/dismiss handler, or the subscription manager's own paywall UI dismissal callback.

```kotlin
// In the paywall's close/dismiss handler:
closeButton.setOnClickListener {
    lifecycleScope.launch {
        Encore.placement("paywall_dismiss").show(activity)
    }
}
```

`show(activity)` is a suspend function, so it needs a coroutine scope, as shown above.

**If no paywall is found**, ask the user: "I couldn't find a paywall or subscription screen in your project. Where is your paywall located? I need to know so I can trigger Encore when the user dismisses it. Please point me to the file/screen and the close/dismiss button or gesture handler."

## Reward Moments

**Do this section if the Step 2 answer was Reward Users or both; skip to User Identification if it was Reduce Churn only.** (The question was already asked in Step 2 — don't ask it again here.)

**Fully supported on Android.** Find where the app detects the reward moment (a purchase success handler, a streak-completion check, a milestone callback) and add:

```kotlin
lifecycleScope.launch {
    Encore.placement("streak_day_7")
        .useCase(UseCase.POST_ACTION_REWARD)
        .show(activity)
}
```

Same optional `.headline(_:)`/`.subheadline(_:)` overrides as iOS.

**Important:** `post-action-reward` is off by default for every app and has no self-serve dashboard toggle yet. Tell the user this explicitly and include it in the Remaining Tasks checklist below. A well-formed request for a use case the app is not enabled for resolves as if there were no eligible offers, not as an error, so a developer who skips this warning sees nothing and has no way to tell why.

## User Identification (optional but recommended)

Search for the app's authentication/login flow and add:

```kotlin
// After successful login:
Encore.shared.identify(
    userId = user.id,
    attributes = UserAttributes(
        email = user.email,
        subscriptionTier = "free"
    )
)

// On logout:
Encore.shared.reset()
```

## Build Check

`./gradlew assembleDebug`. Must complete with zero new warnings or errors vs. the pre-integration baseline.

## Remaining Tasks

When assembling Step 2's checklist (see the main command file), this platform contributes:

- [ ] **Replace the API key**: go to dashboard.encorekit.com, create your app, and replace `<USER_API_KEY>` with your actual API key (starts with `pk_live_` for production or `pk_test_` for testing)
- [ ] **Set log level to `LogLevel.NONE`** before shipping to production
- [ ] **Identify users**: call `identify()` after login with the user's ID and attributes for better offer targeting; call `reset()` on logout
- [ ] **Configure Google Real-Time Developer Notifications**: set up RTDN in Google Play Console pointing to `https://api.encorekit.com/encore/webhooks/google` for analytics
- [ ] **Test the integration**: use a `pk_test_` API key during development to bypass geo-filtering
- [ ] **Enable Reward Users** (only if wired above): `post-action-reward` is off by default and has no self-serve toggle yet; contact Encore to turn it on for this app before the reward moment renders anything
