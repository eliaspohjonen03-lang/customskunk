# Haisunaata – palomuuriapuri (ajetaan järjestelmänvalvojana, Haisunaata.ps1 käynnistää)
#
# Avaa saapuvan TCP-portin vain:
#   - yksityisissä verkoissa (ei julkisissa, kuten kahvila tai juna)
#   - samasta aliverkosta (hotspotin puhelimet)
#   - Haisunaatan Python-ohjelmalle
# Odottaa, että palvelinprosessi loppuu, ja poistaa säännön. Edelliseltä kerralta jäänyt sääntö
# (esim. sähkökatko) poistetaan ensin.

param(
    [Parameter(Mandatory = $true)][int]$PalvelinPid,
    [int]$Portti = 3200,
    [Parameter(Mandatory = $true)][string]$Python,
    [Parameter(Mandatory = $true)][string]$TilaTiedosto
)

$nimi = 'Haisunaata-peli'

function Poista-Saanto {
    Get-NetFirewallRule -Name $nimi -ErrorAction SilentlyContinue | Remove-NetFirewallRule -ErrorAction SilentlyContinue
}

try {
    Poista-Saanto

    # Varmistetaan, että pid on yhä Haisunaatan Python (pid voi vaihtua omistajaa)
    $p = Get-Process -Id $PalvelinPid -ErrorAction SilentlyContinue
    if (-not $p -or $p.ProcessName -notlike 'python*') { return }

    $saanto = @{
        Name          = $nimi
        DisplayName   = 'Haisunaata (vain pelin ajan)'
        Description   = 'Haisunaata-käynnistimen väliaikainen sääntö. Poistetaan automaattisesti, kun Haisunaata suljetaan.'
        Direction     = 'Inbound'
        Action        = 'Allow'
        Protocol      = 'TCP'
        LocalPort     = $Portti
        Profile       = 'Private'
        RemoteAddress = 'LocalSubnet'
    }
    # Microsoft Storen Pythonissa todellinen ohjelma on eri polussa, joten ohjelmarajausta ei käytetä siinä
    if ($Python -notmatch '\\WindowsApps\\') { $saanto.Program = $Python }
    New-NetFirewallRule @saanto | Out-Null

    # Pythonia estävä sääntö (esim. aiemmin painettu "Peruuta" Windowsin kysymyksessä) voittaa salliavan
    $esto = Get-NetFirewallApplicationFilter -Program $Python -ErrorAction SilentlyContinue |
        Get-NetFirewallRule -ErrorAction SilentlyContinue |
        Where-Object { $_.Direction -eq 'Inbound' -and $_.Action -eq 'Block' -and $_.Enabled -eq 'True' -and
                       $_.Profile.ToString() -match 'Private|Any' }
    $tila = if ($esto) { 'esto' } else { 'auki' }
    Set-Content -Path $TilaTiedosto -Value "$tila $PalvelinPid" -Encoding ASCII

    try { $p.WaitForExit() } catch { }
}
finally {
    Poista-Saanto
    Remove-Item $TilaTiedosto -ErrorAction SilentlyContinue
}
