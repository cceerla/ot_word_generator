import sys
from pysat.examples.rc2 import RC2
from pysat.formula import WCNF
import word as wd
import wdencodings as ec


if len(sys.argv) < 2:
    # "cat" in english
    word_string = "kkat"
else:
    word_string = sys.argv[1]

print(f"Input string: {word_string}")

wd.read_lang_from_csvs("toy1")
wd1 = wd.Word(0, word_string)

encoding = WCNF()

ec.encode_MAX_s(encoding, wd1, ec.get_next_weight())
ec.encode_bad_neighbors_s(encoding, wd1,
                          "vowel", False,
                          "vowel", False,
                          ec.get_next_weight())
ec.encode_DEP(encoding, wd1, ec.get_next_weight())
for ftr in wd.ftr_indices.keys():
    ec.encode_ID(encoding, wd1, ftr, ec.get_next_weight())
    ec.encode_MAX_a(encoding, wd1, ftr, ec.get_next_weight())

print(encoding.to_dimacs())

with RC2(encoding) as rc2:
    i = 0
    for m in rc2.enumerate():
        print(f"cost: {rc2.cost}")
        retword = wd.Word(0, var=list(m))
        i = i + 1
        if i == 1:
            break
print("INPUT -----------------------------------")
print(wd1)
print("OUTPUT ----------------------------------")
print(retword)
