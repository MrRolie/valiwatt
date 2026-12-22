# Valiwatt Live: the live forecasts (plan)

## The owner's ruling, 2026-11-13
His go on this plan, as carded:

1. **Official:** v2 refitted on data through 2025, v2's rules unchanged.
2. **Experimental:** the same refit, corrected for the 1.2–1.7 % low bias, with the asymmetric range that varies with
   forecast temperature. Its rules are frozen before any 2026 data is looked at.
3. Both forecasts go live by early December and are logged before the demand comes in, so this winter decides between
   them. No new model research for now.

The live record is new and separate: its own freeze tag, its own log. It is not a departure from `rules-frozen-v2`,
and it changes nothing in v2's 2024 and 2025 records.

## Status, 2026-12-10
Hydro-Québec's demand feed (`demande-electricite-quebec`) published nothing from 2026-11-17 14:30 UTC to 2026-12-04
18:19 UTC, with no notice; its other datasets kept updating. It came back holding readings from 2026-12-03 00:00 EST
on: the hours between were not restored. The 11-18 issue was partial, and every issue from 11-19 to 12-09 is missed for
want of inputs: an issue reads the same hours a day and a week before, and the first day whose week-before hours were
captured is 12-10. Hydro-Québec's open-data team was asked on 2026-11-24 whether the missing hours will be restored; no
reply so far.

Issues resumed 2026-12-10: issued in full (24 hours) at 00:30 EST, its hash pushed, and line 3's updates issued and
pushed every hour from k = 1.

Two reading faults, fixed 2026-12-22 (`live/daily.py`); the frozen models and the logged issues are unchanged, and the
input rules gain one line ("The live inputs", stray stamps):
- The feed also carries stray stamps off the quarter hour (7 from 12-17 to 12-20). One stray made five readings of an
  hour's four, and the hour was dropped: 12-18 went out without its first two hours and 12-21 without two evening hours,
  and four measured hours were left out of the scoring. A stray is now left out of an hour that has its four quarter-hour readings, so
  those four measured hours count again.
- On 12-12, 12-13, 12-15, 12-16, 12-18, 12-19 and 12-22 the 00:30 attempt ran before D−1's last hour was in the feed
  and went out without D's last hour. The issue now waits for that hour, up to the 00:50 attempt, then goes out with
  the hours it has.

The blank hours stay blank. From 2026-12-22 a daily check (`live/check.py`) reports a day that is missed, partial or
without its hash pushed by the deadline, and the hourly updates the day before lost. It runs while a session holds
`scripts/live-watch.sh`; after a report or a restart it must be started again.

The owner's ruling, 2026-12-03: keep waiting. The verdict period stays 2026-12-01 to 2027-03-31 as declared below; its
missed days are counted and never imputed. Neither the start nor the end moves, and no stand-in input is used.

## Why this shape
- Every year 2020–2025 has been seen, so no held-out year remains for a changed rule. A forecast issued before its
  demand exists is the only clean test left, and the live page produces one every day.
- The point forecast's form stays: v3's 2025 test did not show its terms better than v2's.
- The evidence for the experimental changes is the interval-shape measurement of 2026-11-12 (scratch, outside the
  tracked runs): the asymmetric band by forecast-temperature bin, rule (c), scored −518 MW [−684, −355] on the interval
  score against the symmetric band, pooled 2023–2024 (95 % week-block CI), and won in every year 2021–2024; the median
  error was +1.2 to +1.7 % in every year 2021–2025.
- The two bands differ most below −11 °C, so this winter is the test; missing it costs a year.

## Conditions
- No 2026 data is read before both models are frozen and the tag is pushed. At the ruling, `data/raw` held no 2026
  file.
- Each day's forecast is issued from readings stamped at or before its origin (D 00:00 EST); a reading stamped after
  the origin is never read, even when it has arrived by issue time. It is logged with its issue
  time, the two model hashes and its own hash before the end of D's first hour, the earliest moment a measured value
  of that hour exists (`live/issue.py`, `append_log`, on the machine's clock). The first issue logged for a day is the
  one that counts; a later one is refused, never a replacement. A day not issued by the deadline is missed and stays
  missed.
- Outside proof: each issue's sha256 is committed and pushed to this public repository's `live-hashes` branch before
  the deadline; the hash reveals nothing of the forecast, and GitHub's push record dates it. The forecasts themselves
  stay private with the page.
- Hydro-Québec's demand is CC BY-NC 4.0. The page stays private (owner's machine, Tailscale) until the owner rules on
  republishing it.

## The experimental rule, pre-declared
The range is rule (c) as the interval-shape measurement scored it: per forecast-temperature bin, the 5 % and 95 %
quantiles of the relative errors e = (actual − forecast)/forecast of the official forecast, applied around the
official forecast. The bias correction is the same bins' median of e: experimental point = official × (1 + median_bin).
So the corrected point is the centre the range already implies, bin by bin. One global factor is not used: in 2024 the
band centred near +3 % below −11 °C and near +1.3 % above 10 °C, so one factor would under-correct in the cold.
- Bins on each hour's forecast temperature (the NBM value the model reads): <−20, −20..−11, −11..0, 0..10, >10 °C;
  going coldest first, a bin with fewer than 200 calibration hours merges into its warmer neighbour (a warm leftover
  merges into the group before it). The bounds are the split-conformal quantiles at α/2 on each side.
- Window: the 12 monthly folds before the live start (the folds of 2025).
- Scored 2026-11-13 on the 2024-2025 folds (decision year 2025): range −592 MW [−840, −349] on the interval score vs
  the official; corrected point MAPE −0.15 pp [−0.28, −0.02]; consistent with the measurement, no departure.
  Both ranges covered under 90 % in 2025 (87.7 % official, 86.9 % experimental).
- What was not measured before that: the corrected point's error. Before the freeze, the exact rule is scored once on the 2024–2025
  folds through the code path that issues live; if its interval score or its error departs materially from rule (c)'s
  measurement, the owner hears it before the tag.
- The page's range text (e.g. "−3,5 % à +9,7 %") is relative to the official forecast.

## Open specification (to settle before the freeze)
- **Calibration of the refit (settled):** `live/freeze.py` runs v2's walk-forward on the 12 folds of 2025 and takes
  their rows scored by the 2026 fit clock (`calibration_rows`), as v2's freeze would for a 2026 replay.
- **The live inputs.** The lags need 24 h and 168 h of demand, and no 2026 export exists. Found: the 15-minute feed
  keeps 48 h, so a blind capture runs from 2026-11-13 (`scripts/live-capture.sh`, twice an hour), read by nothing until
  the tag. Settled from the publisher's documentation (2026-11-13): the export's hour is the mean of 5-minute samples,
  labelled at its end (2:00 = 1:05 to 2:00); the feed's value is a reading taken at its stamp. A live hour H is
  therefore the mean of the four readings stamped in (H − 1 h, H], labelled H: 4 samples where the export has 12. The
  difference is measured once the export covers live days; the verdict's record vintage is the export. Measured on the
  first captures (2026-11-13): the feed normally runs about 22 minutes behind (D−1's last reading arrives near
  00:22 EST), stalls in outages, and backfills an outage with one repeated value. Input rules, declared before any
  outcome: a run of four or more identical consecutive readings is a fill and is blank; an hour short of four
  readings is missing; an issue forecasts the hours whose inputs exist and leaves the others blank (counted, never
  imputed); a day with no hour forecast is missed. Added 2026-12-22, after the first outcomes: a reading stamped off
  the quarter hour is left out of an hour that has its four quarter-hour readings; any other hour is read as before. The NBM's newest run was in the archive within two hours of its
  run time (2026-11-13), as v2's availability rule assumes.
- **The daily issue:** v2's origin, D 00:00 EST (`features.day_origin`), from demand through D−1's last hour and the
  newest NBM run available by then. The issue runs a few minutes after midnight, once D−1's last hour is in the feed,
  and is logged before D's first hour ends (`live/issue.py`, `append_log`).
- **Consequence for the page:** v2's forecast is not issued at noon the day before (v3's horizon was). The prototype's
  "émise la veille à 12 h", its Flex D card (peak notices go out the afternoon before) and its peak-forecast vintages
  row are corrected in the page build.
- **Proof of order:** see Conditions: the log line and its pushed hash, both before the end of D's first hour. The
  runner records a missed or late day as a "missed" line in the log, with its reason; nothing replaces it.

## The winter's verdict, declared before any outcome
- Period: issues for the days 2026-12-01 to 2027-03-31 (local standard time). Both forecasts come from the same issue,
  so every scored hour is paired.
- Target: the hourly mean of Hydro-Québec's 15-minute feed as captured (the live vintage); the whole comparison is
  scored again on the yearly export once Hydro-Québec publishes 2026–2027, and that export is the vintage of record: the first yearly export covering
  each day, fetched once, its sha256 recorded.
- Scored hours: hours whose issue met the deadline, with both forecasts finite and a measured value. Missed issues,
  missing hours and their count are reported, never imputed.
- Range: the interval score at α = 0.10 (MW), paired experimental − official, with a 95 % week-block bootstrap CI;
  coverage above and below reported beside it.
- Point: MAPE, paired, same CI.
- Verdict for each: "experimental better" or "official better" when the CI excludes 0, else "not separated". The cold
  slice (hours with forecast < −11 °C) is reported and decides nothing.
- Limit: the evidence for the experimental rule comes from monthly refits (2024–2025 folds); live, both forecasts come
  from one frozen model ageing through the winter. Both hang from the same base model, so the comparison stays fair,
  but its size may differ from the folds'.

## Before the tag
- Rehearse issue → log → score on a seen day of 2025 (`uv run python -m live.issue --rehearse <day>`).
- A fresh-context review of this section and the freeze code.
- New code lives in its own package and calls `valiwatt.forecast`; v2's modules, `config.FREEZES`, `THROUGH_YEARS` and
  their tests stay unchanged (the v3 report stamp hashes tests).

## Out of scope
The intraday "adjusted" line in prototype A3 was a mock and does not ship. The updates below replace it, under their
own ruling, rules and tag.

## The live page's other sources
Besides the yearly history (`docs/data-licences.md`), the page reads two more Hydro-Québec datasets, each CC BY-NC 4.0
by the portal's own metadata (checked 2026-11-16): `demande-electricite-quebec`, the 15-minute feed, and
`evenements-pointe`, the winter peak events. The same terms apply: private until the owner's CC BY-NC ruling.

## Line 3, the updates: the owner's ruling, 2026-11-16
His card: "Build both", an hourly re-forecast that carries forward the latest error, and sampled paths for the daily
peak. Both are frozen and tagged before 2026-12-01 and scored this winter against the midnight official. `live-frozen`
and its verdict are unchanged: the updates are a third line beside them, with their own tag `live-updates-frozen`.

Why: within a day, the official forecast's errors persist. A first look at v2's 2025 test hours (seen data, three
values of ρ tried on it, so no claim) put the remaining hours' MAPE at 2.99 % for the midnight issue and 1.98 % when
re-issued at noon.

### The re-forecast, pre-declared
- Base: the official midnight forecast F (`live-frozen`, unchanged). Hour k of day D is complete when its four
  readings exist (the input rules above). At each complete hour k (1 to 23), at k + 25 min, the update issues every
  later hour h > k of D:
  `U(k, h) = F(h) × (1 + ē(k) × ρ^(h − k))`, where ē(k) is the mean relative error (A − F)/F of the last m complete
  hours up to k. (Settled at the review of 2026-11-16, before the tag: the decay runs from j, the hour the newest
  error used comes from, `ρ^(h − j)`. j = k on every design day; j < k only when hour k is complete but has no
  forecast.) The hours used are all at or before k and all of D (the update never reaches back past D's origin).
  With no complete hour of D yet, U = F.
- Design set: v2's walk-forward on 2020–2024 (monthly refits, 7-day embargo, the production model;
  `live/updates_folds.py`, which writes `data/analysis/live-updates/out/oos.parquet`; the record holds its sha256). Grid: ρ ∈ {0.80, 0.85, 0.90, 0.93, 0.95, 0.97, 0.99, 1.00}, m ∈ {1, 2, 3}.
  Criterion: the mean absolute percentage error over every pair (k, h > k) of every complete day, pooled. Ties go to
  the smaller m, then the smaller ρ.
- Range: for each lead ℓ = h − k (1 to 23), the α/2 and 1 − α/2 quantiles (α = 0.10) of the updated relative
  error (A − U)/U on the design set; U × (1 + q_lo), U × (1 + q_hi). If a lead has n < 2,000, it merges into the
  next shorter lead (lead 23 has at most one pair per day).
- Check on 2025 (seen data, deciding nothing but a stop), on the 2025 walk-forward folds of the same procedure:
  if the chosen rule does not lower the noon re-issue's MAPE
  on hours 13–24 against F, the build stops and the finding is reported before any tag.

### The peak paths, pre-declared
- At midnight and at each update, 1,000 paths of D's remaining hours: U(k, h) × (1 + r(h)), where r is the vector of
  updated relative errors for hours h > k of one design day, drawn with replacement. That day comes from 2020–2024,
  within ±30 days of D's calendar date, and has the same k. A whole day is drawn at once, so the hour-to-hour
  persistence is kept. The path's peak is the max of the measured hours ≤ k and the path hours > k.
- Published: the peak's P10, P50 and P90, and the peak hour most frequent across the paths. A measured hour with no
  complete reading does not enter the peak: a display limit, declared. The paths are a display. Their scores are
  reported and decide nothing: 80 % peak-interval coverage (P10–P90) and the pinball loss of P50, for the midnight
  issue and the noon update.

### The verdict, declared before any outcome
- Period, target, scored hours and CI: as the winter's verdict above (2026-12-01 to 2027-03-31, the live vintage,
  then the export of record, week-block bootstrap).
- Primary: the noon update (k = 12, the hour ending 12:00 EST) against F on hours 13–24, MAPE paired by hour.
  "Update better" or "midnight better" when the 95 % CI excludes 0, else "not separated". If the noon update is
  missing (hour 12 incomplete), the latest earlier update stands in, and the count is reported.
- Reported, deciding nothing:
  - the 06:00 update on hours 7–24;
  - the range's coverage and interval score by lead;
  - the peak paths' scores.
- Limit: as the winter's verdict. The design comes from monthly refits; live, one frozen model ages through the winter.

### Proof and timing
- Every update is appended to its own log with its own record and hash, and its hash is pushed to `live-hashes`. The
  push's completion is recorded in `data/live/updates-pushes.jsonl` (day, k, sha256, pushed_at), and a failed push is
  retried while the deadline holds. The push time proves the update existed before hour k + 1 ended and before hours
  k + 2 onward began. It is issued 25 to 55 minutes into hour k + 1, using no reading of hour k + 1.
- Deadline: update k counts only if it is logged AND its hash push completes before hour k + 1 ends (the midnight
  rule's mirror). A late update, or one whose push does not complete in time, is missed and counted, and the latest
  earlier update stands for its hours.
- An update logged in time stands, including as the noon stand-in, even if its hour k is later blanked as a fill or
  revised by later feed data. Whether hour k counts as complete can depend on readings stamped after k (a fill run
  can cross the hour's end): this decides only whether update k is issued, never its values.
- Updates go to their own append-only log, `data/live/updates.jsonl`, in their own module and cron step: a failure in
  the updates can neither block nor change the midnight issue or its log.
- Only hours h > k are ever scored for an update k.

### Data exposure and the tag
- 2026 data has been on the private page since 2026-11-11, so the condition "no 2026 data before the freeze" cannot
  hold for line 3 as it did for `live-frozen`. What holds: the design code reads only the 2020–2025 folds; no 2026 value
  enters a choice; no live error (A − F)/F exists before the first live issue, on 2026-11-18. Aim: the tag before
  that issue. If the tag slips past it, this section records the date, and nothing measured on live hours touches the rule.
- "Before the tag" above applies to this tag too: a rehearsal on a seen day of 2025 and a fresh-context review.
- Reported beside the pooled choice, deciding nothing: the (ρ, m) each design year alone would choose. The 2020 folds
  train on one year, so their errors may persist more than the live model's.

## Build order
1. Walk-forward folds 2024–2025 and the 2026 freeze (official and experimental), tag `live-frozen` (named `rules-frozen-live` until the owner's ruling of 2026-11-15, same commit: that name matched v2/v3's `rules-frozen*` freeze guard).
2. The demand feed (every 15 min) and the daily issue just after midnight, written as static JSON plus the
   append-only log and its hash commitments.
3. The page from prototypes A3/A4, reading the JSON; FR by default, EN switch.
4. The Wallpaper Engine skin on the same files: `live/wallpaper/` fetches the served page, its code and its data and
   runs them in wall mode (no frame: Wallpaper Engine's browser crashes on a cross-origin frame, measured 2026-11-15)
   (`index.html?wall&lang=&mode=&bottom=`: no controls, scaled to the screen, filled down to the taskbar). It bundles no
   data and no copy of the page. The server address is a Wallpaper Engine property, never a tracked value. When the
   server cannot be reached, it says so over the page.

## Next winter's candidate: the peak-event notice (owner's ruling 2026-11-17: capture the timing first)
- Finding, on seen data (v2's 2025 test hours, so a hypothesis only): on hours inside a Hydro-Québec peak event
  (`evenements-pointe`, 99 distinct windows from 2024-12 to 2025-12), the official error (A − F)/F averaged +4.91 %,
  against +2.31 % on non-event winter hours at the same local hour with a forecast temperature within 3 °C. That is a
  difference of +2.59 points, 95 % day-block CI [+1.84, +3.90] over 39 event days; the range held 61.6 % of event
  hours. Events are called on the days Hydro-Québec expects the most demand, and the model under-forecasts them even
  at equal temperature.
- Before it can be an input: when an event reaches the public feed is unknown (Flex D residential notice by 15:00 the
  day before; the other offers are unverified). Only an event published before D's origin is usable for D.
- What runs this winter: `scripts/live-events-capture.sh` snapshots the feed hourly into `data/live/events/` (cron
  :11). Each event's first-seen time is read from the snapshots after the winter. No forecast reads them. A line built
  on this is designed and frozen for the winter of 2027–28, with its own ruling.

