"""Independent slow check using the decimal module: python verify_reference.py input.csv outdir
Recomputes everything from the CSV text and compares with the serial output."""
import sys, csv
from decimal import Decimal, ROUND_HALF_UP
G = [(85,"A","4.00"),(80,"A-","3.67"),(75,"B+","3.33"),(70,"B","3.00"),(65,"B-","2.67"),
     (60,"C+","2.33"),(55,"C","2.00"),(50,"C-","1.67"),(0,"F","0.00")]
def grade(m):
    for lo, n, p in G:
        if m >= lo: return n, Decimal(p)
tot, cr, cl, dist = {}, {}, {}, {}
for r in csv.DictReader(open(sys.argv[1])):
    s = int(r["student_id"]); m = int(r["marks"]); h = int(r["credit_hours"])
    n, p = grade(m)
    tot[s] = tot.get(s, 0) + p * h; cr[s] = cr.get(s, 0) + h; cl[s] = int(r["class_id"])
    dist[(r["course_code"], n)] = dist.get((r["course_code"], n), 0) + 1
gpa = {s: (tot[s] / cr[s]).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) for s in tot}
ok = True
got = {int(a): b for a, b in (l.strip().split(",") for l in list(open(sys.argv[2] + "/gpa.csv"))[1:])}
ok &= all(str(gpa[s]) == got[s] for s in gpa)
rows = []
for c in sorted(set(cl.values())):
    mem = sorted((s for s in gpa if cl[s] == c), key=lambda s: (-gpa[s], s))
    # rank = 1 + number of students with a higher GPA
    from bisect import bisect_left
    neg = [-gpa[s] for s in mem]
    for s in mem:
        rows.append(f"{c},{s},{gpa[s]},{bisect_left(neg, -gpa[s]) + 1}")
ok &= rows == [l.strip() for l in list(open(sys.argv[2] + "/ranks.csv"))[1:]]
exp = [f"C{k:02d},{n},{dist.get((f'C{k:02d}', n), 0)}" for k in range(1, 41) for _, n, _ in G]
ok &= exp == [l.strip() for l in list(open(sys.argv[2] + "/distribution.csv"))[1:]]
print("REFERENCE CHECK:", "PASS" if ok else "FAIL")
