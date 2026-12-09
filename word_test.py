import word as wd

def varsign(v:bool) -> int:
    if v:
        return 1
    else:
        return -1

wd.read_lang_from_csvs("toy1")
wd1 = wd.Word(1, "kat")
print(f"num ftrs: {wd.num_ftrs}")
print(wd.ftr_indices)
print(f"len {len(wd1.act)}")
vars_set = []
for p, i in zip(wd1.act, range(len(wd1.act))):
    for f, j in zip(map(varsign, p), range(len(p))):
        vars_set.append(f * wd.ftrn_to_var(i, wd.FtrType.ACT, j))

for p, i in zip(wd1.xst, range(len(wd1.xst))):
    for f, j in zip(map(varsign, p), range(len(p))):
        vars_set.append(f * wd.ftrn_to_var(i, wd.FtrType.XST, j))

for p, i in zip(wd1.seg, range(len(wd1.act))):
        vars_set.append(varsign(p) * wd.ftrn_to_var(i, wd.FtrType.SEG, 0))

print(vars_set)

print("wd1:")
print(wd1)
print("wd2:")
wd2 = wd.Word(0, var=vars_set) 
print(wd2)

# Successfully encoding and decoding!
