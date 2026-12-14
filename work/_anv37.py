import glob,re,io,os
pat=re.compile(r's6pro_platform|s6_platform|addDesktop')
for p in glob.glob(r'**\*.py',recursive=True)+glob.glob(r'**\*.js',recursive=True)+glob.glob(r'**\*.json',recursive=True):
    if 'node_modules' in p: continue
    try: t=io.open(p,encoding='utf-8',errors='ignore').read()
    except Exception: continue
    if pat.search(t): print(p, len(t))
