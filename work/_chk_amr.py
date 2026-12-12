import zipfile, hashlib, os, json
cur = r'E:\A CODING\LoliCVi\projects\randompic\randompic.1.0.0.amr'
prev = os.path.join(os.environ['TEMP'], 'rp_before.amr')

for tag, p in (('CURRENT', cur), ('PREV(14:50)', prev)):
    z = zipfile.ZipFile(p)
    print(tag, os.path.basename(p), os.path.getsize(p), 'md5', hashlib.md5(open(p,'rb').read()).hexdigest()[:12])
    for n in z.namelist():
        d = z.read(n)
        print('   ', n, len(d), hashlib.md5(d).hexdigest()[:12])

z1 = zipfile.ZipFile(cur); z2 = zipfile.ZipFile(prev)
m1 = json.loads(z1.read('manifest.json')); m2 = json.loads(z2.read('manifest.json'))
print('manifest equal:', m1 == m2)
print('cert cur:', json.dumps(m1.get('cert'), ensure_ascii=False)[:200])
