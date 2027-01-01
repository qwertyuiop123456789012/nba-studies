# Rebound price: code

Needs study 04's tables and outputs in `~/nba-reruns/04-rebounding-value` (see its own `code/README.md`). Results go to `~/nba-reruns/05-rebound-price`.

| Script | What it does |
|---|---|
| `climbers.py` | The planned run: the 48 biggest jumps at each end, the checks, the two example teams and the worked game. Refuses to run unless the plan is locked. About two minutes. |
| `slope_gap.py` | The difference between the two slopes, with its interval. |
| `houston_pair.py` | **Exploratory.** Houston with Adams and Şengün both on the floor. Needs study 07's floor files and study 03's player box scores (its `code/download.py`). |
| `../../_template/journal/precise.py <script>` | Runs a script above again, unchanged and without rounding, and saves the exact results in `full/`. `figures.py` reads those. |
| `figures.py` | Writes the paper's figure data and table rows from the saved results to `figures/data/`, then builds each figure from `figures/<name>.tex`. |
| `figures_talk.py` | The first drawings, kept because `docs/talk/build_talk.py` uses them. |
