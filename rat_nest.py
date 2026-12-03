import sys
from pysat.examples.rc2 import RC2
from pysat.formula import WCNF
import phoneme as pn

# CONFIGURABLES ----------------------------------

# the number of slots added between each letter of the original IPA
# these slots are used for epenthesis, dipthongs, etc.
PADDING_SLOTS = 1
assert PADDING_SLOTS >= 0

# GLOBAL STATE -----------------------------------
ftr_ct = 0

# END DEFINES ------------------------------------

def empty_phon() -> tuple[dict,dict]:
    return ({"vowel": False, "alveolar": False,},
            {"vowel": False, "alveolar": False,}, )

# NOTE ABOUT STRINGTOFEATURES
# i'm thinking of an implementation that uses a .csv file as the input/output
# of features
# that's probably pretty extensible by a user interested in conlanging; all
# they have to do to add characters, change characters, add features, or change
# features' names is to edit the spreadsheet. 
# in that case, string_to_features would involve a lookup in the spreadsheet
# features can have a value of True (+), False (-), or None (nothing in the spreadsheet)

# word: a string of IPA characters
# returns a list of features, one per parsed phoneme
# --force skips bad characters instead of erroring when
# they're encountered
def string_to_features(string: str, force=False) -> [dict]:
    word = []
    for e in range(PADDING_SLOTS):
        word.append(empty_phon())
    ftr_ct = 2 * 2 # (2 features, * 2 for activation + existence)
    for c in string:
        if c == 'k':
            word.append(({"vowel": False, "alveolar": False,},
                         {"vowel": True, "alveolar": True,}, ))
        elif c == 'æ':
            word.append(({"vowel": True, "alveolar": None,},
                         {"vowel": True, "alveolar": False,}, ))
        elif c == 't':
            word.append(({"vowel": False, "alveolar": True,},
                         {"vowel": True, "alveolar": True,}, ))
        else:
            if force:
                pass
            else:
                raise Exception(f"unsupported input character: {c}")
        for e in range(PADDING_SLOTS):
            word.append(empty_phon())
    return word

# returns the number of the boolean variable
# that corresponds to the activation of that feature
# (the next variable will be the existence of that feature)
# features: dict of features
# pos: position in word (including padding)
# ftr: which feature
# exist: 0 if the feature itself, 1 if it's the existence marker
def feature_to_var(features:dict, pos:int, ftr:str, exist:int) -> int:
    #assert exist is 0 or exist is 1
    # total features*2 (for 2 lists, active + exists) * position
    # + 2 * index of feature (again, each feature occurs twice, once for each list)
    # + exist (offset for whether its activation or existence list) +
    # 1 (since variables are 1-indexed, not 0-indexed)
    print(f"f2v: {len(features)}*{pos}*2 + 2*{list(features.keys()).index(ftr)} + {exist} + 1")
    return (len(features)*pos*2 + list(features.keys()).index(ftr)*2 + exist + 1)

# sets a feature to True based on a variable
def decode_feature(word:[tuple[dict,dict]], var:int):
    var_cpy = var
    default = empty_phon()
    if (var < 0):
        setting = False
        var = var * -1
    else:
        setting = True
    var = var - 1 # offset for 1-indexing
    pos = var // (len(word[0]) * 2)
    var = var - (pos * len(word[0])*2)
    exist = var % 2
    var = var - exist
    ftr = var // 2
    # totally hard coded. this is a rats nest
    if ftr == 0:
        ftr_string = "vowel"
    else:
        ftr_string = "alveolar"
    word[pos][exist][ftr_string] = setting

    #print((var_cpy, pos, ftr, exist))

# im a little worried about this function ngl.
# not every feature combination needs to correspond to a character...
# the solver could create characters that are (a) complete nonsense or (b) a
# legit character, but not quite close enough to the version in the
# spreadsheet. i need to work out a way of converting these close-enough
# feature sets, or some sort of useful feedback to the user so they can fix it.
def features_to_string(word:[tuple[dict, dict]]) -> str:
    out = ""
    for letter in word:
        if letter[1]["vowel"] is True and letter[0]["vowel"] is True:
            out += "æ"
        else:
            if letter[1]["alveolar"] is True and letter[0]["alveolar"] is True:
                out += "t"
            elif letter[1]["alveolar"] is True:
                out += "k"
    return out

# FAITHFULNESS CONSTRAINTS ------------------------------------------------

# appends clauses to the supplied word, encoding the maximality faithfulness
# constraint (MAX)
def encode_MAX(encoding: WCNF,
               word:[tuple[dict, dict]], weight:int) -> None:
    i = 0
    for phn in word:
        # src: https://stackoverflow.com/questions/1663807
        for name, exists in zip(phn[1].keys(), phn[1].values()):
            if exists is True:
                encoding.append([feature_to_var(phn[1], i, name, 1)], weight=weight)
        i = i + 1


# encodes the dependent / don't epenthesize faithfulness constraint (DEP)
def encode_DEP(encoding: WCNF,
               word:[tuple[dict, dict]], weight:int) -> None:
    i = 0
    for phn in word:
        # src: https://stackoverflow.com/questions/1663807
        for name, exists in zip(phn[1].keys(), phn[1].values()):
            if exists is False:
                encoding.append([-feature_to_var(phn[1], i, name, 1)], weight=weight)
        i = i + 1

# encodes identical faithfulness constraint (IDENT F)
# feature is the integer index of the feature in the dict
def encode_IDENT(encoding: WCNF,
                 word:[tuple[dict, dict]], ftr:str, weight:int) -> None:
    i = 0
    for phn in word:
        # src: https://stackoverflow.com/questions/1663807
        if phn[1][ftr] is True:
            if phn[0][ftr] is True:
                encoding.append([
                    -feature_to_var(phn[1], i, ftr, 1),
                    feature_to_var(phn[1], i, ftr, 0),
                    ], weight=weight)
            elif phn[0][ftr] is False:
                encoding.append([
                    -feature_to_var(phn[1], i, ftr, 1),
                    -feature_to_var(phn[1], i, ftr, 0),
                    ], weight=weight)
        i = i + 1

# MARKEDNESS CONSTRAINTS ------------------------------------

def encode_bad_neighbors(encoding: WCNF, word:[tuple[dict, dict]],
                         ftr_l:str, val_l:bool, ftr_r:str, val_r:bool, weight:int):
    for i in range(len(word)-1): # -1 since we need room for j to come after
        for j in range(i+1, len(word)):
            if word[i][1][ftr_l] is True and word[i][0][ftr_l] is val_l:
                if word[j][1][ftr_r] is True and word[j][0][ftr_r] is val_r:
                    if val_l is True:
                        l_sign = -1
                    else:
                        l_sign = 1
                    if val_r is True:
                        r_sign = -1
                    else:
                        r_sign = 1
                    clause = [
                        -feature_to_var(word[0][1], i,   ftr_l, 1),
                        -feature_to_var(word[0][1], j, ftr_r, 1),
                        l_sign * feature_to_var(word[0][1], i,   ftr_l, 0),
                        r_sign * feature_to_var(word[0][1], j, ftr_r, 0),
                        ]
                    for k in range(i+1, j):
                        clause.append(
                            feature_to_var(word[0][1], k, ftr_l, 1)
                            )
                        clause.append(
                            feature_to_var(word[0][1], k, ftr_r, 1)
                            )
                    encoding.append(clause, weight=weight)
# -----------------------------------------------------------

if len(sys.argv) < 2:
    # "cat" in english
    word_string = "kæt"
else:
    word_string = sys.argv[1]

print(f"Input string: {word_string}")

word = string_to_features(word_string)
print(word)
print(f"Decoded string: {features_to_string(word)}")
wordlen = len(word)

encoding = WCNF()
print(type(encoding))

# ranking: IDENT(ALL) >> DEP >> MAX
encode_MAX(encoding, word, 5)
encode_bad_neighbors(encoding, word,
                     "vowel", False, "vowel", False, 3)

encode_DEP(encoding, word, 1)

for ftr in word[0][0].keys():
    encode_IDENT(encoding, word, ftr, 10)

print("RESULTS ------------------")

print(encoding)
print("--------------------------")
retword = []
for i in range(wordlen):
    retword.append(empty_phon())

with RC2(encoding) as rc2:
    i = 0
    for m in rc2.enumerate():
        print(f"cost: {rc2.cost}")
        for var in m:
            if var > 0:
                print(var, end=", ")
                decode_feature(retword, var)
        i = i + 1
        if i == 1:
            break
print(retword)
print(features_to_string(retword))

pn.setup("toy1")
print(pn.ftr)
