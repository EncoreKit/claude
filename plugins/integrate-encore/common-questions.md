# Common Developer Questions

Optional. Read this file only when the developer asks one of these questions during or after the integration. It is not a step: do not add any of it to the integration unless they ask. Each answer is one line plus the docs page that owns it; fetch that page before you answer in detail.

These are the questions publishers ask Encore most often while they integrate.

| Question | Short answer | Docs page |
|---|---|---|
| Where do I get my API keys? | In the dashboard: create the project, add the app, then Settings → Project API Keys. The test key serves demo offers only; the live key serves real offers. | `https://dashboard.encorekit.com`, `https://docs.encorekit.com/publishers/guides/integration-checklist` |
| The Gifts Button shows nothing, or users tap and see no offers. | Usually the setup (key, `identify`, SDK version) or no offer for that user and country. Work through the page's checks in order. | `https://docs.encorekit.com/publishers/triggers/troubleshooting` |
| Offers I turned on in the portal do not show in the app. | Not a code problem: an offer serves only where it targets the user's country and passes Encore's checks. Ask Encore with the offer name. | none (contact Encore) |
| A user claimed an offer, but it still shows. | Brands confirm a completion with a delay (minutes to days). Encore hides the offer for that user once it is confirmed. Add no cooldown in code. | `https://docs.encorekit.com/publishers/triggers/gifts-button` (After a claim) |
| Can I draw my own button or snackbar? | Yes, with a claim handle per placement; show it only when its state is not hidden. Rule C7 in `placement-and-timing.md`. | `https://docs.encorekit.com/publishers/triggers/custom-ui` |
| Can the sheet match our app's look? | Text, brand colors and fonts, set in the portal or in code. Prefer the portal (section 4 of `placement-and-timing.md`). For more, ask Encore. | `https://docs.encorekit.com/publishers/<platform>/guides/customize-the-sheet` |
| A newer feature (Claim Reminder, a new Gifts Button look) does not appear. | The app is likely on an older SDK. Update to the newest release; looks are served by Encore and need no code change after that. | the platform's install page |
| What goes in the App Store and Google Play privacy forms? | The page lists each data type the SDK collects and why. | `https://docs.encorekit.com/publishers/guides/store-privacy-disclosures` |
| Can we skip the SDK (another engine, a website, server only)? | A website or an app with no Encore SDK can link to a hosted offer page. Other server-side routes are set up with Encore. | `https://docs.encorekit.com/publishers/web/guides/hosted-offer-page` |
| How do we learn that a user completed an offer? | The `offer_completed` webhook, deduplicated on `transactionId` + `actionId`. | `https://docs.encorekit.com/publishers/offers-api/guides/receive-completion-events` |

For anything not here, start from `https://docs.encorekit.com/llms.txt`. For a contract, privacy agreement (DPA) or business question, tell the developer to ask their Encore contact; do not answer it.
