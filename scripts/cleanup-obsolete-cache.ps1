$ErrorActionPreference = 'Stop'
$expected = 'C:\Users\Gaming\.t3\projects\wgtun\src\WGTun.Native\target\debug\incremental'
$workspace = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
if ($workspace -ne 'C:\Users\Gaming\.t3\projects\wgtun') { throw 'Unexpected workspace' }
if (-not (Test-Path -LiteralPath $expected)) { return }
if ((Resolve-Path -LiteralPath $expected).Path -ne $expected) { throw 'Unexpected target' }
$parent = Get-Item -LiteralPath $expected
while ($parent.FullName -ne $workspace) {
    if ($parent.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked ancestor' }
    $parent = $parent.Parent
}
if (Get-CimInstance Win32_Process | Where-Object { $_.Name -match '^(cargo|rustc|cl|link|MSBuild)\.exe$' }) { throw 'Build active' }
$items = @(Get-ChildItem -LiteralPath $expected -Recurse -Force)
if ($items | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }) { throw 'Linked cache entry' }
$files = @($items | Where-Object { -not $_.PSIsContainer })
$report = @{path=$expected; bytes=($files | Measure-Object Length -Sum).Sum; files=$files.Count; reason='Disposable debug incremental cache; no compiler active; preserve binaries/source/data/evidence'}
Remove-Item -LiteralPath 'C:\Users\Gaming\.t3\projects\wgtun\src\WGTun.Native\target\debug\incremental' -Recurse -Force
$report.removed = -not (Test-Path -LiteralPath $expected)
$report | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $workspace 'artifacts/admin-runner/continuation-low/cleanup.json')
$report | ConvertTo-Json -Compress
