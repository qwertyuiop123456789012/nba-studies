# Crash cost: code

Needs the 2015-16 camera tables and play-by-play from `tracking/` (see its README). Results go to `~/nba-reruns/06-crash-cost`. Run in this order. Packages: `tracking/requirements.txt`, and `matplotlib` and `scikit-learn` (only for `timeouts_price.py --test`). The papers and figures are built with `tectonic`.

| Script | What it does |
|---|---|
| `positions.py` | Finds each jump shot in the camera data, and where all ten players stood at the release and at the rim. |
| `draw_marks.py` | Draws the 100 shots that were marked by eye, without the result or any name. The marks are in `../marking/`. |
| `mark_page.py` | The same 100 drawings as a page, for a person to mark by clicking. Saves to `../marking/marks-owner.csv`. |
| `compare_marks.py` | Exploratory. How often the rule, the owner's marks and Claude's marks agree. |
| `outcomes.py` | Follows each shot in the play-by-play to the end of the other team's next trip. |
| `crash.py --power` | How big an effect could be found, on made-up results. Run before the lock. |
| `crash.py` | The planned run, with every planned check. |
| `explore.py` | **Exploratory.** Reward and price per shot, players' habits in other games, and starting spots. |
| `transition.py` | **Exploratory.** Does crashing cost more against good transition teams? Needs study 04's built tables. |
| `legs.py feet`, then `legs.py` | **Exploratory.** How far everyone ran, and whether crashing pays only for some players. |
| `timeouts.py` | Exploratory. Counts made shots followed by a timeout, and lists the plays the first figure was chosen from. |
| `../../_template/journal/precise.py <script>` | Runs a script above again, unchanged and without rounding, and saves the exact results in `full/`. Run it on `crash.py`, `explore.py`, `transition.py` and `legs.py`. `timeouts_price.py` and `figures.py` read those. |
| `timeouts_price.py` | **Exploratory**, locked in `../plan-timeouts.md`. The price after makes without early timeouts, and when timeouts happen. `--test` uses shuffled results. About two minutes. |
| `figures.py` | Writes the paper's figure data and table rows from the saved results to `figures/data/`, then builds each figure from `figures/<name>.tex`. |
| `figures_talk.py` | The first drawings, kept because `docs/talk/build_talk.py` uses them. |
