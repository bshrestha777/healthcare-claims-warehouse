"""Draw docs/cost_per_member.png from the local warehouse. Run `make demo` first."""

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORS = {"HMO": "#257de0", "PPO": "#f47230", "HDHP": "#00b894"}
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
LABEL_GAP = 14  # smallest dollar distance between two end labels

with duckdb.connect("data/claims.duckdb", read_only=True) as con:
    rows = con.execute(
        "select plan_type, coverage_month, paid_pmpm "
        "from marts.mart_cost_per_member_month order by coverage_month"
    ).fetchall()

months = sorted({month for _, month, _ in rows})
series = {plan: [value for p, _, value in rows if p == plan] for plan in COLORS}

plt.rcParams["font.family"] = ["Inter", "DejaVu Sans"]
fig, ax = plt.subplots(figsize=(9, 4.6), dpi=200, facecolor="white")
fig.subplots_adjust(left=0.075, right=0.86, top=0.77, bottom=0.14)

for plan, values in series.items():
    ax.plot(values, color=COLORS[plan], linewidth=2, solid_capstyle="round", label=plan)
    ax.plot(len(values) - 1, values[-1], "o", color=COLORS[plan], ms=8, mec="white", mew=1.5)

previous = None
for plan in sorted(series, key=lambda p: series[p][-1]):
    value = series[plan][-1]
    y = value if previous is None else max(value, previous + LABEL_GAP)
    ax.text(len(months) - 0.87, y, f"{plan}  ${value:,.0f}", color=INK, va="center", fontsize=10.5)
    previous = y

ax.set_ylim(200, 400)
ax.set_yticks(range(200, 401, 50), [f"${tick}" for tick in range(200, 401, 50)])
ax.set_xticks(range(len(months)), [month.strftime("%b") for month in months])
ax.set_xlim(-0.15, len(months) - 1 + 0.05)
ax.grid(axis="y", color=GRID, linewidth=0.8)
ax.set_axisbelow(True)
ax.tick_params(length=0, colors=MUTED, labelsize=10)
ax.spines[:].set_visible(False)
ax.legend(
    loc="lower left", bbox_to_anchor=(-0.01, 1.0), ncols=3, frameon=False, fontsize=10,
    labelcolor=INK, handlelength=1.4, columnspacing=1.6, borderaxespad=0.2,
)  # fmt: skip
fig.text(
    0.03, 0.93, "Paid amount per member per month, by plan", color=INK, fontsize=14, weight=600
)
fig.text(0.03, 0.875, "January to June 2026. Synthetic data. The axis starts at $200.", color=MUTED)

fig.savefig("docs/cost_per_member.png")
