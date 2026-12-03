[CmdletBinding(SupportsShouldProcess)]
param()

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Invoke-Git {
    param([string[]] $GitArguments)

    & git @GitArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Git command failed (exit $LASTEXITCODE)."
    }
}

& node --test (Join-Path $PSScriptRoot 'demo\tests\demo.test.js')
if ($LASTEXITCODE -ne 0) {
    throw 'Demo validation failed; nothing was published.'
}
& (Join-Path $PSScriptRoot 'build-demo.ps1')

$origin = Invoke-Git -GitArguments @('-C', $PSScriptRoot, 'remote', 'get-url', 'origin')
$sourceCommit = Invoke-Git -GitArguments @('-C', $PSScriptRoot, 'rev-parse', '--short=12', 'HEAD')
$dirty = @(Invoke-Git -GitArguments @('-C', $PSScriptRoot, 'status', '--porcelain')).Count -gt 0
if ($dirty) {
    Write-Warning 'Publishing the current working-tree demo, including uncommitted changes. Source changes will not be committed or pushed.'
}
if (-not $PSCmdlet.ShouldProcess('origin/gh-pages', 'Publish generated static demo')) {
    return
}

$authorName = Invoke-Git -GitArguments @('-C', $PSScriptRoot, 'var', 'GIT_AUTHOR_IDENT')
if ($authorName -notmatch '^(?<name>.+) <(?<email>[^>]+)> \d+ [+-]\d+$') {
    throw 'Could not resolve the Git author identity.'
}
$commitName = $Matches.name
$commitEmail = $Matches.email
$existingBranch = @(Invoke-Git -GitArguments @('-C', $PSScriptRoot, 'ls-remote', '--heads', 'origin', 'refs/heads/gh-pages'))
$staging = Join-Path ([System.IO.Path]::GetTempPath()) ("az-capacity-pages-{0}" -f [guid]::NewGuid())

try {
    New-Item -ItemType Directory -Path $staging | Out-Null
    Invoke-Git -GitArguments @('init', '--quiet', '--initial-branch=gh-pages', $staging)
    Invoke-Git -GitArguments @('-C', $staging, 'config', 'core.autocrlf', 'false')
    Invoke-Git -GitArguments @('-C', $staging, 'remote', 'add', 'origin', $origin)
    if ($existingBranch.Count -gt 0) {
        Invoke-Git -GitArguments @('-C', $staging, 'fetch', '--quiet', '--depth=1', 'origin', 'refs/heads/gh-pages')
        Invoke-Git -GitArguments @('-C', $staging, 'checkout', '--quiet', '-B', 'gh-pages', 'FETCH_HEAD')
        Invoke-Git -GitArguments @('-C', $staging, 'rm', '-r', '--quiet', '--ignore-unmatch', '.')
    }
    $site = Join-Path $PSScriptRoot 'artifacts\demo\az-capa'
    Get-ChildItem -LiteralPath $site -Force | Copy-Item -Destination $staging -Recurse
    Invoke-Git -GitArguments @('-C', $staging, 'add', '--all')
    & git -C $staging diff --cached --quiet --exit-code
    if ($LASTEXITCODE -eq 0) {
        Write-Host 'The gh-pages branch already matches the generated demo.'
        return
    }
    if ($LASTEXITCODE -ne 1) {
        throw 'Could not compare the generated demo with gh-pages.'
    }
    $sourceDescription = if ($dirty) { "$sourceCommit, working tree" } else { $sourceCommit }
    $message = "Publish static ODCR demo ($sourceDescription)`n`nCo-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
    Invoke-Git -GitArguments @('-C', $staging, '-c', "user.name=$commitName", '-c', "user.email=$commitEmail", 'commit', '--quiet', '-m', $message)
    Invoke-Git -GitArguments @('-C', $staging, 'push', 'origin', 'HEAD:refs/heads/gh-pages')
    Write-Host 'Published generated assets to gh-pages. Source branch and working tree were not changed.'
}
finally {
    if (Test-Path -LiteralPath $staging) {
        Remove-Item -LiteralPath $staging -Recurse -Force
    }
}
