"""Exercise the real installer/uninstaller against temporary files, without services or registry writes."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import uuid

repo = Path(__file__).resolve().parent.parent
root = Path(os.environ["TEMP"]) / ("OpenPrism-Fixture-" + uuid.uuid4().hex)
package = root / "package"
installed = root / "installed"
package.mkdir(parents=True)
for name in ["OpenPrism.exe", "backend/OpenPrism.Service.exe", "backend/OpenPrism.Core.dll", "backend/OpenPrism.Tun.exe", "README.md"]:
    target = package / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("fixture " + name, encoding="utf-8")
(package / "uninstall-openprism.ps1").write_bytes((repo / "scripts/uninstall-openprism.ps1").read_bytes())

def inventory():
    return {"product": "OpenPrism", "version": "fixture", "files": [
        {"path": str(p.relative_to(package)).replace("\\", "/"), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
        for p in package.rglob("*") if p.is_file() and p.name != "package-manifest.json"]}

manifest = inventory()
(package / "package-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

def run(script, *args, success=True):
    env = os.environ.copy()
    env["LOCALAPPDATA"] = str(root / "local-app-data")
    # Windows PowerShell can inherit PowerShell 7's incompatible module path in CI.
    system_modules = str(Path(env.get('SystemRoot', env.get('WINDIR', r'C:\Windows'))) / 'System32/WindowsPowerShell/v1.0/Modules')
    env['PSModulePath'] = system_modules + os.pathsep + env.get('PSModulePath', '')
    result = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script), *map(str, args)], capture_output=True, text=True, env=env)
    if (result.returncode == 0) != success:
        raise AssertionError(result.stdout + result.stderr)

installer = repo / "scripts/install-openprism.ps1"
common = ["-PackageDirectory", package, "-InstallDirectory", installed]
run(installer, *common, "-ValidateOnly")
assert not installed.exists()
print("PASS unsigned package validates without installing or requiring a flag")
profile = root / "local-app-data" / "OpenPrism"
profile.mkdir(parents=True)
settings = profile / "settings.json"
settings.write_text("{}", encoding="utf-8")
run(installer, "-PackageDirectory", package, "-InstallDirectory", profile, "-Fixture", success=False)
legacy_profile = profile.parent / "WGTun"
legacy_profile.mkdir()
legacy_settings = legacy_profile / "settings.json"
legacy_settings.write_text('{"legacy":true}', encoding="utf-8")
run(installer, "-PackageDirectory", package, "-InstallDirectory", legacy_profile, "-ValidateOnly", success=False)
run(installer, "-PackageDirectory", package, "-InstallDirectory", legacy_profile / "app", "-ValidateOnly", success=False)
legacy_install = root / "old-install"
legacy_install.mkdir()
legacy_manifest = legacy_install / "package-manifest.json"
legacy_manifest.write_text('{"product":"WGTun"}', encoding="utf-8")
run(installer, "-PackageDirectory", package, "-InstallDirectory", legacy_install, "-Fixture", success=False)
assert json.loads(legacy_manifest.read_text(encoding="utf-8"))["product"] == "WGTun"
run(installer, "-PackageDirectory", package, "-Fixture")
default_install = profile.parent / "Programs" / "OpenPrism"
assert (default_install / "OpenPrism.exe").exists()
assert settings.read_text(encoding="utf-8") == "{}"
assert legacy_settings.read_text(encoding="utf-8") == '{"legacy":true}'
print("PASS default installation keeps the existing profile separate")
run(installer, *common, "-Fixture")
assert (installed / "backend/OpenPrism.Service.exe").exists()
(installed / "foreign.txt").write_text("keep me", encoding="utf-8")
(installed / "README.md").write_text("modified by user", encoding="utf-8")
run(installed / "uninstall-openprism.ps1", "-InstallDirectory", installed, "-Fixture")
assert (installed / "foreign.txt").read_text() == "keep me"
assert (installed / "README.md").read_text() == "modified by user"
assert not (installed / "backend/OpenPrism.Service.exe").exists()
print("PASS uninstall removes owned payload and preserves foreign/modified files")
(package / "OpenPrism.exe").write_text("tampered", encoding="utf-8")
run(installer, *common, "-ValidateOnly", success=False)
print("PASS tampered package rejected")
manifest["files"][0]["path"] = "../escape.exe"
(package / "package-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
run(installer, *common, "-ValidateOnly", success=False)
assert not (root / "escape.exe").exists()
print("PASS path traversal rejected before writes")
print("Temporary fixture retained:", root)
