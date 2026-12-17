# EncoreKit — Claude Code Plugins

Official Claude Code plugins for integrating [EncoreKit](https://encorekit.com) — the rewards SDK that earns revenue from moments your app already owns.

## Plugins

| Plugin | Description |
|---|---|
| `integrate-encore` | Walks Claude through a complete SDK integration: detects your platform (iOS in Swift or Objective-C / Android / Flutter / React Native / Unity / Web), installs the SDK, identifies the user and sends the age and other user data your app holds, plans the placements and wires the reward moments with Gifts Buttons, adds paywall dismissal and your subscription manager where Reduce Churn applies, and commits behind a safe git workflow after you confirm one build plan. |

## Install

In Claude Code, add this repo as a plugin marketplace:

```
/plugin marketplace add EncoreKit/claude
```

Testing an unpublished local change instead: point at the local path.

```
/plugin marketplace add /path/to/your/local/claude
```

Then install the plugin:

```
/plugin install integrate-encore@encorekit
```

That's it. Now, in any project, run:

```
/integrate-encore
```

Claude will detect your stack, find the reward moments, and show you one build plan with any questions it needs answered (your live key, for example). After you confirm, it builds, checks and commits a minimal-diff integration on a dedicated branch for your review. It never pushes.

## Updating

```
/plugin marketplace update encorekit
/plugin update integrate-encore
```

## What the integration does

1. **Git safety**: creates an `encore-integration` branch, refuses destructive git commands, commits on that branch after you confirm the build plan and the build check passes, prints (but does not run) the push command.
2. **Platform detection**: detects your framework and states it in the build plan, then reads that platform's own file for the rest of the walkthrough.
3. **SDK install**: adds the dependency via SPM / CocoaPods / Maven / pub / npm / Unity Package Manager. A Kotlin Multiplatform project gets the native iOS and Android SDKs, because the Kotlin Multiplatform SDK is deprecated.
4. **Configure**: the `pk_test_` key in debug builds and the `pk_live_` key in release builds, from the Encore portal's setup prompt or asked for (no placeholders).
5. **Subscription manager wiring**: detects RevenueCat, Superwall, Adapty, Qonversion, StoreKit, Play Billing, or react-native-iap and wires `onPurchaseRequest` with real code. Not applicable on Web.
6. **Paywall dismissal hook**: finds your close/back handler and fires `Encore.placement(...).show()` with reentrancy + lifecycle guards.
7. **Placement plan**: finds your app's milestone moments, celebration screens, rewards center and waiting screens, and shows you a plan with Encore's Placement and Timing rule IDs before it wires anything.
8. **Gifts Buttons and the reward sheet**: a Gifts Button on each screen in the plan, with the moment it celebrates, and the reward sheet only where no screen can hold a button. The app's own accent color goes in code; the rest of the look stays with Encore.
9. **User identification and data**: `identify()` at login and launch, `reset()` on logout, and the real age or birth date, gender and country the app already holds. Never a placeholder.
10. **Verify & commit**: runs the platform build/analyze against a baseline taken before any edit, checks the diff against the plan, stages files explicitly, commits on the integration branch, and shows you the commit summary.

The full skill definition is split by platform: [`plugins/integrate-encore/SKILL.md`](./plugins/integrate-encore/SKILL.md) is the router (git safety, detection, verify/commit); each platform's install-through-checklist walkthrough lives in [`plugins/integrate-encore/platforms/`](./plugins/integrate-encore/platforms/). It's a plugin-root skill with `disable-model-invocation: true`, so `/integrate-encore` only ever runs when you type it; Claude never loads it on its own.

## License

MIT
