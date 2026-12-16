[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$workspace = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
$directory = Join-Path $workspace 'artifacts/steering-driver'
New-Item -ItemType Directory -Force -Path $directory | Out-Null
$assets = @{
 'WinDivert.dll' = '16ABD6A029E65557C6A309BEA7B13BF81FFF4E193567582E1CDDBF6719F323E0'
 'WinDivert64.sys' = '8DA085332782708D8767BCACE5327A6EC7283C17CFB85E40B03CD2323A90DDC2'
}
foreach ($name in $assets.Keys) {
 $target = Join-Path $directory $name
 if (-not (Test-Path -LiteralPath $target)) {
  $cached = Join-Path $env:LOCALAPPDATA ('WGTun/downloads-v1/' + $assets[$name].ToLowerInvariant() + '.zip')
  if ((Test-Path -LiteralPath $cached) -and (Get-FileHash -LiteralPath $cached -Algorithm SHA256).Hash -eq $assets[$name]) {
   Copy-Item -LiteralPath $cached -Destination $target
  } else {
   $download = Join-Path $directory ([Guid]::NewGuid().ToString('N') + '.download')
   try {
    Invoke-WebRequest -UseBasicParsing -TimeoutSec 120 -Uri ('https://raw.githubusercontent.com/bol-van/zapret-win-bundle/6b4375fa04f6bd7017eec379e16e462d3ea8df66/zapret-winws/' + $name) -OutFile $download
    if ((Get-FileHash -LiteralPath $download -Algorithm SHA256).Hash -ne $assets[$name]) { throw "Driver hash mismatch: $name" }
    Move-Item -LiteralPath $download -Destination $target
   } finally { if (Test-Path -LiteralPath $download) { Remove-Item -LiteralPath $download } }
  }
 }
 if ((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash -ne $assets[$name]) { throw "Existing driver hash mismatch: $name" }
}
Write-Output 'Pinned test driver files verified; no driver loaded.'
