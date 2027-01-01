# NBA studies

Finished studies of how basketball works, by Lucas Dee. Each one starts with a question, sets its rules in a written plan, and ends in a paper. "We can't tell" counts as an answer here.

| | Question | Short answer | Paper |
|---|---|---|---|
| 01 | [Does a 20-point lead really play like 15?](01-lead-collapse/) | **Yes, at halftime.** Between even teams it ends as a 15.2-point win on average (95% interval 14.6 to 15.8). | [PDF](01-lead-collapse/paper.pdf) |
| 02 | [How good can pre-game forecasts get?](02-forecast-ceiling/) | **Most of each miss is luck.** The clearest room left is knowing who plays. How much room there is in all is uncertain. | [PDF](02-forecast-ceiling/paper.pdf) |
| 03 | [How often do massive underdogs win, and which kind?](03-big-upsets/) | **About 1 game in 9.** Underdogs of 12 or more won 10.7% of games (95% interval 9.1% to 12.4%). Why a team was such an underdog made no detectable difference. | [PDF](03-big-upsets/paper.pdf) |

![Halftime leads shrink by about a quarter](01-lead-collapse/chart.png)

## How each study works

1. **The plan comes first.** The question, the main comparison and the rules for judging it are written down before the results they cover. The plans here are exact copies.
2. **Results are reported either way.** Several of the hypotheses were not supported, and the papers say so.
3. **Every main estimate has a range,** and the text says when that range includes zero.
4. **Anything added after seeing results is labelled** as unplanned or exploratory.
5. **Changes of mind are listed** in each paper as departures from the plan.

Studies 01 and 03 also have a second build: the main numbers rebuilt by an AI agent from the plan, with separate code. They matched, within limits set beforehand.

## Who did what

The questions, predictions and decisions are mine. I worked with Claude, an AI model made by Anthropic, which wrote the analysis code and the draft text under my direction. Each paper says this too.

An AI reviewer also tried to find fault with each study, and it failed drafts of all three. The problems it found were then fixed. No main number changed, but some conclusions were worded more carefully. It hasn't seen the final fixes, so none of the three finished papers has a passing review.

## What's in each folder

| File | What it is |
|---|---|
| `README.md` | The study on one page |
| `paper.pdf` | The full paper, with methods and limits |
| `plan.md` (or `plan-h1.md` and so on) | The plan |
| `code/` | The scripts behind the numbers |
| `second-build/` | The independent rebuild (01 and 03) |

No data is included. It comes from ESPN files published by [sportsdataverse](https://github.com/sportsdataverse), and each study's `code/README.md` says how to get it. Drafts and working notes live in a separate repo that isn't public. When a paper or a code note mentions "the project repository", or a file that isn't here, it means that one.
