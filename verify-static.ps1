param([switch]$Sonar, [string]$Source)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$lab = 'labs4-8/lab5'
$work = (New-Item -Type Directory -Force '.state/php').FullName
$out = (New-Item -Type Directory -Force "$lab/artifacts").FullName
$file = 'dvwa-blind-low.php'
$target = ".state/php/$file"
$sha = '28E34B5F7F4DD2AE1A38B1FAE4C1BF67AAF3B98791C4A6C7560E322D1079F73A'
if ($Source) {
    Copy-Item -LiteralPath $Source -Destination $target
} elseif (!(Test-Path $target)) {
    $uri = 'https://raw.githubusercontent.com/digininja/DVWA/502ac150ce37c20ca6e04cab7c5ca959f315f2d0/vulnerabilities/sqli_blind/source/low.php'
    Invoke-WebRequest -Uri $uri -OutFile $target -UseBasicParsing
}
if ((Get-FileHash $target).Hash -ne $sha) { throw 'Unexpected PHP source hash' }
$env:PYTHONUTF8 = '1'
$prevEap = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
& .\.venv\Scripts\semgrep.exe scan --metrics=off --disable-version-check --no-git-ignore --config "$lab/php-sql-taint.yml" --json --output "$out/semgrep-dvwa.json" $target
$ErrorActionPreference = $prevEap
if ($LASTEXITCODE) { throw "Semgrep exited with $LASTEXITCODE" }
$scan = Get-Content "$out/semgrep-dvwa.json" -Raw | ConvertFrom-Json
$lines = ($scan.results | ForEach-Object { $_.start.line } | Sort-Object) -join ','
if ($scan.errors.Count -or $lines -ne '13,34' -or $scan.paths.scanned.Count -ne 1) { throw 'Unexpected Semgrep result' }
Write-Output "Semgrep $($scan.version), exit 0, SHA256 $sha, findings on lines $lines"
if (!$Sonar) { return }

if (!$env:SONAR_TOKEN) { throw 'Set SONAR_TOKEN for the local SonarQube server' }
$key = 'sdlc-lab5-dvwa'
$server = 'http://127.0.0.1:19005'
$headers = @{Authorization = "Bearer $env:SONAR_TOKEN"}
function Get-SonarResult([string]$Path) {
    Invoke-RestMethod -Uri "$server/api/$Path" -Headers $headers -MaximumRedirection 0 -TimeoutSec 30
}
$version = (Get-SonarResult 'system/status').version
$profile = (Get-SonarResult "qualityprofiles/search?project=$key&language=php").profiles | Where-Object language -eq php
if ($profile.name -ne 'SDLC LAB 5 PHP') { throw 'Check PHP profile assignment' }
$rule = Get-SonarResult "rules/search?activation=true&qprofile=$($profile.key)&rule_key=php:S2077"
if ($rule.total -ne 1) { throw 'Activate php:S2077 for the project' }
$taint = Get-SonarResult 'rules/search?rule_key=php:S3649'
$scanner = 'sonarsource/sonar-scanner-cli@sha256:8bb84373f00346f9a579adb7ccb2999f8cd050ab7167fa9ae08a16069de03c84'
$task = "task-$([guid]::NewGuid().ToString('N')).txt"
$dockerArgs = @(
    'run','--rm','--network','container:sdlc-lab5-sonar',
    '-e','SONAR_HOST_URL=http://127.0.0.1:9000','-e','SONAR_TOKEN',
    '--mount',"type=bind,source=$work,target=/usr/src",$scanner,
    "-Dsonar.projectKey=$key","-Dsonar.sources=$file",'-Dsonar.scm.disabled=true',
    '-Dsonar.working.directory=/tmp/scannerwork',"-Dsonar.scanner.metadataFilePath=/usr/src/$task"
)
$log = & docker @dockerArgs 2>&1
$code = $LASTEXITCODE
$log = $log | ForEach-Object { "$_".Replace($env:SONAR_TOKEN,'[redacted]') }
$log | Set-Content "$out/sonar-scanner.log" -Encoding utf8
if ($code) { throw "Scanner exited with $code. Check sonar-scanner.log" }
$id = (Get-Content "$work/$task" | ConvertFrom-StringData).ceTaskId
if (!$id) { throw 'Missing task id' }
for ($i = 0; $i -lt 90; $i++) {
    $job = (Get-SonarResult "ce/task?id=$id").task
    if ($job.status -notin 'PENDING','IN_PROGRESS') { break }
    Start-Sleep -Seconds 2
}
if ($job.status -ne 'SUCCESS' -or $job.componentKey -ne $key) { throw 'SonarQube task failed or timed out' }
$issues = Get-SonarResult "issues/search?componentKeys=$key&resolved=false"
$hotspots = Get-SonarResult "hotspots/search?project=$key"
$issues | ConvertTo-Json -Depth 20 | Set-Content "$out/sonarqube-issues.json" -Encoding utf8
$hotspots | ConvertTo-Json -Depth 20 | Set-Content "$out/sonarqube-hotspots.json" -Encoding utf8
[ordered]@{
    date = (Get-Date).ToString('o')
    sourceSHA256 = $sha
    server = $version
    profile = $profile.name
    activeRules = $profile.activeRuleCount
    S2077Active = $rule.total
    S3649Available = $taint.total
    exitCode = $code
    taskStatus = $job.status
    analysis = $job.analysisId
    issues = $issues.paging.total
    hotspots = $hotspots.paging.total
} | ConvertTo-Json | Tee-Object -FilePath "$out/sonarqube-run.json"
