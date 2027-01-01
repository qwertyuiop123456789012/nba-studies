# Plan: how often do massive underdogs win, and which kind?

Written 2026-12-28, before any results. Version 4. Version 3 passed the skeptic's third and last round, and this one fixes the five small problems it found. The skeptic has not seen these fixes. Approved by the owner on 2026-12-28, and locked the same day.

**What had already been looked at:** no upset count, win rate or result against the spread has been calculated for this study. These were seen:
- The idea came from one game, Thunder 119, Rockets 102 on 2026-12-27, which was studied in detail. Any later test on 2026-27 must leave it out.
- Study 01 used the spreads and results of 2012-13 to 2025-26. It printed that final margin follows the spread with a slope of 0.985 over all games.
- Study 02 and the forecasting model used 2023-24 to 2025-26. Study 02's code (`s7_vegas_curve.py`) also compared results with the betting line for two groups close to question 2: teams out of the playoff race late in the season, and teams getting a star back. It covered spreads of every size, not massive underdogs on their own.
- 2026-27 files have been opened for other work: by study 01's coverage scripts, by a side check in study 02, and for the breakdown of the Thunder game, which used both teams' games and three-point totals for players across the league. None of that counted upsets.
- The rules below were tried on made-up games only (`code/plan_sims.py`).
- For this plan, column names of the box-score and closing-line files, and how often each reason for not playing appears in 2012-13 to 2025-26. No scores were read.

## Questions
1. Do massive underdogs win as often as the betting line says they should?
2. Does it matter why a team is a massive underdog? A good team missing players and a bad team at full strength can get the same spread.

Why they win (shooting, turnovers, rebounds) is part two. It gets its own plan, because it needs a tested measure of shooting luck first.

## What is already known
Read as abstracts or summaries, not in full, unless noted. For Compton and Sigler, the results and tables were read.
- **Big underdogs used to beat the spread a little.** Paul and Weinbach (2005), 1995-96 to 2001-02, found that betting big underdogs beat a fair bet ([abstract](https://econpapers.repec.org/RePEc:sae:jospec:v:6:y:2005:i:4:p:390-400)). Kochman and Goodwin (2012) report 53.4% for underdogs of 10 or more over five seasons ending in 2007 ([abstract](https://econpapers.repec.org/article/nyenyervw/v_3a43_3ay_3a2012_3ai_3a1_3ap_3a70-74.htm)).
- **It may never have been solid.** Compton and Sigler, 2000-01 to 2007-08, found 52.1% for underdogs of 10 or more, which was not significant in any period. Only home underdogs stood out. That was a small group, and the edge was gone in the later half ([article](https://thesportjournal.org/article/nba-gambling-inefficiencies-a-second-look/)).
- **Missing players:** Dare, Dennis and Paul (2015) found that opening lines are wrong when players are out, but closing lines are not wrong enough to profit from ([abstract](https://econpapers.repec.org/RePEc:eee:finlet:v:13:y:2015:i:c:p:130-136)). That leans against U2.
- **What this study adds:** newer seasons, winning outright and not only beating the spread, and short-handed against full-strength underdogs.

## The owner's prediction
Given 2026-12-28, 01:18 ET, before any result and before the research above was read. His words, typos fixed:
- **Q1:** "if they're getting 12 or more points they're gonna win, I don't know, 80% of the time". He confirmed at 01:27 that he means the underdog wins about 20%.
- **Q2:** "a good team missing certain players could be disorganized, but if they have good depth they could still beat a bad team, because the bad team is just so uncoordinated itself". Read as: at the same spread, the short-handed good team does better, above all with depth. He confirmed this reading on 2026-12-28.
- **Part two:** "hot shooting for sure has a lot to do with it", and hustle: rebounds and turnovers, such as a favourite that usually controls its defensive glass giving up offensive rebounds.
- **Cut-off:** 12 is enough, "4-5 possessions worth feels meaningful enough".

## Hypotheses
- **U1:** underdogs of 12 points or more win at a different rate from the one that smaller spreads predict.
- **U2:** among those underdogs, at the same spread, the better teams that are short-handed do better against the spread than the worse teams that are whole.

## The one main comparison
U1: actual wins minus expected wins, as a share of games, for spreads of +12 or more.

U2 is the second planned test. Everything else is secondary.

## Method

### Q1
A spread is a number of points, not a win chance, so a curve has to turn one into the other. A wrong curve would look like a finding. So two curves are used, and both must agree:
- **Logistic:** `chance the favourite wins = 1 / (1 + exp(-k * s))`
- **Bell curve:** `chance the favourite wins = Phi(s / w)`

`s` is the size of the spread. `k` and `w` are fitted to wins, not margins, on games from the **last five earlier seasons** (or all of them, when there are fewer), using **only spreads below 12**. If massive underdogs were in the fit, the curve would bend towards them and hide part of the gap. 2012-13 to 2014-15 are used only for fitting. Test seasons are 2015-16 to 2025-26.

So U1 asks whether massive underdogs differ from what smaller spreads predict.

### Q2
One row per massive-underdog game, 2013-14 to 2025-26, from the underdog's side. 2012-13 is used only to work out how much missing players cost.

- **Surprise** = final margin minus the margin the spread expected.
- **Usual rotation:** every player who has played at least 5 games for the team this season, averages at least 10 minutes in the games he played, has played in at least one of the team's last 20 games, and has not since played for another team. Earlier games only. Both teams need at least 10 earlier games. The 20-game limit is there because a player who was released, or has been out for months, would otherwise count as missing all season.
- **Missing** = a rotation player who was not available tonight: not listed in the box score, or listed as not playing for any reason except "Coach's decision". A healthy player left on the bench is **not** missing.
- **Missing share** = average minutes of the missing players, divided by the average minutes of the whole rotation.
- **Full-strength rating** = how good the team is with nobody missing, from its earlier games this season. It is the average margin, corrected for opponents, home court and who was missing:
  - `margin = own rating - opponent's rating + home court - L * (own missing share - opponent's missing share)`
  - `L`, the cost of missing players, is fitted on all earlier seasons.
  - Each rating is pulled towards average as if the team had also played 5 average games.
  - In a team's first 10 games, the missing share counts as zero.

**The two groups.** Take all massive-underdog games in these seasons, and find the middle value of missing share and of full-strength rating. Both middles are worked out before any result is joined. They use all the seasons together, so an early game is sorted partly by later ones. No results are involved, and this is not a forecast.
- **Better and short-handed:** above the middle on both.
- **Worse and whole:** at or below the middle on both.

"Better" means better than the usual massive underdog, not a good team. "Whole" means missing no more than the usual one, not missing nobody. The write-up gives each group's average rating, how many were above the league average, and its average missing share. If the middle missing share is above 15%, the "whole" teams may not be whole, so stop and ask the owner before joining results.

**The test,** on those two groups:

`surprise = season constant + g * (1 if better and short-handed) + c * spread + h * home + f * favourite's missing share`

- `g` is the answer: how many points better the short-handed group does against its line.
- `home` is 0 for both teams in neutral-floor games, including the 2020 restart.

**THIS IS NOT A FORECAST. The missing share knows who was available tonight.** It explains results, and it could not be used as it stands before a game.

Missing share alone does not say whether a team is good, because the spread also depends on the opponent. That is why the rating is needed, and why the old single measure is now only a secondary check.

## Decision rules
- **U1 holds** if the 95% interval for actual minus expected win rate excludes zero, on the same side, under **both** curves. If only one does, the answer is "depends on the curve". If neither does, "no detectable difference", with the smallest gap the test could find with 80% power.
- **U2 holds** if the 95% interval for `g` is wholly above zero. If it is wholly below zero, the short-handed group does worse. Otherwise "no detectable difference", with the smallest effect it could find.
- **What a U2 result may be said to mean:** the groups differ in two ways at once, team quality and missing players. So the write-up says that the two groups differ, not which of the two is behind it. All four groups (secondary check 7) are shown next to the headline.
- **The owner's 20%** is "not ruled out" if the 95% interval for the underdogs' actual win rate contains 20%, and "ruled out" if it does not. This uses the same test seasons as U1, 2015-16 to 2025-26. The rate over all 14 seasons is shown beside it.
- **When a repeat disagrees:** this applies only if U1 holds, or if U2's interval is wholly above or wholly below zero. If a repeat with a different curve window, or on stamped lines only, then gives the opposite sign, the headline says so and that result is called "not settled". For U1, each curve is compared with its own repeat, and one flip is enough. A result of "no detectable difference" keeps that name, because a sign close to zero can flip by chance.
- **Shown beside U1:** how often underdogs of 12 or more beat the spread (secondary check 2). U1 alone can't say whether the betting line is wrong or the link between spread and winning bends at big spreads.

**Intervals,** 2,000 draws each:
1. *Games:* redraw games within every season, fitting seasons included. For U1, refit each test season's curve on the redrawn games. Then compute the result.
2. *Seasons:* redraw whole test seasons as blocks, with the games in them left as they are. For U1, each season's curve is still refitted on redrawn games. Redrawing the test games as well would count their luck twice.

The wider interval decides. Seasons are few, so the second kind is rough, and the write-up says so.

## How small an effect would matter
Set before counting:
- Q1: 4 percentage points, which is one extra upset in every 25 games. The owner confirmed it on 2026-12-28.
- Q2: 3 points of margin between the two groups, about one possession. The owner confirmed it on 2026-12-28. It replaces "1 point per 10 percentage points of minutes missing", because the test changed.

**What the tests can probably find.** Made-up games, 300 studies per row for Q1 and 400 for Q2, from `code/plan_sims.py`. They assume about 1,200 massive-underdog games, which is a guess. They are simpler than the real test in two ways: 200 redraws in place of 2,000, and **the full-strength rating is not built**. Instead, each team's true rating gets a random error of 1.8 points. Real ratings may be rougher, so some rows show 2.5 and 3.0 as well.

| Planted in Q1 | U1 holds |
|---|---|
| No gap, even with a slow drift over the years | 1% to 4% of the time |
| 4 points more upsets | 68% if the bell curve is true, 92% if the logistic one is |
| 4 points fewer upsets | 97% if the bell curve is true, 88% if the logistic one is |
| 5 points more upsets | 92% (bell curve true) |

| Planted in Q2 | Gap between the groups | U2 holds |
|---|---|---|
| Nothing | 0 | 2% |
| Every short-handed team beats its line, better or worse | 3.0 points | 73% (76% with a rating error of 2.5) |
| Only *better* short-handed teams beat their line, the owner's idea | 3.1 points | 69% |
| The same, but a smaller effect | 2.5 points | 55% |
| Better teams beat their line by 3 points, and missing players make no difference | 1.9 points | 39% |
| Only *worse* short-handed teams beat their line | 0.6 to 1.1 points | 6%, 13% and 15%, with rating errors of 1.8, 2.5 and 3.0 |

The last two rows are why a "yes" on U2 is described so carefully above. On these guesses, both tests probably fall short of the 80% below, so the study would probably pause after the count for the owner to decide.

**The stopping rule.** If the counts show that Q1 can't find a 4-point gap, or Q2 a 3-point one, with 80% power, stop and ask the owner before joining results. Power is the chance of finding a real effect.
- **Q1:** work out four figures, 4 points more and 4 points fewer under each curve. **The lowest one decides.**
- **Q2:** work out two figures for a 3-point gap, one with every short-handed team beating its line and one with only the better ones. **The lower one decides.**
- Power is worked out with `code/plan_sims.py`, using the real counts by season and spread, the real sizes of the two Q2 groups, both curves and the wider interval. A textbook formula would be too hopeful.
- The usual size of a miss against the line, needed for Q2, is measured on games with spreads below 12.

The edge in the older studies was a few percent on beating the spread. An edge that small would probably be too small to see in outright wins here. This study can catch a gap of about 5 points or more, and can't settle a tiny one.

## Definitions
- **Massive underdog:** a team getting 12 points or more. The owner's choice, made before any count.
- **Spread:** `home_team_spread` in the ESPN play-by-play files, the main spread of study 01. In that code a **positive number means the home team is favoured**, the opposite of how "+12" is spoken. The first check is that favourites win more than half of their games in the made-up data and in the fitting seasons.

## Data and exclusions
- Regular seasons 2012-13 to 2025-26. Play-by-play, schedules and spreads from sportsdataverse as in study 01, with the same exclusions, reported with counts.
- Player box scores from sportsdataverse. The reason for not playing is filled in for all 14 seasons. "Coach's decision" is the most common one in each.
- Stamped closing lines from 2020 on: `closing_lines_odds_api.parquet` in sportsdataverse/hoopR-nba-data. Lines stamped after tip-off are dropped. This file has spreads and totals but **no moneylines**, so a moneyline check is not possible.
- A missing or placeholder spread is dropped, not filled in. Any single spread value that is suspiciously common is reported.
- Play-in games and the NBA Cup final are left out. Playoffs are shown apart and are descriptive.
- **2026-27 is not opened for this study.** What other work opened is listed at the top.

## Before any result
1. **Count first.** Count massive-underdog games by season and by size of spread, and the games in each of the four Q2 groups, without joining results. Report the middle missing share and each group's average. Work out the smallest effects each test can find, and apply the stopping rule above. Make a table by season of the reasons for not playing, and of how many rotation players are not listed at all. If "Coach's decision" is clearly used differently in some seasons, stop and ask the owner.
2. **Check known upsets are in the data.** Four were reported by Action Network: Portland over Minnesota, 2023-04-02 (+19.5); San Antonio over Sacramento, 2023-04-02 (+16); Detroit over Milwaukee, 2022-01-03 (+17); Brooklyn over Milwaukee, 2020 (+18.5). They come from project notes that give no links. They test the data, not a hypothesis. A gap of more than 2 points gets explained.
3. **Made-up games.** The code must find nothing when there is nothing, and find planted effects in Q1 and Q2. Three traps are planted too: a true curve that is a bell curve while the logistic one is fitted, and the other way round; healthy bench players who only get in when the game is a rout; and only the worse short-handed teams beating their line. For Q2, the made-up games go through the real code for the usual rotation, `L` and the full-strength rating. Report how far those ratings are from the true ones, and how often U2 falsely holds in the last trap. Put both numbers in the write-up.

## Known traps
| Trap | Which way it pushes | What we do |
|---|---|---|
| The curve is wrong at big spreads | Either way for U1 | Both curves must agree |
| The link between spread and winning drifts over the years | Either way for U1 | Curves use the last five seasons. Repeat with the last three, and with all earlier seasons |
| Bad teams that sit players late look "short-handed" | Fakes U2 if missing share is used alone | The two groups also use the full-strength rating |
| Healthy bench players who only play in routs | Fakes U2 | "Coach's decision" is not missing. Planted in the made-up games |
| The main spread's time of recording is unknown for older seasons. Taken before the injury news, it is too kind to a team that then lost players | Against U2 | Repeat on lines stamped before tip-off |
| Spreads updated after tip-off already know part of the game | False "less often" for U1. Hides U2 | Same check |
| Garbage time squeezes the margin of blowouts | Raises the surprise of all underdogs. Affects U2 only if it differs between the two groups | Repeat Q2 with the margin at the end of Q3 against three quarters of the spread |
| Favourites who rest players | Helps underdogs | The favourite's missing share is in the model |
| Teams with nothing to play for sit good players late in the season | Against U2 | Repeat without April games |
| A player out for months: the line and his team adjusted long ago | Blurs U2 | Repeat counting only players who played in one of the team's last 5 games |

**Limit of the stamped-line check.** Study 01's rerun found the stamped line equal to the main spread in 5,332 of 7,230 games, and it starts in 2020. Report how many lines differ here, and don't call it independent.

## Secondary checks, all fixed now and all descriptive
1. Spreads of 10 to 11.5, 12 to 14.5, and 15 or more, for Q1 and Q2. The curves are fitted on spreads that include 10 to 11.5, so for Q1 that band only shows how well they fit.
2. How often underdogs of 10 or more, and 12 or more, beat the spread, ties left out, to compare with the older studies. All 14 seasons, and home underdogs apart.
3. Q1 and Q2 on stamped closing lines only.
4. The repeats in the trap table.
5. Home and away underdogs apart, for Q1 and Q2.
6. **Depth, the owner's idea.** Among underdogs missing at least 20% of their usual minutes, does the surprise rise with the quality of who is left? Quality is the minutes-weighted average Game Score per minute of the available rotation players, from earlier games only.
7. All four groups side by side, adding better and whole, and worse and short-handed. Shown next to the U2 headline.
8. Missing share on its own, for all massive underdogs: points of surprise per 10 percentage points of minutes missing, at the same spread and full-strength rating. This was version 2's main test of Q2.

Anything not listed here is exploratory and will be labelled so.

## Already seen, and which way it leans
- The ceiling study found that favourites win more often than a bell curve fitted to margins implies, using 2020-21 to 2025-26. Some of those are test seasons here. That is why the curves in this plan are fitted to wins.
- Portland in 2023 was also missing several regulars, which leans towards U2.
- Two Action Network articles, from project notes with no links, disagree about how often teams getting 18 or more have won. Neither count is used.

## What this cannot show
- No cause. Teams are not short-handed at random.
- Nothing about truly good teams, unless enough of them turn out to be massive underdogs.
- Not a betting edge. Nothing here tests one after the bookmaker's cut.
