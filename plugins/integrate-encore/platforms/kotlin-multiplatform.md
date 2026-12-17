# Kotlin Multiplatform Integration

> **Deprecated: `SKILL.md` no longer routes here.** The Encore Kotlin Multiplatform SDK is deprecated, so a Kotlin Multiplatform project gets the native SDKs in each app instead (see Step 1 of `SKILL.md`). This file stays only for a project that already uses the Kotlin Multiplatform SDK and asks to keep it.

Self-contained walkthrough for this platform. Steps 0 to 5 (git safety, detection, use-case choice, placement plan, verify/commit) live in the main command file; everything platform-specific is here. **Reward Users is not supported on Kotlin Multiplatform.** A project that keeps this SDK gets Reduce Churn only; say so before any edit.

## Install: Gradle

1. Add to the shared module's `build.gradle.kts`. Use an open-ended patch range rather than pinning an exact version, so the integration doesn't go stale:
```kotlin
kotlin {
    sourceSets {
        commonMain.dependencies {
            implementation("com.encorekit:encore-kmp:0.1.+")
        }
    }
}
```

2. If targeting iOS, run: `./gradlew :shared:podInstall`

3. Verify the import:
```kotlin
import com.encorekit.kmp.Encore
```

## Configure

**Ask the user for their Encore API key before writing any config code, as a plain conversational question, not a multiple-choice prompt.** The key is a free-form secret string, not a choice among options: asking "want to paste your key?" as a selectable option just forces a second round-trip to get the actual value. Ask directly ("What's your Encore API key? Format `pk_live_...` or `pk_test_...`.") so the user can type or paste it straight into their next message. Do not invent a placeholder; if the user doesn't have one yet, pause and direct them to dashboard.encorekit.com first.

`configure()` on Kotlin Multiplatform has no `unlock`/entitlement-timing parameter at all: there is nothing to set here, unlike the other platforms where one exists but is simply left at its default.

**Android, Application.onCreate():**
```kotlin
import com.encorekit.kmp.Encore
import com.encorekit.kmp.configure
import com.encorekit.kmp.models.LogLevel

class YourApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        Encore.configure(
            context = this,
            apiKey = "<USER_API_KEY>",  // TODO: Replace with your API key
            logLevel = LogLevel.DEBUG  // TODO: Change to LogLevel.NONE for production
        )
    }
}
```

**Android, Activity lifecycle (required for presenting offers):**
```kotlin
import com.encorekit.kmp.Encore
import com.encorekit.kmp.setActivity

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Encore.setActivity(this)
    }

    override fun onDestroy() {
        Encore.setActivity(null)
        super.onDestroy()
    }
}
```

**iOS, App entry point (SwiftUI):**
```swift
import EncoreKMP

@main
struct YourApp: App {
    init() {
        Encore.shared.configure(apiKey: "<USER_API_KEY>", logLevel: .debug)
    }
}
```

## Subscription Manager

Detect what subscription/billing manager the project uses. Search for: `RevenueCat`/`Purchases.sharedInstance` in dependencies.

- If **multiple managers** are found, ask the user which one Encore should route purchases through.
- If **none** is found in the KMP project, do not set `onPurchaseRequest`; the native SDKs handle billing automatically via StoreKit 2 / Play Billing.

**RevenueCat:** RevenueCat's own SDK is not shared between targets (the Android RevenueCat SDK needs an `Activity` and differs from the iOS/Swift RevenueCat SDK), so `Encore.onPurchaseRequest`'s handler body cannot be written once in `commonMain`; register it from each platform's own entry point instead, immediately after that platform's `configure()`/`setActivity()` calls above.

**Android** (in `MainActivity` or wherever `Encore.setActivity()` is called, so an `Activity` is in scope):
```kotlin
Encore.onPurchaseRequest { request ->
    val product = Purchases.sharedInstance.getProducts(listOf(request.productId)).firstOrNull()
    if (product != null) {
        Purchases.sharedInstance.purchase(PurchaseParams.Builder(activity, product).build())
    }
}
```

**iOS** (in the `App` struct's `init()`, using the RevenueCat Swift SDK directly; this call goes through `Encore.shared`, not the shared Kotlin module, since the purchase itself is native Swift code):
```swift
Encore.shared.onPurchaseRequest { purchaseRequest in
    let products = try await Purchases.shared.products([purchaseRequest.productId])
    guard let product = products.first else { return }
    try await Purchases.shared.purchase(product: product)
}
```

Register `onPassthrough` once per platform the same way:
```kotlin
Encore.onPassthrough { placementId ->
    // Encore didn't result in a purchase; resume your original flow
}
```

**Native billing (no third-party manager):** only register the passthrough:
```kotlin
Encore.onPassthrough { placementId ->
    // Encore didn't result in a purchase; resume your original flow
}
```

## Paywall Dismissal (churn-intervention, the default)

This is the core integration point for Encore's default use case. Encore should be triggered when a user dismisses their paywall (taps the X, swipes down, or otherwise closes it without purchasing). Every placement is `churn-intervention` unless a `useCase` is set explicitly, but see Reward Moments below; KMP doesn't have that option at all today.

Search for paywall-related code: a screen named `*Paywall*`/`*Subscription*`/`*Premium*`/`*Upgrade*`/`*Upsell*` with a close/dismiss handler.

```kotlin
// In the paywall's close handler:
scope.launch {
    Encore.placement("paywall_dismiss").show()
}
```

**If no paywall is found**, ask the user: "I couldn't find a paywall or subscription screen in your project. Where is your paywall located? I need to know so I can trigger Encore when the user dismisses it. Please point me to the file/screen and the close/dismiss button or gesture handler."

## Reward Moments

**Not supported on Kotlin Multiplatform.** No `UseCase` type and no `.useCase()` method exist anywhere in this SDK (verify against the checked-out SDK source, not just this note; this changes if the feature ships here). **Do not write any code for this.** Tell the user plainly that Reward Users isn't available on Kotlin Multiplatform yet, full stop, and move on.

## Trigger Components

**Not supported on Kotlin Multiplatform.** This SDK has no Gifts Button or Claim Reminder (verify against the SDK source; this changes if they ship here). Write no code for them, and tell the user plainly.

## User Identification and User Data (required)

Search for the app's authentication/login flow. Call `identify()` at login and at launch for an already-signed-in user, with the app's own stable user ID (never an email address), and `reset()` on logout. Send the user data the app already has, following the "Send what you know about the user" section of `https://docs.encorekit.com/publishers/guides/integration-checklist`: **send no birth date and no age on this SDK for now**, even when the app stores one. It has no `age` field, and the native SDKs it wraps (see `gradle/libs.versions.toml`) send `dateOfBirth` to the server as the full date instead of turning it into an age on the device, which the checklist says never happens. Send `gender` only if the app asks the user for it, and only the answer the user chose, when it is exactly `female`, `male`, or `undisclosed` (omit any other answer, and never infer gender from a name, title, pronoun, or photo); send `countryCode` when known. Never send names, email addresses, or phone numbers.

```kotlin
// After successful login, and at launch for a signed-in user:
Encore.identify(
    userId = user.id,
    attributes = UserAttributes(
        countryCode = user.countryCode // ISO alpha-2, only when the app knows the real country
        // No dateOfBirth on Kotlin Multiplatform yet: the wrapped native SDKs send the full date.
    )
)

// On logout:
Encore.reset()
```

## Build Check

`./gradlew assembleDebug`. Must complete with zero new warnings or errors vs. the pre-integration baseline.

## Remaining Tasks

When assembling Step 4's checklist (see the main command file), this platform contributes:

- [ ] **Replace the API key**: go to dashboard.encorekit.com, create your app, and replace `<USER_API_KEY>` with your actual API key (starts with `pk_live_` for production or `pk_test_` for testing)
- [ ] **Set log level to `LogLevel.NONE`** before shipping to production
- [ ] **Check identify and user data**: `identify()` runs at login and launch, `reset()` on logout, and attributes carry no birth date or age
- [ ] **Age isn't sent on Kotlin Multiplatform yet**: the wrapped native SDKs send a birth date as the full date, so this integration sends none. Revisit once the KMP SDK wraps a native SDK that turns the date into an age on the device
- [ ] **Configure App Store Server Notifications** (iOS side) and **Google RTDN** (Android side): set the respective webhook URLs (`https://api.encorekit.com/encore/webhooks/apple`, `https://api.encorekit.com/encore/webhooks/google`) for analytics
- [ ] **Test the integration**: use a `pk_test_` API key during development to bypass geo-filtering

Do not include an "Enable Reward Users" item; Kotlin Multiplatform doesn't support the use case at all, so there's nothing enabling would fix today. If the user asked for it, make sure your response already told them plainly instead of leaving it as a to-do.
