# Placement and Timing

Where and when the integration shows Encore, and which Encore component goes on which screen. Read this in Step 3 of `SKILL.md`, after the use case is settled and before you wire any placement. It applies to every platform. The platform files say how to write each call; this file says where the call goes.

Each rule has an ID from Encore's Placement and Timing Guidelines. Cite the ID when you state the plan, so each choice is traceable to its rule. The docs at `https://docs.encorekit.com` stay the source of truth for API behavior; this file is the source of truth for placement and timing.

## Terms

- **Milestone moment:** an accomplishment worth celebrating. Three kinds: a first (first lesson, first upload), a count (10th export, 100 guests), and a streak (7 days in a row).
- **Celebration screen:** a screen the app already shows right after an accomplishment ("Lesson complete", "Goal reached", "Export saved", a confetti screen).
- **Rewards center:** a place users open on their own to see what they earned (a "Rewards", "Achievements" or "Perks" tab, a profile badge area, a home screen card area).
- **Waiting screen:** a screen where the user waits on the app with nothing to do (order tracking, "Uploading…", "Exporting…", "Finding a match…").
- **App upsell:** the app's own paywall, trial offer, or "Remove ads".

## 1. Find the milestone moments

Search the code for where the app finishes the actions it most wants users to repeat, then pick the moments:

- **MM1.** Pick 1 to 3 milestone moments.
- **MM2.** Start with a first. Every app has one.
- **MM3.** Use a streak only where the app already counts one. Never add streak logic.
- **MM4.** Fire at the end of a task, never the middle: after the upload finishes, not while the user edits.
- **MM5.** The moment names the celebration. Pass a headline that names it ("Congrats on your first party!") where the call takes copy.
- **MM6.** Prefer the actions that make a user stay longer or pay (finishing a lesson, hosting, uploading), never compulsive use.

Pass the moment on every placement call and trigger component that takes one (`.moment(...)` on the placement, `moment` on the component), with a number from the app's own state where the moment type takes one. The moments page (`https://docs.encorekit.com/publishers/guides/moments`) names the minimum SDK version. Never pass `0` for a number the app does not have: leave it out.

## 2. Find the integration points

| ID | Integration point | Component | Required? |
|---|---|---|---|
| I1 / C1 | Celebration screen | Gifts Button, inline on that screen | Yes |
| I2 / C2 | Rewards center | Gifts Button | Recommended: offer it, the developer can say no |
| I5 / C8 | Waiting screen | Gifts Button, inline below the status the user waits on | Where the app has one |

When the app lacks a point, Encore supplies it:

- **I4. No celebration screen:** call `show()` with the reward use case right at the milestone moment, with a headline that names the moment. This is Encore's celebration sheet.
- **I3. No rewards center:** offer a Gifts Button inline on the home screen or main feed. Wire it only if the developer accepts it in the plan; many apps keep their home screen free of it. It acts as the rewards center: it shows gifts, turns into the claim reminder while the user has a pending claim, and takes no space when there is nothing to show.
- **C3.** A Claim Reminder is optional. Use it only on the home screen of an app that has a rewards center somewhere else that is hard to reach.

Rules for every screen:

- **C4.** One Encore component per screen. Never a Gifts Button and a Claim Reminder on the same screen.
- **C6.** Render the Gifts Button on its screen every time the screen shows. Never gate it on the moment (for example `streak === 1 &&`): the moment changes what the button says, and the SDK decides whether it has offers to show.
- **C5.** A Gifts Button replaces the `show()` call for the same moment. Never both, or the user can get two sheets. Keep `show()` only for a moment with no screen to hold the button (I4).
- **C7.** If the developer wants their own entry instead of an Encore component, it must hide when there are no gifts. Use the custom UI handle from `https://docs.encorekit.com/publishers/triggers/custom-ui`, never a button that is always visible.

What a Gifts Button shows after a claim is set by Encore for each placement, so there is no code for it. Use a distinct placement ID for each integration point (`lesson_complete`, `rewards_tab`, `order_tracking`, `home`), so analytics can tell them apart.

## 3. Check the timing

| ID | Do | Don't |
|---|---|---|
| PL1 | Right after the accomplishment screen | Mid-task |
| PL2 / G1 | After the app's own paywall or trial offer, when both follow the same moment | Before the paywall or trial offer |
| PL4 / X3 | On a natural pause | During onboarding or first-run setup |
| PL5 | A dismissible sheet with a clear close | A forced full-screen takeover |
| PL6 | An opt-in on the app's own celebration screen (the Gifts Button), the sheet one tap away | An immediate sheet over the celebration screen |
| PL7 | Inline on a waiting screen, below the status | Over the status, in a pop-up during the wait, or on a wait of a few seconds |

Exceptions that change the code:

- **X1.** If an app upsell shows after the same milestone moment, put Encore after the upsell in the flow, never before it.
- **X3.** Never wire a placement into onboarding or first-run setup screens.
- **X4.** Paying subscribers are off by default. That is Encore's decision, not app code: write no subscriber check around a call or a Gifts Button. If the developer wants subscribers handled differently, add a Remaining Tasks item to ask Encore.
- **X6.** If health or other sensitive data drove the moment, pass only a generic moment label (`workout_logged`), never the health value.
- **X8.** Send a real age or date of birth where the app has one (the User Data section of the platform file). Never invent one.

How often a celebration shows (the display schedule, at most one a day) is Encore's server-side decision. Do not write counters, cooldowns or random gates around the calls.

## 4. Brand it with the app's accent color, leave the rest to Encore

The Gifts Button's and Claim Reminder's look (layout, copy, colors, height) is served by Encore, which can change and test it without an app update (`https://docs.encorekit.com/publishers/triggers/experiments`). The app brands it in code, with a few public settings (`https://docs.encorekit.com/publishers/<platform>/guides/customize-the-sheet`).

- Use the Encore component, not a hand-built button, unless the developer asks for their own (C7).
- Never give a component a fixed height, and never hide it yourself.
- **Pass the app's own accent color in code.** Set `appearance` with `accentColor` (and `onAccentColor` only if the app defines one) on each Gifts Button and on any `show()` placement, read from the app's existing theme or color constants. Never invent a color: if the app has no clear accent color, pass none and add a Remaining Tasks item. The sheet the button opens takes the same accent.
- **Pass no other colors** (background, surface, text) unless the developer asks: the look's own colors already fit, and the sheet keeps its own background and text.
- **The Style editor in the Encore portal is only for apps where Encore turned it on.** Do not send the developer there. If they say their app uses it, ask before passing colors on trigger components: a color in code wins over the Style editor there.
- Copy (`headline`, `subheadline`, `cta`, `sheetHeadline`, `sheetSubheadline`) is optional. Pass it only to name the milestone moment (MM5), in the user's language.

## 5. Put the placements in the Build Plan

Put the placements, with rule IDs, in the Build Plan (`SKILL.md` Step 3); the developer confirms them with everything else in one reply:

```
Placement plan
- Milestone moments: first lesson finished (MM2), 7-day streak (MM3: the app already counts it)
- LessonCompleteView: Gifts Button "lesson_complete" (I1, C1), after the trial offer (X1)
- HomeView: Gifts Button "home" as the rewards center (I3, recommended: say no to leave the home screen as it is)
- No waiting screen found (I5 skipped)
- Not wired: OnboardingFlow (X3)
```

Ask in the Build Plan when no screen clearly celebrates an accomplishment and the moment itself is unclear, or when the app has several candidate home screens.
