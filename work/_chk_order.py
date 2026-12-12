import re
p = r'E:\A CODING\LoliCVi\projects\randompic\pages\index\index.js'
s = open(p, encoding='utf-8').read()

i = s.find('gallerySchemeName: function')
print('schemeName:', repr(s[i:i+80]))
j = s.find('if (stage === 1) this.gallerySrc')
print('applyStage:', repr(s[j:j+70]))
print('order file,data,base64 :', "['file', 'data', 'base64']" in s)
print('stale order file,base64,data :', "['file', 'base64', 'data']" in s)
print('stale stage1=base64 :', "if (stage === 1) this.gallerySrc = 'base64://'" in s)
