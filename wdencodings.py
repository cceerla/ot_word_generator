import sys
from pysat.examples.rc2 import RC2
from pysat.formula import WCNF
import word as wd

# starting weight
weight = 1
# multiplier between weights
# aka the number of conflicts of a lower tier that will be needed to
# overwhelm the next tier up. the weight is exponential wrt this
# but the bigger it is the safer you are from breaching the total domination
wgt_mult = 4

# -----------------------------------------------------------------
# HELPERS
# -----------------------------------------------------------------

# BAD API NOTE:
# indirect_neighbors wants features as INTS
# append_bad_seg wants features as STRINGS

# makes a clause satisfied if there is an interceding neighbor in any of the "rails"
def indirect_neighbors(
    clause:list[int], i:int, j:int, ftrtype:wd.FtrType, ftrs:list[int]):
    for k in range(i+1, j):
        for f in ftrs:
            clause.append(wd.ftrn_to_var(k, ftrtype, f))

def ftr_to_num(ftr:str) -> int:
    return wd.ftr_indices[ftr]

def varsign(v:bool) -> int:
    if v:
        # note -1 when v is true
        return -1
    else:
        return 1

# oopsy daisy! this function cant work for a slew of preceding features
# because those need to all be separate clauses :)
# i iterates from 0-s
# s is the index of the segment-- should loop thru every value
def append_bad_seg(clause:list[int], i: int, s:int, ftrs:list[str], vals:list[bool]):
    clause.append(-wd.ftrn_to_var(s, wd.FtrType.SEG, 0))
    ftrns = list(map(ftr_to_num, ftrs))
    print(f"appending i,s {i},{s} w {list(ftrns)}")
    # note: i is provided for us, since each i needs to be part of a new clause
    # for each feature (+ corr value) we care about
    for f, vs in zip(ftrns, map(varsign, vals)):
        # satisfied if NOT the bad feature
        clause.append(vs * wd.ftrn_to_var(i, wd.FtrType.ACT, f))
        # satisfied if no autoseg there
        clause.append(-wd.ftrn_to_var(i, wd.FtrType.XST, f))
    # also satisfied (veiled) if theres another autoseg in the way
    print(f"neighborveil inside append_bad_seg w/ {i}, {s+1}, XST, {list(ftrns)}")
    indirect_neighbors(clause, i, s+1, wd.FtrType.XST, ftrns)

# -----------------------------------------------------------------
# MISC
# -----------------------------------------------------------------
def get_next_weight():
    global weight
    weight = weight * wgt_mult
    return weight

# -----------------------------------------------------------------
# FAITHFULNESS
# -----------------------------------------------------------------

def encode_MAX_s(encoding: WCNF, word:wd.Word, weight:int) -> None:
    for i, seg in zip(range(len(word.act)), word.seg):
        if seg == True:
            encoding.append([wd.ftrn_to_var(i, wd.FtrType.SEG, 0)], weight=weight)

def encode_MAX_a(encoding: WCNF, word:wd.Word, feature:str, weight:int) -> None:
    f = wd.ftr_indices[feature]
    for i, xst in zip(range(len(word.act)), [x[f] for x in word.xst]):
            if xst == True:
                encoding.append([wd.ftrn_to_var(i, wd.FtrType.XST, f)], weight=weight)

def encode_MAX(encoding: WCNF, word:wd.Word, weight:int) -> None:
    encode_MAX_s(encoding, word, weight)
    for ftr in wd.ftr_indices.keys():
        encode_MAX_a(encoding, word, ftr, weight)

def encode_DEP_s(encoding: WCNF, word:wd.Word, weight:int) -> None:
    for i, seg in zip(range(len(word.act)), word.seg):
        if seg == False:
            encoding.append([-wd.ftrn_to_var(i, wd.FtrType.SEG, 0)], weight=weight)

def encode_DEP_a(encoding: WCNF, word:wd.Word, feature:str, weight:int) -> None:
    f = wd.ftr_indices[feature]
    for i, xst in zip(range(len(word.act)), [x[f] for x in word.xst]):
            if xst == False:
                encoding.append([-wd.ftrn_to_var(i, wd.FtrType.XST, f)], weight=weight)

def encode_DEP(encoding: WCNF, word:wd.Word, weight:int) -> None:
    encode_DEP_s(encoding, word, weight)
    for ftr in wd.ftr_indices.keys():
        encode_DEP_a(encoding, word, ftr, weight)

def encode_ID(encoding: WCNF, word:wd.Word, feature:str, weight:int) -> None:
    # useful guide on lists/slices:
    # https://railsware.com/blog/indexing-and-slicing-for-lists-tuples-strings-sequential-types/
    # https://stackoverflow.com/questions/14864922/in-python-list-comprehension-is-it-possible-to-access-the-item-index
    # (i ended up just messing with it in another file)
    f = wd.ftr_indices[feature]
    for i, act, xst in zip(
        range(len(word.act)), 
        [a[f] for a in word.act], # list comprehension to extract the feature from
        [x[f] for x in word.xst] # the lists of all features together
        ):
        if xst == True:
            if act == True:
                # NOTE: we dont encode anything relating to autosegment
                # max/dep here like we did in rat_nest.
                encoding.append([ wd.ftrn_to_var(i, wd.FtrType.ACT, f)], weight=weight)
            else:
                encoding.append([-wd.ftrn_to_var(i, wd.FtrType.ACT, f)], weight=weight)

# -----------------------------------------------------------------
# MARKEDNESS
# -----------------------------------------------------------------

def encode_bad_neighbors_a(
    encoding: WCNF, word:wd.Word,
    ftr_l:str, val_l:bool,
    ftr_r:str, val_r:bool,
    weight:int) -> None:

    f_l = wd.ftr_indices[ftr_l]
    f_r = wd.ftr_indices[ftr_r]
    s_l = -1 if val_l else 1 # left sign
    s_r = -1 if val_r else 1

    for i in range(len(word.act) - 1):
        for j in range(i+1, len(word.act)):
            clause = ([
                -wd.ftrn_to_var(i, wd.FtrType.XST, f_l),
                -wd.ftrn_to_var(j, wd.FtrType.XST, f_r),
                s_l * wd.ftrn_to_var(i, wd.FtrType.ACT, f_l),
                s_r * wd.ftrn_to_var(j, wd.FtrType.ACT, f_r),
                ])
            # encodes the fact that these neighbors dont have to be next to each other
            indirect_neighbors(encoding, i, j, wd.FtrType.XST, [f_l, f_r])
            encoding.append(clause, weight=weight)

def encode_bad_neighbors_s(
    encoding: WCNF, word:wd.Word,
    ftr_l:str, val_l:bool,
    ftr_r:str, val_r:bool,
    weight:int) -> None:
    
    for l in range(len(word.act) - 1):
        for r in range(l+1, len(word.act)):
            for i in range(l+1):
                for j in range(r+1):
                    clause = []
                    print(f"bad seg l {l} with autoseg i {i}")
                    append_bad_seg(clause, i, l, [ftr_l], [val_l])
                    print(clause)
                    indirect_neighbors(clause, l, r, wd.FtrType.SEG, [0])
                    print("bad neighbors")
                    print(clause)
                    print(f"bad seg r {r} with autoseg j {j}")
                    append_bad_seg(clause, j, r, [ftr_r], [val_r])
                    encoding.append(clause, weight=weight)
                    print(clause)
                    print("------------------------------------------------------------")

def encode_bad_triple_s(
    encoding: WCNF, word:wd.Word,
    ftr_l:str, val_l:bool,
    ftr_c:str, val_c:bool,
    ftr_r:str, val_r:bool,
    weight:int) -> None:

    for i in range(len(word.act) - 2):
        for j in range(i+1, len(word.act) - 1):
            for k in range(j+1, len(word.act)):
                clause = []
                append_bad_seg(clause, i, [ftr_l], [val_l])
                indirect_neighbors(clause, i, j, wd.FtrType.SEG, [0])
                append_bad_seg(clause, j, [ftr_c], [val_c])
                indirect_neighbors(clause, j, k, wd.FtrType.SEG, [0])
                append_bad_seg(clause, k, [ftr_r], [val_r])
                encoding.append(clause, weight=weight)


def encode_bad_coex_s(
    encoding: WCNF, word:wd.Word,
    ftrs:list[str], vals:list[bool],
    weight:int) -> None:

    for i in range(len(word.act)):
        clause = []
        append_bad_seg(clause, i, map(ftr_to_num, ftrs), vals)
        encoding.append(clause, weight=weight)
