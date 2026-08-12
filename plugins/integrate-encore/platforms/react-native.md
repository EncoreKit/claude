# React Native Integration

Self-contained walkthrough for this platform. Steps 0, 1, and 3 (git safety, detection, verify/commit) live in the main command file; everything platform-specific is here.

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
import Encore, { EncoreProvider } from '@encorekit/react-native';
```

## Configure

**Ask the user for their Encore API key before writing any config code, as a plain conversational question, not a multiple-choice prompt.** The key is a free-form secret string, not a choice among options: asking "want to paste your key?" as a selectable option just forces a second round-trip to get the actual value. Ask directly ("What's your Encore API key? Format `pk_live_...` or `pk_test_...`.") so the user can type or paste it straight into their next message. Do not invent a placeholder; if the user doesn't have one yet, pause and direct them to dashboard.encorekit.com first.

Wrap the app root with `EncoreProvider`:

```tsx
import { EncoreProvider } from '@encorekit/react-native';

export default function App() {
  return (
    <EncoreProvider
      apiKey="<USER_API_KEY>"  // TODO: Replace with your API key from dashboard.encorekit.com
      options={{ logLevel: 'debug' }}  // TODO: Change to 'none' for production
    >
      <YourApp />
    </EncoreProvider>
  );
}
```

## Subscription Manager

Detect what subscription/billing manager the project uses. Search for: `react-native-purchases` (RevenueCat), `react-native-adapty`, `react-native-qonversion`, or `react-native-iap` in dependencies.

- If **multiple managers** are found, ask the user which one Encore should route purchases through.
- If **none** is found, ask which one they use, or plan to use.

**IMPORTANT for React Native:** you MUST call `Encore.completePurchaseRequest(true/false)` in the `onPurchaseRequest` handler in ALL code paths, otherwise the SDK hangs with a 60-second timeout.

Register handlers inside a `useEffect` in your root component (or a setup hook), with **real purchase code**, not TODOs.

**RevenueCat (react-native-purchases):**
```tsx
useEffect(() => {
  const unsubPurchase = Encore.onPurchaseRequest(async ({ productId }) => {
    try {
      const { customerInfo } = await Purchases.purchaseProduct(productId);
      await Encore.completePurchaseRequest(true);
    } catch (error) {
      await Encore.completePurchaseRequest(false);
    }
  });

  const unsubPassthrough = Encore.onPassthrough(({ placementId }) => {
    // Encore didn't result in a purchase; resume your original flow
  });

  return () => { unsubPurchase(); unsubPassthrough(); };
}, []);
```

**Adapty (react-native-adapty):**
```tsx
useEffect(() => {
  const unsubPurchase = Encore.onPurchaseRequest(async ({ productId }) => {
    try {
      const paywall = await adapty.getPaywall('your_paywall');
      const products = await adapty.getPaywallProducts(paywall);
      const product = products.find(p => p.vendorProductId === productId);
      if (product) {
        await adapty.makePurchase(product);
      }
      await Encore.completePurchaseRequest(true);
    } catch (error) {
      await Encore.completePurchaseRequest(false);
    }
  });

  const unsubPassthrough = Encore.onPassthrough(({ placementId }) => {
    // Encore didn't result in a purchase; resume your original flow
  });

  return () => { unsubPurchase(); unsubPassthrough(); };
}, []);
```

**react-native-iap:**
```tsx
useEffect(() => {
  const unsubPurchase = Encore.onPurchaseRequest(async ({ productId }) => {
    try {
      await RNIap.requestSubscription({ sku: productId });
      await Encore.completePurchaseRequest(true);
    } catch (error) {
      await Encore.completePurchaseRequest(false);
    }
  });

  const unsubPassthrough = Encore.onPassthrough(({ placementId }) => {
    // Encore didn't result in a purchase; resume your original flow
  });

  return () => { unsubPurchase(); unsubPassthrough(); };
}, []);
```

**No third-party manager:** if no billing library is detected, ask the user which one they plan to use. Do not leave a placeholder; the purchase handler must call a real billing API or the purchase will silently fail.

## Paywall Dismissal (churn-intervention, the default)

This is the core integration point for Encore's default use case. Encore should be triggered when a user dismisses their paywall (taps the X, swipes down, or otherwise closes it without purchasing). Every placement is `churn-intervention` unless a `useCase` is set explicitly, so nothing here changes if the developer also wants the reward moment below.

Search for paywall-related code: a component named `*Paywall*`/`*Subscription*`/`*Premium*`/`*Upgrade*`/`*Upsell*` with a close handler, or the subscription manager's own paywall UI dismissal callback (RevenueCat's paywall dismiss callback, for example).

```tsx
// In the paywall component's close handler:
const handleClose = async () => {
  navigation.goBack();
  await Encore.placement('paywall_dismiss').show();
};
```

**If no paywall is found**, ask the user: "I couldn't find a paywall or subscription screen in your project. Where is your paywall located? I need to know so I can trigger Encore when the user dismisses it. Please point me to the file/screen and the close/dismiss button or gesture handler."

## Reward Moments (optional)

Before moving on, ask: **"Do you also want to celebrate a moment your app already detects, like a completed purchase, a kept streak, or a cleared milestone? Encore calls this Reward Users."**

**Not yet functional on React Native.** The JS-level `useCase` API exists and type-checks, but the native bridge (`ios/EncoreReactSDK.swift`, `android/.../EncoreReactSDKModule.kt`) has no handler for it yet; calling it resolves `{ status: 'not_granted', reason: 'use_case_unsupported' }` by design (verify against the checked-out SDK source, not just this note, since this changes as the native bridge ships). **Do not wire this.** Tell the user plainly that Reward Users isn't available on React Native yet because the native bridge doesn't carry it through, and move on. Writing the call anyway would compile and look complete while doing nothing at runtime, which is worse than not writing it.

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

## Build Check

`npx tsc --noEmit` and a platform build (`pod install` + `xcodebuild`, or `./gradlew assembleDebug`). Must complete with zero new warnings or errors vs. the pre-integration baseline.

## Remaining Tasks

When assembling Step 2's checklist (see the main command file), this platform contributes:

- [ ] **Replace the API key**: go to dashboard.encorekit.com, create your app, and replace `<USER_API_KEY>` with your actual API key (starts with `pk_live_` for production or `pk_test_` for testing)
- [ ] **Set log level to `'none'`** before shipping to production
- [ ] **Identify users**: call `identify()` after login with the user's ID and attributes for better offer targeting; call `reset()` on logout
- [ ] **Configure App Store Server Notifications** (iOS side) and **Google RTDN** (Android side): set the respective webhook URLs (`https://api.encorekit.com/encore/webhooks/apple`, `https://api.encorekit.com/encore/webhooks/google`) for analytics
- [ ] **Test the integration**: use a `pk_test_` API key during development to bypass geo-filtering

Do not include an "Enable Reward Users" item; React Native doesn't support the use case yet, so there's nothing enabling would fix today. If the user asked for it, make sure your response already told them plainly instead of leaving it as a to-do.
