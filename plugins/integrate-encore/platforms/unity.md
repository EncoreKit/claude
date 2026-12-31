# Unity Integration

Self-contained walkthrough for this platform. Steps 0 to 5 (git safety, detection, use-case choice, placement plan, verify/commit) live in `SKILL.md`, and where each component goes lives in `placement-and-timing.md`; everything platform-specific is here. **Reward Users is fully supported in Unity** (see Reward Moments below). If the Step 2 answer was Reward Users only, skip Subscription Manager entirely.

**Source of truth for every code sample below:** `https://docs.encorekit.com/publishers/unity/`. Fetch the linked page and use its snippet verbatim (adapting only placement IDs, variable names, and the game's own scene and script layout) rather than writing the call from memory: see the Operating Principles note in `SKILL.md` for why.

## Install: Unity Package Manager

Fetch `https://docs.encorekit.com/publishers/unity/quickstart/install` and follow it:

1. **External Dependency Manager for Unity (EDM4U).** Without it the native SDKs are not in the build. Many ad and analytics SDKs already bring EDM4U (look for `com.google.external-dependency-manager` in `Packages/manifest.json`, or an `ExternalDependencyManager` folder under `Assets/`). Keep one copy: add it only if the project has none.
2. **The package** `com.encorekit.unity` from its git URL with a version tag, in `Packages/manifest.json`. Take the newest tag from `https://github.com/EncoreKit/unity-sdk/releases`; never write `vX.Y.Z` literally.
3. **Android:** check the project's minimum API level against the doc. If it is lower, ask in the Build Plan before raising it, because that drops devices; raise it only on an explicit yes. Add an `Assets/Plugins/Android` folder if the project has none (EDM4U writes its Gradle templates there).

Then fetch `https://docs.encorekit.com/publishers/unity/guides/build-compatibility` and check the project against its table (the Unity version in `ProjectSettings/ProjectVersion.txt`, and Unity IAP or RevenueCat in `Packages/manifest.json`). If a row says the build fails, apply its fix only if it is a file the doc names. When the fix edits a Unity-generated template (such as `baseProjectTemplate.gradle`) that does not exist yet, ask in the Build Plan for the developer to tick that template in Player Settings first (never write it from memory), and move the project to another Unity IAP major version only on an explicit yes in the Build Plan.

## Configure

**API key:** follow the key rule in `SKILL.md`: the `pk_test_...` key in development builds and the `pk_live_...` key in release builds, selected with `Debug.isDebugBuild`, taken from the portal context when it gave them, otherwise asked for in plain text (not as a multiple-choice prompt). Never write a placeholder such as `pk_your_api_key_here`; if the user has no key yet, pause and direct them to dashboard.encorekit.com first.

Fetch `https://docs.encorekit.com/publishers/unity/quickstart/configure` for the `Encore.Configure` call. Call it once, from the main thread, before any other Encore call. Put it in the game's existing bootstrap (a `MonoBehaviour` in the first scene that already runs start-up code, or one that persists with `DontDestroyOnLoad`). Add a new bootstrap script only if the game has none, and add a Remaining Tasks item that names the scene and GameObject to attach it to.

**Reward Users only (from Step 2):** pass no purchase controller.

**Entitlement timing: don't ask.** Leave the unlock mode at the SDK's default. If the developer asks for strict mode, fetch `https://docs.encorekit.com/publishers/concepts/strict-unlock` and tell them the costs it lists before you set it.

## Subscription Manager

**Skip this entire section if the Step 2 answer was Reward Users only.** Only a `ReduceChurn` placement whose offers sell a product needs a purchase controller.

Detect the billing stack in `Packages/manifest.json` and the scripts: Unity IAP (`com.unity.purchasing`, `UnityPurchasing`, `IStoreController`), RevenueCat (`com.revenuecat.purchases-unity`, `Purchases`), or another. Fetch `https://docs.encorekit.com/publishers/unity/sdk-reference/purchase-controller` and implement `IEncorePurchaseController` with the stack's own purchase call, then pass it to `Encore.Configure`. If none or several are found, ask which one Encore should route purchases through.

## Paywall Dismissal (Reduce Churn)

**Skip this section if the Step 2 answer was Reward Users only.**

Search for the game's store or paywall screen (`*Paywall*`, `*Store*`, `*Shop*`, `*Premium*`, `*Subscription*`) and its close handler. Fetch `https://docs.encorekit.com/publishers/unity/sdk-reference/placement` and await `ShowAsync()` on a placement in the close handler (`UseCase.ReduceChurn` is the default). Use `Show(Action<PresentationResult>)` where the call site can't await. `ShowAsync()` never throws: read the result and resume the game's own flow on every outcome.

## Reward Moments

**Do this section if the Step 2 answer was Reward Users or both.**

**Fully supported in Unity.** Fetch `https://docs.encorekit.com/publishers/unity/quickstart/present-offers`. Every reward placement must set `.UseCase(UseCase.RewardUsers)`, because `ReduceChurn` is the default.

**Where `ShowAsync()` goes comes from the Step 3 placement plan.** A milestone moment that has a screen to hold a Gifts Button gets the button (Trigger Components, below), not a `ShowAsync()`. Keep `ShowAsync()` only for a moment with no such screen (rule I4: a level just ended, a run just finished), with a `.Headline(...)` that names the moment (MM5). The Unity package has no `moment` API yet: the placement ID names the moment (`level_complete`, `daily_streak`).

- Never pay out or unlock on `result.Claim` alone: a claim is not a completion.
- The game keeps running under the sheet, and on Android `OnApplicationPause` does not fire while it is open. If the game pauses timers or audio on pause, the present-offers page says how to pause them while a sheet is open; follow it only where the call site already pauses something.

**Important:** `post-action-reward` needs nothing turned on. Don't tell the user to contact Encore or flip a dashboard toggle.

## Trigger Components (Gifts Button and Claim Reminder)

**Do this section whenever Reward Users is in scope.** Requires package 2.5.0 or later; raise the version tag if the project pins an older one.

Fetch `https://docs.encorekit.com/publishers/triggers/quickstart` (its Unity notes) and `https://docs.encorekit.com/publishers/unity/sdk-reference/gifts-button`, `.../claim-reminder` and `.../encore-trigger`.

Unity can't embed a native view in its UI, so a trigger component **floats above the Unity view**:

1. **A Gifts Button on each screen the Step 3 placement plan names** (C1, C2 or I3, C8). Create it from a script that screen already has, with `GiftsButton.Create(...)` and `SetFrame` from the screen's layout. **Never edit `.unity` or `.prefab` files by hand**: if the developer prefers the `EncoreGiftsButtonView` component, add a Remaining Tasks item naming the RectTransform and scene to add it to in the Inspector. Give each its own placement ID. It replaces that moment's `ShowAsync()`: never keep both at one moment (C5).
2. **A Claim Reminder only where the plan uses rule C3**, never on a screen that already holds a Gifts Button (C4).
3. **It draws above all Unity content.** Call `SetVisible(false)` while the game shows its own modal, pause menu or loading screen over that screen, and `SetVisible(true)` after, from the scripts of the screens in the plan. If a modal lives in a script outside them, name it in the plan and ask before you touch it. Dispose a trigger created from code when its screen closes (`Dispose()` is safe to call twice).
4. **Brand it with the game's accent color** (`placement-and-timing.md`, section 4): `SetAppearance` with the game's own accent color only, no other colors unless the developer asks, no fixed height (the height arrives through `HeightChanged`).

In the Unity Editor the components stay empty and every placement returns not presented. That is expected: test on a device build.

## User Identification and User Data (required)

Fetch `https://docs.encorekit.com/publishers/unity/quickstart/user-management`. Call `Encore.Identify(playerId, attributes)` once the game knows the player (after sign-in, and at launch for a signed-in player), after `Configure` and before the first offer. Use the game's own stable player ID (Game Center, Google Play Games, the game's backend), never an email address and never a device ID the game does not already use as the player's identity. Call `Encore.Reset()` when the player signs out. A game with no accounts calls neither.

Attributes follow the same rules as every platform (the "Send what you know about the user" section of `https://docs.encorekit.com/publishers/guides/integration-checklist`): `Age` or `DateOfBirth` only from the game's own player data and set on every launch, never invented; `Gender` only as the player's own `female`, `male`, or `undisclosed`; `CountryCode` only when the game knows the real country; no names, email addresses, phone numbers or data about a person's health. If the game has none of these, send no attributes and add a Remaining Tasks item.

## Build Check

Read the editor version from `ProjectSettings/ProjectVersion.txt` and run that editor in batch mode, which imports the project and compiles every script:

```bash
"<Unity editor path>" -batchmode -nographics -quit -projectPath . -logFile -
```

The import writes a `.meta` file for each new script: commit it with the script. It can also rewrite files under `ProjectSettings/` or write EDM4U output; list those in the Step 4 summary rather than committing them silently. On macOS the editor is usually at `/Applications/Unity/Hub/Editor/<version>/Unity.app/Contents/MacOS/Unity`. The log must have no new `error CS` lines and no new warnings from the files you changed, against a run before the integration. If that editor version is not installed, say so and ask the developer to open the project once in Unity and confirm the Console has no new errors; do not report the build as checked.

## Remaining Tasks

When assembling Step 4's checklist (see `SKILL.md`), this platform contributes:

- [ ] **Check the API keys**: the `pk_test_` key in development builds and the `pk_live_` key in release builds (only if one of them was not available during the integration)
- [ ] **Set the log level to `LogLevel.None`** (or remove it) before shipping, if you set a debug level
- [ ] **Check identify and user data**: `Identify` runs before the first offer, `Reset` on sign-out, and attributes carry a real age or birth date (never a placeholder) where the game has one
- [ ] **Check the trigger components on a device**: in a development build, each Gifts Button in the placement plan shows over its screen, hides under the game's own modals, and opens the sheet with test offers
- [ ] **Run a first Android and iOS device build**, because EDM4U resolves the native SDKs only at build time
- [ ] **Configure analytics**: forward subscription events to Encore so the dashboard can measure offer impact. Follow `https://docs.encorekit.com/publishers/ios/quickstart/configure-analytics` for the App Store side and `https://docs.encorekit.com/publishers/android/quickstart/configure-analytics` for the Google Play side.

Do not include an "Enable Reward Users" item; `post-action-reward` is automatic, with nothing to turn on.

## Platform Notes

- Offers show on iOS 17 and later and on Android API 24 and later; below that, placements return not presented and trigger components draw nothing, so the game's own flow must not depend on them. Check the current bounds on the install page.
- WebGL builds are supported with limits the install page lists. Integrate WebGL only if the game already ships a WebGL build.
