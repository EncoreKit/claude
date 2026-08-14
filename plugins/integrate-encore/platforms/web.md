# Web Integration

Self-contained walkthrough for this platform. Steps 0, 1, 2, and 4 (git safety, detection, use-case choice, verify/commit) live in the main command file; everything platform-specific is here. **Reward Users is fully supported on Web** (see Reward Moments below). Note that Subscription Manager is a no-op on this platform regardless of the Step 2 answer, see below.

## Install: npm

1. Install the package:
```bash
npm install @encorekit/web-sdk
```

2. Verify the import:
```javascript
import Encore from '@encorekit/web-sdk';
```

## Configure

**Ask the user for their Encore API key before writing any config code, as a plain conversational question, not a multiple-choice prompt.** The key is a free-form secret string, not a choice among options: asking "want to paste your key?" as a selectable option just forces a second round-trip to get the actual value. Ask directly ("What's your Encore API key? Format `pk_live_...` or `pk_test_...`.") so the user can type or paste it straight into their next message. Do not invent a placeholder; if the user doesn't have one yet, pause and direct them to dashboard.encorekit.com first.

Find the app's entry point (`main.ts`/`index.tsx`/root layout, before anything else Encore-related runs, and before any `show()` call) and add:

```javascript
import Encore from '@encorekit/web-sdk';

Encore.configure({
    apiKey: '<USER_API_KEY>',  // TODO: Replace with your API key from dashboard.encorekit.com
    logLevel: 'debug',         // TODO: Change to 'none' for production
});
```

`configure()` is configure-once: only the first successful call is honored, later calls log a warning and are ignored. There is no purchase-related option here (no `purchaseController`, no `unlock`/entitlement-timing option) since Web has no purchase funnel at all, see Subscription Manager below.

## Subscription Manager

**Skip this section entirely.** There is no app-store billing to route: a claimed offer redirects to the advertiser directly, in the same gesture, with no purchase controller or purchase code of any kind on this platform. Move straight to Paywall Dismissal.

If a third-party subscription manager (RevenueCat, etc.) is detected, it is relevant only to analytics forwarding, not to purchasing, see the "Forward subscription events" Remaining Tasks item below. Do not write any purchase-routing code for it.

## Paywall Dismissal (churn-intervention, the default)

**Skip this section if the Step 2 answer was Reward Users only.**

This is the core integration point for Encore's default use case. Encore should be triggered when a user dismisses their paywall (taps the X, swipes down, or otherwise closes it without purchasing). Every placement is `reduceChurn` unless a `useCase` is set explicitly, so nothing here changes if the developer also wants the reward moment below.

Search for paywall-related code: a component named `*Paywall*`/`*Subscription*`/`*Premium*`/`*Upgrade*`/`*Upsell*` with a close handler.

```javascript
// In the paywall's close handler:
const result = await Encore.placement('paywall_dismiss').show();

switch (result.status) {
  case 'claimed':
    // The user claimed an offer; the advertiser tab is already open, in the
    // same gesture that triggered the claim. Nothing more to do here.
    break;
  case 'dismissed':
    // Closed without claiming (result.reason says why). Proceed with the
    // user's original action (e.g. let the cancellation continue).
    break;
  case 'unavailable':
    // No eligible offers. Proceed with the user's original action.
    break;
}
```

`show()` **never rejects**; every outcome, including an internal error, arrives as a value on `result`, so there is no `catch` block to add. There is no second call to make: claiming redirects immediately, in the same gesture, so there is nothing analogous to a deferred "redeem later" step on this platform.

**If no paywall is found**, ask the user: "I couldn't find a paywall or subscription screen in your project. Where is your paywall located? I need to know so I can trigger Encore when the user dismisses it. Please point me to the file/screen and the close/dismiss button or gesture handler."

## Reward Moments

**Do this section if the Step 2 answer was Reward Users or both; skip to User Identification if it was Reduce Churn only.** (The question was already asked in Step 2, don't ask it again here.)

**Fully supported on Web.** Find where the app detects the reward moment (a purchase success handler, a streak-completion check, a milestone callback) and add:

```javascript
const result = await Encore.placement('streak_day_7', {
  useCase: 'rewardUsers',
  headline: 'Nice work, Sam!',       // optional per-call copy override
  subheadline: 'That is your fifth week running',  // optional
}).show();

if (result.status === 'unavailable') {
  // No eligible offer, or the use case isn't enabled for this app yet.
}
```

`headline`/`subheadline` are optional per-call overrides, same as iOS and Android; without them the copy comes from the Encore dashboard, then the shipped default. `.useCase()` is also available as a builder method (`Encore.placement('streak_day_7').useCase('rewardUsers').show()`) if that reads better at the call site.

**Important:** `post-action-reward` needs nothing turned on, it's granted automatically at app creation from whatever the project declared under Settings → Outcomes, so it works the moment this code ships. Don't tell the user to contact Encore or flip a dashboard toggle; there's nothing to do beyond what's written here.

## User Identification (optional but recommended)

Search for the app's authentication/login flow and add:

```javascript
// After successful login:
Encore.identify(user.id, {
  email: user.email,
  subscriptionTier: 'free',
});

// On logout:
Encore.reset();
```

Call `identify()` as early as reliably possible, and always before any `show()` call: claims and exposures join on this id.

## Build Check

`npx tsc --noEmit` (if TypeScript) and the project's own build command (`npm run build`, or equivalent). Must complete with zero new warnings or errors vs. the pre-integration baseline.

## Remaining Tasks

When assembling Step 2's checklist (see the main command file), this platform contributes:

- [ ] **Replace the API key**: go to dashboard.encorekit.com, create your app, and replace `<USER_API_KEY>` with your actual API key (starts with `pk_live_` for production or `pk_test_` for testing)
- [ ] **Set log level to `'none'`** before shipping to production
- [ ] **Identify users**: call `identify()` after login with the user's ID and attributes for better offer targeting, before any `show()` call; call `reset()` on logout
- [ ] **Forward subscription events to Encore**: have your own server POST subscription lifecycle events (subscribe, renew, cancel) to `https://api.encorekit.com/encore/webhooks/encore` for analytics; there is no console setting for this, it's server code your team has to write. If RevenueCat manages subscriptions, its own webhook can carry these events instead, ask the developer which applies.
- [ ] **Test the integration**: use a `pk_test_` API key during development to bypass geo-filtering

Do not include an "Enable Reward Users" item; `post-action-reward` is automatic, with nothing to turn on.
