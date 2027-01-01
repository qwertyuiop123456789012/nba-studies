# Choices, written before calculating anything on real data
(Only column names, spread counts, and reasons for not playing had been looked at.)

## Which games
1. Regular season = schedule rows with season_type 2 and type "STD". That leaves out play-in, playoffs, NBA Cup final and All-Star games. Cup group, quarter- and semi-final games stay in. Both teams must be among the 30 clubs.
2. Final play-by-play score = the highest home score and highest away score seen in the game's play-by-play, compared with the schedule. Fewer than four periods = highest period number below 4.
3. A game is dropped for the first reason that applies, in this order: not completed, not two clubs, no play-by-play, fewer than four periods, no spread, score disagrees.
4. Spread used as stored, quarter points included. Massive = size 12 or more. The curve is fitted on sizes above 0 and below 12. A spread of 0 has no favourite, and tells a curve nothing.
5. No placeholder spread stood out: the most common single value in any season covers under 6% of games.

## Question 1
6. Curves have one parameter, no constant, fitted by maximum likelihood to won or lost.
7. The gap pools all test games: (actual wins - sum of expected wins) / games.
8. Intervals are the 2.5 and 97.5 percentiles of 2,000 draws. "Wider" = larger high minus low.
9. A redraw of games takes all used games of a season. In kind 1 the same redraw serves as test games and as fitting games for later seasons. In kind 2 the curves come from redrawn games, the test games stay put, and the test seasons are redrawn as blocks. A season drawn twice uses the same curve in both copies.

## Question 2
10. Missing share and ratings use every completed regular-season game between clubs, also those dropped for having no spread or play-by-play. "Earlier" = an earlier calendar date.
11. "Played" = did_not_play is false and minutes are filled in (0 minutes counts as played). A few rows have neither minutes nor a did-not-play mark: not played, and missing unless the reason is "Coach's decision". A blank reason counts as missing.
12. Five games, average minutes and last 20 games are counted for the current team only. "Not since played for another team" = his latest earlier game this season was for this team.
13. A game where either team has no box score can't be grouped. For ratings its missing share counts as zero.
14. Rating: least squares with a penalty of 5 times each squared rating (the same as 5 games against an average team with margin 0). Margins include overtime and are not capped. Home court is 0 on neutral floors and in all games from July 2020 on.
15. L and home court are fitted together on all games of all earlier seasons, with one rating per team and season and the same penalty. Those two numbers are then held fixed for the season being rated.
16. "In a team's first 10 games" is applied to each team separately.
17. Surprise = underdog's margin + spread size, one for one (not the 0.985 slope).
18. Groupable = both teams have at least 10 earlier games and both box scores exist. Middles are medians over all groupable games, 2013-14 on. "Above" is strictly above.
19. home = 1 if the underdog is at home, else 0. Spread = its size in points.
20. The groups, missing shares and ratings stay fixed in the redraws. Only games or seasons are redrawn. Kind 1 redraws all used games in a season; those outside the groups simply fall away.
21. Other tests (average surprise, beating the spread) use the same two kinds of redraw. Beating the spread uses all 14 seasons.
22. wanted.json says not to stop at the stopping rules, so the power calculation is not done, and the 15% rule does not stop the build. Only what wanted.json needs is built, plus the made-up games and the check of known upsets.
