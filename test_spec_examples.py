from common import *
# GPA example from the assignment: 36.02 / 12 = 3.0017 -> 3.00
num = 367*2 + 400*3 + 267*4 + 0*1 + 300*2
assert gpa_hundredths(num, 12) == 300
# rank example: 3.90, 3.75, 3.75, 3.60 -> 1, 2, 2, 4
g = {1: 390, 2: 375, 3: 375, 4: 360}
assert rank_class([1, 2, 3, 4], g) == ([1, 2, 3, 4], [1, 2, 2, 4])
# half-up check: 2.675 style value must round up
assert gpa_hundredths(2675, 10) == 268
assert [CREDITS[k] for k in (1, 2, 3, 4)] == [2, 3, 4, 1]
print("spec examples OK")
