[CmdletBinding()]
param([string]$Archive)
$ErrorActionPreference = 'Stop'
$version = '1.0.0'
$name = "ml-inbetweener-blender-win64-v$version.zip"
$parent = Join-Path $env:LOCALAPPDATA 'Cubeless/MotionInbetweener'
$target = Join-Path $parent $version
$installed = Join-Path $target 'ml_inbetweener'

function Test-WorkerInstall([string]$Root) {
    foreach ($relative in 'runtime/python.exe', 'inference/worker.py', 'model/model.onnx', 'model/model_meta.json') {
        $file = Get-Item -LiteralPath (Join-Path $Root $relative) -ErrorAction SilentlyContinue
        if (-not $file -or $file.PSIsContainer -or $file.Length -eq 0) {
            throw "Missing or empty worker file: $relative"
        }
    }
    $info = New-Object System.Diagnostics.ProcessStartInfo
    $info.FileName = Join-Path $Root 'runtime/python.exe'
    $info.WorkingDirectory = $Root
    $info.Arguments = '-B -u inference/worker.py'
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardInput = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $worker = [Diagnostics.Process]::Start($info)
    try {
        $stdout = $worker.StandardOutput.ReadToEndAsync()
        $stderr = $worker.StandardError.ReadToEndAsync()
        $worker.StandardInput.WriteLine('{"cmd":"preload","model_dir":"model","device":"cpu"}')
        $worker.StandardInput.WriteLine('{"cmd":"shutdown"}')
        $worker.StandardInput.Close()
        if (-not $worker.WaitForExit(60000)) { throw 'Worker model check timed out.' }
        $log = $stderr.GetAwaiter().GetResult()
        if ($worker.ExitCode -ne 0) { throw "Worker exited with code $($worker.ExitCode). $log" }
        $lines = @($stdout.GetAwaiter().GetResult() -split '\r?\n' | Where-Object { $_ })
        if ($lines.Count -ne 3) { throw "Unexpected worker startup response. $log" }
        $ready, $loaded, $stopped = @($lines | ForEach-Object { ConvertFrom-Json -InputObject $_ })
        if ($ready.status -ne 'ready' -or $loaded.status -ne 'ok' -or
            $loaded.backend -ne 'onnx' -or $loaded.provider -ne 'CPUExecutionProvider' -or
            $loaded.joint_names.Count -ne 23 -or -not $stopped.shutdown) {
            throw "Worker could not load the 23-joint ONNX model. $($loaded.error)"
        }
    } finally {
        try {
            if (-not $worker.HasExited) { $worker.Kill(); $worker.WaitForExit() }
        } finally { $worker.Dispose() }
    }
}

function Confirm-ExistingInstall {
    try { Test-WorkerInstall $installed }
    catch { throw "Worker validation failed at '$installed'. Move '$target' aside and rerun SetupWorker.ps1. $($_.Exception.Message)" }
}

if (Test-Path -LiteralPath $target) {
    Confirm-ExistingInstall
    Write-Output $installed
    return
}
$parent = [IO.Path]::GetFullPath($parent)
$stageName = [guid]::NewGuid().ToString('N')
$stage = (New-Item -ItemType Directory -Path (Join-Path $parent $stageName)).FullName
try {
    if (-not $Archive) {
        $Archive = Join-Path $stage $name
        Invoke-WebRequest -UseBasicParsing -Uri "https://github.com/lopezmauro/ml-Inbetweener/releases/download/v$version/$name" -OutFile $Archive
    }
    $archivePath = (Get-Item -LiteralPath $Archive).FullName
    $sha = [Security.Cryptography.SHA256]::Create()
    $stream = [IO.File]::OpenRead($archivePath)
    try { $digest = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '') }
    finally { $stream.Dispose(); $sha.Dispose() }
    if ($digest -ne 'bcfc6fec7977a72df9ce18bb6095977eaae2705967ed316486218ae9e9a60de5') {
        throw 'Unexpected release archive SHA256'
    }
    $expanded = Join-Path $stage 'expanded'
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory($archivePath, $expanded)
    Test-WorkerInstall (Join-Path $expanded 'ml_inbetweener')
    try { [IO.Directory]::Move($expanded, $target) }
    catch [IO.IOException] {
        if (-not (Test-Path -LiteralPath $target)) { throw }
        Confirm-ExistingInstall
    }
} finally {
    $resolved = (Get-Item -LiteralPath $stage).FullName
    if ([IO.Path]::GetDirectoryName($resolved) -ne $parent -or [IO.Path]::GetFileName($resolved) -ne $stageName) {
        throw "Unexpected staging directory: $resolved"
    }
    Remove-Item -LiteralPath $resolved -Recurse -Force
}
Write-Output $installed
