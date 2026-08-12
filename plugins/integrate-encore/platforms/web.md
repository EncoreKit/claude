# Web Integration

Self-contained walkthrough for this platform. Steps 0, 1, 2, and 4 (git safety, detection, use-case choice, verify/commit) live in the main command file; everything platform-specific is here. **Reward Users is fully supported on Web** (see Reward Moments below). Note that Subscription Manager is a no-op on this platform regardless of the Step 2 answer — see below.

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

Find the app's entry point (`main.ts`/`index.tsx`/root layout, before anything else Encore-related runs) and add:

```javascript
import Encore from '@encorekit/web-sdk';

Encore.configure({
    apiKey: '<USER_API_KEY>',  // TODO: Replace with your API key from dashboard.encorekit.com
    logLevel: 'debug',         // TODO: Change to 'none' for production
});
```

`redemptionMode` defaults to `'deferred'` (claim now, `redeem()` after your own conversion step, no redirect yet). Only set it to `'immediate'` if the placement should redirect to the advertiser the moment the user claims, with no separate `redeem()` call. This is a per-app default; Reward Moments below can override it per placement if needed.

## Subscription Manager

**Skip this section entirely.** There is no app-store billing to route: the Web SDK has no `onPurchaseRequest`/subscription-manager concept, since a claimed offer redirects to the advertiser directly (the `show()`/`redeem()` flow below handles this). Move straight to Paywall Dismissal.

## Paywall Dismissal (churn-intervention, the default)

**Skip this section if the Step 2 answer was Reward Users only.**

This is the core integration point for Encore's default use case. Encore should be triggered when a user dismisses their paywall (taps the X, swipes down, or otherwise closes it without purchasing). Every placement is `churn-intervention` unless a `useCase` is set explicitly, so nothing here changes if the developer also wants the reward moment below.

Search for paywall-related code: a component named `*Paywall*`/`*Subscription*`/`*Premium*`/`*Upgrade*`/`*Upsell*` with a close handler.

```javascript
// In the paywall's close handler:
const result = await Encore.placement('paywall_dismiss').show();
```

`redemptionMode` defaults to `'deferred'`: closing the paywall triggers `show()`, which renders the offer carousel itself and resolves once the user picks an offer from it, with no redirect yet. Sending the user onward needs a second call, `Encore.placement('paywall_dismiss').redeem()`, and where that call belongs depends on whether this app has its own gate in between (an email confirmation, a survey, anything the app wants to happen before handing off to the advertiser).

**Ask the user directly, in plain language, rather than leaving this as a checklist item:** "Once the user picks an offer from the carousel, should they be sent to the advertiser right away, or is there a step in between first (like a confirmation screen)? I'll wire it to whichever you say." Then wire `redeem()` accordingly: right after `show()` resolves, in the same handler, for the first answer; at the named gate for the second. Don't use the words "claim," "redeem," or "conversion step" in the question itself. Only fall back to a Remaining Tasks checklist item, spelled out in the same plain terms, if the user is unavailable to answer in this session.

**If no paywall is found**, ask the user: "I couldn't find a paywall or subscription screen in your project. Where is your paywall located? I need to know so I can trigger Encore when the user dismisses it. Please point me to the file/screen and the close/dismiss button or gesture handler."

## Reward Moments

**Do this section if the Step 2 answer was Reward Users or both; skip to User Identification if it was Reduce Churn only.** (The question was already asked in Step 2 — don't ask it again here.)

**Fully supported on Web.** Find where the app detects the reward moment (a purchase success handler, a streak-completion check, a milestone callback) and add:

```javascript
const result = await Encore.placement('streak_day_7')
    .useCase('post-action-reward')
    .show();
```

Unlike iOS and Android, the Web SDK has **no per-call copy override**: the headline and subheadline always come from the Encore dashboard, never from code. Don't write a `.headline()`/`.subheadline()` call for Web; it doesn't exist on this SDK.

**Important:** `post-action-reward` is off by default for every app and has no self-serve dashboard toggle yet. Tell the user this explicitly and include it in the Remaining Tasks checklist below. A well-formed request for a use case the app is not enabled for resolves as if there were no eligible offers, not as an error, so a developer who skips this warning sees nothing and has no way to tell why.

## User Identification (optional but recommended)

Search for the app's authentication/login flow and add:

```javascript
// After successful login:
Encore.identify(user.id, { email: user.email });

// On logout:
Encore.reset();
```

Web's `UserAttributes` doesn't have a `subscriptionTier` field the way the other SDKs do; stick to the fields the type actually has (`email`, `firstName`, `lastName`, `phoneNumber`, `postalCode`, `city`, `state`, `countryCode`).

## Build Check

`npx tsc --noEmit` (if TypeScript) and the project's own build command (`npm run build`, or equivalent). Must complete with zero new warnings or errors vs. the pre-integration baseline.

## Remaining Tasks

When assembling Step 2's checklist (see the main command file), this platform contributes:

- [ ] **Replace the API key**: go to dashboard.encorekit.com, create your app, and replace `<USER_API_KEY>` with your actual API key (starts with `pk_live_` for production or `pk_test_` for testing)
- [ ] **Set log level to `'none'`** before shipping to production
- [ ] **Identify users**: call `identify()` after login with the user's ID and attributes for better offer targeting; call `reset()` on logout
- [ ] **Forward subscription events to Encore**: have your own server POST subscription lifecycle events (subscribe, renew, cancel) to `https://api.encorekit.com/encore/webhooks/encore` for analytics; there is no console setting for this, it's server code your team has to write
- [ ] **Test the integration**: use a `pk_test_` API key during development to bypass geo-filtering
- [ ] **Enable Reward Users** (only if wired above): `post-action-reward` is off by default and has no self-serve toggle yet; contact Encore to turn it on for this app before the reward moment renders anything
