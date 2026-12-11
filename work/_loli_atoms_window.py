import json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
idx = json.load(open(r'E:\A CODING\LoliCVi\.analysis\atoms.json', encoding='utf-8'))['index.js.bin']
for lo,hi,title in [(3920,3960,'file:// / album / save'),(3600,3640,'image picker / base64'),(4490,4520,'gallery handler'),(5425,5460,'viewer save'),(3110,3145,'图库 mkdir scan'),(2550,2560,'desk icon 相册'),(2880,2935,'album list')]:
    print('\n===== %s [%d..%d] =====' % (title,lo,hi))
    for i in range(lo,min(hi,len(idx))):
        print('[%4d] %s' % (i, idx[i][:140].replace('\n','\\n')))
