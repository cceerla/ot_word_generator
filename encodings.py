import sys
from pysat.examples.rc2 import RC2
from pysat.formula import WCNF
import word as wd


# -----------------------------------------------------------------
# HELPERS
# -----------------------------------------------------------------

# makes a clause satisfied if there is an interceding neighbor in any of the "rails"
def indirect_neighbors(
    clause:list[int], i:int, j:int, ftrtype:wd.FtrType, ftrs:list[int]):
    for k in range(i+1, j):
        for f in ftrs:
            clause.append(ftrn_to_var(k, ftrtype, f))

def varsign(v:bool) -> int:
    (return -1) if v else (return 1)

def append_bad_seg(clause:list[int], s:int, ftrs:list[int], vals:list[bool]):
    clause = ([
        -ftrn_to_var(s, wd.FtrType.SEG, 0)
        ])
    val_signs = map(varsign, vals)
    for i in range(s):
        for f, vs in zip(ftrs, val_signs):
            clause.append(vs * ftrn_to_var(i, wd.FtrType.ACT, f))
        indirect_neighbors(clause, i, s, wd.FtrType.XST, ftrs)
#    for f, ftr, val in zip(range(wd.num_ftrs), ftrs, vals):
#        s_f = -1 if val else 1

# -----------------------------------------------------------------
# FAITHFULNESS
# -----------------------------------------------------------------

def encode_MAX_s(encoding: WCNF, word:wd.Word, weight:int) -> None:
    for i, seg in zip(range(len(word.act)), word.seg):
        if seg == True:
            encoding.append(wd.ftrn_to_var(i, wd.FtrType.SEG, 0), weight=weight)

def encode_MAX_a(encoding: WCNF, word:wd.Word, feature:str, weight:int) -> None:
    f = wd.ftr_indices[feature]
    for i, xst in zip(range(len(word.act)), [x[f] for x in word.xst]):
            if xst == True:
                encoding.append(wd.ftrn_to_var(i, wd.FtrType.XST, f), weight=weight)

def encode_MAX(encoding: WCNF, word:wd.Word, weight:int) -> None:
    encode_MAX_s(encoding, word, weight)
    for ftr in wd.ftr_indices.keys():
        encode_MAX_a(encoding, word, ftr, weight)

def encode_DEP_s(encoding: WCNF, word:wd.Word, weight:int) -> None:
    for i, seg in zip(range(len(word.act)), word.seg):
        if seg == False:
            encoding.append(-wd.ftrn_to_var(i, wd.FtrType.SEG, 0), weight=weight)

def encode_DEP_a(encoding: WCNF, word:wd.Word, feature:str, weight:int) -> None:
    f = wd.ftr_indices[feature]
    for i, xst in zip(range(len(word.act)), [x[f] for x in word.xst]):
            if xst == False:
                encoding.append(-wd.ftrn_to_var(i, wd.FtrType.XST, f), weight=weight)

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
    for (i, act, xst, in zip(
        range(len(word.act)), 
        [a[f] for a in word.act], # list comprehension to extract the feature from
        [x[f] for x in word.xst]) # the lists of all features together
        ):
        if xst == True:
            if act == True:
                # NOTE: we dont encode anything relating to autosegment
                # max/dep here like we did in rat_nest.
                encoding.append( wd.ftrn_to_var(i, wd.FtrType.ACT, f), weight=weight)
            else:
                encoding.append(-wd.ftrn_to_var(i, wd.FtrType.ACT, f), weight=weight)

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
                -ftrn_to_var(i, wd.FtrType.XST, f_l),
                -ftrn_to_var(j, wd.FtrType.XST, f_r),
                s_l * ftrn_to_var(i, wd.FtrType.ACT, f_l),
                s_r * ftrn_to_var(j, wd.FtrType.ACT, f_r),
                ])
            # encodes the fact that these neighbors dont have to be next to each other
            indirect_neighbors(encoding, i, j, wd.FtrType.XST, [f_l, f_r])
            encoding.append(clause, weight=weight)

def encode_bad_neighbors_s(
    encoding: WCNF, word:wd.Word,
    ftr_l:str, val_l:bool,
    ftr_r:str, val_r:bool,
    weight:int) -> None:
    
    for i in range(len(word.act) - 1):
        for j in range(i+1, len(word.act)):
            clause = []
            append_bad_seg(clause, i, [ftr_l], [val_l])
            indirect_neighbors(clause, i, j, wd.FtrType.SEG, [0])
            append_bad_seg(clause, j, [ftr_r], [val_r])
            encoding.append(clause, weight=weight)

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
    ftr_a:str, val_a:bool,
    ftr_b:str, val_b:bool,
    weight:int) -> None:

    f_a = wd.ftr_indices[ftr_a]
    f_b = wd.ftr_indices[ftr_b]
    s_a = -1 if val_a else 1
    s_b = -1 if val_b else 1
    
    for i in range(len(word.act)):
        for j in range(0, i):     # ftr a
            for k in range(0, i): # ftr b
                clause = ([
                    -ftrn_to_var(j, wd.FtrType.XST, f_a) # a as cant be there
                    s_a * ftrn_to_var(j, wd.FtrType.ACT, f_a) # a cant have bad val
                    -ftrn_to_var(k, wd.FtrType.XST, f_b) # b as cant be there
                    s_b * ftrn_to_var(k, wd.FtrType.ACT, f_b) # b bad val
                    -ftrn_to_var(i, wd.FtrType.SEG, 0) # or the seg cant be there!
                    ])
                indirect_neighbors(clause, j, i, wd.FtrType.XST, [f_a])
                indirect_neighbors(clause, k, i, wd.FtrType.XST, [f_b])
                encoding.append(clause, weight=weight)

