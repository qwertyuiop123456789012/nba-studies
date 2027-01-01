# Tracking data

A tool that downloads NBA tracking data into tables you can use in a study. It is not a study, and it draws no conclusions.

**Tested on 2026-12-31** on the owner's Mac, with small real downloads. `python3 tracking/live_test.py` runs those checks again, and is the first thing to try if something looks wrong. It works only from a home computer: NBA.com doesn't answer cloud ones. The six camera tables below come from GitHub, so they work anywhere.

## Set up, once

**In Terminal**, from the `nba-research` folder:

```
python3 -m pip install -r tracking/requirements.txt
python3 tracking/tracking.py check
```

`check` asks NBA.com one small question and says whether it works from this computer.

## Use it

```
python3 tracking/tracking.py list
python3 tracking/tracking.py show drives --seasons 2022-23 --who team
python3 tracking/tracking.py get passing --seasons 2013-14:2022-23
python3 tracking/tracking.py get drives --seasons 2022-23 --by day
python3 tracking/tracking.py show movement --team GSW
```

- `list` shows every table, and the first season we expect for it.
- `show` downloads a table and prints the top of it. `get` only downloads.
- `--by day` gives one row per player or team per game day.
- `--csv drives.csv` also writes a file you can open in Excel or Numbers.
- `--playoffs` gets the playoffs instead of the regular season.
- `--limit 3` asks only the first three questions, as a cheap trial.

In a study script, run from the repo folder:

```python
from tracking.tracking import load
drives = load("drives", "2013-14:2022-23", who="team", by="day")
```

If a download stops, run the same command again. It keeps every answer, so it carries on where it stopped.

## Camera tables

The arena cameras also measure bodies and hands. NBA.com shows some of the results, and these six tables hold them.

| Name | What a row is | From |
|---|---|---|
| `shot_contests` | One shot: nearest defender, how far away, hand height, shooter's speed, release time, expected FG% | 2026-27 |
| `game_spotlights` | One player NBA.com picked out in one game: gravity, leverage or defense | 2026-27 |
| `handles` | One ball-handling moment that scored 60 or more | 2025-26 |
| `shot_quality` | One player's season: how hard their shots were, and makes above expected | 2025-26 |
| `leverage` | One player's season: NBA.com's leverage score, split by skill | 2025-26 |
| `zone_defense` | One team's season with and without zone, on offense and on defense | 2025-26 |

```
python3 tracking/tracking.py show shot_contests --seasons 2026-27
```

- **Some shots are missing.** On 2026-12-31, `shot_contests` had 94% of the shots in the games it covered, and 453 of the 457 games up to 2026-12-25. We don't know why the rest are missing.
- **The units aren't labelled.** `contest_distance` looks like inches, because the middle value is about 35. That is our guess. Don't match it to NBA.com's "4-6 feet" groups without checking.
- **The expected FG% is NBA.com's own model.** We can't see how it works.
- **Not everyone is in the season tables.** `shot_quality` had 125 players for 2025-26, all with 455 shots or more.
- **Season totals for 2026-27 are refused** until the clean test is opened, because they can't be cut off at 2026-12-25. The first three tables can be, so they work now.
- **To pick up shots added late,** run `clear shot_contests`, then `get` again.

## Keep your Mac light, and keep the data fresh

Nothing downloads until you ask, so take only the tables a study needs.

```
python3 tracking/tracking.py size
python3 tracking/tracking.py clear drives
python3 tracking/tracking.py clear
```

- `size` shows how much is on this computer.
- `clear` deletes one table's downloads, or all of them. The code can fetch them again while NBA.com still has them. Clear when a study is finished.
- **To update,** run the same `get` again. With `--by day`, it asks only for days it doesn't have.
- **This season stops at 2026-12-25** because of the clean-test rule, so an update adds nothing newer until you open the clean test.
- **Raw movement is large,** about 16 MB for the one game we measured. Take single games.

## Match the 2015-16 camera games to play-by-play

```
python3 tracking/camera_match.py plays
python3 tracking/camera_match.py cameras 12
python3 tracking/camera_match.py count
```

- `plays` downloads NBA.com's play-by-play for the camera games and checks it against the box score. It is slow, and carries on where it stopped.
- `cameras 12` opens 12 games spread over the season and checks each shot. `cameras 0` opens all of them, about 3.8 GB of downloads and 13 GB on disk.
- On 2026-12-31, 631 of the 636 files were usable. Four are empty, and one has names but no positions.
- `count` prints the summary. It never links where players were to who got the rebound.

## Traps

1. **Season totals know the future.** A 2022-23 total includes games played after the one you are studying. To say anything about a past game, use `--by day` and add up only the earlier days (rule 3 in `CLAUDE.md`).
2. **The clean test is protected.** Games after 2026-12-25 are left out. `--clean-test` turns them on, and is only for a final, locked test.
3. **The cameras changed.** The league moved to a new tracking company for 2023-24, so a jump between 2022-23 and 2023-24 may be the cameras and not basketball.
4. **Ranges, not single shots.** NBA.com says how many shots had a defender 4 to 6 feet away. It doesn't say which shots. The exception is `shot_contests`, for 2026-27 only.
5. **Hustle numbers for 2015-16 are mostly blank**, so the tool starts them in 2016-17.
6. **The shot-clock table misses about 1 shot in 1,000.** In 2022-23 its six groups held 216,176 of 216,335 shots.

7. **This season can be a game off.** On 2026-12-31, at least one team's drives table differed from the 2026-27 schedule by one game. We don't know why yet, so compare the games played before you use it.

## What we can't get

- **Raw body tracking.** The cameras follow 29 points on each player, 60 times a second. Teams get it. One university paper used it under a data agreement.
- **Player and ball positions,** except 636 games from 2015-16.
- **Defender distance for each single shot before 2026-27.** Earlier seasons only come in ranges.
- **What someone sees when watching.** Clips are public, but no table says what happened in them.

## Where it comes from

- **NBA.com** (`stats.nba.com`), the same tables its stats pages show. We ask through [nba_api](https://github.com/swar/nba_api), a community tool, because NBA.com ignored our own code. There is no official guide to it, so it can change without warning. The [terms](https://www.nba.com/terms) allow news or private, non-commercial use, and ask for a clear credit to NBA.com. They rule out gambling use, and any product with a regularly updated database.
- **Camera tables:** [SportsDataverse](https://github.com/sportsdataverse/sportsdataverse-data/releases), a public project that copies NBA.com's tables to GitHub. If it stops updating, so do these six. We haven't checked its licence.
- **Raw movement:** 636 game files from 2015-16, from a [public GitHub copy](https://github.com/linouk23/NBA-Player-Movements). We found no licence there.

Tables land in `data/tracking/tables/`. Git ignores that folder, so no data is committed.

`python3 tracking/test_tracking.py` checks the code without the internet.
