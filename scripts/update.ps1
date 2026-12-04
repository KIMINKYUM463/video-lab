# 다른 PC에서 편집 시작 전에 실행: 최신 안정 버전(v* 태그)으로 맞추고 환경을 검사한다.
#   powershell -ExecutionPolicy Bypass -File scripts/update.ps1             # 최신 안정 버전
#   powershell -ExecutionPolicy Bypass -File scripts/update.ps1 -Version v0.1.0   # 특정 버전(롤백)
param([string]$Version = "")
$ErrorActionPreference = "Stop"
$lab = Split-Path $PSScriptRoot -Parent
Set-Location $lab
$log = Join-Path $lab "logs/update.log"
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
function Write-Log($m) { $line = "$(Get-Date -Format s) [$env:COMPUTERNAME] $m"; Write-Host $line; Add-Content -Encoding utf8 $log $line }

if (Test-Path "automation/state/runner.lock") { Write-Log "중단: 자율 연구/편집 작업이 실행 중 (automation/state/runner.lock). 끝난 뒤 다시 실행"; exit 1 }
$dirty = git status --porcelain --untracked-files=no
if ($dirty) { Write-Log "중단: 로컬 수정이 있음. 덮어쓰지 않는다. 커밋하거나 git stash 후 다시 실행`n$dirty"; exit 1 }

$before = (Get-Content VERSION -Raw).Trim()
try { git fetch --tags --quiet origin; Write-Log "GitHub 연결 OK" }
catch { Write-Log "GitHub 연결 실패 → 로컬 버전 $before 로 계속 (로컬 버전이 v* 태그면 편집 가능)"; }

if (-not $Version) { $Version = git tag --list "v*" --sort=-v:refname | Select-Object -First 1 }
if (-not $Version) { Write-Log "안정 버전 태그가 아직 없음. 현재 버전 $before 유지"; }
else {
  git -c advice.detachedHead=false checkout --quiet $Version
  Write-Log "엔진 $before → $((Get-Content VERSION -Raw).Trim()) ($Version)"
  Get-Content CHANGELOG.md -TotalCount 30
}

python -m pip install --quiet -r requirements.txt
python automation/lab.py env | Out-Null
python tests/test_vlab.py
if ($LASTEXITCODE -ne 0) { Write-Log "자기검증 실패 → 이전 버전으로 돌아가려면 -Version 에 이전 태그 지정"; exit 1 }
Write-Log "업데이트·검증 완료. 영상마다 사용한 엔진 버전은 VERSION 값을 기록할 것"
