# How good can pre-game forecasts get?

**[Read the paper (PDF)](paper.pdf)** · version 2.0, December 2026

Even a perfect forecaster would miss NBA games, because games are partly luck. This study asks how much of the miss is luck, and where a forecast can still improve.

![What each source of information adds](chart.png)

## What I found

- **Most of each miss is luck.** The model misses the final margin by 10.72 points on average. Luck alone would give about 10.3.
- **The clearest room left is knowing who plays.** It improved the forecast more than 42 other box-score and play-by-play inputs together. It was not clearly better than ratings built with hindsight.
- **How close the model is to the limit is uncertain.** On log loss, a score for win chances where lower is better, the model gets 0.583 when told who plays. The best possible is somewhere from 0.54 to 0.58.
- **The Vegas closing line is still better,** at 0.578. Adding the model to it gained little, and the range for that gain includes zero.

Tested on 3,660 games, 2023-24 to 2025-26.

## Keep in mind

- "Luck" means whatever the model can't explain, including injuries nobody reported.
- The lineups come from box scores, so they include late scratches that a real forecast could miss.
- These three seasons had been looked at in earlier work, so this was not a fresh test.
- The study was run three times, and only the third run's code was kept.

## Files

- [Plan](plan.md) and the [detailed rules](PREREGISTRATION.md)
- [Code](code/) and [how it was run](code/README.md). **It can't be rerun from this folder alone:** it also needs the forecasting model, which is in a repo that isn't public.
