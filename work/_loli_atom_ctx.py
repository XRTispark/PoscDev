import json
p = r"E:\A CODING\LoliCVi\.analysis\atoms.json"
atoms = json.load(open(p, encoding="utf-8"))["index.js.bin"]

def show(title, lo, hi):
    print("==== %s (%d..%d) ====" % (title, lo, hi))
    for i in range(max(0, lo), min(len(atoms), hi)):
        print(i, repr(atoms[i])[:160])

show("displayImageSrc 2848-2870", 2848, 2870)
show("photos/album 8560-8600", 8560, 8600)
show("src 1970-1990", 1970, 1990)
show("gallery pick 2465-2505", 2465, 2505)
show("openPhoto neighborhood 3120-3140", 3120, 3140)
