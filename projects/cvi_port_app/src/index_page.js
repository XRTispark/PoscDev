// ===== CVI Port Tool - Pure JS version (no Vue) =====
// 使用 falcon 的基础 API 直接构建界面，无需 Vue 编译

// 常量
var CVI_SO_NAME = 'cvi_bridge.so'
var SO_KEY = 'libs/libjsapi_bridge.so'
var WORK_DIR = '/userdisk/cvi_port'
var SCAN_DIR = '/userdisk'

// 工具函数
function formatSize(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1024 / 1024).toFixed(2) + ' MB'
}

function shellExec(cmd) {
  return new Promise(function(resolve, reject) {
    try {
      $falcon.shell.exec(cmd, function(result) {
        if (result && result.code !== undefined) {
          resolve({
            code: result.code,
            stdout: result.stdout || '',
            stderr: result.stderr || ''
          })
        } else {
          resolve({ code: 0, stdout: String(result), stderr: '' })
        }
      })
    } catch (e) {
      try {
        var res = $falcon.shell.exec(cmd)
        resolve({ code: 0, stdout: String(res), stderr: '' })
      } catch (e2) {
        reject(e2)
      }
    }
  })
}

async function fileExists(path) {
  var r = await shellExec('test -f "' + path + '" && echo yes || echo no')
  return r.stdout.trim() === 'yes'
}

async function fileSize(path) {
  var r = await shellExec('wc -c < "' + path + '" 2>/dev/null')
  if (r.code === 0 && r.stdout) {
    return parseInt(r.stdout.trim())
  }
  return 0
}

async function md5File(path) {
  var r = await shellExec('md5sum "' + path + '" 2>/dev/null')
  if (r.code === 0 && r.stdout) {
    return r.stdout.split(' ')[0].trim()
  }
  return ''
}

async function scanAmrFiles(dir) {
  var files = []
  var r = await shellExec('find "' + dir + '" -maxdepth 2 -name "*.amr" -type f 2>/dev/null')
  if (r.code === 0 && r.stdout) {
    var lines = r.stdout.trim().split('\n')
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i].trim()
      if (line && line.endsWith('.amr')) {
        var szR = await shellExec('ls -la "' + line + '" 2>/dev/null')
        var sz = 0
        if (szR.stdout) {
          var parts = szR.stdout.trim().split(/\s+/)
          // 第 5 列通常是大小
          for (var j = 0; j < parts.length; j++) {
            var n = parseInt(parts[j])
            if (!isNaN(n) && n > 1000) {
              sz = n
              break
            }
          }
        }
        var name = line.split('/').pop()
        files.push({
          path: line,
          name: name,
          size: sz,
          sizeStr: formatSize(sz)
        })
      }
    }
  }
  files.sort(function(a, b) { return b.size - a.size })
  return files
}

async function analyzeAmr(filePath) {
  var result = {
    appName: '',
    appid: '',
    version: '',
    fileCount: 0,
    soArch: '未知',
    soSize: 0,
    soSizeStr: '',
    canPort: false,
    reason: '',
    soFiles: []
  }

  var tmpDir = WORK_DIR + '/analyze_tmp'
  await shellExec('rm -rf "' + tmpDir + '" && mkdir -p "' + tmpDir + '"')

  // 读取 manifest
  var manifestR = await shellExec('unzip -p "' + filePath + '" manifest.json 2>/dev/null')
  if (manifestR.code === 0 && manifestR.stdout && manifestR.stdout.indexOf('{') >= 0) {
    try {
      var jsonStr = manifestR.stdout
      if (jsonStr.charCodeAt(0) === 0xFEFF) {
        jsonStr = jsonStr.substring(1)
      }
      var m = JSON.parse(jsonStr)
      result.appName = m.appName || ''
      result.appid = m.appid || ''
      result.version = m.version || ''
      result.fileCount = m.cert ? Object.keys(m.cert).length : 0
    } catch (e) {
      result.reason = 'manifest 解析失败'
    }
  }

  // 列出 .so 文件
  var soListR = await shellExec('unzip -l "' + filePath + '" 2>/dev/null | grep "\.so"')
  if (soListR.code === 0 && soListR.stdout) {
    var lines = soListR.stdout.trim().split('\n')
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i].trim()
      if (line.indexOf('.so') >= 0 && line.indexOf('libs/') >= 0) {
        var parts = line.split(/\s+/)
        var fname = parts[parts.length - 1]
        if (fname && fname.endsWith('.so')) {
          result.soFiles.push(fname)
        }
      }
    }
  }

  // 检查 .so 架构
  if (result.soFiles.indexOf(SO_KEY) >= 0) {
    var soTmp = tmpDir + '/libjsapi_bridge.so'
    await shellExec('unzip -p "' + filePath + '" ' + SO_KEY + ' > "' + soTmp + '" 2>/dev/null')
    var exists = await fileExists(soTmp)
    if (exists) {
      var sz = await fileSize(soTmp)
      result.soSize = sz
      result.soSizeStr = formatSize(sz)

      // 读取 ELF 头第 5 字节
      var classR = await shellExec('head -c 5 "' + soTmp + '" | tail -c 1 | od -An -tu1')
      var eiClass = parseInt(classR.stdout.trim())
      if (eiClass === 1) {
        result.soArch = '32-bit (CVI, 无需移植)'
        result.canPort = false
        result.reason = '已经是 CVI 架构'
      } else if (eiClass === 2) {
        result.soArch = '64-bit (X7P)'
        if (result.soFiles.length === 1) {
          result.canPort = true
        } else {
          result.canPort = false
          result.reason = '有 ' + result.soFiles.length + ' 个原生库'
        }
      }
    }
  } else if (result.soFiles.length > 0) {
    result.canPort = false
    result.reason = '非标准原生库: ' + result.soFiles[0]
  } else {
    result.canPort = false
    result.reason = '未找到原生库'
  }

  await shellExec('rm -rf "' + tmpDir + '"')
  return result
}

async function portAmr(filePath, cviSoPath, onProgress, onLog) {
  var tmpDir = WORK_DIR + '/port_tmp'
  var outDir = WORK_DIR + '/output'

  await shellExec('rm -rf "' + tmpDir + '" && mkdir -p "' + tmpDir + '" && mkdir -p "' + outDir + '"')
  onLog('工作目录就绪')

  // 解压
  onProgress(10, '解压文件...')
  onLog('解压中...')
  await shellExec('unzip -o "' + filePath + '" -d "' + tmpDir + '" > /dev/null 2>&1')
  onLog('解压完成')

  // 读取 manifest
  onProgress(20, '读取 manifest...')
  var manifestPath = tmpDir + '/manifest.json'
  var catR = await shellExec('cat "' + manifestPath + '"')
  var manifest
  try {
    var jsonStr = catR.stdout
    if (jsonStr.charCodeAt(0) === 0xFEFF) {
      jsonStr = jsonStr.substring(1)
    }
    manifest = JSON.parse(jsonStr)
  } catch (e) {
    throw new Error('manifest 解析失败')
  }
  onLog('应用: ' + (manifest.appName || 'unknown'))

  // 校验文件
  onProgress(35, '校验文件...')
  var cert = manifest.cert || {}
  var certKeys = Object.keys(cert)
  var removed = 0

  for (var i = 0; i < certKeys.length; i++) {
    var fname = certKeys[i]
    var fpath = tmpDir + '/' + fname
    var exists = await fileExists(fpath)
    if (!exists) {
      delete cert[fname]
      removed++
      continue
    }
    var sz = await fileSize(fpath)
    if (sz !== cert[fname].size) {
      delete cert[fname]
      removed++
    }
  }

  if (removed > 0) {
    onLog('移除 ' + removed + ' 个不完整文件')
  } else {
    onLog(certKeys.length + ' 个文件全部通过')
  }

  manifest.cert = cert

  // 替换 .so
  onProgress(55, '替换 CVI .so...')
  var soDest = tmpDir + '/' + SO_KEY
  await shellExec('cp "' + cviSoPath + '" "' + soDest + '"')
  var cviSize = await fileSize(cviSoPath)
  var cviMd5 = await md5File(cviSoPath)
  manifest.cert[SO_KEY] = { size: cviSize, md5: cviMd5 }
  onLog('CVI .so 已替换: ' + formatSize(cviSize))

  // 写回 manifest
  onProgress(70, '更新 manifest...')
  var newManifest = JSON.stringify(manifest, null, 2)
  // 用 printf 写入，避免 echo 的引号问题
  await shellExec('printf \'%s\' \'' + newManifest.replace(/'/g, "'\\''") + '\' > "' + manifestPath + '"')
  onLog('manifest 已更新')

  // 重新打包
  onProgress(85, '重新打包...')
  var baseName = filePath.split('/').pop()
  var nameNoExt = baseName.replace('.amr', '')
  var outName = nameNoExt + '_cvi.amr'
  var outPath = outDir + '/' + outName

  await shellExec('rm -f "' + outPath + '"')
  await shellExec('cd "' + tmpDir + '" && zip -r "' + outPath + '" . > /dev/null 2>&1')
  onLog('打包完成')

  // 验证
  onProgress(95, '验证输出...')
  var outSz = await fileSize(outPath)
  onLog('输出大小: ' + formatSize(outSz))

  var verifyR = await shellExec('unzip -p "' + outPath + '" ' + SO_KEY + ' | md5sum')
  if (verifyR.stdout) {
    var vmd5 = verifyR.stdout.split(' ')[0].trim()
    if (vmd5 === cviMd5) {
      onLog('.so 校验通过 ✓')
    } else {
      throw new Error('.so 校验失败')
    }
  }

  onProgress(100, '完成!')

  // 移动到 userdisk 根目录
  var finalPath = SCAN_DIR + '/' + outName
  await shellExec('cp "' + outPath + '" "' + finalPath + '"')
  onLog('保存到: ' + finalPath)

  return {
    outputPath: finalPath,
    outputName: outName,
    outputSize: outSz,
    outputSizeStr: formatSize(outSz)
  }
}

// ===== 界面 =====
var currentView = 'list'
var fileList = []
var selectedFile = null
var analyzeResult = null
var canPort = false
var progress = 0
var currentStep = ''
var portLog = []
var portSuccess = false
var outputFile = ''
var outputSize = ''
var errorMsg = ''
var statusText = '就绪'

function updateView() {
  var root = $falcon.page.getRootView()
  // 简单起见，我们用 $falcon.navTo 或重新渲染
  // 实际 falcon 框架可能有自己的视图管理
  // 这里我们直接操作 DOM
}

// ===== 入口函数 =====
function main() {
  // 初始化工作目录
  shellExec('mkdir -p "' + WORK_DIR + '"').then(function() {
    // 复制 cvi_bridge.so 到工作目录
    var appSoPath = 'libs/' + CVI_SO_NAME
    var workSo = WORK_DIR + '/' + CVI_SO_NAME
    return shellExec('cp "' + appSoPath + '" "' + workSo + '" 2>/dev/null || echo "copy failed"')
  }).then(function() {
    return scanAmrFiles(SCAN_DIR)
  }).then(function(files) {
    fileList = files
    statusText = '找到 ' + files.length + ' 个 .amr 文件'
    // 渲染界面...
    return '就绪: ' + files.length + ' 个文件'
  }).catch(function(e) {
    return '错误: ' + e.message
  })
}

// 暴露给全局
globalThis.main = main
globalThis.__indexComponent = {
  name: 'index',
  data: function() {
    return {
      view: 'list',
      fileList: [],
      statusText: '就绪'
    }
  },
  methods: {
    scanFiles: function() {
      var self = this
      scanAmrFiles(SCAN_DIR).then(function(files) {
        self.fileList = files
      })
    }
  },
  mounted: function() {
    var self = this
    setTimeout(function() {
      self.scanFiles()
    }, 500)
  },
  // 简单的 render 函数（占位）
  render: function() {
    return null
  }
}
