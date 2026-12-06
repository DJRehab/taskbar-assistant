# Runs on the Windows CI machine after the build: installs the .exe like a user would
# (twice: fresh install, then an update over it) and checks the installed app keeps running.
$ErrorActionPreference = "Stop"
$exe = Resolve-Path "dist\Taskbar Assistant\Taskbar Assistant.exe"
$installDir = Join-Path $env:LOCALAPPDATA "Programs\Taskbar Assistant"
$log = Join-Path $env:LOCALAPPDATA "TaskbarAssistant\TaskbarAssistant.log"

foreach ($round in "install", "update") {
    Write-Host "== $round =="
    Start-Process -FilePath $exe
    Start-Sleep -Seconds 25
    $procs = Get-Process -Name "Taskbar Assistant" -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -like "$installDir*" }
    if (-not (Test-Path (Join-Path $installDir "version.txt"))) { throw "not installed to $installDir" }
    Write-Host ("installed version: " + (Get-Content (Join-Path $installDir "version.txt")))
    if (Test-Path $log) { Write-Host "--- log ---"; Get-Content $log; Write-Host "-----------" }
    if (-not $procs) { throw "the installed app is not running after $round" }
    if ((Test-Path $log) -and (Select-String -Path $log -Pattern "Traceback|=== crash ===" -Quiet)) {
        throw "the app logged an error"
    }
    Write-Host "running: pid $($procs.Id -join ', ')"
}
$lnk = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Taskbar Assistant.lnk"
if (-not (Test-Path $lnk)) { throw "no Start menu shortcut" }
Write-Host "Start menu shortcut OK"
Get-Process -Name "Taskbar Assistant" -ErrorAction SilentlyContinue | Stop-Process -Force
Write-Host "SMOKE TEST PASSED"
