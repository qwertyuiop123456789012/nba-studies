# Does a 20-point lead really play like 15?

**[Read the paper (PDF)](paper.pdf)** · version 1.2, December 2026

Celtics coach Joe Mazzulla said that being up 20 is "analytically" only a 15-point lead. At halftime, he's about right.

![Average final margin by halftime lead](chart.png)

## What I found

- **A 20-point halftime lead between even teams ends as a 15.2-point win on average** (95% interval 14.6 to 15.8). By the end of the third quarter, 20 plays like 17.1.
- **It is still a big lead.** Teams up 16 to 24 at the half won 92% of the time, across all matchups.
- **Luck alone doesn't explain it.** Pure luck would widen the range of results but leave the average at 20.
- **Two explanations were not supported.** Weak rebounding and turnovers, and high-scoring games, made no detectable difference. Both ranges include zero.

Based on 16,847 regular-season games, 2012-13 to 2025-26, controlling for the betting spread.

## Keep in mind

This describes averages and doesn't show cause. No rule was set in advance for what counts as "really" 15.

## Files

- Plans: [the main question](plan-h1.md), then [the two explanations and the luck test](plan-h2-h3.md), written after the main result was known and before the rest
- [Code](code/) and [how to run it](code/README.md)
- [Second build](second-build/)
