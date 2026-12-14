b = open(r"work\loli_ref\libjsapi_bridge.so","rb").read()
import re
i = b.find(b"openSystemVideo: path required")
print("err idx", i)
seg = b[i-1500:i+2500]
out=[]
for m in re.finditer(rb"[ -~]{6,}", seg):
    out.append(m.group().decode())
print("\n".join(out))
