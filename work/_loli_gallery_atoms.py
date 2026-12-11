import json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
idx = json.load(open(r'E:\A CODING\LoliCVi\.analysis\atoms.json', encoding='utf-8'))['index.js.bin']
# strings that look like shell commands used to enumerate files
for i,a in enumerate(idx):
    if any(k in a for k in ['find ','ls -','ls "','-type f','readdir','scandir','for f in','*.jpg','*.png','*.jpeg','*.webp','-printf','%f','%s','sort','head -n','tail -n','file://','data:image','toDataURL','getImageInfo','\.(jpg|png)']):
        print('[%4d] %s' % (i, a[:200].replace('\n','\\n')))
