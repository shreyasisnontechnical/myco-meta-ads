# How to run a check

Runs on Mondays and Thursdays at about 10 pm India time. Needs the Claude desktop app open on the owner's computer, because the Ad Library is read in the app's built-in browser. Nothing here signs in to Facebook.

0. **Private notes.** The repo is public, so product notes are kept out of it. Save the dashboard document `files/demi.json` (its `text` field) as `dashboard/demi.json` before starting. Never commit anything in `dashboard/`, and never put those notes in a commit message, label or run note.
1. **Open** the Ad Library page in the built-in browser:
   `https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=ALL&view_all_page_id=1355192194354054&search_type=page&media_type=all`
   If it shows a sign-in wall, a CAPTCHA or an error, stop and report it. Do not work around it.
2. **Capture.** Run all of `scripts/capture.js` in the page, then `await mc.scroll()` until `done` is true, `await mc.build()`, and `mc.out(0)`, `mc.out(1)`... until `END`. Copy the lines exactly into `data/capture.txt`. Where an ad ID comes back redacted, leave that last field empty. Never guess it.
3. **Update.** `python3 scripts/update.py YYYY-MM-DD "one plain sentence on what changed"` (today's date in India).
   - Exit code 2 lists new creatives. Resize the browser to 1600x1200, view them five at a time with `await mc.sheet([group numbers])` and a screenshot, then add each one to `data/labels.json` under the key shown, with `hook`, `hook_type` and `style` (and `look` for statics). Use the wording already in `data/videos.csv`. Put the fit for each (High, Medium or Low, by the `rules` in `dashboard/demi.json`) under `new_fit` in `dashboard/demi.json`, with the same key. Quote only what is readable on screen. Run the script again, then reset the browser size.
   - Any other error means the capture is incomplete or miscopied. Fix it. Never edit the script to get past a check.
4. **New winners.** For each one, add a row to `plan` in `dashboard/demi.json` if its verdict is Run first, Test or Adapt and test. Add a point to `learnings` in the same file only if it teaches something the existing points don't, and say in it which date it is from. If a new result contradicts an existing point, change that point. Then copy both lists to `dashboard/plan.json` and `dashboard/learnings.json`. Keep product names other than MyCo out of `finding`, `evidence` and `why`, because those are published.
5. **Dashboard** (`2c759849-5e53-4e41-9356-ea8a2399ebab`). Upload the changed JSON files from `dashboard/` as assets (pass `shared_live` as get_artifact reports it) and point `datasets/<name>` at each new url, with `updated` set to now. The names are videos, statics, groups, tracker, newads, runs, plan, learnings. Do not change who it is shared with. Save `dashboard/demi.json` back to the document `files/demi.json` as `{"text": ...}`. If a chart heading is no longer true of the numbers, change that heading: read the live page first, since people may have edited it.
6. **GitHub.** Commit everything with the message `Check YYYY-MM-DD: N new, N new winners` and push to `main`.

## Rules in use
- **Winner:** best rank 100 or better, 10+ live copies, 20+ days live
