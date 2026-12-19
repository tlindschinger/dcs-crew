@echo off
rem DCSCrew v1.39: adds the two lines the DCSCrew mission bridge needs to autoexec.cfg:
rem     net.allow_dostring_in("server")
rem     net.allow_dostring_in("mission")
rem They give F10 map marks, signal flares, DF beacons and hit calls in single player and as host.
rem   1. Finds your Saved Games folder (also when it was moved to another drive) and in it
rem      DCS and DCS.openbeta (each one that exists).
rem   2. Creates Config\autoexec.cfg if it is missing. An existing one is copied to
rem      autoexec.cfg.bak first (autoexec.cfg.bak1, .bak2 ... if that name is taken).
rem   3. Adds only the lines that are missing and keeps every other line. Safe to run twice.
rem Nothing else is changed. Run it with a double-click; no admin rights needed.
rem Restart DCS afterwards.
setlocal EnableExtensions
title Set up autoexec.cfg for DCSCrew
set "DCSCREW_BAT=%~f0"
echo.
echo DCSCrew: autoexec.cfg for the mission bridge
echo =============================================
echo.
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s = [IO.File]::ReadAllText($env:DCSCREW_BAT); $m = '#== Power' + 'Shell =='; $i = $s.LastIndexOf($m); if ($i -lt 0) { Write-Host 'This .bat file is damaged - download DCSCrew again.'; exit 2 }; Invoke-Expression $s.Substring($i)"
if errorlevel 1 (
    echo.
    echo Something went wrong - see the lines above. autoexec.cfg was not changed by the failed step.
)
echo.
echo Press a key to close this window.
pause >nul
endlocal
exit /b

#== PowerShell ==
$ErrorActionPreference = 'Stop'
$needed = @('server', 'mission')

function Get-SavedGames {
    try {
        $p = (New-Object -ComObject Shell.Application).NameSpace('shell:SavedGames').Self.Path
        if ($p -and (Test-Path -LiteralPath $p)) { return $p }
    } catch { }
    try {
        $k = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders'
        $v = (Get-ItemProperty -LiteralPath $k -ErrorAction Stop).'{4C5C32FF-BB9D-43B0-B5B4-2D72E54EAAA4}'
        if ($v) {
            $p = [Environment]::ExpandEnvironmentVariables($v)
            if (Test-Path -LiteralPath $p) { return $p }
        }
    } catch { }
    return (Join-Path $env:USERPROFILE 'Saved Games')
}

# the states with a live net.allow_dostring_in line (text after "--" is a comment)
function Get-Allowed([string]$text) {
    $found = @{}
    foreach ($line in ($text -split "`r?`n")) {
        $code = $line -replace '--.*$', ''
        foreach ($m in [regex]::Matches($code, 'allow_dostring_in\s*\(\s*["'']([A-Za-z0-9_]+)["'']\s*\)')) {
            $found[$m.Groups[1].Value.ToLower()] = $true
        }
    }
    return $found
}

$sg = Get-SavedGames
Write-Host "Saved Games folder: $sg"
$roots = @()
foreach ($n in @('DCS', 'DCS.openbeta')) {
    $p = Join-Path $sg $n
    if (Test-Path -LiteralPath $p -PathType Container) { $roots += $p }
}
if ($roots.Count -eq 0) {
    Write-Host ''
    Write-Host "No DCS folder found in $sg (looked for DCS and DCS.openbeta)."
    Write-Host 'Start DCS once so it creates its Saved Games folder, then run this again.'
    exit 1
}

$utf8 = New-Object System.Text.UTF8Encoding($false)   # no byte-order mark
foreach ($root in $roots) {
    Write-Host ''
    $cfgDir = Join-Path $root 'Config'
    $file = Join-Path $cfgDir 'autoexec.cfg'
    if (-not (Test-Path -LiteralPath $cfgDir -PathType Container)) {
        New-Item -ItemType Directory -Path $cfgDir | Out-Null
    }
    $exists = Test-Path -LiteralPath $file -PathType Leaf
    $text = ''
    if ($exists) { $text = [IO.File]::ReadAllText($file) }
    $have = Get-Allowed $text
    $missing = @($needed | Where-Object { -not $have.ContainsKey($_) })
    if ($missing.Count -eq 0) {
        Write-Host "$file"
        Write-Host '  already has both lines - nothing changed.'
        continue
    }
    if ($exists) {
        $bak = "$file.bak"
        $n = 1
        while (Test-Path -LiteralPath $bak) { $bak = "$file.bak$n"; $n++ }
        Copy-Item -LiteralPath $file -Destination $bak
    }
    $nl = "`r`n"
    if ($text -match "[^`r]`n") { $nl = "`n" }
    $add = ''
    if ($text.Length -gt 0 -and -not $text.EndsWith("`n")) { $add = $nl }
    foreach ($st in $missing) { $add += 'net.allow_dostring_in("' + $st + '")' + $nl }
    [IO.File]::WriteAllText($file, $text + $add, $utf8)
    if ($exists) {
        Write-Host "$file"
        Write-Host "  backed up as $bak"
    } else {
        Write-Host "$file"
        Write-Host '  created (it did not exist)'
    }
    foreach ($st in $missing) { Write-Host ('  added:  net.allow_dostring_in("' + $st + '")') }
}
Write-Host ''
Write-Host 'Done. Restart DCS for the change to take effect.'
exit 0
