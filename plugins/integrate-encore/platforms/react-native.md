# React Native Integration

Self-contained walkthrough for this platform. Steps 0, 1, 2, and 4 (git safety, detection, use-case choice, verify/commit) live in the main command file; everything platform-specific is here. **Reward Users is fully supported on React Native** (see Reward Moments below) — if the Step 2 answer was Reward Users only, skip straight to the "Reward Users only" note under Configure and skip Subscription Manager entirely.

## Install: npm

1. Install the package:
```bash
npm install @encorekit/react-native
```

2. iOS setup:
```bash
cd ios && pod install && cd ..
```

3. Android auto-links automatically; no extra setup.

4. Verify the import:
```tsx
import Encore, { EncoreProvider, UseCase } from '@encorekit/react-native';
import type { PurchaseController } from '@encorekit/react-native';
```

## Configure

**Ask the user for their Encore API key before writing any config code, as a plain conversational question, not a multiple-choice prompt.** The key is a free-form secret string, not a choice among options: asking "want to paste your key?" as a selectable option just forces a second round-trip to get the actual value. Ask directly ("What's your Encore API key? Format `pk_live_...` or `pk_test_...`.") so the user can type or paste it straight into their next message. Do not invent a placeholder; if the user doesn't have one yet, pause and direct them to dashboard.encorekit.com first.

Hold onto the key: the actual `configure()` call happens at the end of the Subscription Manager section below, once the purchase controller (or the decision that none is needed) exists. Binding the controller is part of configuring, so there's nothing to gain from configuring twice.

**Reward Users only (from Step 2):** skip the Subscription Manager section below entirely — a reward claim never leads to a purchase, so there's no controller to build. Wrap the app with `EncoreProvider apiKey="<USER_API_KEY>"`, omitting `purchaseController` entirely, then continue to Reward Moments.

## Subscription Manager

**Skip this entire section if the Step 2 answer was Reward Users only.** Only Reduce Churn can lead to a purchase.

Detect what subscription/billing manager the project uses. Search for: `react-native-purchases` (RevenueCat) or `react-native-iap` in dependencies.

- If **multiple managers** are found, ask the user which one Encore should route purchases through.
- If **none** is found, ask which one they use, or plan to use.

**The SDK has no built-in billing and never runs purchase code you didn't write.** Register a `PurchaseController` — a single function passed to `configure()`, not a set of closures registered separately — with **real purchase code**, not a TODO. `PurchaseController` is three-valued (`'purchased' | 'cancelled' | 'pending'`): map a deferred store transaction (Ask to Buy on iOS, SCA or a pending Play transaction on Android) to `'pending'`, never `'cancelled'` — the latter silently misreports a sale still in flight as a decline. Throw only for a real failure.

**RevenueCat (react-native-purchases):**
```tsx
import Purchases from 'react-native-purchases';
import type { PurchaseController } from '@encorekit/react-native';

const purchaseController: PurchaseController = async ({ productId }) => {
  try {
    await Purchases.purchaseProduct(productId);
    return 'purchased';
  } catch (error) {
    if (error.userCancelled) return 'cancelled';
    // RevenueCat surfaces a deferred store transaction as its payment-pending
    // error code — check the constant your installed version exports.
    if (isPaymentPending(error)) return 'pending';
    throw error;   // a real failure — Encore records it as publisher: 'failed'
  }
};
```

**react-native-iap:**
```tsx
import * as RNIap from 'react-native-iap';
import type { PurchaseController } from '@encorekit/react-native';

const purchaseController: PurchaseController = async ({ productId, basePlanId }) => {
  try {
    const purchase = await RNIap.requestSubscription({
      sku: productId,
      ...(basePlanId ? { subscriptionOffers: [{ sku: productId, offerToken: basePlanId }] } : {}),
    });
    if (isPending(purchase)) return 'pending';
    return 'purchased';
  } catch (error) {
    if (isUserCancelled(error)) return 'cancelled';
    if (isDeferredPayment(error)) return 'pending';
    throw error;
  }
};
```

**No third-party manager:** write your own controller directly against your billing library. Ask the user which one they plan to use rather than leaving a placeholder; the purchase controller must call a real billing API or the purchase will silently fail.

**Now bind the controller at `configure()`, wrapping the app root:**

```tsx
import { EncoreProvider } from '@encorekit/react-native';

export default function App() {
  return (
    <EncoreProvider
      apiKey="<USER_API_KEY>"  // TODO: Replace with your API key from dashboard.encorekit.com
      purchaseController={purchaseController}  // omit if no manager was found and native billing wasn't chosen either
      options={{
        logLevel: 'debug',    // TODO: Change to 'none' for production
        unlock: 'optimistic',  // or 'strict'; see "Entitlement Timing" below
      }}
    >
      <YourApp />
    </EncoreProvider>
  );
}
```

`EncoreProvider` calls `configure()` once, on mount, with the controller from its first render bound. If the controller genuinely has to change at runtime (e.g. a billing stack that only exists after login), swap it later with `Encore.setPurchaseController(controller)` — but that's a runtime detail to mention only if it comes up, not something to wire proactively.

**Entitlement timing.** Ask the user directly, in plain language, rather than leaving this as a checklist item: "Should people get access to what they unlocked right away, or only once we've confirmed the purchase with the advertiser? The second option is slower but never grants on a purchase that turns out to be invalid." Set `unlock: 'optimistic'` for the first answer, `'strict'` for the second. Don't use the word "unlock mode" in the question itself.

## Paywall Dismissal (churn-intervention, the default)

**Skip this section if the Step 2 answer was Reward Users only.**

This is the core integration point for Encore's default use case. Encore should be triggered when a user dismisses their paywall (taps the X, swipes down, or otherwise closes it without purchasing). Every placement is `churn-intervention` unless a `useCase` is set explicitly, so nothing here changes if the developer also wants the reward moment below.

Search for paywall-related code: a component named `*Paywall*`/`*Subscription*`/`*Premium*`/`*Upgrade*`/`*Upsell*` with a close handler, or the subscription manager's own paywall UI dismissal callback (RevenueCat's paywall dismiss callback, for example).

`show()` never rejects; there are no global callbacks to register. Read the result at the call site instead:

```tsx
// In the paywall component's close handler:
const handleClose = async () => {
  const result = await Encore.placement('paywall_dismiss').show();

  if (result.status === 'presented' && (result.claim !== null || result.publisher === 'purchased')) {
    // The user claimed an offer or completed a purchase — don't proceed with cancellation.
    return;
  }
  navigation.goBack();
};
```

**If no paywall is found**, ask the user: "I couldn't find a paywall or subscription screen in your project. Where is your paywall located? I need to know so I can trigger Encore when the user dismisses it. Please point me to the file/screen and the close/dismiss button or gesture handler."

## Reward Moments

**Do this section if the Step 2 answer was Reward Users or both; skip to User Identification if it was Reduce Churn only.** (The question was already asked in Step 2 — don't ask it again here.)

**Fully supported on React Native.** Find where the app detects the reward moment (a purchase success handler, a streak-completion check, a milestone callback) and add:

```tsx
import Encore, { UseCase } from '@encorekit/react-native';

await Encore.placement('streak_day_7')
  .useCase(UseCase.rewardUsers)
  .headline("That's three days in a row staying informed 🔥")
  .subheadline("Here's a little thank you from us")
  .show();
```

`.headline()`/`.subheadline()` are optional per-call overrides; without them the copy comes from the Encore dashboard.

**Important:** `post-action-reward` needs nothing turned on — it's granted automatically at app creation from whatever the project declared under Settings → Outcomes, so it works the moment this code ships. Don't tell the user to contact Encore or flip a dashboard toggle; there's nothing to do beyond what's written here.

## User Identification (optional but recommended)

Search for the app's authentication/login flow and add:

```tsx
// After successful login:
await Encore.identify(user.id, {
  email: user.email,
  subscriptionTier: 'free',
});

// On logout:
await Encore.reset();
```

## Observing outcomes globally (optional)

For analytics forwarding, app-owned state, or a debug overlay, `Encore.onOutcome()` subscribes to every presentation outcome from one place instead of reading the result at each call site. This is additive, not a replacement for reading `show()`'s result — mention it only if the developer's app has a natural place for centralized outcome logging (e.g. an existing analytics wrapper), don't wire it unprompted.

## Build Check

`npx tsc --noEmit` and a platform build (`pod install` + `xcodebuild`, or `./gradlew assembleDebug`). Must complete with zero new warnings or errors vs. the pre-integration baseline.

## Remaining Tasks

When assembling Step 2's checklist (see the main command file), this platform contributes:

- [ ] **Replace the API key**: go to dashboard.encorekit.com, create your app, and replace `<USER_API_KEY>` with your actual API key (starts with `pk_live_` for production or `pk_test_` for testing)
- [ ] **Set log level to `'none'`** before shipping to production
- [ ] **Identify users**: call `identify()` after login with the user's ID and attributes for better offer targeting; call `reset()` on logout
- [ ] **Configure App Store Server Notifications** (iOS side) and **Google RTDN** (Android side): set the respective webhook URLs (`https://api.encorekit.com/encore/webhooks/apple`, `https://api.encorekit.com/encore/webhooks/google`) for analytics
- [ ] **Test the integration**: use a `pk_test_` API key during development to bypass geo-filtering

Do not include an "Enable Reward Users" item; `post-action-reward` is automatic, with nothing to turn on.
