"""Serial reference version (one process, one thread): python serial.py input.csv outdir"""
import sys, time
from array import array
from common import *


def phase_records(d, S):
    """Grade every record; add per-student sums; count grades per course."""
    # per-student totals, index = student id (1..S); 4-byte ints keep memory small
    num = array("i", bytes(4 * (S + 1)))      # sum of (grade points x100) x credit hours
    den = array("i", bytes(4 * (S + 1)))      # sum of credit hours
    scls = bytearray(S + 1)                   # class id of each student
    dist = [0] * ((NCOURSES + 1) * 9)         # grade counters: index = course number * 9 + grade index
    gp, gi = MARK_GP, MARK_GIDX               # local names are faster than globals in the loop
    for s, cl, co, c, m in zip(d["sid"], d["cls"], d["course"], d["cr"], d["marks"]):
        num[s] += gp[m] * c                   # grade points x credit hours (whole number)
        den[s] += c                           # credit hours
        scls[s] = cl                          # same class on all 5 records of a student
        dist[co * 9 + gi[m]] += 1             # one more record with this grade in this course
    return num, den, scls, dist


def phase_gpa(num, den, scls, S):
    """GPA of every student, and the list of students of each class."""
    gpa = [0] * (S + 1)
    by_class = {c: [] for c in range(1, NCLASSES + 1)}
    for s in range(1, S + 1):
        gpa[s] = gpa_hundredths(num[s], den[s])   # GPA x100, rounded half up
        by_class[scls[s]].append(s)
    return gpa, by_class


def phase_rank(gpa, by_class):
    """Rank the students inside each class."""
    return {c: rank_class(l, gpa) for c, l in by_class.items() if l}


def process_serial(d):
    S = len(d["sid"]) // 5                    # 5 records per student
    t0 = time.perf_counter()                  # timer starts after the input is in memory
    num, den, scls, dist = phase_records(d, S)
    t1 = time.perf_counter()
    gpa, by_class = phase_gpa(num, den, scls, S)
    t2 = time.perf_counter()
    ranked = phase_rank(gpa, by_class)
    t3 = time.perf_counter()                  # timer stops before the files are written
    t = {"records": t1 - t0, "gpa": t2 - t1, "rank": t3 - t2, "total": t3 - t0}
    return S, gpa, ranked, dist, t


if __name__ == "__main__":
    d = load_input(sys.argv[1])
    nowrite = "--nowrite" in sys.argv          # skip writing files (used by bench_fresh.py)
    S, gpa, ranked, dist, t = process_serial(d)
    print(f"N={len(d['sid'])} serial processing time: {t['total']:.3f} s  {t}")
    if not nowrite:
        write_outputs(sys.argv[2], S, gpa, ranked, dist)
