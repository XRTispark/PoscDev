# loli video sync — quick entry
# Usage:
#   .\sync.ps1 plan        preview what would be synced (no download)
#   .\sync.ps1 sync 10     sync N landscape videos
#   .\sync.ps1 watch 30    keep syncing until N added
#   .\sync.ps1 list        show library
#   .\sync.ps1 check       check missing files
#   .\sync.ps1 clean       dry-run cleanup
#   .\sync.ps1 clean!      actually cleanup

param(
    [Parameter(Position = 0)][string]$Command = "",
    [Parameter(Position = 1)][string]$Count = "10"
)

$ErrorActionPreference = 'Stop'
$Py = "C:\Program Files\Thonny\python.exe"
if (-not (Test-Path $Py)) {
    $Py = (Get-Command python -ErrorAction SilentlyContinue).Source
}
if (-not $Py) { Write-Host "python not found" -ForegroundColor Red; exit 1 }

$env:PYTHONIOENCODING = 'utf-8'
$Tools = Join-Path $PSScriptRoot 'tools'

function Show-Usage {
    Write-Host ""
    Write-Host "loli video sync" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "  .\sync.ps1 plan         preview (no download)"
    Write-Host "  .\sync.ps1 sync  N      sync N landscape videos"
    Write-Host "  .\sync.ps1 watch N      keep going until N added"
    Write-Host "  .\sync.ps1 list         show library"
    Write-Host "  .\sync.ps1 check        check missing files"
    Write-Host "  .\sync.ps1 clean        dry-run cleanup"
    Write-Host "  .\sync.ps1 clean!       actually cleanup"
    Write-Host ""
}

switch ($Command.ToLower()) {
    'plan' {
        & $Py "$Tools\bili_sync.py" -s popular --limit 8 --landscape --plan
    }
    'sync' {
        & $Py "$Tools\bili_sync.py" -s popular --limit $Count --landscape --min-dur 30 --max-dur 900
    }
    'watch' {
        & $Py "$Tools\bili_watch.py" --target $Count --landscape --min-dur 30 --max-dur 900
    }
    'list' {
        & $Py "$Tools\bili_lib.py" list
    }
    'check' {
        & $Py "$Tools\bili_lib.py" check
    }
    'clean' {
        & $Py "$Tools\bili_lib.py" clean --dry
    }
    'clean!' {
        & $Py "$Tools\bili_lib.py" clean
    }
    default {
        Show-Usage
    }
}
