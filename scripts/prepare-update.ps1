[CmdletBinding()]
param([string]$OutputDirectory = ('artifacts/update-candidate-' + (Get-Date -Format 'yyyyMMdd-HHmmss')))
$ErrorActionPreference = 'Stop'
$workspace = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
$output = [IO.Path]::GetFullPath((Join-Path $workspace $OutputDirectory))
if (-not $output.StartsWith($workspace + '\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Candidate must stay inside the workspace.' }
if (Test-Path -LiteralPath $output) { throw 'Candidate already exists; choose a new output directory.' }
# No running processes, installed files, services, routes or DNS are modified.
New-Item -ItemType Directory -Path $output | Out-Null
$ui = @(Get-CimInstance Win32_Process -Filter "name='WGTun.exe' OR name='wgtun-native.exe' OR name='WGTun.Desktop.exe'" | Select-Object Name,ExecutablePath)
$service = Get-ItemProperty 'HKLM:/SYSTEM/CurrentControlSet/Services/WGTunBroker' -ErrorAction SilentlyContinue
$registration = Get-ItemProperty 'HKCU:/Software/Microsoft/Windows/CurrentVersion/Uninstall/OpenPrism' -ErrorAction SilentlyContinue
$baseline = @()
$brokerPath = $null
if ($service.ImagePath -match '^"([^"]+)"') { $brokerPath = $Matches[1] }
foreach ($path in @($ui.ExecutablePath) + @($brokerPath)) {
 if (-not $path) { continue }
 try {
  $file = Get-Item -LiteralPath $path -ErrorAction Stop
  $baseline += @{ path = $file.FullName; sha256 = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash; version = $file.VersionInfo.FileVersion; readable = $true }
 } catch { $baseline += @{path = $path; readable = $false; note = 'Read this baseline with administrator rights before installation.'} }
}
$plan = @{
 schema = 1; status = 'building'; preparedUtc = [DateTime]::UtcNow.ToString('o')
 installed = @{ runningUi = $ui; brokerCommand = $service.ImagePath; registeredUiDirectory = $registration.InstallLocation; baselineFiles = $baseline }
 packageDirectory = (Join-Path $output 'package')
 packageBackend = 'embedded sing-box + selective sing-tun + WinDivert; ProxiFyre removed'
 steeringIntegrated = $true
 developmentPackageReady = $false
 productionCertification = $false
 limitations = @('fail-open for unavailable/ambiguous ownership and unsupported fragments', 'Zapret transport is IPv4 only', 'native IPv6 and real-ISP tests depend on host connectivity')
 installationPerformed = $false
}
function Save-Plan { $plan | ConvertTo-Json -Depth 7 | Set-Content -LiteralPath (Join-Path $output 'update-plan.json') -Encoding UTF8 }
Save-Plan
try {
 & (Join-Path $PSScriptRoot 'build-native.ps1') -OutputDirectory (Join-Path $OutputDirectory 'package')
 & (Join-Path $output 'package/install-openprism.ps1') -PackageDirectory (Join-Path $output 'package') -DevelopmentPackage -ValidateOnly
 $plan.status = 'selective-tun-development-package-validated'
 $plan.developmentPackageReady = $true
 $plan.manifestSHA256 = (Get-FileHash -LiteralPath (Join-Path $output 'package/package-manifest.json') -Algorithm SHA256).Hash
 $evidence = Join-Path $workspace 'artifacts/steering-driver/result.json'
 if (Test-Path -LiteralPath $evidence) {
  New-Item -ItemType Directory -Path (Join-Path $output 'evidence') | Out-Null
  Copy-Item -LiteralPath $evidence -Destination (Join-Path $output 'evidence/steering-result.json')
 }
 Copy-Item -LiteralPath (Join-Path $workspace 'docs/steering-update-and-test.tr.md') -Destination (Join-Path $output 'UPDATE-AND-TEST.tr.md')
 Save-Plan
 Write-Output "Prepared paired development package: $output"
 Write-Output 'Installed app untouched. Matched UI, broker and embedded selective TUN engine are ready for development installation.'
} catch {
 $plan.status = 'failed'; $plan.error = $_.Exception.Message; Save-Plan
 throw
}
