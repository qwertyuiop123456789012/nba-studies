# Review: before the shot falls

| Round | What was attacked | Evidence | Outcome |
|---|---|---|---|
| Plan, 1 | The balance check can't see players who go because the lane is open. The time window was written backwards | The plan's own text and code | FAIL. Added controls for speed and a clear way in, the tipping point, and softer verdict words |
| Plan, 2 | Wording of rules and of the slip | The plan | FAIL. Fixed |
| Plan, 3 | The fixes | The plan | PASS. Locked by Claude for the owner |
| Result, 1 | The fast break was called "mostly borrowed", which these numbers don't show. Side checks used 400 redraws, not 2,000, and players under 300 shots shared an average, neither listed. Some planned checks not reported. Advice written as orders | A full rerun of the planned analysis, identical to the saved numbers | FAIL. The main result held. All fixed in `results.md` and the paper, and the checks were rerun. |
| Result, 2 | The fixes | Every number in both tables, and three side checks rerun | PASS. A few cause words changed after it |
| Owner's two ideas, 1 | One rating let later games in. "Six other versions" was loose. Two numbers clear of zero and the unrated goers were left out. The camera row stopped while the ball was loose | Both scripts read and partly rerun | FAIL. All eight points fixed, the rating rerun |
| Owner's two ideas, 2 | The fixes | The rating redone by hand for 40 shots, both changed tests rerun | PASS. Two small wordings fixed after it |
| Timeout plan, 1 | It left out timeouts called after the next trip began, its verdict could have changed the abstract, and it offered weighting as a cure for selection | The plan and the counts | FAIL. Three serious and three small points, all fixed |
| Timeout plan, 2 | The fixes | The plan | PASS. Five small points fixed, then the owner approved it and it was locked |
| Final review, 2027-01-01 | The timeout result, the owner's marks, and every number, formula and script behind the paper | The timeout code against its plan, line by line; the marks recounted | PASS, with four moderate points and five small ones. Fixed: the paper reported three side checks of nine, "called" is now "charged to", the share of shots with nobody going now says how it depends on the rule, and the missing late-timeout numbers are in `results.md` |
| Writing and figures, 2027-01-01 | The text and every page of the PDF | The pages in color and gray | Not ready at first. One serious point: the Discussion said the benefit of a first or second crasher held in many versions, but only the average was tested that widely. Fixed, with the other wording and layout points |
| Second look, 2027-01-01 | The fixes, and Backgrounds B and 0 for the first time | Every changed number, and the sample table recounted from the saved shots | Paper 06 PASS, and its writing ready after four small edits. Background B FAIL at first: it used later games in one exploratory check without saying so. Fixed with the smaller points, and PASS on the recheck. Background 0 PASS |

## Second build
The allowed differences were written into `second-build.json` at 17:07 on 2026-12-31, before the second builder was started. Its answers came at 17:16.

A separate agent built nine numbers from the locked plan alone. It saw no code and no results, except the few counts and the balance check that the plan itself prints. It kept 36,434 shots against 37,398. It fixed one bug of its own after a first run (a filler score of 0-0 read as real), which it reports.

```
match     misses value: first 22901, second 22286, allowed 700
match     makes value: first 14497, second 14148, allowed 450
match     q value: first 0.6237, second 0.6235182325691887, allowed 0.005
match     mean_n value: first 1.074, second 1.0694680792666191, allowed 0.03
match     V value: first 0.0554, second 0.05617232676273151, allowed 0.012
match     V low: first 0.0291, second 0.030721980279375987, allowed 0.015
match     V high: first 0.0808, second 0.08293187523702752, allowed 0.015
match     miss_net value: first 0.094, second 0.09062149206920007, allowed 0.018
match     miss_net low: first 0.0574, second 0.05696109305233007, allowed 0.022
match     miss_net high: first 0.1311, second 0.12503150031636445, allowed 0.022
match     make_opp value: first 0.0085, second 0.0008813861221044437, allowed 0.015
match     make_opp low: first -0.023, second -0.03174098255258536, allowed 0.02
match     make_opp high: first 0.0415, second 0.03541754439773924, allowed 0.02
match     oreb value: first 8.48, second 8.518277823516454, allowed 0.7
match     oreb low: first 7.29, second 7.309485397795684, allowed 0.8
match     oreb high: first 9.55, second 9.586435606629138, allowed 0.8
match     balance value: first -0.0021, second 0.0008556834048633988, allowed 0.015
match     balance low: first -0.0153, second -0.012293244310696625, allowed 0.02
match     balance high: first 0.0108, second 0.013706048134828425, allowed 0.02
The two builds match.
```

## Second build of the timeout numbers, 2027-01-01
The allowed differences were written into `second-build-timeouts.json` before this builder was started, and after the first results were known. A separate agent built eleven numbers from `plan-timeouts.md`, without the first build's code or results. Limits: it was given the finished shot table, so a mistake in that table would be in both builds. The plan prints three of the eleven (the 810 and 425 counts and the price after all makes), so only eight were built without seeing an answer. Its first real run stopped with an error before any price was shown. It changed the solver's step size and not the model.

```
match     makes_early value: first 810, second 810, allowed 15
match     makes_late value: first 425, second 425, allowed 15
match     price_all value: first 0.8473104023733724, second 0.8473104023665965, allowed 0.05
match     price_all low: first -2.3019175881020337, second -2.3233090138561696, allowed 0.5
match     price_all high: first 4.150920025278031, second 4.160114385671781, allowed 0.5
match     price_no_early value: first 0.034719116059186296, second 0.03471911605103547, allowed 0.3
match     price_no_early low: first -3.3514149981825345, second -3.473828821665471, allowed 0.6
match     price_no_early high: first 3.5693430364125884, second 3.534391008750675, allowed 0.6
match     change value: first -0.8125912863141861, second -0.812591286315561, allowed 0.3
match     change low: first -1.606220017657967, second -1.6270031955221032, allowed 0.35
match     change high: first 0.04216131131972261, second 0.036222321548776616, allowed 0.35
match     weighted_change value: first -0.7247771636070128, second -0.7301992446738017, allowed 0.35
match     weighted_change low: first -1.5702423078349357, second -1.6032066111289796, allowed 0.45
match     weighted_change high: first 0.25642034357793286, second 0.2549715604831603, allowed 0.45
match     V_after value: first 5.8477391489856405, second 5.847567573556365, allowed 0.2
match     V_after low: first 3.12631952185316, second 3.1416126883733955, allowed 0.5
match     V_after high: first 8.479201280126677, second 8.549104077838258, allowed 0.5
match     quick_change value: first -0.22918361645645613, second -0.22918361645649019, allowed 0.1
match     quick_change low: first -0.5074168434416326, second -0.49935864151817455, allowed 0.15
match     quick_change high: first 0.011394030462582732, second 0.00892743811537701, allowed 0.15
match     misses_early value: first 106, second 106, allowed 10
match     goers_timeouts value: first -0.48799149415775783, second -0.48722015407653274, allowed 0.1
match     goers_timeouts low: first -1.191303372347387, second -1.212935179510719, allowed 0.2
match     goers_timeouts high: first 0.27187759971703923, second 0.29787133426557955, allowed 0.2
match     share_q4 value: first 10.654867256637168, second 10.654867256637168, allowed 0.3
match     share_q4 low: first 9.559764770962463, second 9.583491178039608, allowed 0.4
match     share_q4 high: first 11.73512026993602, second 11.732283839261026, allowed 0.4
The two builds match.
```

## The owner's decisions
**2026-12-31: Stop 0 (brief), Stop A (plan locked) and Stop B (go on to a draft) approved.** Claude made these decisions while he was away, at his request. He approved them in chat afterwards, from a summary of each one. The plan was locked and the results were known by then. He has also marked the 100 drawings (see `results.md`). His reading was added the same day. On 2027-01-01 he said he had read the plans and both papers in full. Still his: say when a version is frozen.
