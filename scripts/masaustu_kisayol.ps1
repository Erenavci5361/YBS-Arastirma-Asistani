# YBS Araştırma Paneli için Masaüstü kısayolu oluşturur.
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$PythonW = Join-Path $RepoRoot ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $PythonW)) {
    $PythonW = (Get-Command pythonw.exe -ErrorAction Stop).Source
}
$Launcher = Join-Path $RepoRoot "scripts\panel_app.pyw"
$IconPath = Join-Path $RepoRoot "scripts\ybs_panel.ico"
$Desktop = [Environment]::GetFolderPath("Desktop")
$ShortcutPath = Join-Path $Desktop "YBS Araştırma Paneli.lnk"

$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $PythonW
$Shortcut.Arguments = "`"$Launcher`""
$Shortcut.WorkingDirectory = $RepoRoot
$Shortcut.Description = "YBS Akademik Araştırma Paneli (yerel uygulama)"
if (Test-Path $IconPath) {
    $Shortcut.IconLocation = "$IconPath,0"
}
$Shortcut.Save()

Write-Output "Kısayol oluşturuldu: $ShortcutPath"
