# EncoreKit — Claude Code Plugins

Official Claude Code plugins for integrating [EncoreKit](https://encorekit.com) — the rewards SDK that earns revenue from moments your app already owns.

## Plugins

| Plugin | Description |
|---|---|
| `integrate-encore` | Walks Claude through a complete SDK integration: detects your platform (iOS / Android / Flutter / React Native / KMP / Web), installs the SDK, identifies the user and sends the age and other user data your app holds, wires the reward moment with a Gifts Button and a Claim Reminder, adds paywall dismissal and your subscription manager where Reduce Churn applies, and commits behind a safe git workflow with a diff-review gate. |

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

Claude will detect your stack, ask a few questions (API key, subscription manager, target paywall), and land a minimal-diff integration on a dedicated branch for your review.

## Updating

```
/plugin marketplace update encorekit
/plugin update integrate-encore
```

## What the integration does

1. **Git safety**: creates an `encore-integration` branch, refuses destructive git commands, commits only after you approve the diff, prints (but does not run) the push command.
2. **Platform detection**: confirms your framework before touching anything, then reads that platform's own file for the rest of the walkthrough.
3. **SDK install**: adds the dependency via SPM / Maven / pub / npm / Gradle.
4. **Configure**: asks for your real `pk_live_` / `pk_test_` API key (no placeholders).
5. **Subscription manager wiring**: detects RevenueCat, Superwall, Adapty, Qonversion, StoreKit, Play Billing, or react-native-iap and wires `onPurchaseRequest` with real code. Not applicable on Web.
6. **Paywall dismissal hook**: finds your close/back handler and fires `Encore.placement(...).show()` with reentrancy + lifecycle guards.
7. **Reward Users moment**: finds where your app celebrates a purchase, streak or milestone and shows the reward sheet there (iOS, Android, React Native, Flutter, Web); tells you plainly that Kotlin Multiplatform doesn't support it yet.
8. **Trigger components**: a Gifts Button at the reward moment (in place of its `show()`) and a Claim Reminder on the screen users return to.
9. **User identification and data**: `identify()` at login and launch, `reset()` on logout, and the real age or birth date, gender and country the app already holds. Never a placeholder.
10. **Verify & commit**: runs the platform build/analyze, shows you the diff, waits for approval, stages files explicitly, commits on the integration branch.

The full skill definition is split by platform: [`plugins/integrate-encore/SKILL.md`](./plugins/integrate-encore/SKILL.md) is the router (git safety, detection, verify/commit); each platform's install-through-checklist walkthrough lives in [`plugins/integrate-encore/platforms/`](./plugins/integrate-encore/platforms/). It's a plugin-root skill with `disable-model-invocation: true`, so `/integrate-encore` only ever runs when you type it; Claude never loads it on its own.

## License

MIT
