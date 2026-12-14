# -*- coding: utf-8 -*-
import io,re
lines=io.open(r'work\atoms_rp2156.txt',encoding='utf-8').read().splitlines()
A=[l.split('|',1)[1] for l in lines]
print("atoms",len(A))
S=set(A)
def chk(names,label):
    miss=[n for n in names if n not in S]
    print("%s: present %d/%d  missing=%s"%(label,len(names)-len(miss),len(names),miss[:12]))
chk("""sourceIds curSource cfgMap curCfg imgUrl imgMeta loading busy diagShow diagLevel customUrl customCands
customPos customPageTried customGen customKey customArmed bingIdx bingSeen bingSeenDay bingNoRepeat
searchResults searchAllResults searchMoreRound searchKey searchIndex searchHost searchQ searchIsGif
searchSource gifDownloading fsMsg searchSelectMode searchSelected searchSaveAsk searchSaveMode searchSaveItems
searchSaveProgress remoteUrl bigUrl bigPath thumbPath localMs fallbackUrl fellBack imgKey waiting waitSec
durHist durBigHist etaMs helpShow upgrading bigShown pendingThumb pendingBig saveAsk saveAfterBig saveDir
fullscreen settingsShow logConfirm logBusy logResult logError logMode updOn updBusy updForced updVer updNotes
updMsg updState updProgress upInfo upPath actionsCollapsed fsScale fsX fsY fsTimer fsDrag fsSuppress editingKey""".split(),"data keys")
chk("fsStageStyle fsZoomText fullscreen-layer fullscreen-img".split(),"fs render")
for kw in ['penguard','makeDirs','copyFile','md5Hex','statPath','runDetached','srvAlive','runUserScript']:
    print("  %-14s %d"%(kw,sum(1 for a in A if a==kw)))
