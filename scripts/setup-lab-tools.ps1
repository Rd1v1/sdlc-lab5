$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
New-Item -ItemType Directory -Force .tools, .cache, artifacts/labs4-8 | Out-Null
$repositories = @(
    @('DVWA','https://github.com/digininja/DVWA.git','b496a5d3de6b967410155e1b7d3e51e9d035eb22'),
    @('sqlmap','https://github.com/sqlmapproject/sqlmap.git','c36d0564814ba4c2c92ab1d470596d36f090b3c7')
)
foreach ($item in $repositories) {
    $target = Join-Path .tools $item[0]
    if (-not (Test-Path $target)) {
        git clone --no-checkout $item[1] $target
        if ($LASTEXITCODE) { throw "Clone failed: $target" }
        git -C $target checkout --detach $item[2]
        if ($LASTEXITCODE) { throw "Checkout failed: $target" }
    }
    $actual = git -C $target rev-parse HEAD
    if ($actual -ne $item[2]) { throw "Unexpected tool revision in $target; preserve and inspect manually." }
}
if (-not (Test-Path .tools/burp.jar)) {
    Invoke-WebRequest 'https://portswigger.net/burp/releases/startdownload?product=community&type=jar&version=2026.1' -OutFile .tools/burp.jar
}
if ((Get-FileHash .tools/burp.jar).Hash -ne 'AB4BCA0442333B5F26357EDB9F5BE19ECB671ABD69C233271D7ABA1DDB69272D') { throw 'Burp checksum mismatch' }
Write-Host 'Pinned local source tools ready. Container scanner images are pinned in scripts/scan-labs.ps1.'
