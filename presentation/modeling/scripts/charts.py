"""Charts for the modeling deck. Every number is copied from skills/MODELING_PHASES.md / model.ipynb outputs."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parents[1] / "assets"
FG, MUTED, ACCENT, ACCENT2, SURFACE, GRID = "#152C43", "#586A7A", "#0072B2", "#D55E00", "#F0F4F7", "#D9E1E8"
plt.rcParams.update({"font.family": "Arial", "font.size": 16, "text.color": FG, "axes.labelcolor": FG,
                     "xtick.color": FG, "ytick.color": FG, "axes.edgecolor": GRID, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID,
                     "grid.linewidth": 0.8, "axes.axisbelow": True, "legend.frameon": False})
W, H = 11.5, 4.6

def finish(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=200, facecolor="white")
    plt.close(fig)

def labels(ax, bars, fmt="{:.2f}", color=FG, size=14):
    for bar in bars:
        ax.annotate(fmt.format(bar.get_height()), (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=size, color=color)

families = ["One-Class\nSVM", "LOF\nfamily", "Gaussian\nmixture", "Auto-\nencoder", "PCA", "Isolation\nForest", "Linear\nregression", "Logistic\n(supervised)"]

# 1. Phase 1: AP on the old random row split
old = [0.728, 0.873, 0.874, 0.897, 0.872, 0.341, 0.844, 0.923]
fig, ax = plt.subplots(figsize=(W, H))
colors = [ACCENT] * 7 + [ACCENT2]
bars = ax.bar(families, old, color=colors, width=0.62)
labels(ax, bars)
ax.set(ylim=(0, 1.05), ylabel="Validation AP")
finish(fig, "c1_random_split_ap.png")

# 2. Duplicate shares
fig, ax = plt.subplots(figsize=(5.4, H))
x = np.arange(2); w = 0.36
b1 = ax.bar(x - w / 2 - 0.01, [17.3, 17.7], w, color=ACCENT, label="Normal")
b2 = ax.bar(x + w / 2 + 0.01, [76.6, 78.2], w, color=ACCENT2, label="DoS")
labels(ax, list(b1) + list(b2), fmt="{:.0f}%")
ax.set_xticks(x, ["Validation", "Test"]); ax.set(ylim=(0, 100), ylabel="Share of rows whose input\nalso occurs in training (%)")
ax.legend(loc="upper left", ncol=2)
finish(fig, "c2_duplicate_share.png")

# 3. Random split vs grouped split (phase 2, before any tuning on the new split)
grouped = [0.250, 0.445, 0.410, 0.505, 0.377, 0.121, 0.337, 0.535]
fig, ax = plt.subplots(figsize=(W, H))
x = np.arange(len(families)); w = 0.38
b1 = ax.bar(x - w / 2 - 0.01, old, w, color=MUTED, label="Random row split (leaky)")
b2 = ax.bar(x + w / 2 + 0.01, grouped, w, color=ACCENT, label="Grouped split, distinct inputs")
labels(ax, b2)
ax.axhline(0.056, color=FG, linewidth=1.2, linestyle=":", label="Random score (0.056)")
ax.set_xticks(x, families); ax.set(ylim=(0, 1.05), ylabel="Validation AP")
ax.legend(loc="upper left", ncol=3, fontsize=14)
finish(fig, "c3_split_effect.png")

# 4. Phase 3: before vs after per novelty family
nov = families[:7]
before = [0.499, 0.445, 0.410, 0.505, 0.377, 0.121, 0.337]
after = [0.697, 0.651, 0.618, 0.505, 0.407, 0.338, 0.348]
fig, ax = plt.subplots(figsize=(W, H))
x = np.arange(len(nov)); w = 0.38
ax.bar(x - w / 2 - 0.01, before, w, color=MUTED, label="End of phase 2")
b2 = ax.bar(x + w / 2 + 0.01, after, w, color=ACCENT, label="After phase 3 (accepted changes only)")
labels(ax, b2)
ax.set_xticks(x, nov); ax.set(ylim=(0, 0.85), ylabel="Validation AP (mean of 5 seeds)")
ax.text(3, after[3] + 0.11, "both ideas\nrejected", ha="center", fontsize=13, color=MUTED)
ax.legend(loc="upper right")
ax.text(-0.4, 0.80, "5 of 12 tested changes accepted", fontsize=16, fontweight="bold", color=FG)
finish(fig, "c4_phase3_gain.png")

# 5. One-Class SVM: AP against gamma (best nu per gamma, log1p inputs)
gamma = [0.0001, 0.001, 0.01, 0.1, 1, 2, 5, 10, 20]
ap = [0.1204, 0.1205, 0.1220, 0.1928, 0.4994, 0.5749, 0.6490, 0.6822, 0.6974]
fig, ax = plt.subplots(figsize=(6.0, H))
ax.plot(gamma, ap, color=ACCENT, linewidth=2.5, marker="o", markersize=8)
ax.set_xscale("log"); ax.set(ylim=(0, 0.8), xlabel="gamma (kernel narrowness)", ylabel="Validation AP")
ax.annotate("old grid edge\ngamma 1: 0.50", (1, 0.4994), xytext=(0.004, 0.55), fontsize=14, arrowprops=dict(arrowstyle="-", color=MUTED))
ax.annotate("selected\ngamma 20: 0.70", (20, 0.6974), xytext=(0.6, 0.73), fontsize=14, arrowprops=dict(arrowstyle="-", color=MUTED))
ax.grid(axis="x", visible=False)
finish(fig, "c5_svm_gamma.png")

# 6. Extra columns: supervised reference vs best novelty family
sets = ["13 base\ncolumns", "+ A\nloss, jitter", "+ B\nhandshake", "+ C\ncounters", "+ A + C", "+ A + B + C"]
sup = [0.5354, 0.6829, 0.5427, 0.7158, 0.8101, 0.8132]
svm = [0.6974, 0.6648, 0.6132, 0.3296, np.nan, np.nan]
fig, ax = plt.subplots(figsize=(W, H))
x = np.arange(len(sets)); w = 0.38
b1 = ax.bar(x - w / 2 - 0.01, sup, w, color=ACCENT2, label="Logistic regression (supervised reference)")
b2 = ax.bar(x[:4] + w / 2 + 0.01, svm[:4], w, color=ACCENT, label="One-Class SVM (best novelty family)")
labels(ax, list(b1) + list(b2))
for i in (4, 5):
    ax.text(x[i] + w / 2, 0.03, "not\ntested", ha="center", fontsize=13, color=MUTED)
ax.set_xticks(x, sets); ax.set(ylim=(0, 1.0), ylabel="Validation AP")
ax.legend(loc="upper left", ncol=2)
finish(fig, "c6_extra_columns.png")
print("charts written to", OUT)

# 7. Workflow: split -> 8 families -> (error analysis <-> targeted changes, repeated) -> test once
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
steps = [("Split", "grouped,\nNormal-only training"), ("8 families", "one score each,\ncompared by AP"),
         ("Error analysis", "who is missed at\n1% false alarms?"), ("Targeted changes", "one change,\naccept or reject"),
         ("Test", "once, with the\nchosen family")]
fig, ax = plt.subplots(figsize=(W, 3.6))
ax.set_xlim(0, 5); ax.set_ylim(0, 1.25); ax.axis("off")
for i, (head, text) in enumerate(steps):
    loop, final = i in (2, 3), i == 4
    ax.add_patch(FancyBboxPatch((i + 0.05, 0.08), 0.82, 0.74, boxstyle="round,pad=0.02,rounding_size=0.04",
                                facecolor=SURFACE, edgecolor=ACCENT if loop else (ACCENT2 if final else GRID),
                                linewidth=2.5 if (loop or final) else 1.2))
    ax.text(i + 0.46, 0.60, head, ha="center", va="center", fontsize=14.5, fontweight="bold", color=FG)
    ax.text(i + 0.46, 0.32, text, ha="center", va="center", fontsize=13, color=FG)
    if i < 4:
        ax.annotate("", xy=(i + 1.04, 0.45), xytext=(i + 0.88, 0.45), arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=2))
ax.add_patch(FancyArrowPatch((3.46, 0.84), (2.46, 0.84), connectionstyle="arc3,rad=0.55", arrowstyle="-|>",
                             mutation_scale=18, color=ACCENT, lw=2.2))
ax.text(2.96, 1.17, "repeat per family", ha="center", va="center", fontsize=14, color=ACCENT, fontweight="bold")
finish(fig, "c7_workflow.png")

# 8. How errors were measured: final One-Class SVM (gamma 20, nu 0.05) on validation, each distinct input once
H8 = {"bins": [-0.6217, -0.5464, -0.4711, -0.3958, -0.3205, -0.2452, -0.1699, -0.0946, -0.0193, 0.056, 0.1313, 0.2066, 0.282, 0.3573, 0.4326, 0.5079, 0.5832, 0.6585, 0.7338, 0.8091, 0.8844, 0.9597, 1.035, 1.1103, 1.1856, 1.2609, 1.3362, 1.4115, 1.4868, 1.5621, 1.6374, 1.7127, 1.788, 1.8633, 1.9386, 2.0139, 2.0892, 2.1645, 2.2398, 2.3151, 2.3904], "normal": [14, 109, 279, 498, 1031, 1570, 5543, 6114, 3356, 183, 99, 66, 48, 50, 35, 39, 28, 24, 24, 15, 24, 16, 12, 17, 21, 21, 19, 16, 12, 16, 10, 12, 8, 8, 13, 13, 11, 7, 10, 71], "dos": [0, 0, 0, 3, 13, 28, 37, 84, 59, 21, 33, 28, 19, 14, 10, 12, 10, 8, 10, 15, 9, 8, 11, 7, 5, 7, 8, 15, 18, 14, 16, 12, 14, 17, 13, 14, 6, 14, 25, 516], "cut": 1.4635}
fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(W, 4.9), gridspec_kw={"width_ratios": [1.25, 0.85, 1.25]})
edges = np.array(H8["bins"]); mid = (edges[:-1] + edges[1:]) / 2; wd = edges[1] - edges[0]
n, d = np.array(H8["normal"]), np.array(H8["dos"])
a1.bar(mid, 100 * n / n.sum(), wd * 0.95, color=MUTED, label="Normal")
a1.bar(mid, 100 * d / d.sum(), wd * 0.95, color=ACCENT2, alpha=0.75, label="DoS")
a1.axvline(H8["cut"], color=FG, lw=2, ls="--")
a1.text(H8["cut"] - 0.06, a1.get_ylim()[1] * 0.55, "cutoff =\n99th pct.\nof Normal", ha="right", va="center", fontsize=12)
a1.set(xlabel="anomaly score", ylabel="% of class"); a1.legend(loc="upper left", fontsize=12)
a1.set_title("1  One cutoff: 1% false alarms", fontsize=15, loc="left", color=FG)
a2.axis("off"); a2.set_xlim(0, 2); a2.set_ylim(0, 2.25)
cells = [(0, 1, "685", "caught", ACCENT), (1, 1, "468", "missed", ACCENT2), (0, 0, "195", "false alarms", ACCENT2), (1, 0, "19,267", "correct", MUTED)]
for x, y, num, lab, c in cells:
    a2.add_patch(plt.Rectangle((x + 0.04, y + 0.04), 0.92, 0.92, color=c, alpha=0.15))
    a2.text(x + 0.5, y + 0.58, num, ha="center", fontsize=17 if len(num) > 4 else 20, fontweight="bold", color=FG)
    a2.text(x + 0.5, y + 0.3, lab, ha="center", fontsize=12, color=FG)
a2.text(0.5, 2.06, "alert", ha="center", fontsize=12, color=MUTED); a2.text(1.5, 2.06, "no alert", ha="center", fontsize=12, color=MUTED)
a2.text(-0.06, 1.5, "DoS", ha="right", va="center", fontsize=12, color=MUTED); a2.text(-0.06, 0.5, "Normal", ha="right", va="center", fontsize=12, color=MUTED)
a2.set_title("2  Label every input", fontsize=15, loc="left", color=FG)
groups = [("Unseen protocol", 0, 198), ("TCP/FIN", 400, 781), ("HTTP", 264, 403), ("UDP/INT one-way", 65, 84)]
yy = np.arange(len(groups))[::-1]
a3.barh(yy, [100 * m / t for _, m, t in groups], 0.6, color=ACCENT2)
for yi, (_, m, t) in zip(yy, groups): a3.text(100 * m / t + 2, yi, f"{m} of {t}", va="center", fontsize=12)
a3.set_yticks(yy, [g[0] for g in groups], fontsize=12); a3.set(xlim=(0, 115), xlabel="missed DoS (% of group)")
a3.grid(axis="y", visible=False); a3.grid(axis="x", visible=True)
a3.set_title("3  Count per traffic group", fontsize=15, loc="left", color=FG)
finish(fig, "c8_error_groups.png")


def step_chart(name, steps, ylim):
    """Bars per step: AP after each idea; label = measured error -> idea; rejected steps hatched in grey."""
    fig, ax = plt.subplots(figsize=(W, H))
    x = np.arange(len(steps))
    for i, (label, value, accepted) in enumerate(steps):
        color = ACCENT if accepted else "white"
        bar = ax.bar(i, value, width=0.6, color=color, edgecolor=ACCENT if accepted else MUTED,
                     hatch=None if accepted else "//", linewidth=1.5)
        ax.text(i, value + 0.015, f"{value:.2f}" if isinstance(value, float) else value, ha="center", va="bottom", fontsize=15)
    ax.set_xticks(x, [s[0] for s in steps], fontsize=14)
    ax.set(ylim=ylim, ylabel="Validation AP")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor=ACCENT, label="accepted"), Patch(facecolor="white", edgecolor=MUTED, hatch="//", label="rejected")],
              loc="upper left", ncol=2)
    finish(fig, name)

step_chart("c9_best_case.png", [
    ("Start\n(grouped split)", 0.25, True),
    ("Best AP at grid edge\n→ gamma grid to 1", 0.50, True),
    ("DoS 0.16 from Normal\n→ gamma 20", 0.70, True),
    ("TCP/FIN still missed\n→ extra columns", 0.66, False)], (0, 0.85))
step_chart("c10_worst_case.png", [
    ("Start\n|residual|", 0.337, True),
    ("False alarms: uploads\n→ positive only", 0.257, False),
    ("Hits: less return\n→ negative only", 0.121, False),
    ("TCP/FIN as predicted\n→ four targets", 0.337, False)], (0, 0.5))

# 11. Shortcut check: all inputs vs inputs from positions that contain DoS
fam = ["Autoencoder", "Isolation\nForest", "Gaussian\nmixture"]
panels = [("All validation inputs", [0.505, 0.338, 0.571], [0.555, 0.383, 0.618]),
          ("Only subnets that contain DoS", [0.659, 0.587, 0.688], [0.637, 0.567, 0.718])]
fig, axes = plt.subplots(1, 2, figsize=(W, H), sharey=True)
for ax, (title, cur, new) in zip(axes, panels):
    x = np.arange(3); w = 0.36
    ax.bar(x - w / 2 - 0.01, cur, w, color=MUTED, label="current")
    b = ax.bar(x + w / 2 + 0.01, new, w, color=ACCENT, label="+ handshake times")
    labels(ax, b)
    ax.set_xticks(x, fam); ax.set_title(title, fontsize=17); ax.set_ylim(0, 0.85)
axes[0].set_ylabel("Validation AP"); axes[0].legend(loc="upper left", ncol=2, fontsize=14)
finish(fig, "c11_shortcut.png")

# 12. Test: missed DoS by group (One-Class SVM, frozen cutoff)
fig, ax = plt.subplots(figsize=(W, 2.3))
groups = [("Unseen protocol", 0, 136), ("All seen protocols", 254, 555), ("TCP/FIN", 223, 461), ("HTTP", 156, 257)]
names = [g[0] for g in groups][::-1]; rates = [100 * g[1] / g[2] for g in groups][::-1]
bars = ax.barh(names, rates, color=ACCENT2, height=0.6)
for bar, (n, k, t) in zip(bars, groups[::-1]):
    ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height() / 2, f"{k} of {t} missed", va="center", fontsize=14)
ax.set(xlim=(0, 100), xlabel="Missed DoS on test (%)"); ax.grid(axis="y", visible=False); ax.grid(axis="x", visible=True)
finish(fig, "c12_test_groups.png")

# 13. How the grouped split works (illustrative example rows, as in daten_split_erklaerung.md)
from matplotlib.patches import FancyBboxPatch, Rectangle
fig, ax = plt.subplots(figsize=(W, H))
ax.set_xlim(0, 12); ax.set_ylim(0, 6.2); ax.axis("off")
GROUP_COLORS = {7: ACCENT, 8: ACCENT2, 9: MUTED}
def row(x, y, text, group, label, crossed=False, w=3.3):
    ax.add_patch(Rectangle((x, y), w, 0.48, facecolor=SURFACE, edgecolor=GROUP_COLORS[group], linewidth=2))
    ax.text(x + 0.12, y + 0.24, text, va="center", fontsize=13, color=FG)
    ax.text(x + w - 0.12, y + 0.24, label, va="center", ha="right", fontsize=13, color=FG, fontweight="bold")
    if crossed:
        ax.plot([x, x + w], [y + 0.24, y + 0.24], color=FG, linewidth=1.5)
# step 1
ax.text(0.1, 5.85, "1  Group identical inputs", fontsize=16, fontweight="bold", color=FG)
rows = [("tcp http FIN 1000 B", 7, "Normal"), ("tcp http FIN 1000 B", 7, "Normal"),
        ("udp dns CON 146 B", 8, "DoS"), ("udp dns CON 146 B", 8, "DoS"), ("udp dns CON 146 B", 8, "DoS"),
        ("tcp - INT 200 B", 9, "Normal"), ("tcp - INT 200 B", 9, "DoS")]
for i, (text, g, lab) in enumerate(rows):
    row(0.1, 5.1 - i * 0.62, text, g, lab, crossed=(g == 9))
ax.text(1.75, 0.55, "group 9 has both labels:\nremoved everywhere", ha="center", fontsize=13, color=MUTED)
# step 2
ax.text(4.2, 5.85, "2  Split whole groups 60 / 25 / 15", fontsize=16, fontweight="bold", color=FG)
for j, (name, groups) in enumerate([("Train", [7]), ("Validation", [8]), ("Test", [])]):
    x = 4.2 + j * 1.25
    ax.add_patch(FancyBboxPatch((x, 1.3), 1.1, 4.1, boxstyle="round,pad=0.02,rounding_size=0.08", facecolor="white", edgecolor=GRID, linewidth=1.5))
    ax.text(x + 0.55, 5.05, name, ha="center", fontsize=13, fontweight="bold", color=FG)
    for k, g in enumerate(groups):
        n = 2 if g == 7 else 3
        for r in range(n):
            ax.add_patch(Rectangle((x + 0.15, 4.35 - r * 0.45), 0.8, 0.36, facecolor=GROUP_COLORS[g], edgecolor="white"))
        ax.text(x + 0.55, 4.35 - n * 0.45 + 0.1, f"group {g}", ha="center", fontsize=12, color=FG)
ax.text(4.2 + 2 * 1.25 + 0.55, 4.2, "other\ngroups", ha="center", fontsize=12, color=MUTED)
ax.text(6.0, 0.55, "all copies of an input stay together:\nno input in two partitions", ha="center", fontsize=13, color=MUTED)
# step 3
ax.text(8.3, 5.85, "3  Count each input once", fontsize=16, fontweight="bold", color=FG)
ax.text(8.3, 5.05, "Validation, group 8:", fontsize=13, color=FG)
for r in range(3):
    ax.add_patch(Rectangle((8.3, 4.35 - r * 0.45), 0.8, 0.36, facecolor=ACCENT2, edgecolor="white"))
ax.annotate("", xy=(9.95, 3.98), xytext=(9.25, 3.98), arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=2))
ax.add_patch(Rectangle((10.1, 3.8), 0.8, 0.36, facecolor=ACCENT2, edgecolor="white"))
ax.text(11.0, 3.98, "weight 3", va="center", fontsize=13, color=FG)
ax.text(8.3, 2.55, "Train, group 7:", fontsize=13, color=FG)
for r in range(2):
    ax.add_patch(Rectangle((8.3, 1.85 - r * 0.45), 0.8, 0.36, facecolor=ACCENT, edgecolor="white"))
ax.text(9.3, 1.65, "keeps both rows", va="center", fontsize=13, color=FG)
ax.text(10.05, 0.55, "repeats add weight, not evidence;\nweights kept for a per-flow view", ha="center", fontsize=13, color=MUTED)
finish(fig, "c13_grouped_split.png")

# 14. Thought experiment: a model that only recognises the 5 largest DoS groups (mean of 20 random runs, verified)
fig, axes = plt.subplots(1, 2, figsize=(W, H), sharey=True)
for ax, title, rand, top in [(axes[0], "Each distinct input once (our metric)", [0.057, 0.056], [0.063, 0.065]),
                             (axes[1], "Every row counted", [0.22, 0.26], [0.61, 0.71])]:
    x = np.arange(2); w = 0.36
    ax.bar(x - w / 2 - 0.01, rand, w, color=MUTED, label="Random scores")
    b = ax.bar(x + w / 2 + 0.01, top, w, color=ACCENT2, label="Knows only the 5 largest DoS groups")
    labels(ax, b)
    ax.set_xticks(x, ["Validation", "Test"]); ax.set_title(title, fontsize=17); ax.set_ylim(0, 0.85)
axes[0].set_ylabel("AP"); axes[0].legend(loc="upper left", fontsize=14)
finish(fig, "c14_five_groups.png")
