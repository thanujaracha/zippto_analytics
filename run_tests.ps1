# Runs all five test files at the same time (about 15 seconds). Usage: .\run_tests.ps1
$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$runs = foreach ($name in "cleaning", "margin", "answers", "experiment", "dashboard") {
    $log = Join-Path $env:TEMP "zippto_test_$name.txt"
    $p = Start-Process $py "-m pytest -q -p no:cacheprovider tests/test_$name.py" -WorkingDirectory $PSScriptRoot -NoNewWindow -PassThru -RedirectStandardOutput $log
    $null = $p.Handle
    [pscustomobject]@{ Name = $name; Process = $p; Log = $log }
}
$failed = 0
foreach ($r in $runs) {
    $r.Process.WaitForExit()
    if ($r.Process.ExitCode -ne 0) { $failed++; Get-Content $r.Log }
    "{0,-12} {1}" -f $r.Name, (Get-Content $r.Log -Tail 1)
}
if ($failed) { "$failed test file(s) FAILED. Do not deploy."; exit 1 } else { "All tests passed." }
