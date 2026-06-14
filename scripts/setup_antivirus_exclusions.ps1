<#
.SYNOPSIS
  Print antivirus exclusion instructions for this project.

.DESCRIPTION
  Avast and other AV tools often kill Python/uvicorn or break HTTPS (SSL errors).
  This script prints step-by-step Avast exclusions and optionally adds Windows Defender exclusions.

  Usage:
    .\scripts\setup_antivirus_exclusions.ps1
    .\scripts\setup_antivirus_exclusions.ps1 -AddDefenderExclusions
#>

param(
    [switch]$AddDefenderExclusions
)

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$VenvPath = Join-Path $ProjectRoot ".venv"
$ChromaPath = Join-Path $ProjectRoot "chroma_db"
$PythonExe = Join-Path $VenvPath "Scripts\python.exe"
$UvicornExe = Join-Path $VenvPath "Scripts\uvicorn.exe"

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host " AVAST ANTIVIRUS SETUP (read carefully)" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "1) Avast -> Menu -> Settings -> General -> Exceptions" -ForegroundColor Yellow
Write-Host "   Add these FOLDER exceptions:" -ForegroundColor Yellow
Write-Host "     $ProjectRoot"
Write-Host "     $VenvPath"
Write-Host "     $ChromaPath"
Write-Host ""
Write-Host "2) Avast -> Protection -> Core Shields -> Behavior Shield -> Exclusions" -ForegroundColor Yellow
Write-Host "   Add process/path exclusions for:" -ForegroundColor Yellow
if (Test-Path $PythonExe) { Write-Host "     $PythonExe" }
if (Test-Path $UvicornExe) { Write-Host "     $UvicornExe" }
Write-Host ""
Write-Host "3) If you see SSL / CERTIFICATE_VERIFY_FAILED errors:" -ForegroundColor Yellow
Write-Host "   Avast -> Protection -> Core Shields -> Web Shield -> Settings" -ForegroundColor Yellow
Write-Host "   Temporarily disable 'Enable HTTPS scanning' while developing" -ForegroundColor Yellow
Write-Host ""
Write-Host "4) Check Virus Chest for quarantined python.exe or chroma_db files" -ForegroundColor Yellow
Write-Host "   Restore them and choose 'Add exception'" -ForegroundColor Yellow
Write-Host ""
Write-Host "Full guide: scripts\AVAST_SETUP.txt" -ForegroundColor Green
Write-Host ""

if (-not $AddDefenderExclusions) {
    Write-Host "Optional: re-run with -AddDefenderExclusions (requires Admin) for Windows Defender." -ForegroundColor DarkGray
    exit 0
}

function Add-DefenderExclusionSafe {
    param([string]$Type, [string]$Value)

    try {
        if ($Type -eq "Path") {
            Add-MpPreference -ExclusionPath $Value | Out-Null
        } else {
            Add-MpPreference -ExclusionProcess $Value | Out-Null
        }
        Write-Host "  [OK] Defender ${Type}: $Value" -ForegroundColor Green
    } catch {
        Write-Host "  [SKIP] Defender ${Type} failed: $Value" -ForegroundColor Yellow
    }
}

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator
)

if (-not $isAdmin) {
    Write-Host "Windows Defender exclusions skipped (not running as Administrator)." -ForegroundColor Yellow
    Write-Host "Right-click PowerShell -> Run as administrator, then:" -ForegroundColor Yellow
    Write-Host "  .\scripts\setup_antivirus_exclusions.ps1 -AddDefenderExclusions"
    exit 0
}

Write-Host "Adding Windows Defender exclusions..." -ForegroundColor Cyan
Add-DefenderExclusionSafe -Type "Path" -Value $ProjectRoot
Add-DefenderExclusionSafe -Type "Path" -Value $VenvPath
Add-DefenderExclusionSafe -Type "Path" -Value $ChromaPath
if (Test-Path $PythonExe) { Add-DefenderExclusionSafe -Type "Process" -Value $PythonExe }

Write-Host ""
Write-Host "Done. Restart Cursor, then run uvicorn." -ForegroundColor Green
