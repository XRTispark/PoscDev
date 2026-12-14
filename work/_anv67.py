# -*- coding: utf-8 -*-
import zipfile,re,json,io
def strings(p):
    raw=open(p,'rb').read() if not p.endswith('.amr') else zipfile.ZipFile(p).read('app.js.bin')
    return raw
raw144=zipfile.ZipFile(r'C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr').read('app.js.bin')
raw2156=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr').read('app.js.bin')
def kw(raw,kw):
    return len(re.findall(re.escape(kw.encode()),raw))
kws=['penguard','makeDirs','copyFile','md5Hex','/userdisk/Pictures','savePath','downloadFile',
     'HPImageArchive','safebooru','nekos.life','image.so.com','otakugifs','thecatapi','pixiv.yuki.sh',
     'transformOrigin','fullscreen','searchResults','diag','updState','/api/logs','/api/updates',
     'selfCheck','detectP5','textEditFinished','FileShare','GIF','batchSave','customUrl']
print("%-22s %8s %8s"%("keyword","1.4.4","2.15.6"))
for k in kws:
    print("%-22s %8d %8d"%(k,kw(raw144,k),kw(raw2156,k)))
