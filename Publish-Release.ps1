param(
    [Parameter(Mandatory=$true)][string]$Version,
    [string]$Repository = "bugsy6776/ForeverHordeMarket"
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$App = Join-Path $Root "outputs\ForeverHordeMarket.exe"
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) { throw "Install GitHub CLI and sign in with: gh auth login" }
if (-not (Test-Path -LiteralPath $App)) { throw "Build outputs\ForeverHordeMarket.exe before publishing." }
$Tag = if ($Version.StartsWith("v")) { $Version } else { "v$Version" }
gh release create $Tag $App --repo $Repository --title "Forever Horde Market $Tag" --notes "Windows app update. Download ForeverHordeMarket.exe and run it." --latest
if ($LASTEXITCODE -ne 0) { throw "GitHub release creation failed." }
Write-Host "Published $Tag to $Repository. Connected apps can now check for this release."
