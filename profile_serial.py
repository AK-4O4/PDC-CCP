import cProfile, pstats, sys
from common import load_input
from serial import process_serial
d = load_input(sys.argv[1])
cProfile.run("process_serial(d)", "serial.prof")
pstats.Stats("serial.prof").sort_stats("cumulative").print_stats(8)
