# Authorized pilot matrix via gh workflow_dispatch (UUID submission_id required).
$ErrorActionPreference = "Stop"
$Repo = "gaganpasupuleti/skillrivet-assessment-engine"
$Owner = "gaganpasupuleti"
$Av = "32b709b"
$Lp = "1.0.0"

$Cases = @(
  @{ key = "PY-002-good"; wf = "assess-python.yml"; pid = "PY-002"; rname = "skillrivet-student-fixtures-python"; sha = "b04c5d84c53f8abedf0318daf019f0b097651c99"; expect = "pass" },
  @{ key = "PY-002-bad-inventory"; wf = "assess-python.yml"; pid = "PY-002"; rname = "skillrivet-student-fixtures-python"; sha = "b9f82f873b39c570855f281af97651cb68bc9baa"; expect = "fail" },
  @{ key = "JV-009-good"; wf = "assess-java.yml"; pid = "JV-009"; rname = "skillrivet-student-fixtures-java"; sha = "1d837d323498728113d5c7044a427ec1d9d02fd9"; expect = "pass" },
  @{ key = "JV-009-bad-order"; wf = "assess-java.yml"; pid = "JV-009"; rname = "skillrivet-student-fixtures-java"; sha = "9823fa6fa1f7f93e90f0c20a1d84ab60cdc77010"; expect = "fail" },
  @{ key = "PY-002-corrected-good"; wf = "assess-python.yml"; pid = "PY-002"; rname = "skillrivet-student-fixtures-python"; sha = "ab424e5d67903ce52934cae69fd8e98d32bba8de"; expect = "pass" },
  @{ key = "JV-009-corrected-good"; wf = "assess-java.yml"; pid = "JV-009"; rname = "skillrivet-student-fixtures-java"; sha = "9ccecbfbc725b12a7369a06fa188ff50ebfe3ff4"; expect = "pass" }
)

$results = @()
foreach ($c in $Cases) {
  $sid = [guid]::NewGuid().ToString()
  $t0 = Get-Date
  gh workflow run $($c.wf) -R $Repo `
    -f submission_id=$sid `
    -f project_id=$($c.pid) `
    -f learning_package_version=$Lp `
    -f assessment_version=$Av `
    -f repo_owner=$Owner `
    -f repo_name=$($c.rname) `
    -f commit_sha=$($c.sha) | Out-Null
  Start-Sleep -Seconds 8
  $run = gh run list -R $Repo --workflow=$($c.wf) --limit 1 --json databaseId,status,conclusion,createdAt,updatedAt,url | ConvertFrom-Json
  $runId = $run[0].databaseId
  gh run watch $runId -R $Repo --exit-status 2>$null
  if ($LASTEXITCODE -ne 0) { $conclusion = "failure" } else { $conclusion = "success" }
  $run2 = gh run view $runId -R $Repo --json conclusion,status,createdAt,updatedAt | ConvertFrom-Json
  $dur = [int](([datetime]$run2.updatedAt) - ([datetime]$run2.createdAt)).TotalSeconds
  $results += [pscustomobject]@{
    fixtureKey = $c.key
    expected = $c.expect
    submissionId = $sid
    commitSha = $c.sha
    workflowRunId = $runId
    conclusion = $run2.conclusion
    durationSec = $dur
    url = "https://github.com/$Repo/actions/runs/$runId"
  }
  $results[-1] | ConvertTo-Json -Compress
}

$docs = Join-Path (Split-Path $PSScriptRoot -Parent) "docs"
New-Item -ItemType Directory -Force -Path $docs | Out-Null
$out = Join-Path $docs "REMOTE_PILOT_RESULTS.json"
$results | ConvertTo-Json -Depth 4 | Set-Content -Encoding utf8 $out
Write-Host "Wrote $out"