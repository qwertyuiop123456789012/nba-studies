# Plan: should one more player go to the glass?

Written on 2026-12-31, before any results. **What had already been looked at:** the 631 camera games were matched and counted. Shots, positions and results were built in separate files. Nothing linking positions to rebounds or points has been opened, except for the count of shots by result (makes and misses). **One slip, before the lock:** a trial run on shuffled results left makes and misses in place, so it printed the real balance check described below: -0.002 more players going on makes (-0.015 to 0.011). It passes. It says nothing about rebounds or points, and no rule was changed after it. Results alone gave: 29% of misses came back, and the other team scored 1.005 points on the trip after a made shot and 1.053 after a defensive rebound (all shots). Study 04's results on other seasons were known.

**Stop 0 and Stop A were decided by Claude while the owner was away.** He had asked for that in chat on 2026-12-31: to use its own judgment at the checkpoints and keep going until the papers are done. He has not read this plan. Agreed with the owner before: the idea and the data check.

## Question
On a jump shot, when one more teammate goes to the glass, does the team come out ahead by the end of the other team's next trip?

## Why it matters
Coaches choose how many players to send. Past work measured the gain and the cost on missed shots. But players leave before anyone knows if the shot is good, so the cost is also paid when it goes in. **A made shot shows the price of going without the reward.**

## Hypotheses
- **CC1 (main):** one more teammate going to the glass changes a team's net points per jump shot (V differs from 0).
- **CC2:** after a MADE jump shot, one more teammate having gone means more points for the other team on its next trip.
- **CC3:** after a MISSED jump shot, one more teammate going means more offensive rebounds.

CC1 is the one main comparison. CC2 and CC3 are locked too, but they explain CC1 and don't decide it.

## Words
- **Jump shot:** listed at 15 to 30 feet in the play-by-play.
- **Release and arrival:** from the cameras. Arrival is the first moment the ball is within 1.6 feet of the center of a basket, seen from above, and between 9 and 12.5 feet high, from 6 seconds before the listed time to 1.5 seconds after it, in real time (scorekeepers log shots late). If several fit, take the one whose release is nearest the listed distance. Release is the last moment, in the 3 seconds before arrival, with the ball within 2.5 feet of the shooter and under 11 feet high.
- **Went to the glass:** at arrival the player is within 8 feet of the basket, or he has come at least 5 feet closer since the release and is within 18 feet. The shooter is not counted. So n is 0 to 4.
- **Where the rule comes from:** Claude marked 100 jump shots by eye from drawings that hid the result, the names and who got the ball (`marking/`). The rule was picked on the 50 odd-numbered shots and agrees with 97.5% of those marks. On the other 50 it agrees with 95.5%. These are an AI's marks of the same camera data, not film.
- **Trip:** a team's run of plays until the other team has the ball, a shot goes in, or the period ends.
- **Net points of a shot** = points the shooting team still scores on the same trip after a miss, minus the points the other team scores on the trip that follows. The shot's own points are never counted.

## The one main comparison
Two regressions, one on misses and one on makes. In each: net points on n, with these held fixed:
- shot: distance from the cameras, position (sx, |sy|), three or two, time in the air, shot clock in bands (none, 0-4, 4-7, 7-10, 10-14, 14-18, over 18)
- **where everyone stood at the release:** the distance to the basket of each of the four teammates and each of the five defenders, sorted from nearest to farthest, and the number of teammates within 8 feet
- **who was already on the way, and who had a clear way in:** for each teammate, in the same order, his speed towards the basket over the 0.4 seconds before the release, and whether no defender was in his way. Speed is cut at 20 feet a second either way, and is 0 where the cameras have a gap. A defender is in the way if, measured along the straight line from the teammate to the basket, he is between the two, and no more than 4 feet to the side of that line
- game: period (overtimes together), time left in the period, lead (cut at 25) and its square, home
- players: number of listed centers (any position with a C in it) on each side
- a separate average for each shooting team and each defending team

**V = q x (slope on misses) + (1 - q) x (slope on makes)**, where q is the share missed among ALL jump shots in the 631 games after the same exclusions, not only those the cameras saw. This is how the uneven loss of misses is handled: 0.624 of all, against 0.612 in the sample. V is in points per jump shot, for one more teammate.

## Decision rules
**Interval:** 95%, percentiles of 2,000 redraws of whole games and, separately, of the 30 shooting teams. The wider one decides. q is held fixed.

| | Holds | Fails | Otherwise |
|---|---|---|---|
| CC1 | V's interval is wholly above 0 ("more goers went with more net points") or wholly below 0 ("with fewer") | It includes 0 and lies wholly inside -0.03 to +0.03: "about break-even" | "Can't tell" |
| CC2 | The slope of the other team's points on n, after makes, has an interval wholly above 0 | Wholly below 0 | "No cost detected", with the largest cost not ruled out |
| CC3 | The slope of getting the ball back on n, after misses, has an interval wholly above 0 | Wholly below 0 | "Can't tell" |

**Smallest effect worth finding:** 0.03 points a shot, about 1 point a game with 33 jump shots. On made-up results with no true effect, the noise (sd) is 0.0115 for V, so a true 0.032 is found 80% of the time and a true 0.03 about 74%. **It falls just short of the usual 80%, and we go on knowing that.** For makes alone the figure is 0.046 a trip, so CC2 can miss a real cost that matters. That was known in advance.

**Before believing CC1, a balance check.** If players go before they know the result, n should be the same on makes and misses with the same controls. Regress n on made. If the difference is more than 0.05 players, with an interval that excludes 0, the headline moves to the early version below, and the paper says so in the abstract. The wider of the two intervals decides here too. CC1's table, its 0.03 and its interval then apply to the early version unchanged.

**What the balance check can't see.** A player who goes because he sees an open lane goes on makes and misses alike. So if CC1 holds with V above 0, the paper gives **the tipping point**: how many extra rebounds per 100 misses would have to be false (the player would have been in place anyway) to bring the NEAR END of V's interval to 0. That is the lower end / (q x 1.16), where 1.16 points is the swing of a rebound on these shots. **Below 2 per 100 the paper must call the result fragile, in the abstract.** 2 is a third of the 6 per 100 I expect going to win. The same number for V itself is shown beside it and decides nothing. If V is below 0 this trap can't explain it, since it flatters going, and no tipping point is needed.

**The early version.** Replace n by the number of teammates who had come at least 2.5 feet closer to the basket 0.6 seconds after the release, when the ball is still rising or near its top. Reported beside the main result whatever happens.

## Data and exclusions
- Positions: SportVU, 25 a second, regular-season games of 2015-16 up to January 23, 2016, from a public GitHub copy. 631 of 636 games usable.
- Results: NBA.com play-by-play for the same games.
- Left out: shots with a foul on a make (and-ones), garbage time as in study 04 (fourth quarter: lead of 25 with over 9 minutes left, 20 with 6 to 9, 15 with under 6), and shots with under 24 seconds left in a period, because there may be no next trip.
- Left out by the cameras: ball never seen at the rim (blocks, air balls, gaps), not all ten players seen at both moments, over 4 feet between the camera's distance and the listed one, time in the air outside 0.6 to 1.6 seconds, or under 90% of frames.
- That leaves 37,398 of 42,128 jump shots: 22,901 misses and 14,497 makes.
- **These are past games used to describe, not to forecast.** 2015-16 is before the seasons already looked at, and this link in it is untouched.

## Quotes and sources
No quotes. Sources, and how far each was read, are in `docs/rebounding-series-plan.md` and study 04's paper.

## Known traps
- **Players go when the ball looks winnable.** This is the worst one, and no check here removes it. Starting positions, speed, a clear way in and the shot are held fixed. The balance check and early version only test whether players react to the shot going in. What is left would flatter going, on misses. Hence the tipping point above. After a make there is no ball to win, so that part of the bias is gone. Other reasons for going, such as a defense that has already left or one that looks slow, could still move that price either way.
- **Teams that go more may be different teams.** Each team has its own average, on both sides.
- **A player near the basket at the release is counted as going if he stays.** Starting distances are held fixed, so the slope compares different choices from the same start.
- **Inbounding slows the break after a make.** So the price after a make need not equal the price after a defensive rebound. They are measured separately.
- **Defenders react.** If they follow the goer in, that is part of what going does, so defenders' positions at arrival are not held fixed.
- **Misses are lost by the cameras more often.** Handled by q. Air balls and blocks are not covered at all.
- **One season, ten years ago, first half only.** Teams went less often then than now.
- **Prediction is not cause.** Nobody told players at random to go.

## Secondary checks
Reported whatever they show. None can change the verdict. But if V changes sign, or its interval starts to include 0, with a separate average for each player (check 2), the abstract must say so.
1. V in parts: rebounds won, second-chance points, the other team's points after a defensive rebound, and after a make. Points in the first 7 seconds of the trip.
2. A separate average for each team in each game. A separate average for each player, on both sides.
3. The rule with 6 and 10 feet, and with 4 and 6 feet gained. Only players who ran in from outside 8 feet.
4. From 0 to 1, 1 to 2, and 2 to 3 or more goers.
5. Threes and long twos. Centers and everyone else.
6. The last 24 seconds put back in. Garbage time put back in.
7. The number who ran back (at least 5 feet farther, and over 25 feet out at arrival) in place of n.

Everything not listed here is exploratory.

## The owner's prediction
Not given. The owner was away. **Claude's, written before any result:** going wins about 6 more misses in 100, costs about 0.02 to 0.03 points a trip after makes and about 0.05 after defensive rebounds, and V is about +0.02, so "can't tell" is the likeliest verdict.

## Changes after the skeptic's first round, before the lock
The first draft failed. It claimed the balance check covered players who go because the lane is open, which it can't. Added: speed, a clear way in, the tipping point, softer verdict words, the rule for check 2, and what happens if the headline moves. The time window for the ball at the rim was written backwards here (the code was right). After the second round, which also failed: the near end of the interval decides "fragile" and only for a positive V, the price after a make is no longer called free of bias, and the rule for a clear way in is spelled out. The third round passed. No real link had been opened at any point.
