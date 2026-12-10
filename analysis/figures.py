"""Charts for the deep-dive slides, in the deck's colours (transparent PNGs, drawn at 2x).

Run after deep_dive.py:  python figures.py   -> figures/*.png
Each figure's size in inches x 100 = its size in px on the 1920x1080 slide.
"""
import os
import pickle

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402
from matplotlib import font_manager                   # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.lines import Line2D                    # noqa: E402

for f in ["/System/Library/Fonts/Avenir Next.ttc"]:
    if os.path.exists(f):
        font_manager.fontManager.addfont(f)
BG, PANEL, LINE = "#14100F", "#241D1B", "#5A4630"
GOLD, TEXT, MUTED, RED, GREEN = "#C7A45D", "#F8EFE2", "#CDBFAF", "#E9585C", "#5CB85F"
GRID = "#3A2F2A"
plt.rcParams.update({
    "font.family": ["Avenir Next", "DejaVu Sans"], "font.size": 18, "text.color": TEXT, "axes.labelcolor": MUTED,
    "axes.edgecolor": LINE, "xtick.color": MUTED, "ytick.color": MUTED, "axes.facecolor": "none",
    "figure.facecolor": "none", "savefig.facecolor": "none", "axes.spines.top": False,
    "axes.spines.right": False, "axes.linewidth": 1.2, "xtick.labelsize": 18, "ytick.labelsize": 18,
    "axes.labelsize": 18, "legend.fontsize": 18, "legend.frameon": False,
})
OUT = "figures"
os.makedirs(OUT, exist_ok=True)
D = pickle.load(open("results.pkl", "rb"))
S, R = D["S"], D["R"]


def save(fig, name):
    fig.savefig(f"{OUT}/{name}.png", dpi=200, transparent=True)
    plt.close(fig)


def rect(ax, zone, **kw):
    hw = zone["half_w"] * 12
    ax.add_patch(plt.Rectangle((-hw, zone["bot"]), 2 * hw, zone["top"] - zone["bot"], fill=False, **kw))


# ------------------------------------------------------------------ 1. challenge rulings on the app's zone
r, Z = R["rulings"], R["zone"]
fig, ax = plt.subplots(figsize=(9.6, 6.6))
fig.subplots_adjust(left=0.1, right=0.62, bottom=0.13, top=0.98)
rect(ax, Z, lw=3.5, ec=TEXT)
s, b, miss = r[r.RulingStrike], r[~r.RulingStrike], r[~r.Match]
ax.scatter(miss.PlateLocSide * 12, miss.PlateLocHeight, s=430, facecolors="none", ec=TEXT, lw=2, zorder=2)
ax.scatter(s.PlateLocSide * 12, s.PlateLocHeight, s=130, c=GOLD, ec=BG, lw=1.5, zorder=3)
ax.scatter(b.PlateLocSide * 12, b.PlateLocHeight, s=110, facecolors="none", ec=RED, lw=2.4, zorder=3)
ax.set_xlim(-22, 22); ax.set_ylim(1.0, 4.3)
ax.set_aspect(12)
ax.set_xlabel("Horizontal location (in)"); ax.set_ylabel("Height (ft)")
ax.set_xticks([-20, -10, 0, 10, 20]); ax.set_yticks([1.5, 2.5, 3.5])
ax.legend(handles=[
    Line2D([], [], color=TEXT, lw=3.5, label="Fordham app zone"),
    Line2D([], [], marker="o", ls="", ms=11, mfc=GOLD, mec=BG, label="Ruled strike"),
    Line2D([], [], marker="o", ls="", ms=10, mfc="none", mec=RED, mew=2.4, label="Ruled ball"),
    Line2D([], [], marker="o", ls="", ms=19, mfc="none", mec=TEXT, mew=2, label="Doesn't match\nthe zone")],
    loc="center left", bbox_to_anchor=(1.02, 0.5), ncol=1, handlelength=1.8, labelspacing=1.1)
save(fig, "zone_check")

# ------------------------------------------------------------------ 2a. the umpire's zone heatmap
u = R["umpzone"]
cmap = LinearSegmentedColormap.from_list("gold", ["#14100F", "#4A3A22", "#8C7340", GOLD, "#F3E3C2"])
fig, ax = plt.subplots(figsize=(6.6, 6.8))
fig.subplots_adjust(left=0.17, right=0.97, bottom=0.13, top=0.97)
X = u["gx"] * 12
ax.pcolormesh(X, u["gz"], u["p"], cmap=cmap, vmin=0, vmax=1, shading="auto", rasterized=True)
ax.contour(X, u["gz"], u["p"], levels=[0.5], colors=[TEXT], linewidths=3.5)
rect(ax, Z, lw=3, ls=(0, (5, 3)), ec=RED)
ax.set_xlim(-19, 19); ax.set_ylim(0.9, 4.1); ax.set_aspect(12)
ax.set_xticks([-15, -10, -5, 0, 5, 10, 15]); ax.set_xticklabels(["15", "10", "5", "0", "5", "10", "15"])
ax.set_yticks([1.5, 2.5, 3.5])
ax.set_xlabel("← Outside      inches      Inside →"); ax.set_ylabel("Height (ft)")
for sp in ax.spines.values():
    sp.set_visible(False)
save(fig, "ump_zone")

# ------------------------------------------------------------------ 2b. umpire's edge vs the app's zone
e = S["ump_edges"]
rows = ["Outside", "Inside", "Top", "Bottom"]
fig, ax = plt.subplots(figsize=(9.4, 4.4))
fig.subplots_adjust(left=0.17, right=0.96, bottom=0.2, top=0.97)
for i, k in enumerate(rows):
    y = len(rows) - 1 - i
    col = RED if k in ("Outside", "Inside") else GOLD
    lo, hi = e[k]["ci"]
    ax.plot([lo, hi], [y, y], color=col, lw=4, solid_capstyle="round")
    ax.scatter([e[k]["extra_in"]], [y], s=260, color=col, ec=BG, lw=2, zorder=3)
    ax.text(max(hi, 0) + 0.14, y, f"{e[k]['extra_in']:+.1f} in".replace("-", "\u2212"), va="center", fontsize=20, color=TEXT, fontweight="bold")
ax.axvline(0, color=MUTED, lw=1.5)
ax.set_yticks(range(len(rows))); ax.set_yticklabels(rows[::-1], fontsize=20, color=TEXT)
ax.set_xlim(-1.3, 4.5); ax.set_ylim(-0.6, len(rows) - 0.4)
ax.set_xticks([-1, 0, 1, 2, 3, 4])
ax.set_xlabel("Umpire's edge past the app's zone (in), 95% CI. Minus = tighter")
ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
ax.grid(axis="x", color=GRID, lw=1); ax.set_axisbelow(True)
save(fig, "ump_edges")

# ------------------------------------------------------------------ 3. the count moves the zone
c = S["count_or"]
order = ["0-2", "1-2", "2-2", "0-1", "1-1", "3-2", "2-1", "1-0", "3-1", "2-0", "3-0"]
fig, ax = plt.subplots(figsize=(16.6, 5.6))
fig.subplots_adjust(left=0.07, right=0.99, bottom=0.17, top=0.97)
ax.axhline(1, color=MUTED, lw=1.5)
for i, k in enumerate(order):
    v = c[k]
    sig = v["lo"] > 1 or v["hi"] < 1
    col = (RED if v["or_"] < 1 else GOLD) if sig else MUTED
    ax.plot([i, i], [v["lo"], v["hi"]], color=col, lw=4, solid_capstyle="round", alpha=1 if sig else 0.7)
    ax.scatter([i], [v["or_"]], s=280, color=col, ec=BG, lw=2, zorder=3)
ax.text(-0.35, c["0-2"]["or_"], f"{c['0-2']['or_']:.2f}", ha="right", va="center", fontsize=20, fontweight="bold")
ax.text(10.35, c["3-0"]["or_"], f"{c['3-0']['or_']:.2f}", ha="left", va="center", fontsize=20, fontweight="bold")
ax.text(2.5, 1.07, "0-0 baseline", ha="center", va="bottom", fontsize=18, color=MUTED)
ax.set_yscale("log"); ax.set_ylim(0.11, 3.4)
ax.set_yticks([0.125, 0.25, 0.5, 1, 2]); ax.set_yticklabels(["1/8×", "1/4×", "1/2×", "1×", "2×"])
ax.minorticks_off()
ax.set_xticks(range(len(order))); ax.set_xticklabels(order, fontsize=22, color=TEXT)
ax.set_xlim(-0.9, len(order) - 0.1)
ax.set_ylabel("Odds of a strike call vs 0-0")
ax.set_xlabel("Count   (pitcher ahead  →  hitter ahead)")
ax.grid(axis="y", color=GRID, lw=1); ax.set_axisbelow(True)
save(fig, "count_effect")

# ------------------------------------------------------------------ 4. challenge win rates
g = S["challenge_groups"]
rows = [("All challenges", "All challenges"), ("Hitters", "Hitters"), ("Catchers", "Catchers"),
        ("Hitters, 0 or 1 strike", "Hitters, 0–1 strikes"), ("Hitters, 2 strikes", "Hitters, 2 strikes"),
        ("Hitters, up and down", "Hitters, up and down"), ("Hitters, side to side", "Hitters, side to side")]
fig, ax = plt.subplots(figsize=(10.6, 6.4))
fig.subplots_adjust(left=0.3, right=0.97, bottom=0.14, top=0.98)
ax.axvline(50, color=MUTED, lw=1.5, ls=(0, (4, 4)))
ys = [7.4, 6, 5, 3.6, 2.6, 1.2, 0.2]
for (k, lab), y in zip(rows, ys):
    p, lo, hi = [v * 100 for v in g[k]["rate"]]
    col = RED if k in ("Catchers", "Hitters, 2 strikes") else TEXT if k == "All challenges" else GOLD
    ax.plot([lo, hi], [y, y], color=col, lw=4, solid_capstyle="round")
    ax.scatter([p], [y], s=240, color=col, ec=BG, lw=2, zorder=3)
    ax.text(101, y, f"{g[k]['won']}/{g[k]['n']}", va="center", fontsize=18, color=MUTED)
ax.set_yticks(ys); ax.set_yticklabels([lab for _, lab in rows], fontsize=19, color=TEXT)
ax.set_xlim(0, 112); ax.set_ylim(-0.4, 8)
ax.set_xticks([0, 25, 50, 75, 100]); ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
ax.set_xlabel("Challenges won, with 95% confidence interval")
ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
ax.grid(axis="x", color=GRID, lw=1); ax.set_axisbelow(True)
save(fig, "challenge_wins")

# ------------------------------------------------------------------ 5. two-strike challenges
cr = S["challenge_rates"]
metrics = [("rate", "Called strikes\nchallenged"), ("right_rate", "Correct calls\nchallenged")]
fig, ax = plt.subplots(figsize=(10.4, 6.2))
fig.subplots_adjust(left=0.1, right=0.98, bottom=0.17, top=0.86)
x0 = {"0-1 strikes": -0.17, "2 strikes": 0.17}
win = {"0-1 strikes": g["Hitters, 0 or 1 strike"]["rate"], "2 strikes": g["Hitters, 2 strikes"]["rate"]}
cols = {"0-1 strikes": MUTED, "2 strikes": RED}
for j, (key, lab) in enumerate(metrics + [("win", "Challenges\nwon")]):
    for grp in ["0-1 strikes", "2 strikes"]:
        p, lo, hi = win[grp] if key == "win" else cr[grp][key]
        x = j + x0[grp]
        ax.bar(x, p * 100, width=0.3, color=cols[grp], alpha=0.9 if grp == "2 strikes" else 0.55)
        ax.plot([x, x], [lo * 100, hi * 100], color=TEXT, lw=2)
        ax.text(x, hi * 100 + 2, f"{p * 100:.0f}%", ha="center", va="bottom", fontsize=20, fontweight="bold")
ax.set_xticks(range(3)); ax.set_xticklabels([m[1] for m in metrics] + ["Challenges\nwon"], fontsize=19, color=TEXT)
ax.set_ylim(0, 100); ax.set_yticks([0, 25, 50, 75, 100]); ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
ax.grid(axis="y", color=GRID, lw=1); ax.set_axisbelow(True)
ax.spines["left"].set_visible(False); ax.tick_params(axis="x", length=0)
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=MUTED, alpha=0.55, label="0 or 1 strike"),
                   plt.Rectangle((0, 0), 1, 1, color=RED, alpha=0.9, label="2 strikes")],
          loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
save(fig, "two_strike")

# ------------------------------------------------------------------ 6. power curve
p = R["power"]; P = S["power"]
fig, ax = plt.subplots(figsize=(10.4, 6.2))
fig.subplots_adjust(left=0.12, right=0.97, bottom=0.15, top=0.97)
ax.axhline(80, color=MUTED, lw=1.5, ls=(0, (4, 4)))
ax.plot(p["n"], p["power"] * 100, color=GOLD, lw=4)
ax.scatter([P["now_n"]], [P["now_power"] * 100], s=300, color=RED, ec=BG, lw=2, zorder=3)
ax.scatter([P["n_for_80"]], [80], s=300, color=GOLD, ec=BG, lw=2, zorder=3)
ax.annotate(f"Today: {P['now_n']} hitter challenges\n{P['now_power'] * 100:.0f}% power",
            (P["now_n"], P["now_power"] * 100), xytext=(P["now_n"] + 22, P["now_power"] * 100 - 22),
            fontsize=19, color=TEXT, va="top", arrowprops=dict(arrowstyle="-", color=MUTED, lw=1.5))
ax.annotate(f"{P['n_for_80']} challenges\n≈ {P['sessions_for_80']:.0f} intersquads",
            (P["n_for_80"], 80), xytext=(P["n_for_80"] + 30, 52), fontsize=19, color=TEXT, va="top",
            arrowprops=dict(arrowstyle="-", color=MUTED, lw=1.5))
ax.text(398, 81.5, "80% target", ha="right", va="bottom", fontsize=18, color=MUTED)
ax.set_xlim(30, 405); ax.set_ylim(0, 100)
ax.set_yticks([0, 20, 40, 60, 80, 100]); ax.set_yticklabels([f"{v}%" for v in [0, 20, 40, 60, 80, 100]])
ax.set_xlabel("Hitter challenges collected"); ax.set_ylabel("Power to confirm the two-strike gap")
ax.grid(color=GRID, lw=1); ax.set_axisbelow(True)
save(fig, "power")
print("saved", sorted(os.listdir(OUT)))
