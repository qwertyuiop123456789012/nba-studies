"""Draws the one chart on each study's page. Run: python3 charts/make_charts.py
Every number below is copied from that study's paper.pdf. Nothing is recalculated here."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
BLUE, INK, MUTED, GRID, BG = '#2a78d6', '#0b0b0b', '#52514e', '#e1e0d9', '#fcfcfb'
plt.rcParams.update({'font.family': 'sans-serif', 'font.size': 11, 'figure.facecolor': BG, 'axes.facecolor': BG,
                     'text.color': INK, 'axes.labelcolor': MUTED, 'xtick.color': MUTED, 'ytick.color': INK,
                     'axes.edgecolor': GRID, 'axes.spines.top': False, 'axes.spines.right': False})

def finish(fig, title, note, where):
    fig.text(0.03, 0.955, title, fontsize=14, fontweight='bold', va='top')
    fig.text(0.03, 0.03, note, fontsize=9, color=MUTED, va='bottom', linespacing=1.4)
    fig.savefig(ROOT / where / 'chart.png', dpi=180); plt.close(fig)

def ranges(ax, rows, fmt, pad):
    """One dot and 95% range per row, first row on top."""
    for i, (_, e, lo, hi) in enumerate(reversed(rows)):
        ax.plot([lo, hi], [i, i], color=BLUE, lw=2, solid_capstyle='round')
        ax.plot(e, i, 'o', color=BLUE, ms=9, mec=BG, mew=1.5)
        ax.text(hi + pad, i, fmt(e), va='center', fontsize=10, bbox={'facecolor': BG, 'edgecolor': 'none', 'pad': 1})
    ax.set_yticks(range(len(rows)), [r[0] for r in reversed(rows)])
    ax.axvline(0, color=MUTED, lw=1); ax.grid(axis='x', color=GRID, lw=.8); ax.set_axisbelow(True)
    ax.spines['left'].set_visible(False); ax.tick_params(length=0); ax.set_ylim(-.6, len(rows) - .4)

# Study 01, paper v1.2, Figure 1: lead, average final margin, standard error
leads = [(2, 1.32, .16), (5, 3.47, .18), (8, 5.65, .19), (11, 8.03, .21), (14, 10.02, .25), (17, 12.07, .31),
         (20, 14.99, .40), (23, 18.17, .52), (26, 20.44, .70), (29, 21.59, 1.05), (32, 26.86, 1.31)]
fig, ax = plt.subplots(figsize=(7.6, 5.8)); fig.subplots_adjust(left=.1, right=.96, top=.86, bottom=.2)
ax.plot([0, 33], [0, 33], color=MUTED, lw=1.5, ls=(0, (5, 4)))
ax.text(23.5, 26.8, 'if the whole lead lasted', ha='right', color=MUTED)
ax.errorbar([r[0] for r in leads], [r[1] for r in leads], [1.96 * r[2] for r in leads], fmt='o', color=BLUE, ms=8, lw=2, mec=BG, mew=1.5)
ax.annotate('a 20-point lead ends\nas a win by about 15', (20.4, 14.4), (22.5, 6.2), color=INK, arrowprops={'arrowstyle': '-', 'color': MUTED})
ax.set(xlim=(0, 34), ylim=(0, 34), xlabel='Halftime lead (points)', ylabel='Average final margin (points)')
ax.grid(axis='y', color=GRID, lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0)
finish(fig, 'Halftime leads shrink by about a quarter',
       'Evenly matched teams, NBA regular seasons 2012-13 to 2025-26. Each dot is a three-point band of leads;\nbars are 95% intervals. Source: paper v1.2, Figure 1.', '01-lead-collapse')

# Study 02, paper v2.0, Figure 1: improvement in log loss, 95% interval
rows = [('Who plays tonight', .0109, .0064, .0153), ('Hindsight ratings (uses later games)', .0081, .0047, .0115),
        ('Ratings and schedule', .0079, .0042, .0116), ('Previous lineup', .0067, .0027, .0107),
        ('Shooting luck and garbage time', .0020, .0002, .0039), ('42 other inputs together', 0, 0, 0)]
fig, ax = plt.subplots(figsize=(8.6, 4.9)); fig.subplots_adjust(left=.35, right=.95, top=.86, bottom=.27)
ranges(ax, rows, lambda e: f'{e:.4f}', .0004); ax.set_xlim(-.001, .018); ax.set_xticks([0, .005, .01, .015])
ax.set_xlabel('Improvement in forecast score (log loss)')
finish(fig, 'Knowing who plays is the clearest room left',
       '3,660 games, 2023-24 to 2025-26, with 95% intervals. The top two rows use information a real forecast would not\n'
       'fully have. The 42 inputs were all but switched off by their tuning. Source: paper v2.0, Figure 1.', '02-forecast-ceiling')

# Study 03, paper v1.0: gap at spreads of 12 or more, upsets per 100 games, 95% interval
rows = [('Logistic curve (planned)', -3.1, -5.1, -1.0), ('Bell curve (planned)', -2.3, -4.3, -.1),
        ('Logistic, one more bend (added later)', .1, -3.0, 2.8), ('Bell, one more bend (added later)', .5, -2.8, 3.3)]
fig, ax = plt.subplots(figsize=(8.6, 4.2)); fig.subplots_adjust(left=.35, right=.95, top=.84, bottom=.31)
ranges(ax, rows, lambda e: f'{e:+.1f}', .2); ax.set_xlim(-6, 5)
ax.set_xlabel('Upsets minus expected, per 100 games')
finish(fig, 'Are big upsets rarer than expected? It depends on the curve',
       '1,302 games with an underdog of 12 or more, 2015-16 to 2025-26, with 95% intervals.\n'
       'The bottom two rows were not planned in advance. Source: paper v1.0.', '03-big-upsets')
