# Luo Haisunaata-pikakuvakkeen työpöydälle ja Käynnistä-valikkoon.
$kansio = Split-Path -Parent $MyInvocation.MyCommand.Path
$kuvake = Join-Path $kansio 'Haisunaata.ico'
$kaynnistin = Join-Path $kansio 'Haisunaata.ps1'
$shell = New-Object -ComObject WScript.Shell
$kohteet = @(
    [Environment]::GetFolderPath('Desktop'),
    (Join-Path ([Environment]::GetFolderPath('StartMenu')) 'Programs')
)
foreach ($k in $kohteet) {
    $lnk = $shell.CreateShortcut((Join-Path $k 'Haisunaata.lnk'))
    $lnk.TargetPath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $lnk.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$kaynnistin`""
    $lnk.WorkingDirectory = Split-Path -Parent $kansio
    $lnk.IconLocation = "$kuvake,0"
    $lnk.Description = 'Varo haisunäätää – korttipeli puhelimilla'
    $lnk.Save()
    Write-Host "Pikakuvake luotu: $k"
}
Write-Host ''
Read-Host 'Valmis. Paina Enter' | Out-Null
