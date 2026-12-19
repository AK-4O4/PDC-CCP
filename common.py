"""Shared helpers for the PDC CCP assignment (Parallel Result Processing).

All GPA arithmetic uses whole numbers only (grade points in hundredths), so
the serial and parallel versions give exactly the same answer.
"""
import os
from array import array

GRADES = ["A", "A-", "B+", "B", "B-", "C+", "C", "C-", "F"]       # order used in distribution.csv
GP100 = [400, 367, 333, 300, 267, 233, 200, 167, 0]               # grade points x 100 (whole numbers)
NCOURSES = 40                                                     # courses C01..C40
NCLASSES = 20                                                     # class ids 1..20
CREDITS = [0] + [(k % 4) + 1 for k in range(1, NCOURSES + 1)]     # credit hours of course Ck = (k mod 4) + 1


def _grade_index(m):
    """Map marks (0..100) to the index of the grade in GRADES."""
    if m >= 85: return 0      # A
    if m >= 80: return 1      # A-
    if m >= 75: return 2      # B+
    if m >= 70: return 3      # B
    if m >= 65: return 4      # B-
    if m >= 60: return 5      # C+
    if m >= 55: return 6      # C
    if m >= 50: return 7      # C-
    return 8                  # F


# lookup tables indexed by marks 0..100, so the main loop needs no if/else
MARK_GIDX = [_grade_index(m) for m in range(101)]     # marks -> grade index
MARK_GP = [GP100[g] for g in MARK_GIDX]               # marks -> grade points x 100


def load_input(path):
    """Read input.csv into compact typed arrays (keeps memory low)."""
    # one typed array per column: 'i' = 4 bytes (student id), 'b' = 1 byte (the other columns)
    sid, cls, course, cr, marks = (array("i"), array("b"), array("b"),
                                   array("b"), array("b"))
    a1, a2, a3, a4, a5 = (sid.append, cls.append, course.append,
                          cr.append, marks.append)
    with open(path) as f:
        f.readline()                                   # skip the header line
        for line in f:
            s, c, co, h, m = line.split(",")           # student_id,class_id,course_code,credit_hours,marks
            a1(int(s)); a2(int(c)); a3(int(co[1:])); a4(int(h)); a5(int(m))   # "C12" -> 12
    return {"sid": sid, "cls": cls, "course": course, "cr": cr, "marks": marks}


def gpa_hundredths(num, den):
    """Round-half-up of num/den to a whole number (num is in hundredths).
    Adding half of the divisor before integer division rounds .5 upwards."""
    return (2 * num + den) // (2 * den)


def rank_class(sids, gpa):
    """Sort the students of one class and give ranks (ties share, next skipped).

    sids : list of student ids in the class
    gpa  : anything indexable by student id giving GPA in hundredths
    Returns (sorted_sids, ranks) ordered by rank then student_id.
    """
    # one integer key per student: high GPA first (400 - gpa), then smaller student id first
    keys = [((400 - gpa[s]) << 24) | s for s in sids]
    keys.sort()
    out_s, out_r = [], []
    prev, r = -1, 0
    pos = 0
    for k in keys:
        pos += 1                    # position in the sorted list (1, 2, 3, ...)
        g = k >> 24                 # (400 - gpa); equal values mean equal GPA
        if g != prev:               # GPA changed: rank = position (so ranks 1, 2, 2, 4 for a tie)
            r = pos
            prev = g
        out_s.append(k & 0xFFFFFF)  # lower 24 bits = student id
        out_r.append(r)
    return out_s, out_r


def write_outputs(outdir, S, gpa, ranked, dist):
    """Write the 3 output files.
    gpa: indexable by sid (hundredths); ranked: {class: (sids, ranks)};
    dist: list indexed course*9+grade."""
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "gpa.csv"), "w") as f:
        f.write("student_id,gpa\n")
        # gpa 367 -> "3.67": whole part // 100, two decimals from % 100 (always 2 decimal places)
        f.write("".join(f"{s},{gpa[s] // 100}.{gpa[s] % 100:02d}\n"
                        for s in range(1, S + 1)))
    with open(os.path.join(outdir, "ranks.csv"), "w") as f:
        f.write("class_id,student_id,gpa,rank\n")
        for c in range(1, NCLASSES + 1):                  # sorted by class id
            if c not in ranked:
                continue
            sids, ranks = ranked[c]                       # already sorted by rank, then student id
            f.write("".join(f"{c},{s},{gpa[s] // 100}.{gpa[s] % 100:02d},{r}\n"
                            for s, r in zip(sids, ranks)))
    with open(os.path.join(outdir, "distribution.csv"), "w") as f:
        f.write("course_code,grade,count\n")
        for k in range(1, NCOURSES + 1):                  # C01..C40
            for g in range(9):                            # all 9 grades, even if the count is 0
                f.write(f"C{k:02d},{GRADES[g]},{dist[k * 9 + g]}\n")
