p = r"E:\A CODING\LoliCVi\work\loli_ref\libjsapi_bridge.so"
b = open(p, "rb").read()
i = -1
while True:
    i = b.find(b"global\x00", i + 1)
    if i < 0:
        break
    print("at", hex(i), repr(b[max(0, i - 60):i + 60]))
print("--- bridge ---")
j = b.find(b"bridge\x00")
print("at", hex(j), repr(b[max(0, j - 80):j + 80]))
print("--- RimeIme ---")
k = b.find(b"RimeIme\x00")
print("at", hex(k), repr(b[max(0, k - 60):k + 60]))
