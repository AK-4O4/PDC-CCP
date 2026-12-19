"""Generator: python generate.py --reg 235133 [--n N] [--out input.csv]
Seed = full Reg# (digits only). N defaults to (d+1)*200000, d = last digit of Reg#.
Records are packed into one integer each while shuffling to keep memory low."""
import argparse, random
from array import array


def generate(path, reg, n):
    assert n % 5 == 0
    S = n // 5
    rng = random.Random(int(reg))
    recs = array("q")
    for s in range(1, S + 1):
        cls = rng.randint(1, 20)
        for k in rng.sample(range(1, 41), 5):
            m = rng.randint(0, 100)
            recs.append((((s << 5 | cls) << 6 | k) << 7) | m)
    rng.shuffle(recs)
    with open(path, "w") as f:
        f.write("student_id,class_id,course_code,credit_hours,marks\n")
        buf = []
        for r in recs:
            m = r & 127; k = (r >> 7) & 63; cls = (r >> 13) & 31; s = r >> 18
            buf.append(f"{s},{cls},C{k:02d},{(k % 4) + 1},{m}\n")
            if len(buf) == 200000:
                f.write("".join(buf)); buf = []
        f.write("".join(buf))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reg", default="235133")
    ap.add_argument("--n", type=int)
    ap.add_argument("--out", default="input.csv")
    a = ap.parse_args()
    n = a.n or (int(a.reg[-1]) + 1) * 200000
    generate(a.out, a.reg, n)
    print("wrote", a.out, "N =", n)
