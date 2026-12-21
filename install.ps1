[CmdletBinding()]
param([string]$Python = 'python', [string]$SkillRoot, [switch]$Update)
$ErrorActionPreference = 'Stop'
if (!$SkillRoot) {
    $homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
    $SkillRoot = Join-Path $homeDir 'skills'
}
$dest = Join-Path $SkillRoot 'fl-studio-remake'
if ((Test-Path $dest) -and !$Update) { throw 'Already installed. Review local changes before using -Update.' }
if (!(Get-Command ffmpeg -ErrorAction SilentlyContinue)) { throw 'Install FFmpeg and add to PATH.' }
function Invoke-CheckedPython($exe, [string[]]$argv) {
    & $exe @argv
    if ($LASTEXITCODE) { throw "Python failed ($LASTEXITCODE)" }
}
Invoke-CheckedPython $Python @('-c','import sys; assert sys.version_info >= (3,10)')
$src = Join-Path $PSScriptRoot 'fl-studio-remake'
if ([IO.Path]::GetFullPath($src) -eq [IO.Path]::GetFullPath($dest)) { throw 'Run from a separate checkout' }
New-Item -ItemType Directory -Force -Path $dest | Out-Null
foreach ($item in 'SKILL.md','requirements.txt','references','agents','scripts') {
    Copy-Item -LiteralPath (Join-Path $src $item) -Destination $dest -Recurse -Force -Exclude '*.onnx','__pycache__','*.pyc'
}
$venv = Join-Path (Split-Path $SkillRoot -Parent) 'fl-remake-env'
Invoke-CheckedPython $Python @('-m','venv',$venv)
$exe = Join-Path $venv 'Scripts/python.exe'
Invoke-CheckedPython $exe @('-m','pip','install','-r',(Join-Path $dest requirements.txt))
Invoke-CheckedPython $exe @((Join-Path $dest 'scripts/fetch_model.py'))
Write-Output "Python: $exe"
Write-Output "Skill: $dest"
