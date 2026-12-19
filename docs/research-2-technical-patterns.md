# Premium Badge Affiliates Flow — Research 2: Technical Patterns

Worker 2 research, 2026-12-19. Scope: badge/achievement engines, XP/levels/streaks
anti-farming, free-trial gating, entitlement checks from ONE FedPromptly shop
subscription (no second checkout), donor badge display, cross-surface identity
(wiki, social, shop, desktop app, mail app, game, permanent Cloudflare Workers,
Spaces). Research only. Nothing built, posted, spent, or account-created.

Alignment with existing work (from memory, verify live before building):
- Master catalog: 134 badges, XP only on badge unlock once ever, max level 50,
  one cross-product streak, freeze earned 1/week bank max 3 never sold,
  repair 1 broken streak per 90 days, 9 premium badges tied to one
  fedpromptly.com/shop subscription.
- MuseAi Social badgification already live: permanent Worker
  `museai-social-api` is badge source of truth there, 31 badges, earned badges
  permanent/never revoked, actor-verified likes, seed aggregates do not backfill.
  This file generalizes that proven pattern; it does not replace it.

---

## 1. The one-sentence architecture

One identity (`fed_user_id`, a UUID), one entitlement (`premium`), one event
ledger, one badge engine Worker. Every surface is a client that (a) proves who
the user is, (b) sends signed/idempotent activity events, (c) asks
`GET /entitlements/me` or verifies a short-lived signed token, and (d) renders
badges/flair from a read-only profile payload. No surface owns premium truth,
no surface runs its own checkout, no client ever awards itself XP.

This is the RevenueCat lesson generalized: "one person, one App User ID, one
entitlement; apps check the entitlement, never a product id" — a user logged
into the same ID on different platforms is the same user and can access
entitlements purchased on any platform [S7][S8]. Stripe Entitlements makes the
same split: Stripe tracks which features a subscription includes and fires
`entitlements.active_entitlement_summary.updated` on grant/revoke; your app
provisions/revokes access in your own system and should persist entitlements
internally for faster resolution [S1].

## 2. Architecture options

### Option A — Central Badge + Entitlement Worker on Cloudflare (RECOMMENDED)
- One permanent Worker (e.g. `fed-badge-api`) + D1 (relational truth) + KV
  (read cache/snapshots) + optional Durable Object per user for serialized
  awards if contention ever matters.
- Shop checkout (the only checkout) -> payment webhook -> Worker mirrors
  subscription state into D1 -> entitlement derived locally. Surfaces never
  call the payment provider per request.
- Pros: fits existing permanent-Worker law, one place to audit, D1 gives
  unique constraints/transactions for idempotency, KV gives fast profile reads.
- Cons: you own webhook correctness, reconciliation, and abuse rules.

### Option B — Per-surface engines + nightly sync (REJECT)
- Each product (wiki, social, game...) keeps its own badges/XP and syncs.
- Cons: divergent XP, double awards, streak disagreements, premium state
  drift, impossible audit. Social already proved central-Worker works; do not
  fragment it. Only acceptable fallback: a surface that must work fully
  offline queues events and replays them into Option A (see §8).

### Option C — Third-party entitlement layer only (Stripe Entitlements / RevenueCat / Polar)
- Stripe Entitlements: feature `lookup_key`s attached to the one shop product;
  webhook summary drives grant/revoke; list-active-entitlements API reconciles
  after webhook failure [S1].
- RevenueCat: one entitlement across web/iOS/Android, `CustomerInfo` check
  [S7][S8]. Useful only if app-store billing ever enters; today it adds a
  vendor between shop and surfaces for no gain.
- Polar trials: built-in one-trial-per-customer matching on normalized email,
  payment-method fingerprint, and customer ID [S6] — a model for trial-abuse
  rules even if Polar is not the processor.
- Verdict: use the provider's entitlement/trial primitives if the chosen shop
  processor offers them, but ALWAYS mirror into your own D1 (Option A). The
  mirror is what surfaces read; the provider is billing truth, not runtime truth.

### Option D — Signed entitlement tokens (complement to A, not a replacement)
- Worker mints a short-lived JWT (15-60 min web, up to 7 days desktop/game
  offline grace) with claims: `sub=fed_user_id`, `ent=["premium"]`,
  `trial=true|false`, `exp`, `aud=<surface>`.
- Surfaces verify signature locally (JWKS / shared public key), no round trip.
  Revocation lag = token lifetime, so keep lifetimes short where revocation
  matters (downloads, premium content) and longer only for cosmetic flair.
- This is the standard OIDC split: ID token says who, access token says what
  they may call; each app gets its own client/audience so one app cannot
  replay another app's token [S10][S11].

**Recommendation: A + D, with C's webhook primitives where available.**

## 3. Data model (D1)

```sql
users(fed_user_id PK, email_norm UNIQUE, display_name, created_at,
      timezone, profile_public INT, hide_badges INT)
identities(fed_user_id, provider, provider_sub, linked_at,
           PRIMARY KEY(provider, provider_sub))   -- wiki/social/shop/game/etc.
subscriptions(fed_user_id PK, provider, provider_customer_id,
              provider_subscription_id, status,        -- trialing|active|past_due|canceled|unpaid|incomplete
              trial_started_at, trial_ends_at, current_period_end,
              cancel_at_period_end INT, updated_at, last_webhook_event_id)
trial_ledger(id PK, fed_user_id, email_norm, payment_fingerprint_hash,
             device_hash, started_at, converted_at)    -- one trial, ever, per person
entitlements(fed_user_id, lookup_key, source, granted_at, expires_at,
             PRIMARY KEY(fed_user_id, lookup_key))     -- e.g. 'premium'
events(event_id PK, fed_user_id, surface, action, object_id, actor_id,
       xp_awarded INT, occurred_at, received_at, meta_json)
       -- event_id is the idempotency key; INSERT ... ON CONFLICT DO NOTHING
counters(fed_user_id, counter_key, value, PRIMARY KEY(fed_user_id, counter_key))
user_badges(fed_user_id, badge_id, earned_at, source_event_id,
            PRIMARY KEY(fed_user_id, badge_id))        -- unlock once, permanent
xp_ledger(event_id PK, fed_user_id, xp, reason, created_at)  -- append-only
streaks(fed_user_id PK, current_streak, longest_streak, last_active_day,
        freezes_banked, last_freeze_grant_week, last_repair_at)
badge_catalog(badge_id PK, family, product, tier, rarity, xp, rule_json,
              free_or_premium, v1 INT, retired INT)
supporter_state(fed_user_id PK, since, active INT, tier_label,
                show_flair INT, show_on_wall INT)      -- display only, see §7
```

Rules baked into schema, not app hope:
- `events.event_id` unique = replayed webhook/double-click/retry cannot pay twice.
- `user_badges` composite PK = badge unlocks once ever, even under races.
- XP is a ledger sum; `users.total_xp` (if cached) is rebuildable from
  `xp_ledger`, never hand-edited. Leaderboards/profile snapshots are caches
  rebuildable from the ledger [S2].
- Badge rules as data (`rule_json`: counter, threshold, window) evaluated by
  one pure rules module with no I/O, so tuning never touches award code [S2].

## 4. Badge / achievement engine pattern

Award flow (single transaction per event, server-authoritative):

```
surface action happens (post, like, lesson, game win, wiki read...)
  -> surface backend (never the browser alone) POSTs /events
     {event_id, fed_user_id, surface, action, object_id, actor_id}
     authenticated with surface service key + user token
  -> Worker: validate action against whitelist + XP table (client sends NO xp)
  -> INSERT event ON CONFLICT DO NOTHING  (duplicate -> return prior result)
  -> apply anti-farming checks (§5) -> xp_awarded (may be 0, event still logged)
  -> update counters, streak, xp_ledger in same transaction
  -> evaluate badge rules for affected counters only
  -> INSERT user_badges ON CONFLICT DO NOTHING for newly earned
  -> commit, then publish profile snapshot to KV + return
     {xp_awarded, total_xp, level, streak, new_badges[]} for toast UI
```

Proven shapes behind this:
- Idempotent awards + locked/serialized per-user updates + ledger-as-truth,
  cache-as-derived [S2]. On Cloudflare, D1 unique constraints + single
  statement upserts replace `SELECT ... FOR UPDATE`; a Durable Object per user
  is the escalation if concurrent writers ever race (DO = single-threaded,
  strongly consistent, `idFromName(userId)` routes one user to one instance;
  KV is eventually consistent ~60s and ~1 write/sec/key, so KV must never be
  the counter/lock — cache only) [S9].
- Server-authoritative scoring, fire-and-forget from the hot path so badge
  logic never blocks the product action; anti-cheat as a separate check in
  the same fan-out [S3].
- GitHub achievements: tiered thresholds (base/bronze/silver/gold), retired
  badges stay on profiles but cannot be newly earned, display is opt-out,
  private activity can count anonymized [S4][S5]. Copy all four behaviors.
  Do NOT copy GitHub's hidden criteria — published exact unlock rules are
  already catalog law here and build trust.
- Steam-style permanence: earned = permanent. Premium lapse never revokes an
  earned badge (see §7 for the supporter-flair exception, which is not a badge).

Level curve: keep catalog formula `round(4.5*(L-1)^2+40*(L-1))`, cap 50.
Level is derived from total XP at read time, never stored as truth.

## 5. Anti-farming rules (XP, levels, streaks)

Design principle: make farming worthless, not policed. XP only on badge
unlock (catalog law) already removes most farming value; the rules below
protect counters, streaks, and any future repeatable XP.

| # | Rule | Mechanism |
|---|------|-----------|
| 1 | Client never sets XP | XP table server-side, action whitelist; unknown action = 0 XP, logged |
| 2 | Idempotency | `event_id` unique; deterministic IDs for countable acts, e.g. `like:{actor}:{post}`, `read:{user}:{article}:{day}` |
| 3 | Actor verification | Likes/comments credit only from a distinct signed-in actor; self-actions = 0; seed/bot/admin aggregates never backfill (already live on Social) |
| 4 | Distinct-object counting | Count distinct objects (articles read, posts liked), not raw repeats; re-read/re-like = 0 |
| 5 | Daily caps per action | e.g. news-read credit max 5/day (already live); cap every repeatable counter's daily XP contribution |
| 6 | Diminishing returns | Repeat same action same day: full -> half -> 0 after cap; breadth beats grind |
| 7 | Minimum engagement | Read credit needs dwell (20s or 70% scroll, already live); post credit needs non-trivial length; game credit needs completed match, not lobby join |
| 8 | Cooldowns | Same actor->same target actions rate-limited; burst detection flags, does not auto-ban |
| 9 | One streak, one rule | Single cross-product streak; one small stable qualifying act per local day (user timezone stored, day boundary computed server-side); personal goals separate from streak rule [S12] |
| 10 | Freeze economy | Freeze earned 1/week, bank max 3, never sold (catalog law); freeze auto-consumes on missed day, visibly. Duolingo evidence: freezes soften all-or-nothing loss aversion and lengthen streak survival [S12][S13] |
| 11 | Repair limit | 1 broken-streak repair per 90 days (catalog law), earned not bought |
| 12 | No premium XP multiplier | Premium must never buy XP/levels/badges faster; premium badges are access/display, not achievement inflation. Pay-to-fake-achievement stays banned |
| 13 | Alt-account resistance | Counters that need other people (likes received) require actor account age + own qualifying activity; new-account like rings earn 0 until actors are established |
| 14 | Anomaly review, not auto-punish | Z-score/burst flags queue for human review [S3]; badge code never removes/mutes/shadowbans anyone (standing law) |
| 15 | Backfill discipline | Historical activity backfills only from actor-verified records with deterministic event IDs; anything unverifiable starts at zero, stated publicly |

Streak specifics: store `last_active_day` as a date in the user's timezone;
qualifying act on consecutive local days increments; same day = no change;
gap of 1 day + freeze banked = freeze consumed, streak kept; larger gap =
reset to 1 on next qualifying act, `longest_streak` preserved forever.

## 6. Trial gating + entitlement flow (one checkout)

### States and access
| Subscription status | Premium access | Notes |
|---|---|---|
| none / free | No | Free badges/XP/streak fully work |
| `trialing` | Yes | Full premium (or defined subset, decided once, published) |
| `active` | Yes | Includes cancel-at-period-end until `current_period_end` |
| `past_due` | Grace, then no | Pick one grace (e.g. 3 days), publish it, apply everywhere [S14][S15] |
| `unpaid` / `incomplete` | No | Checkout abandoned/failed never grants |
| `canceled` (period ended) | No | Earned badges/XP/streak untouched |

### Flow
```
1. User signs in anywhere -> fed_user_id exists (identity first, payment second)
2. Any surface "Go Premium" -> deep link to fedpromptly.com/shop ONLY
   (return_to param allowed; checkout itself never duplicated per surface)
3. Shop checkout creates subscription (trial if eligible, see below)
4. Provider webhook (verified signature) -> Worker upserts subscriptions row
   idempotently by provider event id; derives entitlements row
5. Worker invalidates KV profile snapshot; mints fresh entitlement tokens
6. Surfaces read local mirror / verify token. NEVER grant from the browser
   returning to a success URL — redirect is UX, webhook is truth [S14][S15]
7. Renewal/cancel/failed payment -> same webhook path updates mirror
8. Daily reconciliation job: list provider subscriptions/entitlements,
   diff vs mirror, repair + alert on drift [S1]
```

### Trial rules
- One trial per person, ever, across all products/surfaces. Match on:
  normalized email (plus-aliases collapse), payment-method fingerprint,
  and `fed_user_id`/customer ID [S6]. Returning customer sees "no free trial
  for this purchase" and can still subscribe at regular price [S6].
- Card up front vs card-less is a policy choice: card-up-front deters abuse
  and auto-converts; card-less converts worse and needs a `trial_ended`
  state where access stops until billing details are added [S6]. Either way,
  trial abuse layering: email verification, disposable-domain blocklist,
  Turnstile/bot check, signup velocity limits, hard usage caps during trial,
  friction (phone/3DS) only when risk signals stack [S16][S17].
- Trial is an entitlement transition, not just billing: explicit logic for
  trialing -> active / past_due / canceled, reminder before first charge,
  easy cancel [S14]. Reminder timing model: 3 days before for trials >=3
  days [S6]; follow card-network trial reminder rules for the chosen processor.
- Trial users get the supporter flair labeled as trial (or no flair until
  paid — decide once); premium badges earned during trial: keep them
  (earned = permanent) but premium-only *access* ends with the trial.
  State this on the trial page before signup.
- Never hold buyer credentials; checkout is provider-hosted, surfaces never
  see card numbers [S18].

## 7. Donor / supporter badge display

Separate three things that are often conflated:
1. **Earned badges** — permanent, achievement-based, never revoked, never sold.
2. **Supporter flair** — active-subscription display (nameplate icon, profile
   frame, "Premium since <date>"), present only while entitled (trial/active/
   grace), removed on lapse. This is a role, not an achievement.
3. **Founder/early badges** — permanent earned badges with a cap/window
   (e.g. first 100), granted once, kept after lapse.

Display pattern (Patreon/Discord model): tier -> role/flair synced
automatically on subscribe, removed automatically on lapse, perks end at
period end [S19][S20]. Implementation here: `supporter_state` derived from
entitlement mirror; every surface renders flair from the same profile payload
`{display_name, level, streak, badges[], supporter:{active,since}, hide_badges}`.
Opt-outs: hide flair, hide from supporter wall, hide badge shelf (GitHub-style
opt-out [S4]). Never display payment amount, tier price, or donor ranking by
money; "supporting since" date is the status signal. No gameplay/stat edge
for supporters in the game — cosmetic + access only.

## 8. Cross-surface identity

Identity rule: key everything on immutable `fed_user_id` (the OIDC `sub`
lesson: identity is the subject ID, not email/username, which change) [S10].
Email is a login/recovery attribute, normalized, never the primary key.
Each surface registers as its own client with its own audience/scopes [S10][S11].

| Surface | Sign-in | Entitlement check | Events it sends | Notes |
|---|---|---|---|---|
| Shop (fedpromptly.com/shop) | Primary account home | Source of subscription via webhook | purchase, trial start/convert | Only checkout; account + billing portal live here |
| MuseAi Social | Existing profile claim -> link to fed_user_id | Worker-to-Worker / shared D1 read | post, like given/received, comment, news read, image draft | Already central-Worker; migrate its badge truth into shared engine or federate via events, do not fork rules |
| FED:XIII wiki | Read free; sign-in for premium/downloads | Edge Worker gate before premium content (server-side paywall, not JS hiding) [S21] | article read (dwell-verified) | Soft typed-username gate must be replaced by real token check before anything paid ships |
| FED:XIII game | Account link code / OAuth PKCE | Signed token, offline grace <=7 days, revalidate on launch | match complete, quest, contest | Client-reported wins need server validation or signed match results; never trust raw client XP |
| Muse 3+3 desktop | OAuth PKCE via system browser, refresh token in OS keychain | Token verify + periodic /entitlements/me | app launch day, feature use (opt-in telemetry only) | Offline: cached token until exp, then premium features lock, free app keeps working |
| MuseAi-Mail | Same account, own client/audience | Token verify per session | mail milestone events only, never message content | Badge events must never include email content/metadata beyond counts |
| Permanent Workers (Sites embeds) | No login inside embed; link out to account/shop | Public profile snapshot by username (read-only) | none | Google Sites embed shields nothing; badge shelf embed is display-only, no secrets, no gating inside Sites |
| Spaces | No durable secret storage assumed | Public snapshot fetch by username; "sign in" links out | none trusted | Space is a display surface; any award claim from a Space is untrusted input |

Account linking: `identities` table maps each surface's existing ID
(Social profile, game save, wiki user) to `fed_user_id` via one-time link
code or signed-in claim. Merge rule: counters take max-or-sum per counter
type defined in advance, badges union, XP ledger replays with original
deterministic event IDs so merging cannot double-pay. Unlinking never
deletes earned badges.

Session/token lifetimes: web access token 15-60 min + refresh rotation;
desktop refresh in keychain with reuse detection; sign-out of one surface
clears that surface only, global sign-out kills refresh family [S10].

## 9. Failure modes and safeguards

- Webhook missed/duplicated/out-of-order: idempotent upsert by event ID,
  store `last_webhook_event_id` + provider timestamps, ignore stale events,
  daily reconciliation diff [S1][S14].
- KV snapshot stale (~60s): acceptable for flair/shelf; never for download
  or premium-content gates — those read D1 or verify fresh token [S9][S21].
- Cache poisoning by entitlement: vary cache by access state; premium HTML
  never shared-cacheable [S21].
- Clock/timezone streak disputes: server computes local day from stored
  timezone; timezone changes apply next day, cannot manufacture a streak day.
- Refund/chargeback: entitlement revoked via webhook, flair removed, earned
  badges kept, trial ledger marked (no second trial).
- Provider outage: mirror keeps serving last known state; grace clock pauses
  rather than mass-revoking.
- Privacy: profile payload is opt-out-able; private activity counts
  anonymized; no sale/sharing of badge data; export-my-data = ledger dump.

## 10. Build order (when ordered; not started here)

1. Identity + D1 schema + event ingestion + badge evaluation (Social first,
   it already has actor-verified events).
2. Profile snapshot API + shelf/flair components (web component reused by
   wiki/social/shop/Spaces embed).
3. Shop checkout + webhook mirror + trial ledger + reconciliation.
4. Entitlement tokens + wiki premium gate replacement.
5. Desktop/mail/game clients (PKCE + offline grace).
6. Anti-farming dashboards: caps hit, anomaly queue, trial-abuse signals.

## Sources

- [S1] Stripe Entitlements docs — webhook grant/revoke, lookup keys, persist internally, reconcile via list API. https://docs.stripe.com/billing/entitlements?dashboard-or-api=api
- [S2] Terminal Skills, gamification system — idempotent eventId, locked updates, ledger authoritative, pure rules file. https://terminalskills.io/use-cases/build-gamification-system
- [S3] OmniRoute gamification framework — server-authoritative, fire-and-forget fan-out, anti-cheat checks. https://github.com/cheaper-inference/OmniRoute/blob/HEAD/docs/frameworks/GAMIFICATION.md
- [S4] GitHub achievements catalog — tiers, retired badges stay, opt-out display. http://github.com:443/christianalberto/github-profile-achievements
- [S5] GitHub Blog, Introducing Achievements — profile display, opt-out. https://blog.github.com/news-insights/product-news/introducing-achievements-recognizing-the-many-stages-of-a-developers-coding-journey/
- [S6] Polar Trials docs — card/card-less trials, reminders, one-trial matching on normalized email + payment fingerprint + customer ID. https://polar.sh/docs/features/subscriptions/trials
- [S7] RevenueCat cross-platform entitlements — same appUserID = same user, check isActive not store. https://www.revenuecat.com/blog/engineering/cross-platform-subscription
- [S8] Same premium on web/iPhone/Android — one ID, one entitlement, check entitlement never product id. https://dev.to/appcontinuity/same-premium-access-on-web-iphone-and-android-with-stripe-and-revenuecat-2jmd
- [S9] Cloudflare KV vs D1 vs Durable Objects — KV eventual ~60s/1 write-per-sec, D1 SQL/upserts, DO single-writer strong consistency. https://whoooop.co.uk/blog/cloudflare-kv-vs-d1-vs-durable-objects
- [S10] SSO with OIDC — per-app clients/audiences, identity is `sub` not email, separate IdP/app sessions. https://igormcsouza.github.io/knowledge-base/knowledge/web-development/single-sign-on-oidc/
- [S11] Central-hub SSO guide — centralized authentication, decentralized authorization, code+PKCE. http://sufyandev.com/blog/one-login-many-apps-sso/
- [S12] Daily streak research — one small stable streak rule separate from personal goals; ledger-based capped points. https://github.com/kennethnnalue/linguacard/blob/HEAD/apps/mobile/epics/research-daily-streak-and-engagement.md
- [S13] Duolingo gamification case study — streak freezes, XP as shared metric. https://trophy.so/blog/duolingo-gamification-case-study
- [S14] SaaS free trials playbook — local subscription mirror, webhook truth not redirect, status-to-entitlement mapping. https://www.saasplaybooks.dev/playbook/free-trials-upgrade-flow
- [S15] SaaS plan gating with Stripe — status access table, cancel-at-period-end, fail closed. https://www.skryptix.com/blog/saas-plan-gating-stripe-subscription-nextjs
- [S16] Stripe, prevent free trial abuse — layered signup controls, device fingerprint, identity reuse signals. https://stripe.com/resources/more/how-to-prevent-free-trial-abuse-in-saas-and-ai-products
- [S17] Trial abuse prevention guide — one trial per card fingerprint, progressive friction. https://www.tagada.io/blog/free-trial-abuse
- [S18] Auth + Stripe on Cloudflare — hosted checkout, webhook source of truth, D1 users/subscriptions schema. https://www.simpleappshipper.com/tutorials/cloudflare-course-platform/auth-and-stripe-subscriptions
- [S19] Discord x Patreon integration — tier perks as auto-synced roles. https://discord.com:2096/blog/inside-the-streamkit-discord-x-patreon-integration
- [S20] Supporter tiers docs — tier badge by name/profile, supporting-since, wall opt-out, role removed on cancel. https://www.thefarmcompanion.com/docs/community-site/supporter-tiers
- [S21] Pelcro Cloudflare paywall — server-side Worker entitlement gate, cache vary by access state, KV cache minutes. https://docs.pelcro.com/v2.4/docs/cloudflare
