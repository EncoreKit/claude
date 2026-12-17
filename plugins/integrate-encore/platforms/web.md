# Web Integration

Self-contained walkthrough for this platform. Steps 0 to 5 (git safety, detection, use-case choice, placement plan, verify/commit) live in `SKILL.md`, and where each component goes lives in `placement-and-timing.md`; everything platform-specific is here. **Reward Users is fully supported on Web** (see Reward Moments below). Note that Subscription Manager is a no-op on this platform regardless of the Step 2 answer, see below.

**Source of truth for every code sample below:** `https://docs.encorekit.com/publishers/web/`. Fetch the linked page and use its snippet verbatim (adapting only placement IDs and variable names) rather than writing the call from memory: see the Operating Principles note in the main command file for why.

## Install: npm

Fetch `https://docs.encorekit.com/publishers/web/quickstart/install` and follow it: install the package (npm/yarn/pnpm, or the UMD script tag for projects without a bundler) and verify the import.

## Configure

**API key:** follow the key rule in `SKILL.md`: the `pk_test_...` key in debug builds and the `pk_live_...` key in release builds, taken from the portal context when it gave them, otherwise asked for in plain text (not as a multiple-choice prompt). Never write a placeholder; if the user has no key yet, pause and direct them to dashboard.encorekit.com first.

Find the app's entry point (`main.ts`/`index.tsx`/root layout, before anything else Encore-related runs, and before any `show()` call). Fetch `https://docs.encorekit.com/publishers/web/quickstart/configure` for the exact `configure()` call shape: pass `apiKey` and, if wanted, `logLevel`. There is no `purchaseController`, since Web has no purchase funnel at all, see Subscription Manager below. Leave `unlockMode` out, so the default (optimistic) applies, and don't suggest strict mode; if the developer asks for it, follow the same rule as the native platforms: fetch `https://docs.encorekit.com/publishers/concepts/strict-unlock` and tell them the costs it lists for the web before you set it, and set it only if they still want it. Note the framework-specific call sites the doc links to (React's `EncoreProvider`, Vue's `onMounted`, Svelte's `onMount`, Angular's root service, vanilla JS's UMD global) if this project uses one of those frameworks.

`configure()` is configure-once: only the first successful call is honored, later calls log a warning and are ignored.

## Subscription Manager

**Skip this section entirely.** There is no app-store billing to route: a claimed offer redirects to the advertiser directly, in the same gesture, with no purchase controller or purchase code of any kind on this platform. Move straight to Paywall Dismissal.

If a third-party subscription manager (RevenueCat, etc.) is detected, it is relevant only to analytics forwarding, not to purchasing, see the "Forward subscription events" Remaining Tasks item below. Do not write any purchase-routing code for it.

## Paywall Dismissal (churn-intervention, the default)

**Skip this section if the Step 2 answer was Reward Users only.**

This is the core integration point for Encore's default use case. Encore should be triggered when a user dismisses their paywall (taps the X, swipes down, or otherwise closes it without purchasing). Every placement is `reduceChurn` unless a `useCase` is set explicitly, so nothing here changes if the developer also wants the reward moment below.

Search for paywall-related code: a component named `*Paywall*`/`*Subscription*`/`*Premium*`/`*Upgrade*`/`*Upsell*` with a close handler.

Fetch `https://docs.encorekit.com/publishers/web/quickstart/present-offers` for the exact `show()` call and the three-way `result.status` switch (`'claimed'`/`'dismissed'`/`'unavailable'`). `show()` **never rejects**; every outcome, including an internal error, arrives as a value on `result`, so there is no `catch` block to add. There is no second call to make: claiming redirects immediately, in the same gesture, so there is nothing analogous to a deferred "redeem later" step on this platform.

**If no paywall is found**, ask the user: "I couldn't find a paywall or subscription screen in your project. Where is your paywall located? I need to know so I can trigger Encore when the user dismisses it. Please point me to the file/screen and the close/dismiss button or gesture handler."

## Reward Moments

**Do this section if the Step 2 answer was Reward Users or both; skip to User Identification if it was Reduce Churn only.** (Step 2 already determined this, by detection or by asking; don't ask again here.)

**Fully supported on Web.** Find where the app detects the reward moment (a purchase success handler, a streak-completion check, a milestone callback) and call `show()` on a placement with the reward use case set, following the pattern in `https://docs.encorekit.com/publishers/web/quickstart/present-offers` and the `useCase` option documented in `https://docs.encorekit.com/publishers/web/sdk-reference/placement`. `headline`/`subheadline` are optional per-call overrides, same as the other platforms; without them the copy comes from the Encore dashboard, then the shipped default.

**Where `show()` goes comes from the Step 3 placement plan.** A milestone moment that has a screen to hold a Gifts Button gets the button (Trigger Components, below), not a `show()`. Keep `show()` only for a moment with no such screen (rule I4), with a headline that names the moment (MM5). Pass the moment with `.moment(...)` on every reward placement: fetch `https://docs.encorekit.com/publishers/guides/moments` for this platform's moment types and its minimum SDK version, and raise the dependency if the project pins an older one.

**Important:** `post-action-reward` needs nothing turned on, it's granted automatically at app creation from whatever the project declared under Settings → Outcomes, so it works the moment this code ships. Don't tell the user to contact Encore or flip a dashboard toggle; there's nothing to do beyond what's written here.

## Trigger Components (Gifts Button and Claim Reminder)

**Do this section whenever Reward Users is in scope.** Every Reward Users integration gets the Gifts Buttons the Step 3 placement plan names; they are how most users find their gifts. Skip it only for a Reduce-Churn-only integration, and say so in the Remaining Tasks checklist.

Fetch `https://docs.encorekit.com/publishers/triggers/quickstart` and use its Web tab verbatim. The components are `Encore.triggers.giftsButton.mount(element, { placement })` / `Encore.triggers.claimReminder.mount(...)`, or `<GiftsButton>` / `<ClaimReminder>` from `@encorekit/web-sdk/react` inside the `EncoreProvider`; the only required argument is `placement`.

1. **A Gifts Button on each screen the Step 3 placement plan names**: each celebration screen (C1), the rewards center (C2) or the home screen when the app has none (I3) if the developer accepted it, and any waiting screen (C8, inline below the status). Give each its own placement ID and the plan's `moment` (the moments page names the minimum SDK version for it). It replaces that moment's `show()` call: when the moment has a screen to hold the button, remove the `show()` you wired there. **Never keep both at one moment** (C5), or the user can get two sheets.
2. **A Claim Reminder only where the plan uses rule C3**: the home screen of an app whose rewards center is somewhere else and hard to reach. Never on a screen that already holds a Gifts Button (C4).
3. **Brand it with the app's accent color** (`placement-and-timing.md`, section 4): `appearance` with the app's own `accentColor`, no other colors unless the developer asks, and copy only to name the moment (section 4 lists the fields).
4. Don't give any of them a fixed height and don't hide it yourself: the height comes from the SDK. Keep the handle `mount()` returns and call `unmount()` when the element is removed; the React components clean up for you.

**Requires SDK 2.4.0 or later.** If the project pins an older SDK, raise the dependency to the current release before adding these.

## User Identification and User Data (required)

Search for the app's authentication/login flow. Fetch `https://docs.encorekit.com/publishers/web/quickstart/user-management` for the `identify()`/`reset()`/`setUserAttributes()` call shapes, and add the login-time `identify()` call and the logout-time `reset()` call at the corresponding points in the app's auth flow.

- Call `identify()` at login **and** at launch for an already-signed-in user, before the first `show()` or trigger component appears: claims and completions are matched to this ID. Use the app's own stable user ID, never an email address. Call `reset()` on logout.
- **Send the user data the app already has**, with `identify()`'s attributes or `setUserAttributes()`, following the "Send what you know about the user" section of `https://docs.encorekit.com/publishers/guides/integration-checklist`. Search the app's user model for a birth date, an age, a gender, and a country:
  - **Age**: pass `dateOfBirth` (`YYYY-MM-DD`) when the app stores a birth date, otherwise `age` in whole years, set on **every launch** (age isn't saved between launches). An age range sends its lowest end. Age decides what a user is served: under 13 gets no offers, 13 to 17 gets age-appropriate offers with no personalization.
  - **Never invent an age.** If the app doesn't know it, omit the field. Never send a placeholder (`13`, `18`, `99`) or a default, and never put the age in `custom`.
  - **Gender**: only if the app asks the user for it, and only the answer the user chose, when it is exactly `female`, `male`, or `undisclosed`. Omit any other answer (never map it onto one of the three), and never infer gender from a name, title, pronoun, or photo.
  - **Country**: `countryCode` (ISO alpha-2) when the app knows the user's real country.
  - **Never send names, email addresses, or phone numbers**, even though the attribute type has fields for them. Other app facts go in `custom` as strings.
- If the app has none of these fields, send no attributes and add a Remaining Tasks item instead; don't ask the user for data the app doesn't hold.

Call `identify()` as early as reliably possible, and always before any `show()` call: claims and exposures join on this id.

## Build Check

`npx tsc --noEmit` (if TypeScript) and the project's own build command (`npm run build`, or equivalent). Must complete with zero new warnings or errors vs. the pre-integration baseline.

## Remaining Tasks

When assembling Step 4's checklist (see the main command file), this platform contributes:

- [ ] **Check the API keys**: the `pk_test_` key in debug builds and the `pk_live_` key in release builds (only if one of them was not available during the integration)
- [ ] **Set log level to `'none'`** before shipping to production
- [ ] **Check identify and user data**: `identify()` runs at login and launch before the first offer, `reset()` on logout, and attributes carry a real age or birth date (never a placeholder) where the app has one. If the app holds no age or birth date, list that here so the developer can decide whether to collect one
- [ ] **Check the trigger components**: in a debug build (test key), each Gifts Button in the placement plan shows and opens the sheet with test offers; after claiming a test offer and leaving, the Gifts Button on the rewards center or home screen usually turns into a reminder for it (Encore decides, see `https://docs.encorekit.com/publishers/triggers/gifts-button`)
- [ ] **Forward subscription events to Encore**: have your own server POST subscription lifecycle events (subscribe, renew, cancel) to `https://api.encorekit.com/encore/webhooks/encore` for analytics; see `https://docs.encorekit.com/publishers/web/quickstart/configure-analytics` for the payload shape and HMAC signing helper; there is no console setting for this, it's server code your team has to write. If RevenueCat manages subscriptions, its own webhook can carry these events instead (`https://docs.encorekit.com/publishers/web/guides/managers/revenuecat`); ask the developer which applies.
- [ ] **Test the integration** in a debug build, which uses the test key and its test offers

Do not include an "Enable Reward Users" item; `post-action-reward` is automatic, with nothing to turn on.
