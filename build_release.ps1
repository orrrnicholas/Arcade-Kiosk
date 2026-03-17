Param(
    [string]$Version = "v1.0.0",
    [string]$OutputDir = "release"
)

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

if (!(Test-Path $OutputDir)) {
    New-Item -ItemType Directory -Path $OutputDir | Out-Null
}

$packageName = "Arcade-Kiosk-$Version"
$staging = Join-Path $OutputDir $packageName
$zipPath = Join-Path $OutputDir "$packageName.zip"

if (Test-Path $staging) { Remove-Item -Recurse -Force $staging }
if (Test-Path $zipPath) { Remove-Item -Force $zipPath }

New-Item -ItemType Directory -Path $staging | Out-Null

$includePaths = @(
    "main.py",
    "config.py",
    "requirements.txt",
    "run.bat",
    "run.sh",
    "README.md",
    "app",
    "docs",
    "pi",
    "game",
    "display",
    "audio",
    "hardware",
    "assets",
    "themes",
    "tickets"
)

foreach ($path in $includePaths) {
    if (Test-Path $path) {
        Copy-Item -Path $path -Destination $staging -Recurse -Force
    }
}

Compress-Archive -Path "$staging\*" -DestinationPath $zipPath -Force
Write-Host "Release package created: $zipPath"
