# Builds "dist\Taskbar Assistant\Taskbar Assistant.exe" (+ a .zip of it). Run on Windows:
#   powershell -ExecutionPolicy Bypass -File build_win.ps1
# Same code as the Mac app: edit assistant.py / ta\*.py, then build again.
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true  # stop if pip / PyInstaller fails
Set-Location $PSScriptRoot

$py = if (Get-Command py -ErrorAction SilentlyContinue) { "py -3.13" } else { "python" }
if (-not (Test-Path .venv-build)) { Invoke-Expression "$py -m venv .venv-build" }
$vpy = ".venv-build\Scripts\python.exe"
& $vpy -m pip install -q --disable-pip-version-check -r requirements.txt pyinstaller
& $vpy tools\make_icon.py build\icon.ico

& $vpy -m PyInstaller --noconfirm --clean --windowed `
    --name "Taskbar Assistant" `
    --icon build\icon.ico `
    --collect-submodules winrt `
    --hidden-import ta.win `
    --exclude-module ta.mac `
    assistant.py

# The zip carries the version: Taskbar-Assistant-2.4.1-windows.zip
$ver = (Select-String -Path ta\__init__.py -Pattern '__version__ = "(.+)"').Matches[0].Groups[1].Value
$zip = "dist\Taskbar-Assistant-$ver-windows.zip"
Remove-Item dist\Taskbar-Assistant-*windows.zip -ErrorAction SilentlyContinue
Compress-Archive -Force -Path "dist\Taskbar Assistant" -DestinationPath $zip
Write-Host "Built dist\Taskbar Assistant\Taskbar Assistant.exe and $zip"
