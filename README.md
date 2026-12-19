# PDC (CS-426) Assignment 04 - Parallel Result Processing

Student: Muhammad Abdullah (ID 235133) | Reg# used as seed: 235133 (d = 3)
Language: Python 3.10+ (tested on Ubuntu under WSL) | Instructor: Dr. Umar Ishfaq

## What the program does
Reads exam records (input.csv) and calculates the grade of every record, the GPA of every student
(whole-number arithmetic, round half up), the rank of every student inside the class, and the grade
distribution per course. It writes gpa.csv, ranks.csv and distribution.csv.
The parallel version (multiprocessing, processes) gives exactly the same files as the serial version.

## Files
| File | Purpose |
|---|---|
| generate.py | Generator. Seed = full Reg#. Writes input.csv |
| size_rule.py | Applies the size rule (start (d+1) x 200,000, add 1,000,000 until serial time >= 2 s) |
| common.py | Grade table, credit hours, rounding, ranking, output writer |
| serial.py | Serial reference version |
| parallel.py | Parallel version (-p workers), 3 phases, per-worker counters, no locks; --phases shows time of each part, --mem shows peak memory |
| bench_fresh.py | Main benchmark: a NEW process for every run, 5 runs, interleaved, serial + 1, 2, 4, 8, 16 workers (16 = more than the 8 physical cores); median, speedup, efficiency, per-phase times, charts |
| bench.py | Second benchmark: all runs inside one Python process (kept to compare with bench_fresh.py) |
| profile_serial.py | cProfile of the serial version |
| counter_experiment.py | Locked shared counters vs separate counters |
| verify_reference.py | Slow independent check with the decimal module |
| test_spec_examples.py | Checks the examples given in the assignment |
| make_diagram.py | Draws the dependency diagram |

## Requirements (Ubuntu / WSL Ubuntu, at least 4 cores)
```
sudo apt update && sudo apt install -y python3 python3-pip time
pip install psutil matplotlib --break-system-packages
```
Linux only (the parallel version uses fork). input.csv is not uploaded, it is regenerated.

## Exact commands (replace REG with the full Reg#, digits only)
```
lscpu | egrep 'Model name|^CPU\(s\)|Thread|Core|Socket'     # CPU model and cores
python3 test_spec_examples.py                                # prints: spec examples OK
python3 size_rule.py --reg REG | tee size_rule_log.txt       # finds final N, writes input.csv
# to regenerate the same file later:
python3 generate.py --reg REG --n FINAL_N --out input.csv

python3 serial.py input.csv out_serial                       # serial reference, prints processing time
for p in 1 2 4 8; do
  python3 parallel.py input.csv out_p$p -p $p --phases
  diff -r out_serial out_p$p && echo "p=$p IDENTICAL"        # no diff output = identical
done

python3 profile_serial.py input.csv | tee profile_output.txt # profile of serial version
python3 counter_experiment.py | tee counter_output.txt       # lock vs separate counters
python3 bench_fresh.py input.csv | tee bench_fresh_output.txt # MAIN timing table: new process per run, 1,2,4,8 and 16 workers
python3 bench.py input.csv | tee bench_output.txt            # runs inside one process (for comparison)
python3 parallel.py input.csv out_p16 -p 16 && diff -r out_serial out_p16 && echo IDENTICAL   # oversubscribed run is also identical

/usr/bin/time -v python3 serial.py input.csv out_s 2>&1 | egrep "processing time|Maximum resident"
for p in 1 2 4 8; do python3 parallel.py input.csv out_m$p -p $p --mem; done | tee memory_output.txt

# optional slow independent check on a small file
python3 generate.py --reg REG --n 100000 --out small.csv
python3 serial.py small.csv small_out
python3 verify_reference.py small.csv small_out              # prints: REFERENCE CHECK: PASS
```
Only the processing phase is timed: after input.csv is in memory, before the output files are written.
Creating the processes and sending data to them is inside the timer.

## Design in short
- All arithmetic uses whole numbers (grade points x 100), so sums do not depend on order and the output is identical.
- Phase 1 (parallel over record chunks): grades, per-student partial sums, per-worker grade counters.
- Phase 2 (parallel over student id ranges): add partial sums, compute GPA, group by class.
- Phase 3 (parallel over classes): sort and rank.
- Data is kept in typed arrays and shared with the workers by fork; results go back through shared memory.

## My results (N = 4,800,000; AMD Ryzen 7 7730U, 8 cores / 16 threads; Ubuntu on WSL) - see results/
Main benchmark (bench_fresh.py: new process for every run, median of 5):

| Workers | Median time (s) | Speedup | Efficiency |
|---|---|---|---|
| Serial | 2.375 | 1.00 | 1.00 |
| 1 | 2.545 | 0.93 | 0.93 |
| 2 | 1.642 | 1.45 | 0.72 |
| 4 | 1.111 | 2.14 | 0.53 |
| 8 | 0.850 | 2.79 | 0.35 |
| 16 | 0.934 | 2.54 | 0.16 |

Target S(4) >= 2.0 reached (2.14). All output files identical to the serial files (diff) for 1, 2, 4, 8 and 16 workers.
Peak memory: 845 MB (sum of RSS, 8 workers), 293 MB (PSS). results/in_process_bench/ holds the first benchmark (bench.py, all runs in one process), which gave a lower speedup (S(4) = 1.62).
