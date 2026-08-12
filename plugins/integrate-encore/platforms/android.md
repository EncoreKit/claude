# Android (Native Kotlin) Integration

Self-contained walkthrough for this platform. Steps 0, 1, and 3 (git safety, detection, verify/commit) live in the main command file; everything platform-specific is here.

## Install: Maven Central

1. Add the dependency to the app-level `build.gradle.kts`:
```kotlin
dependencies {
    implementation("com.encorekit:encore:1.+")
}
```

2. Sync Gradle and verify the import:
```kotlin
import com.encorekit.encore.Encore
```

## Configure

**Ask the user for their Encore API key before writing any config code, as a plain conversational question, not a multiple-choice prompt.** The key is a free-form secret string, not a choice among options: asking "want to paste your key?" as a selectable option just forces a second round-trip to get the actual value. Ask directly ("What's your Encore API key? Format `pk_live_...` or `pk_test_...`.") so the user can type or paste it straight into their next message. Do not invent a placeholder; if the user doesn't have one yet, pause and direct them to dashboard.encorekit.com first.

Find or create a custom `Application` subclass and add:

```kotlin
import com.encorekit.encore.Encore
import com.encorekit.encore.core.canonical.LogLevel

class YourApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        Encore.shared.configure(
            context = this,
            apiKey = "<USER_API_KEY>",  // TODO: Replace with your API key from dashboard.encorekit.com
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

## Subscription Manager

Detect what subscription/billing manager the project uses. Search for: `RevenueCat`/`Purchases.sharedInstance`, `Adapty`, `Qonversion`, or `BillingClient`/`com.android.billingclient` (native Play Billing).

- If **multiple managers** are found, ask the user which one Encore should route purchases through.
- If **none** is found, ask which one they use, or whether to use Encore's built-in billing.

Register handlers with **real purchase code**, not TODOs.

**RevenueCat:**
```kotlin
Encore.shared.onPurchaseRequest { activity, request ->
    val product = Purchases.sharedInstance.getProducts(listOf(request.productId)).firstOrNull()
    if (product != null) {
        Purchases.sharedInstance.purchase(PurchaseParams.Builder(activity, product).build())
    }
}

Encore.shared.onPassthrough { placementId ->
    // Encore didn't result in a purchase; resume your original flow
}
```

**Adapty:**
```kotlin
Encore.shared.onPurchaseRequest { activity, request ->
    val paywall = Adapty.getPaywall("your_paywall_id")
    val products = Adapty.getPaywallProducts(paywall)
    val product = products.firstOrNull { it.vendorProductId == request.productId }
    if (product != null) {
        Adapty.makePurchase(activity, product)
    }
}

Encore.shared.onPurchaseComplete { result, productId ->
    Adapty.reportTransaction(result.purchaseToken)
}

Encore.shared.onPassthrough { placementId ->
    // Encore didn't result in a purchase; resume your original flow
}
```

**Qonversion:**
```kotlin
Encore.shared.onPurchaseRequest { activity, request ->
    Qonversion.shared().purchase(activity, request.productId)
}

Encore.shared.onPassthrough { placementId ->
    // Encore didn't result in a purchase; resume your original flow
}
```

**Native Play Billing (or no third-party manager), Encore's built-in billing:**
```kotlin
Encore.shared.onPurchaseRequest { activity, request ->
    Encore.shared.purchaseSubscription(
        activity = activity,
        productId = request.productId,
        offerId = request.promoOfferId
    )
}

Encore.shared.onPassthrough { placementId ->
    // Encore didn't result in a purchase; resume your original flow
}
```

## Paywall Dismissal (churn-intervention, the default)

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

## Reward Moments (optional)

Before moving on, ask: **"Do you also want to celebrate a moment your app already detects, like a completed purchase, a kept streak, or a cleared milestone? Encore calls this Reward Users."** If no, skip to User Identification.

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
