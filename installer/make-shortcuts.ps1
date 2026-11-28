param(
    [Parameter(Mandatory = $true)][string]$Dest,
    [string]$AppName = "Lima Telor Ceplok"
)
# Membuat shortcut Desktop + Start Menu (dipanggil oleh installer\INSTALL.bat)
$ErrorActionPreference = 'Stop'
$ws = New-Object -ComObject WScript.Shell

# Shortcut Desktop
$desktop = [Environment]::GetFolderPath('Desktop')
$sc = $ws.CreateShortcut((Join-Path $desktop "$AppName.lnk"))
$sc.TargetPath = Join-Path $Dest 'main.exe'
$sc.WorkingDirectory = $Dest
$sc.Description = $AppName
$sc.Save()

# Folder Start Menu
$smDir = Join-Path ([Environment]::GetFolderPath('StartMenu')) "Programs\$AppName"
New-Item -ItemType Directory -Force -Path $smDir | Out-Null

# Shortcut aplikasi
$sc2 = $ws.CreateShortcut((Join-Path $smDir "$AppName.lnk"))
$sc2.TargetPath = Join-Path $Dest 'main.exe'
$sc2.WorkingDirectory = $Dest
$sc2.Description = $AppName
$sc2.Save()

# Shortcut uninstall
$sc3 = $ws.CreateShortcut((Join-Path $smDir "Uninstall $AppName.lnk"))
$sc3.TargetPath = Join-Path $Dest 'Uninstall.bat'
$sc3.WorkingDirectory = $Dest
$sc3.Description = "Uninstall $AppName"
$sc3.Save()

Write-Output 'OK'
