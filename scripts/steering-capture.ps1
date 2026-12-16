[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$workspace = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
$directory = Join-Path $workspace 'artifacts/steering-driver'
$report = Join-Path $directory 'result.json'
$captureLock = [IO.File]::Open((Join-Path $directory 'capture.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
try {
$expected = @{
 'WinDivert.dll' = '16ABD6A029E65557C6A309BEA7B13BF81FFF4E193567582E1CDDBF6719F323E0'
 'WinDivert64.sys' = '8DA085332782708D8767BCACE5327A6EC7283C17CFB85E40B03CD2323A90DDC2'
}
# Exact pinned repository hashes; never reuse or stop an unrelated driver.
$result = @{ success = $false; backend = 'sing-box-selective-tun'; operation = 'SteeringCapture'; startedUtc = [DateTime]::UtcNow.ToString('o') }
$process = $null
$driverWasAbsent = $false
function Read-DnsSnapshot {
 return (@(Get-DnsClientServerAddress | Sort-Object InterfaceIndex,AddressFamily | Select-Object InterfaceIndex,AddressFamily,ServerAddresses) | ConvertTo-Json -Depth 5 -Compress)
}
$dnsBefore = Read-DnsSnapshot
try {
 foreach ($name in $expected.Keys) {
  if ((Get-FileHash -LiteralPath (Join-Path $directory $name) -Algorithm SHA256).Hash -ne $expected[$name]) { throw "Hash mismatch: $name" }
 }
 $existing = @(Get-CimInstance Win32_SystemDriver | Where-Object { $_.Name -like '*WinDivert*' })
 $result.existingDrivers = @($existing | Select-Object Name,State,PathName)
 if ($existing.Count) {
  if ($existing.Count -ne 1 -or $existing[0].State -ne 'Running') { throw 'Unexpected existing driver state; preserved.' }
  $existingPath = $existing[0].PathName.Trim('"') -replace '^\\\?\?\\',''
  if ((Get-FileHash -LiteralPath $existingPath -Algorithm SHA256).Hash -ne $expected['WinDivert64.sys']) { throw 'Existing driver differs from pinned version; preserved.' }
  $result.borrowedExistingDriver = $true
 } else { $driverWasAbsent = $true; $result.borrowedExistingDriver = $false }
 $priorCapture = $env:WGTUN_CAPTURE_TEST
 $priorNoInstall = $env:WGTUN_CAPTURE_NO_INSTALL
 try {
  $env:WGTUN_CAPTURE_TEST = '1'
  $env:WGTUN_CAPTURE_NO_INSTALL = if ($existing.Count) { '1' } else { '0' }
  $process = Start-Process -FilePath (Join-Path $workspace 'artifacts/WGTun.Tun.exe') -WorkingDirectory $workspace -ArgumentList @('self-test','-driver',('"' + (Join-Path $directory 'WinDivert.dll') + '"')) -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $directory 'stdout.txt') -RedirectStandardError (Join-Path $directory 'stderr.txt')
  $null = $process.Handle
 } finally { $env:WGTUN_CAPTURE_TEST = $priorCapture; $env:WGTUN_CAPTURE_NO_INSTALL = $priorNoInstall }
 if (-not $process.WaitForExit(25000)) { $process.Kill(); $process.WaitForExit(); throw 'Capture test timed out; owned test process terminated.' }
 $process.Refresh()
 $result.exitCode = $process.ExitCode
 $result.stdout = [IO.File]::ReadAllText((Join-Path $directory 'stdout.txt'))
 $result.stderr = [IO.File]::ReadAllText((Join-Path $directory 'stderr.txt'))
 if ($process.ExitCode -ne 0 -or $result.stdout -notmatch 'PASS selective production engine') { throw 'Production packet engine capture tests did not pass.' }
 $result.nativeIPv6Verified = ($result.stdout -notmatch 'SKIP native IPv6')
 $result.success = $true
} catch { $result.message = $_.Exception.Message }
finally {
 if ($process -and -not $process.HasExited) { $process.Kill(); $process.WaitForExit() }
 if ($driverWasAbsent) {
  $ownedPath = [IO.Path]::GetFullPath((Join-Path $directory 'WinDivert64.sys'))
  foreach ($driver in @(Get-CimInstance Win32_SystemDriver | Where-Object { $_.Name -like '*WinDivert*' })) {
   $actualPath = $driver.PathName.Trim('"') -replace '^\\\?\?\\',''
   if ([IO.Path]::GetFullPath($actualPath) -eq $ownedPath) {
    & sc.exe stop $driver.Name | Out-Null
    & sc.exe delete $driver.Name | Out-Null
   } else { $result.success = $false; $result.cleanupError = 'Unexpected driver path; preserved.' }
  }
  $remaining = @(Get-CimInstance Win32_SystemDriver | Where-Object { $_.Name -like '*WinDivert*' })
  $result.remainingDriverRegistrations = $remaining.Count
  if ($remaining.Count) { $result.success = $false; $result.cleanupError = 'Driver registration remains.' }
 } elseif ($result.borrowedExistingDriver) {
  $after = @(Get-CimInstance Win32_SystemDriver | Where-Object { $_.Name -like '*WinDivert*' })
  $result.existingDriverPreserved = ($after.Count -eq 1 -and $after[0].Name -eq $existing[0].Name -and $after[0].State -eq $existing[0].State -and $after[0].PathName -eq $existing[0].PathName)
  if (-not $result.existingDriverPreserved) { $result.success = $false; $result.cleanupError = 'Existing driver state changed.' }
 }
 $result.dnsConfigurationUnchanged = ($dnsBefore -ceq (Read-DnsSnapshot))
 if (-not $result.dnsConfigurationUnchanged) { $result.success = $false; $result.dnsError = 'DNS configuration changed during the test; no restoration attempted.' }
 $result.finishedUtc = [DateTime]::UtcNow.ToString('o')
 $result | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $report -Encoding UTF8
}
$result | ConvertTo-Json -Depth 5 -Compress
} finally { $captureLock.Dispose() }
