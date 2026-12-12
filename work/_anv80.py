# -*- coding: utf-8 -*-
import importlib.util,zipfile
spec=importlib.util.spec_from_file_location("q",r"tools\analyze\qjs_atoms_v2.py")
q=importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
at,_,_,_=q.parse(zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr').read('app.js.bin'))
A=set(at)
names="""showDiag closeDiag detectP5 selfCheck loadAll persist saveCustom applySource switchSource fetchImage
customHost failCustom showCustomLocal loadCustom fetchCustomPageCandidates startCustomCandidates tryCustomCandidate
recoverCustomPage fetchPhotoUrls fetchGifUrls searchKeyFor applySearchResults loadSearchImage showSearchUrl
pickSearchResult loadMoreSearchResults searchThumbError toggleSearchMode selectAllSearch startBatchSave
askSearchSave doSearchSave saveViaLocal saveFrom saveAskNow saveAskWait saveAskCancel openFullscreen
onFsImgLoad onFsImgError closeFullscreen onStageClick stopFsAnim clampFs animateFs zoomIn zoomOut zoomReset
onFsTouchStart onFsTouchMove onFsTouchEnd ensureUpdGuard fetchLatest checkUpdate downloadUpdate waitFile
installUpdate bingToday searchMoreBing toggleBingNoRepeat askUploadLog doUploadLog uploadLogHttp updHttp""".split()
missing=[n for n in names if n not in A]
print("method atoms present",len(names)-len(missing),"/",len(names))
print("missing:",missing)
dk="""sourceIds curSource cfgMap curCfg imgUrl imgMeta loading busy diagShow diagLevel customUrl customCands
customPos customPageTried customGen customKey customArmed bingIdx bingSeen bingSeenDay bingNoRepeat
searchResults searchAllResults searchMoreRound searchKey searchIndex searchHost searchQ searchIsGif
searchSource gifDownloading fsMsg searchSelectMode searchSelected searchSaveAsk searchSaveMode searchSaveItems
searchSaveProgress remoteUrl bigUrl bigPath thumbPath localMs fallbackUrl fellBack imgKey waiting waitSec
durHist durBigHist etaMs helpShow upgrading bigShown pendingThumb pendingBig saveAsk saveAfterBig saveDir
fullscreen settingsShow logConfirm logBusy logResult logError logMode updOn updBusy updForced updVer updNotes
updMsg updState updProgress upInfo upPath actionsCollapsed fsScale fsX fsY fsTimer fsDrag fsSuppress editingKey""".split()
dm=[n for n in dk if n not in A]
print("data keys present",len(dk)-len(dm),"/",len(dk)); print("missing:",dm)
