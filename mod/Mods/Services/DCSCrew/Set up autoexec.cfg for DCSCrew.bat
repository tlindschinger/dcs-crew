@echo off
rem DCSCrew v1.40: makes sure autoexec.cfg lets the DCSCrew mission bridge in. It needs
rem     "userhooks" in net.allow_unsafe_api   and   "server" in net.allow_dostring_in
rem (DCS 2.9.18 and later: both are lists, for example
rem     net.allow_unsafe_api = { "userhooks", }
rem     net.allow_dostring_in = { "server", } )
rem They give F10 map marks, signal flares, DF beacons and hit calls in single player and as host.
rem "mission" is not needed.
rem   1. Finds your Saved Games folder (also when it was moved to another drive) and in it
rem      DCS and DCS.openbeta (each one that exists).
rem   2. Creates Config\autoexec.cfg if it is missing. An existing one is copied to
rem      autoexec.cfg.bak first (autoexec.cfg.bak1, .bak2 ... if that name is taken).
rem   3. Adds only what is missing, at the end, with table.insert - your own lists and every
rem      other line stay as they are. Safe to run twice.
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
# list in net.*, value it must hold
$needed = @(
    @{ list = 'allow_unsafe_api';  value = 'userhooks' },
    @{ list = 'allow_dostring_in'; value = 'server' }
)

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

# "list/value" for every value in a net.<list> = { ... } table or a table.insert(net.<list>, "value")
# (text after "--" is a comment)
function Get-Allowed([string]$text) {
    $found = @{}
    $code = (($text -split "`r?`n") | ForEach-Object { $_ -replace '--.*$', '' }) -join "`n"
    foreach ($n in $needed) {
        $l = $n.list
        foreach ($b in [regex]::Matches($code, $l + '\s*=\s*\{([^}]*)\}')) {
            foreach ($v in [regex]::Matches($b.Groups[1].Value, '["'']([A-Za-z0-9_]+)["'']')) {
                $found[$l + '/' + $v.Groups[1].Value.ToLower()] = $true
            }
        }
        foreach ($v in [regex]::Matches($code, 'table\.insert\s*\(\s*net\.' + $l + '\s*,\s*["'']([A-Za-z0-9_]+)["'']')) {
            $found[$l + '/' + $v.Groups[1].Value.ToLower()] = $true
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
    $missing = @($needed | Where-Object { -not $have.ContainsKey($_.list + '/' + $_.value) })
    if ($missing.Count -eq 0) {
        Write-Host "$file"
        Write-Host '  already lets DCSCrew in - nothing changed.'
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
    $add += '-- added by DCSCrew (Set up autoexec.cfg for DCSCrew.bat)' + $nl
    $add += 'if not net then net = {} end' + $nl
    foreach ($m in $missing) {
        $add += 'if type(net.' + $m.list + ') ~= "table" then net.' + $m.list + ' = {} end' + $nl
        $add += 'table.insert(net.' + $m.list + ', "' + $m.value + '")' + $nl
    }
    [IO.File]::WriteAllText($file, $text + $add, $utf8)
    if ($exists) {
        Write-Host "$file"
        Write-Host "  backed up as $bak"
    } else {
        Write-Host "$file"
        Write-Host '  created (it did not exist)'
    }
    foreach ($m in $missing) { Write-Host ('  added:  "' + $m.value + '" to net.' + $m.list) }
}
Write-Host ''
Write-Host 'Done. Restart DCS for the change to take effect.'
exit 0
