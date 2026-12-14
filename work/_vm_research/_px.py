from PIL import Image
from collections import Counter
im = Image.open(r"E:\A CODING\LoliCVi\work\_vm_research\after_direct.png").convert("RGB")
c = Counter(im.getdata())
print("size", im.size, "unique colors", len(c))
for col,n in c.most_common(12): print("  ", col, n)