# AI usage

## Tools

Claude Code (model: Claude Sonnet 5.6).

## What I had it do

- Explain the task to me in plain language.
- Profile the four CSVs and report data problems.
- Propose the scope: one BDM visit flow.
- Write the app, tests, README and video outline.
- Translate the BDM screens into five Indian languages (not yet checked by a native speaker).
- Run the tests and take screenshots to check the screens.

## Where the AI was wrong

**Shops in the sea.** The AI plotted the supplied coordinates without checking them, looked at its own screenshot and reported that the map rendered properly. I opened the app and saw Chennai shops in the Bay of Bengal. Those points are now kept off the map and flagged (`in_sea` in `data.py`), not moved to invented positions.

**Ranking.**

Its first ranking formula counted 25% of recent billing as "money at stake" for outlets that were steady or growing. Large healthy shops then ranked high in "Go to these first": in the Madurai list, steady outlets sat second, third and fourth, ahead of a shop that had stopped buying.

It was caught by reading the actual list the app returned. The tests passed, because they checked how outlets were labelled and not how they were ordered. The weight was lowered to 10% (`value_at_stake` in `data.py`), and dropping and quiet outlets now make up most of the lists.
