# Contributing

Premium Badge Affiliates Flow is Git-FED's workflow. Contributions are welcome as
proposals; Git-FED approves what ships, and every premium badge name.

## Ground rules (non-negotiable)

1. **Free forever stays free.** No proposal may move any of the 125 free
   badges, earning/keeping/pinning, or the basic profile behind a paywall.
2. **No pay-to-fake-achievement.** Money never buys a free achievement,
   game power, or moderation immunity.
3. **One checkout.** fedpromptly.com/shop, subscription only. No second
   checkout, no side doors.
4. **Every badge is one countable sentence.** If the unlock rule cannot be
   stated in one sentence and verified at its source, it is not a badge yet.
5. **Original only.** No other platform's badge names, art, or lookalikes.
   Shield crest with the 45-degree cut corner is the family mark.
6. **Prices are decision pending.** Do not invent final prices, trial
   lengths, or lifetime terms in issues, docs, or code.

## How to propose a badge

Open an issue with: name (2-3 plain words; premium names are FED-first and
ALL CAPS), family, surface, tier, rarity target, the one-sentence unlock
rule, and the source of truth that verifies it. Anti-farming notes (daily
caps, self-action exclusion, deleted-content handling) are required.

## How to propose a change

- Small doc fixes: pull request directly.
- Flow, catalog, or premium changes: issue first, discussion, then PR.
- Artwork: regenerate via `tools/generate-art.py`; commit source and output.

## Code

`index.html` + `assets/app.js` are dependency-free on purpose. Keep them
that way: no trackers, no network calls, dark theme always.
