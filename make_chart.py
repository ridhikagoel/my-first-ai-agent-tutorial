"""
The one chart: an agent is a list of messages that grows by one entry each step
until the model answers with text instead of asking for a tool.

Draws scenario 01 (transcripts/01_wear_oslo.md). Run after demo.py:
    python3 make_chart.py  ->  outputs/message_array.png
"""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).parent / "outputs"

# (role, short label) in the order they land in `messages` for scenario 01.
ROWS = [
    ("system", "system prompt"),
    ("user", '"What should I wear in Oslo today?"'),
    ("assistant", "model → CALL get_weather({city: 'Oslo'})"),
    ("tool", "get_weather returns {temp_c: 0, cond: 'cloudy'}"),
    ("assistant", "model → text: \"It's 0°C and cloudy, dress warm…\""),
]

# which loop iteration added each row, and what the model did that step
STEPS = [
    (2, 3, "step 0: model asks for a tool  →  loop runs it, appends result, goes again"),
    (4, 4, "step 1: model answers with text  →  loop stops, returns it"),
]

COLORS = {
    "system": ("#ede9fe", "#7c3aed"),
    "user": ("#e8e8e8", "#666666"),
    "assistant": ("#fde68a", "#d97706"),
    "tool": ("#dbeafe", "#3b82f6"),
}

fig, ax = plt.subplots(figsize=(10.5, 5.6))
n = len(ROWS)
row_h = 0.82

for i, (role, label) in enumerate(ROWS):
    y = n - 1 - i
    fill, edge = COLORS[role]
    ax.add_patch(FancyBboxPatch(
        (0.02, y + (1 - row_h) / 2), 3.36, row_h,
        boxstyle="round,pad=0.02,rounding_size=0.06",
        linewidth=1.6, edgecolor=edge, facecolor=fill, mutation_aspect=0.35))
    ax.text(0.16, y + 0.5, f"[{i}]", fontsize=10, va="center", ha="left",
            fontweight="bold", color=edge)
    ax.text(0.52, y + 0.5, f"{role}", fontsize=10, va="center", ha="left",
            fontweight="bold", color=edge, family="monospace")
    ax.text(0.52, y + 0.5 - 0.28, label, fontsize=9, va="center", ha="left", color="#111")

# step brackets on the right
for lo, hi, text in STEPS:
    y_lo = n - 1 - hi
    y_hi = n - 1 - lo + 1
    ax.plot([3.5, 3.62, 3.62, 3.5], [y_lo + 0.1, y_lo + 0.1, y_hi - 0.1, y_hi - 0.1],
            color="#444", linewidth=1.2)
    ax.text(3.74, (y_lo + y_hi) / 2, text, fontsize=8.7, va="center", ha="left",
            color="#222", style="italic")

ax.text(0.02, n + 0.35,
        "An agent is this list, growing by one message per step",
        fontsize=13.5, fontweight="bold", ha="left")
ax.text(0.02, n + 0.02,
        "The loop appends and re-sends the whole list until the model replies with text instead of a tool call. "
        "That is the entire mechanism.",
        fontsize=9.2, ha="left", color="#444")

# legend
handles = [plt.Line2D([0], [0], marker="s", linestyle="", markersize=11,
                      markerfacecolor=COLORS[r][0], markeredgecolor=COLORS[r][1],
                      label=r) for r in ["system", "user", "assistant", "tool"]]
ax.legend(handles=handles, loc="upper right", frameon=False, fontsize=8.5, ncol=1,
          bbox_to_anchor=(1.0, 0.62))

ax.set_xlim(0, 8.6)
ax.set_ylim(-0.4, n + 0.9)
ax.axis("off")
plt.tight_layout()
OUT.mkdir(exist_ok=True)
plt.savefig(OUT / "message_array.png", dpi=150, bbox_inches="tight")
print(f"wrote {OUT / 'message_array.png'}")
