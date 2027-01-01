# Review: what a rebounding percentage tells you

| Round | What was attacked | Evidence | Outcome |
|---|---|---|---|
| Plan, 1 | Called new though study 04 nearly answers it. No control for weak teams bouncing back. The gap between the ends was never tested | Study 04's slopes, and climbers' net rating the season before | FAIL. Relabelled a retelling, control added, gap made the main comparison |
| Plan, 2 | The new control took off too much, because climbers were weak partly from bad rebounding | The skeptic's own sums on non-climbers | FAIL. Control changed to the rest of the game |
| Plan, 3 | The fixes. Three small ones | The plan and the code on shuffled results | PASS. Small ones fixed, then locked by Claude for the owner |
| Result, 1 | Said "no change" on defense where the verdict is "can't tell", and left out that study 04 leans the other way. One planned number of the worked game was missing. Checks shown only for the gap. An adjusted number given without saying so | The saved results, study 04's `puzzle.json`, and a rerun of the code that gave the same numbers | FAIL. No number was wrong. All six points fixed in `results.md` and the paper. See rounds 2 and 3 |
| Result, 2 | Numbers added from study 04 had no intervals, and the paper cited a source that doesn't hold them. One abstract sentence still claimed both ends | The fixes | FAIL. All fixed |
| Result, 3 | This table was out of date | The fixes, against the saved numbers | PASS |

## Second build
A separate agent built nine numbers from the locked plan and study 04's season totals. It did not go back to the raw play-by-play, so an error in those totals would be in both builds. The plan it read says roughly what to expect, so it was not fully blind.

It also ran the check without 2012-13 and 2015-16 and got a gap of 1.87 (0.31 to 3.87), against 1.69 (0.18 to 3.83) here. The reason: it used the league's pooled percentage and this build the plain average of 30 teams, and the 36th and 37th largest DREB% rises are nearly tied (2.10 and 2.08) with very different rests (-3.9 and +1.2). The verdict is the same.

```
match     gap value: first 2.4, second 2.4075370877202755, allowed 0.05
match     gap low: first 0.78, second 0.9141441246725007, allowed 0.35
match     gap high: first 4.02, second 3.934231104587954, allowed 0.35
match     rest_oreb value: first -2.06, second -2.0668777383759744, allowed 0.05
match     rest_oreb low: first -3.33, second -3.2568568167000187, allowed 0.3
match     rest_oreb high: first -0.72, second -0.6762000179841019, allowed 0.3
match     rest_dreb value: first 0.34, second 0.34065934934430125, allowed 0.05
match     rest_dreb low: first -0.69, second -0.7005453240986578, allowed 0.3
match     rest_dreb high: first 1.42, second 1.416035547473196, allowed 0.3
match     rise_O value: first 4.2, second 4.196773574899296, allowed 0.05
match     rise_O low: first 3.8, second 3.800886447825489, allowed 0.3
match     rise_O high: first 4.58, second 4.596832648592753, allowed 0.3
match     net_O value: first 0.56, second 0.5548010974869415, allowed 0.05
match     net_O low: first -0.89, second -0.9474562325383432, allowed 0.3
match     net_O high: first 1.97, second 1.9769281955308047, allowed 0.3
match     second_O value: first 2.16, second 2.1616948103092137, allowed 0.05
match     second_O low: first 1.88, second 1.9121087360256177, allowed 0.3
match     second_O high: first 2.46, second 2.476800816344133, allowed 0.3
match     rise_D value: first 3.2, second 3.2015168874827444, allowed 0.05
match     rise_D low: first 2.89, second 2.871068615493027, allowed 0.3
match     rise_D high: first 3.5, second 3.4912564476217027, allowed 0.3
match     net_D value: first 2.25, second 2.2532280206646704, allowed 0.05
match     net_D low: first 1.02, second 1.0064140539237676, allowed 0.3
match     net_D high: first 3.26, second 3.296265006378142, allowed 0.3
match     second_D value: first 1.47, second 1.4667882476720384, allowed 0.05
match     second_D low: first 1.23, second 1.2312755265722917, allowed 0.3
match     second_D high: first 1.66, second 1.6728326772032989, allowed 0.3
The two builds match.
```

## Final review, 2027-01-01
Two separate AI reviewers, neither of which built the study.
- **Numbers, maths and code: PASS,** with three moderate points and six small ones. It rebuilt the Houston pair from the raw substitutions and the planned comparison with its own code, and both held. Fixed: how the Houston intervals were made, the wrong lead for 2024-25 (7.1 on those misses, not 7.3), the rate with Adams alone in both seasons, the three areas of the court, and the missing entries in `numbers.json`.
- **Writing and figures: not ready at first, nothing serious.** Fixed: the Houston passage has its own section and leads with its point, Milwaukee gets a sentence, the Conclusion's sums add up, the abstract is 249 words, and the legend of Figure 6 moved.
- **The address:** the reviewer could not open the GitHub address in the paper without logging in. The paper now points to the public repository, `nba-studies`.

## Second look, 2027-01-01
The same two reviewers checked the fixes, and the background papers for the first time.
- **Paper 05: numbers PASS, writing ready after four small edits.** Every earlier point was fixed. One new moderate point: the paper left out that the three later seasons look different (0.93 per point of OREB% inside one franchise, 0.40 to 1.46). That is now in Section 4.1, and the Conclusion gives its dates. The smaller points are fixed too.
- **Background A: PASS,** with two moderate points, both fixed: what happens in the last 24 seconds, and the exceptions to "mostly no".
- **Background 0: numbers PASS, writing not ready at first.** Fixed: a row for 2026-27 that the text said was not used, and a check of shot distances that sounded more independent than it is.
- The reviewers have not seen these last fixes to Paper 05 and Background A.

## The owner's decisions
**2026-12-31: Stops 0, A and B approved.** Claude made these decisions while he was away, at his request. He approved them in chat afterwards, from a summary of each one. The plan was locked and the results were known by then. His reading was added on 2026-12-31. On 2027-01-01 he said he had read the plans and both papers in full. Still his: say when a version is frozen.
