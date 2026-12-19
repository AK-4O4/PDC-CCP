import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
fig, ax = plt.subplots(figsize=(8, 5.2)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 10.4)
def box(x, y, w, h, t, c):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=c, ec="black"))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=8.5)
def arrow(x1, y1, x2, y2): ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="->"))
G, Y = "#cfe8cf", "#f6e3a6"
box(2.5, 9.2, 5, 0.9, "Read input.csv into memory (typed arrays)\nSERIAL - not timed", Y); arrow(5, 9.2, 5, 8.6)
box(1, 7.1, 8, 1.4, "PHASE 1 - parallel over record chunks (p workers)\ngrade each record, add grade points x credits per student (whole numbers),\ncount grades per course in the worker's own counters (no locks)", G)
arrow(5, 7.1, 5, 6.5); ax.text(5.2, 6.75, "WAIT: all 5 records of a student are spread over chunks", fontsize=8, style="italic")
box(1, 5.0, 8, 1.4, "PHASE 2 - parallel over student id ranges\nadd the p partial sums of each student, GPA = round-half-up(sum / credits),\ngroup students by class", G)
arrow(5, 5.0, 5, 4.4); ax.text(5.2, 4.65, "WAIT: ranking needs every GPA of the class", fontsize=8, style="italic")
box(1, 2.9, 8, 1.4, "PHASE 3 - parallel over the 20 classes\nsort by GPA (high first) then student id, give ranks (ties share, next skipped)", G)
arrow(5, 2.9, 5, 2.3)
box(1, 1.0, 8, 1.2, "Merge grade counters (p x 360 numbers), collect results   <- timer stops here\nThen write gpa.csv, ranks.csv, distribution.csv  SERIAL - not timed", Y)
ax.text(0.2, 0.3, "green = runs in parallel, yellow = serial", fontsize=8)
plt.tight_layout(); plt.savefig("dependency_diagram.png", dpi=160)
