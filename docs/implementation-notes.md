# Implementation Notes

Working notes for whoever builds each surface's badge engine. The full
spec, when it lands in this repo, supersedes this page.

## Verification
- Every unlock is verified server-side at its source of truth (product DB,
  payment webhook + order DB for shop lanes). Client-writable unlocks get
  cheated; never ship them.
- Counted actions exclude self-actions, deleted content, and seed
  aggregates. Daily caps per lane (e.g. 25 countable social actions/day,
  max 5 news-read credits/day on MuseAi Social).
- Shop lanes count after the refund window (14 days; 30 for Gold).
  Refunds reverse the count.

## XP and levels
- XP once at unlock, frozen forever. Tier x rarity table lives in the
  Master Badge Catalog v1.0.
- Cumulative level formula: round(4.5*(L-1)^2 + 40*(L-1)); level 50 at
  12,764 XP; overflow = 1 prestige star per 1,000 XP.
- Never strip a badge or XP for rarity tuning. Under 1,000 eligible
  profiles, show counts, not percentages.

## Display and feed
- Bronze Common/Uncommon: private toast only. Silver: no post unless the
  user opted in. Gold or Epic/Legendary: default-on for public profiles
  not opted out. Max 1 bundled post/day, 15-minute undo.
- Shop, mail, and streak-freeze events never auto-post. Backfill never posts.
- Badge code never removes, mutes, or shadowbans anyone.

## Art
- Original vertical shield crest, 45-degree cut corner top-right.
- Type A: transparent cut-out, no background (profile/inline).
  Type B: full-bleed filled themed background (showcase/master).
  No floating-on-white middle ground. Dark base always, max 3 colors.
- This repo's artwork regenerates from `tools/generate-art.py`.

## Reference implementation
- MuseAi Social badgification is live (Dec 19, 2026): permanent Worker as
  badge source of truth, profile shelf + unlock toast in the frontend,
  31 badges, earned badges permanent.
