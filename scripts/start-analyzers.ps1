param([ValidateRange(1024,65535)][int]$BurpPort=18081)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
function CheckExit([string]$step) { if ($LASTEXITCODE) { throw "$step failed" } }
$names = docker ps -a --format '{{.Names}}'
if ($names -contains 'sdlc-lab5-sonar') { docker start sdlc-lab5-sonar | Out-Null }
else {
    docker run -d --name sdlc-lab5-sonar -p 127.0.0.1:9000:9000 -e SONAR_ES_BOOTSTRAP_CHECKS_DISABLE=true --memory 3g sonarqube@sha256:4905574ab8584dcac1a06c01cdc43a4ce9e369723ac4a7ab1d029c1bf71e6fe9
}
CheckExit 'Sonar startup'
if ($names -contains 'sdlc-lab5-burp') {
    $existingBurp = docker inspect sdlc-lab5-burp | ConvertFrom-Json
    $existingPort = $existingBurp.HostConfig.PortBindings.'8080/tcp'[0].HostPort
    if ($existingPort -ne "$BurpPort") {
        # The previous lab container published 8080. Its preferences, EULA and
        # logs persist in the same project-local .state/burp mount.
        docker stop sdlc-lab5-burp | Out-Null
        docker rm sdlc-lab5-burp | Out-Null
        CheckExit 'Burp port migration'
        $names = $names | Where-Object { $_ -ne 'sdlc-lab5-burp' }
    }
}
if ($names -contains 'sdlc-lab5-burp') { docker start sdlc-lab5-burp | Out-Null }
else {
    if (-not (Test-Path .tools/burp.jar)) { throw 'Run scripts/setup-lab-tools.ps1 first' }
    docker run -d -i --name sdlc-lab5-burp --network sdlc-lab5-dvwa_frontend -p "127.0.0.1:${BurpPort}:8080" -v "${PWD}/.tools/burp.jar:/burp.jar:ro" -v "${PWD}/lab5/burp-config.json:/config.json:ro" -v "${PWD}/.state/burp:/data" eclipse-temurin@sha256:8da0490fa9a3c26867012019565948eef0ee69438f5c75ac28146967bae984b5 java '-Djava.awt.headless=true' '-Duser.home=/data' -jar /burp.jar --use-defaults --disable-auto-update --data-dir=/data --config-file=/config.json
}
CheckExit 'Burp startup'
Write-Host 'Sonar readiness: http://127.0.0.1:9000/api/system/status must show UP.'
Write-Host "Burp loopback proxy: 127.0.0.1:$BurpPort (probe: python -m lab5.burp_probe --proxy-port $BurpPort)"
Write-Host 'First Burp launch: docker attach sdlc-lab5-burp, read/accept EULA yourself, then detach Ctrl-P Ctrl-Q. Later launches reuse project-local preferences.'
