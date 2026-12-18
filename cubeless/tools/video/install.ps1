# Restore this repository's Windows video tools without changing the user's PATH.
param([switch]$LinkWorkspace)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$skills = Join-Path $root '.agents\skills'
$assets = Get-Content -Raw "$PSScriptRoot\assets.json" | ConvertFrom-Json
$setup = Join-Path $root 'Saved\Video\Setup'
$ff = Join-Path $PSScriptRoot 'ffmpeg'
$sfx = Join-Path $skills 'media-use\audio\assets\sfx'
$archiveHash = 'b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd'
$release = 'ffmpeg-9.1-essentials_build'
$revision = '3eaf9df9fe76660a16ca1715b683817d8ee8c83e'

function Test-VideoHash($file, $expected) {
    return (Test-Path -LiteralPath $file -PathType Leaf) -and
        ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -eq $expected)
}

function Get-VideoAsset($url, $file, $expected) {
    if (Test-VideoHash $file $expected) { return }
    $part = Join-Path $setup ([guid]::NewGuid().ToString() + '.part')
    try {
        curl.exe --proto '=https' --proto-redir '=https' -fsSL --retry 3 -o $part $url
        if ($LASTEXITCODE -ne 0 -or !(Test-VideoHash $part $expected)) {
            throw "Download or SHA256 check failed for $url"
        }
        Move-Item -LiteralPath $part -Destination $file -Force
    } finally {
        if (Test-Path -LiteralPath $part) { Remove-Item -LiteralPath $part }
    }
}

node.exe -e "const [m,n]=process.versions.node.split('.').map(Number);process.exit(m>22 || (m===22 && n>=19)?0:1)"
if ($LASTEXITCODE) { throw 'Node.js 22.19+ required' }
python.exe -c "import sys; sys.exit(sys.version_info < (3,10))"
if ($LASTEXITCODE) { throw 'Python 3.10+ required' }
foreach ($dir in @($setup, "$root\Saved\Video\Input", "$root\Saved\Video\Output", "$root\Saved\Video\Temp", $ff, $sfx)) {
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
}

$executables = $assets.ffmpeg.PSObject.Properties
if ($executables | Where-Object { !(Test-VideoHash "$ff\bin\$($_.Name)" $_.Value) }) {
    $zip = Join-Path $setup "$release.zip"
    Get-VideoAsset "https://www.gyan.dev/ffmpeg/builds/packages/$release.zip" $zip $archiveHash
    tar.exe -xf $zip --strip-components=1 -C $ff "$release/bin" "$release/LICENSE"
    if ($LASTEXITCODE) { throw 'FFmpeg extraction failed' }
    foreach ($exe in $executables) {
        if (!(Test-VideoHash "$ff\bin\$($exe.Name)" $exe.Value)) { throw "Invalid $($exe.Name)" }
    }
}
foreach ($item in $assets.sfx.PSObject.Properties) {
    $name = $item.Name
    Get-VideoAsset "https://raw.githubusercontent.com/heygen-com/hyperframes/$revision/skills/media-use/audio/assets/sfx/$name" "$sfx\$name" $item.Value
}
Push-Location $PSScriptRoot
try {
    npm.cmd ci --ignore-scripts --no-audit --no-fund
    if ($LASTEXITCODE) { throw 'npm ci failed' }
    node.exe .\video.mjs --version
    if ($LASTEXITCODE) { throw 'HyperFrames check failed' }
    node.exe .\video.mjs --ffmpeg-skill _contract doctor
    if ($LASTEXITCODE) { throw 'FFmpeg check failed' }
} finally {
    Pop-Location
}

# Optional discovery from the enclosing Codex workspace in a nested checkout.
if ($LinkWorkspace) {
    $parent = Split-Path -Parent $root
    if (!(Test-Path -LiteralPath "$parent\AGENTS.md") -or (Test-Path -LiteralPath "$parent\.git")) {
        throw 'Only link into an enclosing Codex workspace with AGENTS.md outside Git.'
    }
    $links = Join-Path $parent '.agents\skills'
    New-Item -ItemType Directory -Force -Path $links | Out-Null
    foreach ($name in 'hyperframes','hyperframes-cli','hyperframes-registry','media-use','reverse-any-video','style-sampling','ffmpeg-skill') {
        $target = Join-Path $skills $name
        $link = Join-Path $links $name
        $existing = Get-Item -LiteralPath $link -Force -ErrorAction SilentlyContinue
        if ($existing) {
            if ($existing.LinkType -ne 'Junction' -or $existing.Target -notcontains $target) {
                throw "Existing workspace skill left unchanged: $link"
            }
        } else {
            New-Item -ItemType Junction -Path $link -Target $target | Out-Null
        }
    }
}
