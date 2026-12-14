# -*- coding: utf-8 -*-
import json
a=json.load(open('work/_atoms_2156.json',encoding='utf-8'))
S=set(a)
methods="""showDiag closeDiag detectP5 selfCheck loadAll persist saveCustom applySource switchSource fetchImage
customHost failCustom showCustomLocal loadCustom fetchCustomPageCandidates startCustomCandidates
tryCustomCandidate recoverCustomPage fetchPhotoUrls fetchGifUrls searchKeyFor applySearchResults
loadSearchImage showSearchUrl pickSearchResult loadMoreSearchResults searchThumbError
toggleSearchMode selectAllSearch startBatchSave askSearchSave doSearchSave saveViaLocal saveFrom
saveAskNow saveAskWait saveAskCancel openFullscreen onFsImgLoad onFsImgError closeFullscreen
onStageClick stopFsAnim clampFs animateFs zoomIn zoomOut zoomReset
onFsTouchStart onFsTouchMove onFsTouchEnd
ensureUpdGuard fetchLatest checkUpdate downloadUpdate waitFile installUpdate
bingToday searchMoreBing toggleBingNoRepeat
askUploadLog doUploadLog uploadLogHttp updHttp""".split()
miss=[m for m in methods if m not in S]
print('methods',len(methods),'missing',miss)

data="""sourceIds curSource cfgMap curCfg imgUrl imgMeta loading busy diagShow diagLevel customUrl customCands customPos customPageTried customGen customKey customArmed bingIdx bingSeen bingSeenDay bingNoRepeat searchResults searchAllResults searchMoreRound searchKey searchIndex searchHost searchQ searchIsGif searchSource gifDownloading fsMsg searchSelectMode searchSelected searchSaveAsk searchSaveMode searchSaveItems searchSaveProgress remoteUrl bigUrl bigPath thumbPath localMs fallbackUrl fellBack imgKey waiting waitSec durHist durBigHist etaMs helpShow upgrading bigShown pendingThumb pendingBig saveAsk saveAfterBig saveDir fullscreen settingsShow logConfirm logBusy logResult logError logMode updOn updBusy updForced updVer updNotes updMsg updState updProgress upInfo upPath actionsCollapsed fsScale fsX fsY fsTimer fsDrag fsSuppress editingKey""".split()
miss2=[k for k in data if k not in S]
print('data',len(data),'missing',miss2)

# find transform region
idx=[i for i,t in enumerate(a) if t=='transform']
print('transform at',idx)
for i in idx:
    print('   ctx',a[i-4:i+6])
print('translate( at',[i for i,t in enumerate(a) if t.startswith('translate')][:5])
