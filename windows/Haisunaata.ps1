# Haisunaata – Windows-käynnistin
#
# 0. Päivittää sovelluksen GitHubista, jos kansio on haettu git clone -komennolla.
# 1. Etsii Pythonin (3.8 tai uudempi).
# 2. Käynnistää palvelimen tavallisena käyttäjänä (ei järjestelmänvalvojana).
# 3. Pyytää järjestelmänvalvojan luvan vain palomuuriapurille (palomuuri.ps1). Apuri avaa portin
#    pelin ajaksi, odottaa palvelimen loppumista ja sulkee portin. Aukko sulkeutuu siis myös,
#    jos tämä ikkuna suljetaan tai palvelin kaatuu.
#
# Käynnistä tiedostolla Haisunaata.cmd tai työpöydän pikakuvakkeella (luo-pikakuvake.cmd).

param([int]$Portti = 3200)

$ErrorActionPreference = 'Stop'
$Host.UI.RawUI.WindowTitle = 'Haisunaata'
$kansio = Split-Path -Parent $MyInvocation.MyCommand.Path
$juuri = Split-Path -Parent $kansio
$palvelin = Join-Path $juuri 'palvelin\server.py'
$apuri = Join-Path $kansio 'palomuuri.ps1'
$tila = Join-Path $juuri 'palomuuri.tila'

function Lopeta-Virheeseen([string]$viesti) {
    Write-Host ''
    Write-Host $viesti -ForegroundColor Red
    Write-Host ''
    Read-Host 'Paina Enter sulkeaksesi ikkunan' | Out-Null
    exit 1
}

function Etsi-Python {
    # py-käynnistin (python.org) ensin, sitten python. Microsoft Storen "python"-pikakomento
    # ilman asennettua Pythonia avaa vain Storen, joten tulos tarkistetaan.
    $ehdokkaat = @(@('py', '-3'), @('python'), @('python3'))
    foreach ($e in $ehdokkaat) {
        if (-not (Get-Command $e[0] -ErrorAction SilentlyContinue)) { continue }
        try {
            $lisa = @($e | Select-Object -Skip 1)
            $tulos = & $e[0] @lisa -c 'import sys; print(sys.executable); print(sys.version_info[0]*100+sys.version_info[1])' 2>$null
            if ($LASTEXITCODE -ne 0 -or -not $tulos) { continue }
            $rivit = @($tulos)
            $exe = $rivit[0].Trim()
            $versio = [int]$rivit[1]
            if ($versio -ge 308 -and (Test-Path $exe)) { return $exe }
        } catch { continue }
    }
    return $null
}

function Aja-Git([string]$argumentit, [int]$aikaraja) {
    # Ajaa gitin ilman ikkunoita ja kirjautumiskyselyjä. Palauttaa tulosteen tai $null.
    $psi = New-Object System.Diagnostics.ProcessStartInfo 'git'
    $psi.Arguments = "-C `"$juuri`" $argumentit"
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.EnvironmentVariables['GIT_TERMINAL_PROMPT'] = '0'
    $psi.EnvironmentVariables['GCM_INTERACTIVE'] = 'never'
    try {
        $p = [System.Diagnostics.Process]::Start($psi)
        $tuloste = $p.StandardOutput.ReadToEndAsync()
        $null = $p.StandardError.ReadToEndAsync()
        if (-not $p.WaitForExit($aikaraja)) { $p.Kill(); return $null }
        if ($p.ExitCode -ne 0) { return $null }
        return $tuloste.Result.Trim()
    } catch { return $null }
}

function Paivita-Sovellus {
    if (-not (Get-Command git -ErrorAction SilentlyContinue) -or -not (Test-Path (Join-Path $juuri '.git'))) {
        Write-Host 'Automaattinen päivitys ei ole käytössä (sovellusta ei ole haettu git clone -komennolla).' -ForegroundColor DarkGray
        return
    }
    Write-Host 'Tarkistetaan päivitykset...'
    if ($null -eq (Aja-Git 'fetch --quiet origin main' 15000)) {
        Write-Host 'Päivityksiä ei voitu tarkistaa (ei internetiä?). Käytetään nykyistä versiota.' -ForegroundColor DarkGray
        return
    }
    $uusia = Aja-Git 'rev-list --count HEAD..origin/main' 5000
    if (-not $uusia -or [int]$uusia -eq 0) {
        Write-Host 'Sovellus on ajan tasalla.' -ForegroundColor DarkGray
        return
    }
    if (Aja-Git 'status --porcelain --untracked-files=no' 5000) {
        Write-Host 'Kansiossa on omia muutoksia, joten päivitystä ei tehty. Käytetään nykyistä versiota.' -ForegroundColor Yellow
        return
    }
    if ($null -eq (Aja-Git 'merge --ff-only --quiet origin/main' 32000)) {
        Write-Host 'Päivitys ei onnistunut. Käytetään nykyistä versiota.' -ForegroundColor Yellow
        return
    }
    $viesti = Aja-Git 'log -1 --format=%s' 5000
    Write-Host "Päivitetty uusimpaan versioon ($uusia muutosta): $viesti" -ForegroundColor Green
}

Write-Host 'Haisunaata' -ForegroundColor Yellow
Paivita-Sovellus

if (-not (Test-Path $palvelin)) {
    Lopeta-Virheeseen "Tiedostoa palvelin\server.py ei löydy kansiosta $juuri. Pidä windows-kansio Haisunaatan kansion sisällä."
}

$python = Etsi-Python
if (-not $python) {
    Lopeta-Virheeseen ("Pythonia (3.8 tai uudempi) ei löytynyt.`n`n" +
        "Asenna Python osoitteesta https://www.python.org/downloads/ (valitse asennuksessa 'Add python.exe to PATH')`n" +
        "tai PowerShellissä: winget install Python.Python.3.12`n`nKäynnistä sitten Haisunaata uudelleen.")
}

Write-Host "Python: $python"
Remove-Item $tila -ErrorAction SilentlyContinue

# -X utf8: tiedostot ja tulosteet UTF-8:na Windowsin asetuksista riippumatta
$argumentit = "-X utf8 `"$palvelin`" --kaynnistin --portti $Portti"
$prosessi = Start-Process -FilePath $python -ArgumentList $argumentit -WorkingDirectory $juuri -NoNewWindow -PassThru
Start-Sleep -Milliseconds 800
if ($prosessi.HasExited) {
    Lopeta-Virheeseen 'Palvelin ei käynnistynyt. Katso virheilmoitus yltä.'
}

Write-Host ''
Write-Host 'Pyydetään järjestelmänvalvojan lupaa palomuurin avaamiseen pelin ajaksi…'
try {
    $apuriArg = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$apuri`" " +
                "-PalvelinPid $($prosessi.Id) -Portti $Portti -Python `"$python`" -TilaTiedosto `"$tila`""
    Start-Process -FilePath 'powershell.exe' -ArgumentList $apuriArg -Verb RunAs -WindowStyle Hidden | Out-Null
    Write-Host 'Palomuuriapuri käynnistetty. Aukko suljetaan automaattisesti, kun Haisunaata suljetaan.' -ForegroundColor Green
} catch {
    Set-Content -Path $tila -Value "hylatty $($prosessi.Id)" -Encoding ASCII
    Write-Host 'Lupaa ei annettu. Palomuuria ei avattu, joten puhelimet eivät pääse mukaan.' -ForegroundColor Red
    Write-Host 'Sulje Haisunaata ja käynnistä se uudelleen, jos haluat pelata puhelimilla.'
}
Write-Host ''
Write-Host 'Sulkeminen: läppärin näytön Sulje Haisunaata -nappi, Ctrl+C tai tämän ikkunan sulkeminen.'
Write-Host ''

$prosessi.WaitForExit()

# Apuri sulkee aukon heti palvelimen loputtua. Tarkistetaan se vielä (luku ei vaadi oikeuksia).
Start-Sleep -Seconds 2
$jaljella = Get-NetFirewallRule -Name 'Haisunaata-peli' -ErrorAction SilentlyContinue
if ($jaljella) {
    Write-Host 'HUOM: palomuurisääntö Haisunaata-peli on vielä olemassa.' -ForegroundColor Red
    Write-Host 'Sulje se PowerShellissä järjestelmänvalvojana: Remove-NetFirewallRule -Name Haisunaata-peli'
    Read-Host 'Paina Enter sulkeaksesi ikkunan' | Out-Null
} else {
    Write-Host 'Palomuurin aukko on suljettu. Näkemiin!' -ForegroundColor Green
    Start-Sleep -Seconds 3
}
