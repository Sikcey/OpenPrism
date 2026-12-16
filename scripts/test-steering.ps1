[CmdletBinding()]
param([switch]$Build, [switch]$ElevatedChild)
$ErrorActionPreference = 'Stop'
$workspace = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
$directory = Join-Path $workspace 'artifacts/steering-driver'
try {
 if ($Build) {
  & (Join-Path $PSScriptRoot 'build-tun.ps1')
  Copy-Item -LiteralPath (Join-Path $workspace 'artifacts/tun-engine/WGTun.Tun.exe') -Destination (Join-Path $workspace 'artifacts/WGTun.Tun.exe') -Force
  & (Join-Path $PSScriptRoot 'prepare-test-driver.ps1')
 }
 if (-not (Test-Path -LiteralPath (Join-Path $workspace 'artifacts/WGTun.Tun.exe'))) { throw 'Build the packet engine with -Build first.' }
 foreach ($file in @('WinDivert.dll','WinDivert64.sys')) {
  if (-not (Test-Path -LiteralPath (Join-Path $directory $file))) { throw 'Test files missing. Run scripts/test-steering.ps1 -Build first.' }
 }
 $principal = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
 if ($ElevatedChild -and -not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Elevated test requires administrator approval.' }
 $started = [DateTime]::UtcNow
 $result = $null
 if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
  $result = (& (Join-Path $PSScriptRoot 'steering-capture.ps1')) | ConvertFrom-Json
 } else {
  # A missing runner is not a failed test: offer one fixed UAC test invocation.
  try { $ping = (& (Join-Path $PSScriptRoot 'admin-command.ps1') -Operation Ping) | ConvertFrom-Json }
  catch { $ping = $null }
  if ($ping -and $ping.success -and $ping.elevated) {
   $result = (& (Join-Path $PSScriptRoot 'admin-command.ps1') -Operation SteeringCapture) | ConvertFrom-Json
  } else {
   Write-Host 'Test icin Windows yonetici onayini kabul et. Uygulama guncellenmeyecek.'
   $child = Start-Process -FilePath 'powershell.exe' -Verb RunAs -WindowStyle Hidden -PassThru -ArgumentList @('-NoLogo','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',('"' + $PSCommandPath + '"'),'-ElevatedChild')
   $null = $child.Handle
   if (-not $child.WaitForExit(60000)) { throw 'Elevated test did not finish within 60 seconds. Check the report before retrying.' }
   $report = Get-Item -LiteralPath (Join-Path $directory 'result.json')
   if ($report.LastWriteTimeUtc -lt $started) { throw 'No fresh test report; elevation may have been cancelled.' }
   $result = [IO.File]::ReadAllText($report.FullName) | ConvertFrom-Json
  }
 }
 if (-not $result -or -not $result.success) { throw ('Test basarisiz: ' + $result.message + ' ' + $result.cleanupError + ' ' + $result.dnsError) }
 Write-Host 'PASS: Uretim paket motoruyla secilen test exe TCP ve UDP yonlendirildi.'
 Write-Host 'PASS: Secilmeyen exe ve direct istisnasi dogrudan gitti.'
 Write-Host 'PASS: Filtre kapandiktan sonra dogrudan baglanti geri geldi.'
 Write-Host ('DNS degismedi: ' + $result.dnsConfigurationUnchanged)
 Write-Host ('Bu makinede gercek IPv6 testi: ' + $result.nativeIPv6Verified)
 Write-Host ('Rapor: ' + (Join-Path $directory 'result.json'))
 Write-Host 'Bu yerel testtir; Discord/tarayici veya kurulu backend degistirilmedi.'
} catch {
 Write-Host $_.Exception.Message -ForegroundColor Red
 exit 1
}
