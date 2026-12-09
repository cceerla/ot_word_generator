import csv
from enum import Enum

# TODO LIST ------------------------

# ----------------------------------

setup_complete = False

num_ftrs = 0
phon_offset = 0
ftr_indices = dict()
FtrType = Enum('FtrType', [('ACT',1),('XST',2),('SEG',3)])
act_of = dict()
xst_of = dict()
seg_of = dict()

mutex_ftrs = []

def read_lang_from_csvs(lang:str):
    # reminder of global keyword: 
    # https://www.freecodecamp.org/news/global-variable-in-python-non-local-python-variables/
    global setup_complete
    global num_ftrs
    global ftr_indices
    global act_of
    global xst_of
    global phon_offset
    
    # reading features/segment status for word encoding
    with open(f"languages/{lang}/phn-ftr.csv", newline='') as pf:
        phonemes = csv.reader(pf, delimiter = ",", quotechar="\"")
        headers = next(phonemes)
        if (headers[1] != "segment" and headers[1] != "Segment"):
            raise Exception("First feature row is not \"Segment\"")

        feature_list = headers[2:]
        for row in phonemes:
            seg_of[row[0]] = ftr_act(row[1])
            act_of[row[0]] = list(map(ftr_act, row[2:]))
            xst_of[row[0]] = list(map(ftr_xst, row[2:]))

    with open(f"languages/{lang}/phn-ftr.csv", newline='') as mu:
        # TODO: mutually exclusive features (such as alveolar/velar, etc.)
        pass

    for i in range(len(feature_list)):
        ftr_indices[feature_list[i]] = i
    # reminder of global keyword: 
    # https://www.freecodecamp.org/news/global-variable-in-python-non-local-python-variables/
    num_ftrs = len(feature_list)
    phon_offset = (num_ftrs * 2) + 1
    setup_complete = True
    
def ftr_act(f:str) -> tuple[bool,bool]:
    if f == "m" or f == "-" or f == "":
        return False
    # utterly bewildering: "is 'p'" doesn't work. must be "==" ???
    elif f == "p" or f == "+" or f == "`+":
        return True
    else:
        # this is an error
        print(f"error in ftr_bool, ignoring {f}")
        return False

def ftr_xst(f:str) -> tuple[bool,bool]:
    if (f == "m" or f == "-" 
        or f == "p" or f == "+" or f == "`+"):
        return True
    elif f == "":
        return False
    else:
        raise Exception(
            "Unsupported value in feature CSV; supported values are +/`+/p and -/m"
            )
        return False

class Word:
    def __init__(self, gap:int, string:str="", var:list[int]=[]):
        global num_ftrs
        global setup_complete
        global ftr_indices
        if not setup_complete:
            raise Exception("the setup() function must be run before initializing any Words in order to initialize global state.")
        # TODO
        # known bug: this error line doesnt account for var[]
        if string != "" and len(var) > 0:
            raise Exception("a Word must be initialized with either a string or three lists of features; not both.")
        self.act = [] # list of lists of bools
        self.xst = [] # same
        self.seg = [] # list of bools

        if (string != ""):
            # front padding
            for i in range(gap):
                self.act.append([False] * num_ftrs)
                self.xst.append([False] * num_ftrs)
                self.seg.append(False)
            for c in string:
                if not (c in act_of.keys()):
                    raise Exception(f"Words must only contain characters that have been given features with ftr-phn.csv. Bad character: {c} in {string}")
                self.act.append(act_of[c])
                self.xst.append(xst_of[c])
                self.seg.append(seg_of[c])
                # intermediate and end padding
                for i in range(gap):
                    self.act.append([False] * num_ftrs)
                    self.xst.append([False] * num_ftrs)
                    self.seg.append(False)
        elif len(var) > 0:
            absvar = list(map(abs,var))
            num_segs = max(absvar) // phon_offset + 1
            for i in range(num_segs):
                self.act.append(list([False] * num_ftrs))
                self.xst.append(list([False] * num_ftrs))
                self.seg.append(False)
            for v in var:
                self.set_ftr_from_var(v)
    
    def __repr__(self):
        string = ""
        for a, x, s in zip(self.act, self.xst, self.seg):
            string = (string + str(s) + "\n" 
                + str(a) + "\n" 
                + str(x) + "\n -- \n")
        return string

    def __str__(self):
        seq = ""
        feature_state = list([False] * num_ftrs)
        for i, act, xst, seg in zip(range(len(self.act)), self.act, self.xst, self.seg):
            for j, x in zip(range(num_ftrs), xst):
                if x:
                    feature_state[j] = act[j]
            if seg:
                seq = seq + list(act_of.keys())[list(act_of.values()).index(feature_state)]
        #return seq
        return seq + "\n" + self.__repr__()

    def set_ftr_from_var(self, var:int) -> None:
        if var > 0:
            val = True
        else:
            val = False
            var = var * -1
        var = var - 1 # deal with 1-indexing
    
        pos = var // phon_offset
        var = var % phon_offset
        if var >= 2 * num_ftrs:
            self.seg[pos] = val
        elif var >= 1 * num_ftrs:
            self.xst[pos][var - num_ftrs] = val
        else: # var < num_ftrs
            self.act[pos][var] = val

# end of class --------------------------------------

def ftrn_to_var(pos:int, exist:FtrType, ftr:int) -> int:
    global num_ftrs
    global phon_offset
    if exist == FtrType.ACT:
        ftr_offset = ftr
    elif exist == FtrType.XST:
        ftr_offset = ftr + num_ftrs
    else: # SEG
        ftr_offset = 2 * num_ftrs
    # +1 at the end b/c one-indexed. 0 is a reserved num in cnf
    return (pos * phon_offset) + ftr_offset + 1

def ftr_to_var(pos:int, exist:FtrType, ftr:str) -> int:
    if exist == FtrType.ACT:
        ftr_offset = ftr_indices[ftr]
    elif exist == FtrType.XST:
        ftr_offset = ftr_indices[ftr] + num_ftrs
    elif exist == FtrType.SEG:
        ftr_offset = 2 * num_ftrs
    # +1 at the end b/c one-indexed. 0 is a reserved num in cnf
    return (pos * phon_offset) + ftr_offset + 1

