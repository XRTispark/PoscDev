# -*- coding: utf-8 -*-
import glob,hashlib,os
target='455b1e4616d8e02f9af3563372ea0951'
hits=[]
for p in glob.glob(r'releases\**\*.amr',recursive=True)+glob.glob(r'work\**\*.amr',recursive=True):
    try:
        h=hashlib.md5(open(p,'rb').read()).hexdigest()
    except Exception: continue
    if h==target: hits.append(p)
print("MATCH:",hits)
print()
print("--- all fspatch amr ---")
for p in glob.glob(r'releases\**\*fspatch*',recursive=True):
    print(p, os.path.getsize(p), hashlib.md5(open(p,'rb').read()).hexdigest())
