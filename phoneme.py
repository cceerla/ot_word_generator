import csv

# TODO LIST ------------------------

# ----------------------------------

setup_complete = False
num_ftrs = 0
ftr_indices = dict()
act_of = dict()
xst_of = dict()
seg_of = dict()
mutexes = []

def read_lang_from_csvs(lang:str):
    # reminder of global keyword: 
    # https://www.freecodecamp.org/news/global-variable-in-python-non-local-python-variables/
    global setup_complete
    global num_ftrs
    global ftr_indices
    global act_of
    global xst_of
    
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
    def __init__(self, gap:int, string:str="", act:list[list]=[], xst:list[list]=[], seg:list[bool]=[]):
        global num_ftrs
        global setup_complete
        if not setup_complete:
            raise Exception("the setup() function must be run before initializing any Words in order to initialize global state.")
        if (string != "" and len(act)+len(xst)+len(seg) > 0):
            raise Exception("a Word must be initialized with either a string or three lists of features; not both.")
        self.act = act # list of lists of bools
        self.xst = xst # same
        self.seg = seg # list of bools
        if (string != ""):
            # front padding
            for i in range(gap):
               act.append([False] * num_ftrs)
               xst.append([False] * num_ftrs)
               seg.append(False)
            for c in string:
               act.append(act_of[c])
               xst.append(xst_of[c])
               seg.append(seg_of[c])
               # intermediate and end padding
               for i in range(gap):
                   act.append([False] * num_ftrs)
                   xst.append([False] * num_ftrs)
                   seg.append(False)
