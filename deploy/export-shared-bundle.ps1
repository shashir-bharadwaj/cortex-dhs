<#
.SYNOPSIS
  Exports the Cortex DHS images + run scripts to a shared folder, so any user
  on this machine can run the app with start.bat (no source code needed).

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File deploy\export-shared-bundle.ps1 -Build
  powershell -ExecutionPolicy Bypass -File deploy\export-shared-bundle.ps1 -Target D:\Shared\cortex-dhs
#>
param(
  [string]$Target = "C:\Shared\cortex-dhs",
  [switch]$Build   # rebuild the images from the current code first
)
$ErrorActionPreference = "Stop"
$repo   = Split-Path -Parent $PSScriptRoot
$bundle = Join-Path $PSScriptRoot "shared-bundle"
$images = @("cortex-dhs-prod-backend:latest", "cortex-dhs-prod-frontend:latest", "postgres:15")

docker info *> $null
if ($LASTEXITCODE -ne 0) { throw "Docker is not running (or another user's Docker Desktop is active)." }

if ($Build) {
  Write-Host "Building images from $repo ..."
  docker compose -f (Join-Path $repo "docker-compose.prod.yml") --profile simulator build
  if ($LASTEXITCODE -ne 0) { throw "Image build failed." }
}

foreach ($img in $images) {
  docker image inspect $img *> $null
  if ($LASTEXITCODE -ne 0) { throw "Image $img not found. Run with -Build (or 'docker pull postgres:15')." }
}

$imgDir = Join-Path $Target "images"
New-Item -ItemType Directory -Force -Path $imgDir | Out-Null

# Save to a temp name first so a half-written tar never replaces a good one.
$tar = Join-Path $imgDir "cortex-dhs-images.tar"
Write-Host "Saving images to $tar ..."
docker save -o "$tar.tmp" @images
if ($LASTEXITCODE -ne 0) { Remove-Item "$tar.tmp" -ErrorAction SilentlyContinue; throw "docker save failed." }
Move-Item -Force "$tar.tmp" $tar

# Image IDs let start.bat tell whether a user's Docker already has this bundle.
$ids = ($images[0..1] | ForEach-Object { docker image inspect $_ --format "{{.Id}}" }) -join " "
[IO.File]::WriteAllText((Join-Path $imgDir "IMAGE_IDS.txt"), $ids + "`r`n")

$commit = (git -C $repo log -1 --format="%h %s" 2>$null)
$dirty  = if (git -C $repo status --porcelain 2>$null) { " (+ uncommitted changes)" } else { "" }
$info = "Code version : $commit$dirty`r`nExported     : $(Get-Date -Format 'yyyy-MM-dd HH:mm') by $env:USERNAME`r`n"
[IO.File]::WriteAllText((Join-Path $imgDir "VERSION.txt"), $info)

# Copy run files with Windows line endings (cmd.exe needs CRLF for labels/goto).
Get-ChildItem $bundle -File | ForEach-Object {
  $text = [IO.File]::ReadAllText($_.FullName) -replace "`r?`n", "`r`n"
  [IO.File]::WriteAllText((Join-Path $Target $_.Name), $text)
}

# Everyone signed in may read and run the bundle, but only admins and the
# exporting user may change it (C:\ otherwise lets all users modify subfolders,
# so anyone could alter start.bat that others then run).
$me = [Security.Principal.WindowsIdentity]::GetCurrent().Name
icacls $Target /inheritance:r /grant:r "*S-1-5-18:(OI)(CI)F" "*S-1-5-32-544:(OI)(CI)F" "${me}:(OI)(CI)F" "*S-1-5-32-545:(OI)(CI)RX" /Q | Out-Null
icacls "$Target\*" /reset /T /Q | Out-Null   # contents inherit exactly the folder's rules

$sizeMb = [math]::Round((Get-Item $tar).Length / 1MB)
Write-Host ""
Write-Host "Bundle ready in $Target ($sizeMb MB)"
Write-Host $info
