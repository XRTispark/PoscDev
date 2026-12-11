import json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
idx = json.load(open(r'E:\A CODING\LoliCVi\.analysis\atoms.json', encoding='utf-8'))['index.js.bin']
for lo,hi,title in [(7595,7620,'img src allowed'),(8155,8185,'find jpg enumeration'),(6905,6925,'ls -l'),(6050,6070,'data:image/jpeg'),(4900,4915,'find -type f'),(4870,4895,'local_path'),(3930,3935,'file:// ctx')]:
    print('\n===== %s [%d..%d] =====' % (title,lo,hi))
    for i in range(lo,min(hi,len(idx))):
        print('[%4d] %s' % (i, idx[i][:200].replace('\n','\\n')))
