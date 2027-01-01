import nbformat as nf
v=nf.v4;c=[];md=lambda s:c.append(v.new_markdown_cell(s.strip()));code=lambda s:c.append(v.new_code_cell(s.strip()))
b=open('build.py').read();s=open('survival.py').read();r=open('run.py').read();fk=open('fake.py').read();ch=open('chart.py').read()
strip=lambda t:'\n'.join(l for l in t.split('\n') if l.strip()!='from survival import *')
md("""# Do NBA leads collapse? Step 1: how much of a lead survives

**Claim (Joe Mazzulla, October 2026):** up 20 is "analytically" only a 15-point lead.

**H1, written before running:** Leads shrink by a meaningful fraction over the second half; the survival slope is below 1.0.

**Main comparison:** halftime slope against 1.0, regular seasons 2012-13 to 2025-26. The full plan is `claude/study-lead-collapse-plan.md` in the project.

Needs: `pip install pandas pyarrow numpy matplotlib`. The first run downloads about 600 MB.""")
md("""## 1. Get the data
Play-by-play and schedules are public files on GitHub. This season (2026-27) is left out on purpose, so it stays a clean test for later.""")
code("""import os,urllib.request
os.makedirs('data',exist_ok=True);os.makedirs('out',exist_ok=True)
B='https://github.com/sportsdataverse/sportsdataverse-data/releases/download/'
for y in range(2003,2027):
    for url,f in ((f'espn_nba_pbp/play_by_play_{y}.parquet',f'data/pbp_{y}.parquet'),(f'espn_nba_schedules/nba_schedule_{y}.parquet',f'data/sched_{y}.parquet')):
        if not os.path.exists(f): urllib.request.urlretrieve(B+url,f)""")
md("""## 2. One row per game
Each game has hundreds of plays, but the question needs only a few numbers:

- the home team's lead at halftime, at 6:00 left in Q3, and at the end of Q3 (the score after the last play at or before that moment)
- the final margin
- how good each team was expected to be before tip-off (the betting spread, with Elo as backup)

Everything is **home minus away**. A negative lead means the home team trails. Using one fixed side avoids choosing "the leader" by looking at the result.

**Check the table before trusting it.** The last lines compare our leads with separately recorded quarter scores. We want almost no disagreements.""")
code(b)
md("""## 3. The method
Fit this line over all games:

`final margin = season constant + b × lead + g × expected margin`

- **b, the survival slope:** two games with equally matched teams, one with a lead one point bigger. How much bigger is the final margin? 1.0 means leads hold. 0.75 means a quarter disappears.
- **g:** how much of the pre-game expectation is still to come.
- **Season constant:** lets the average home margin differ by year.

**Why control for strength?** Good teams get ahead *and* keep outscoring people. Leave strength out and b soaks that up, so leads look safer than they are.

**What would pure luck give?** If the second half ignored the score, an even team that's up 20 would be as likely to gain as to lose. The average stays at 20, so b = 1.0. Luck makes the outcome *uncertain*. It doesn't make the average *smaller*.

**The interval (bootstrap):** redraw the games at random with repeats, refit, and do that 2,000 times. The middle 95% of the answers is the interval.""")
code(s)
md("""## 4. Test the method on made-up games
Before using real data, invent games where we *know* the slope, and see if the code finds it.

"Strength error" makes the pre-game rating worse on purpose. Notice two things: with a good control the code finds the truth, and with a bad one the slope comes out **too high**. So an imperfect control hides shrinkage. It doesn't invent it.""")
code(strip(fk))
md("## 5. The real result\nRead the `MAIN spread` rows first. Everything below them is a check that was listed in the plan.")
code(strip(r))
md("""**Reading it.** At halftime b = 0.748, with an interval of about 0.73 to 0.76. All of it is below 1.0, so H1 holds. An even team up about 20 at the half wins by 15.2 on average (14.6 to 15.8).

**Try it:** the `no strength control` row gives 0.868. That is the mistake from section 3, on real data.""")
md("## 6. The picture\nEach dot is a group of games with a similar halftime lead, after taking out what the spread expected.")
code('%matplotlib inline\n'+strip(ch).replace('import matplotlib; import','import'))
md("""## 7. What this does not show
- **Why** leads shrink. Coasting, lineup changes, fouling and the trailing team pressing harder would all look the same here.
- That Mazzulla's *reason* is right. He said variance. Variance alone predicts 1.0.
- H2 and H3. They are next, and need their own written plan first.""")
nb=v.new_notebook(cells=c);nb.metadata.kernelspec={'name':'python3','display_name':'Python 3','language':'python'};nf.write(nb,'lead_collapse_step1.ipynb')
