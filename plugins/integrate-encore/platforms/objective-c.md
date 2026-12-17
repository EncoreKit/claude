# iOS (Objective-C) Integration

Self-contained walkthrough for this platform. Steps 0 to 5 (git safety, detection, use-case choice, placement plan, verify/commit) live in `SKILL.md`, and where each component goes lives in `placement-and-timing.md`; everything platform-specific is here. **Reward Users is fully supported** (see Reward Moments below). If the Step 2 answer was Reward Users only, skip Subscription Manager entirely.

This file is for an iOS app whose own code is Objective-C. It uses **EncoreObjC**, a thin bridge over the Swift SDK: behavior, use cases and results match the Swift SDK. A Swift app, even one with some Objective-C files, uses `platforms/ios.md` instead.

**Source of truth for every code sample below:** `https://docs.encorekit.com/publishers/ios/guides/objective-c`. Fetch it and use its snippets verbatim (adapting only placement IDs, variable names and the app's own classes) rather than writing a call from memory, with two exceptions named below: the attribute example's `email`, and the sample look and copy in "Tell Encore the moment". Its API map links each call to the Swift reference page that explains what it does; fetch that page when you need a parameter's meaning.

## Install

Check the page's Requirements first. If the app's deployment target or Xcode version is below what it lists, ask in the Build Plan; raise the deployment target only on an explicit yes. Then follow the page's Install section with the dependency manager the project already uses:

- **Swift Package Manager:** add `https://github.com/EncoreKit/objc` with the rule the page gives, and the **EncoreObjC** library to the app target.
- **CocoaPods** (a `Podfile` exists): add the two pod lines the page gives, both from Encore's spec repo, then run `pod install --repo-update`. If the Podfile has no `use_frameworks!`, or uses `:linkage => :static`, ask in the Build Plan before adding it, because it changes how every pod links; add it only on an explicit yes. Add the page's `post_install` deployment-target block only if `pod install` or the build fails with the error the page names, and merge it into an existing `post_install` hook (CocoaPods allows only one).

Do not add both. Import the module with `@import EncoreObjC;` in each file that calls Encore.

**If the version the page names does not resolve, the release has not shipped.** Stop and tell the user to check `https://github.com/EncoreKit/objc/releases`; never fall back to an older version.

## Configure

**API key:** follow the key rule in `SKILL.md`: the `pk_test_...` key in debug builds and the `pk_live_...` key in release builds, selected with `#if DEBUG`, taken from the portal context when it gave them, otherwise asked for in plain text (not as a multiple-choice prompt). Never write a placeholder; if the user has no key yet, pause and direct them to dashboard.encorekit.com first.

Configure once in `application:didFinishLaunchingWithOptions:`, with the page's `EncoreOptions` form. Set only `logLevel`. **Entitlement timing: don't ask.** Leave `unlockMode` unset. If the developer asks for strict mode, fetch `https://docs.encorekit.com/publishers/concepts/strict-unlock` and tell them the costs it lists before you set it, then follow the page's Strict unlock section.

**Reward Users only (from Step 2):** register no purchase handler.

## Subscription Manager

**Skip this entire section if the Step 2 answer was Reward Users only.**

Detect the billing stack: RevenueCat (`RCPurchases`, `Purchases`), Adapty, Qonversion, or StoreKit (`SKPaymentQueue`, `SKProductsRequest`). The bridge takes purchases through `onPurchaseRequest:` or `onPurchaseRequestWithResult:` (`https://docs.encorekit.com/publishers/ios/sdk-reference/purchase-controller` explains each outcome). The page shows no signature for them: read the block signature, and where to register it relative to `configureWithApiKey:options:`, from the installed EncoreObjC headers. Prefer `onPurchaseRequestWithResult:`, which also reports a cancelled or pending purchase. Call the stack's own purchase API inside it. If none or several stacks are found, ask which one Encore should route purchases through.

## Paywall Dismissal (Reduce Churn)

**Skip this section if the Step 2 answer was Reward Users only.**

Search for the paywall view controller (`*Paywall*`, `*Subscription*`, `*Premium*`, `*Upgrade*`) and its close action. Call `showWithCompletion:` on a placement there, as in the page's "Present offers" section, Unlock only on `EncorePresentationKindGranted`, then resume the app's own flow (close the paywall) for every kind, `Granted` included. The completion runs on the main thread.

## Reward Moments

**Do this section if the Step 2 answer was Reward Users or both.**

Select `EncoreUseCaseRewardUsers` with `useCase:` on every reward placement, as in the page.

**Where `showWithCompletion:` goes comes from the Step 3 placement plan.** A milestone moment that has a screen to hold a Gifts Button gets the button (Trigger Components, below). Keep `showWithCompletion:` only for a moment with no such screen (rule I4), with `headline:` naming the moment (MM5). Pass the moment with `moment:` and an `EncoreMoment` (the page's "Tell Encore the moment" section), from the app's own count or streak. **Do not copy that snippet's sample accent color, `cta:` or copy**: use the app's own accent color and words (`placement-and-timing.md`, section 4). Set every builder setter before `showWithCompletion:`.

**Important:** `post-action-reward` needs nothing turned on. Don't tell the user to contact Encore or flip a dashboard toggle.

## Trigger Components (Gifts Button and Claim Reminder)

**Do this section whenever Reward Users is in scope.** Use the page's "Add a trigger component" section.

1. **An `EncoreGiftsButtonView` on each screen the Step 3 placement plan names** (C1, C2 or I3, C8), created with `initWithPlacement:` and the plan's `moment`, on the main thread. Pin the leading and trailing edges into the screen's existing layout (a stack view, or the constraints the page shows); never pin the height. It replaces that moment's `showWithCompletion:` call: never keep both at one moment (C5).
2. **An `EncoreClaimReminderView` only where the plan uses rule C3**, never on a screen that already holds a Gifts Button (C4).
3. **Capture `self` weakly** in every block the view keeps (`onResult`, and `onStateChange` on a claim handle), as the page does.
4. **Brand it with the app's accent color** (`placement-and-timing.md`, section 4): an `EncoreAppearance` with the app's own `accentColor`, and no other colors unless the developer asks.
5. If the developer wants their own button instead (C7), use `EncoreClaimHandle` from the page's "Build your own button" section, and keep the handle and the binding in properties.

They draw on iOS 17 or later and render nothing below that. Keep any view the app already shows there as the fallback, checked with `EncoreClient.isSupported`.

## User Identification and User Data (required)

Call `identifyWithUserId:attributes:` after sign-in, and at launch for a signed-in user, before the first offer; call `reset` at sign-out. Use the app's own stable user ID, never an email address.

**Do not copy the page's attribute example as written: it sets `email`.** Never set `email`, names or phone numbers. Set only what the "Send what you know about the user" section of `https://docs.encorekit.com/publishers/guides/integration-checklist` allows, from the app's own user model: an age or date of birth (never invented, set on every launch), gender only as the user's own `female`, `male` or `undisclosed`, and the real country. Check the property names on `EncoreUserAttributes` in the installed EncoreObjC headers before you write them. If the app has none of these, pass `nil` attributes and add a Remaining Tasks item.

## Build Check

`xcodebuild -scheme <Scheme> -destination 'generic/platform=iOS' build`, or with `-workspace <App>.xcworkspace` when CocoaPods made one. It must finish with zero new warnings or errors against the pre-integration baseline. If it fails on a signing error unrelated to your changes, re-run with `-destination 'generic/platform=iOS Simulator' CODE_SIGNING_ALLOWED=NO` and say so plainly.

## Remaining Tasks

When assembling Step 4's checklist (see `SKILL.md`), this platform contributes:

- [ ] **Check the API keys**: the `pk_test_` key in debug builds and the `pk_live_` key in release builds (only if one of them was not available during the integration)
- [ ] **Set `logLevel` to none** (or remove it) before shipping, if you set a debug level
- [ ] **Check identify and user data**: identify runs before the first offer, `reset` at sign-out, and attributes carry a real age or birth date (never a placeholder, never an email) where the app has one
- [ ] **Check the trigger components**: in a debug build on iOS 17 or later, each Gifts Button in the placement plan shows and opens the sheet with test offers
- [ ] **Configure analytics**: forward App Store subscription events to Encore so the dashboard can measure offer impact. Follow `https://docs.encorekit.com/publishers/ios/quickstart/configure-analytics`.
- [ ] **Test the integration** in a debug build, which uses the test key and its test offers

Do not include an "Enable Reward Users" item; `post-action-reward` is automatic, with nothing to turn on.
