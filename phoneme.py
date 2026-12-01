import csv

# TODO LIST ------------------------

# ----------------------------------

num_ftrs = 0
ftr_indices = dict()
ftr = dict()

def ftr_bool(f:str) -> bool:
    if f is 'm':
        return False
    elif f is 'l':
        return True
    else:
        # this is an error
        print(f"error in ftr_bool, ignoring {f}")
        return False

def setup(lang:str):
    # reminder of global keyword: 
    # https://www.freecodecamp.org/news/global-variable-in-python-non-local-python-variables/
    global num_ftrs
    global ftr_indices
    global phon_ftrs

    with open(f"languages/{lang}/phn-ftr.csv", newline='') as pf:
        phonemes = csv.reader(pf, delimiter = ",", quotechar="\"")
        feature_list = next(phonemes)[1:]
        for row in phonemes:
            ftr[row[0]] = list(map(ftr_bool, row[1:]))


    for i in range(len(feature_list)):
        ftr_indices[feature_list[i]] = i
    # reminder of global keyword: 
    # https://www.freecodecamp.org/news/global-variable-in-python-non-local-python-variables/
    num_ftrs = len(feature_list)
    

class Word:
    def __init__(self):
        self.acts = [] # list of lists of bools
        self.xsts = [] # same
        self.segs = [] # list of bools
        pass

    def from_string(cls, string):
        # convert using data read in from csv
        pass
