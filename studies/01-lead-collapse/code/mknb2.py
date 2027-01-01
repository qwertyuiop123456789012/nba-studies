import nbformat as nf
v=nf.v4;c=[];md=lambda s:c.append(v.new_markdown_cell(s.strip()));code=lambda s:c.append(v.new_code_cell(s.strip()))
md("""# Lead collapse, step 2: H2, H3 and the random walk
Run `lead_collapse_step1.ipynb` first, in the same folder. It creates `out/games.parquet`. Also needs `scipy` and `statsmodels`.

Plan, saved before these results: `claude/study-lead-collapse-plan-h2-h3.md`.""")
code("""import os,urllib.request
B='https://github.com/sportsdataverse/sportsdataverse-data/releases/download/espn_nba_team_boxscores/'
for y in range(2013,2027):
    f=f'data/tb_{y}.parquet'
    if not os.path.exists(f): urllib.request.urlretrieve(B+f'team_box_{y}.parquet',f)
f='data/lines.parquet'
if not os.path.exists(f): urllib.request.urlretrieve('https://raw.githubusercontent.com/sportsdataverse/hoopR-nba-data/main/nba/betting_lines/closing_lines_odds_api.parquet',f)""")
md("## Team channels\nOne ridge regression per channel, refitted for every date on earlier games only. The end of the output is a leak check: a changed result must not move any row up to and including its own day.")
code(open('channels.py').read())
md("""## The planned tests
- **H2:** `P` is possession weakness, `H` is shooting weakness, both in standard deviations. H2 needs `P` above 0 *and* `P-H` above 0.
- **H3:** the `lead x T` term must be below 0.
- **MDE** is the smallest effect the design finds 80% of the time: 2.8 standard errors.
- **walk / revert:** the random walk against mean reversion on held-out seasons.""")
code(open('tests.py').read())
md("## Rechecks\nSame models in statsmodels with clustered or robust errors, planted effects, and the exploratory extras.")
code(open('verify.py').read().replace("import io,contextlib\nwith contextlib.redirect_stdout(io.StringIO()): exec(open('tests.py').read())\n",''))
md("## How well do six channels rebuild net margin?");code(open('r2.py').read().replace('from channels import load\n',''))
md("## Coefficient plot");code('%matplotlib inline\n'+open('fig2.py').read())
nb=v.new_notebook(cells=c);nb.metadata.kernelspec={'name':'python3','display_name':'Python 3','language':'python'};nf.write(nb,'lead_collapse_step2.ipynb')
