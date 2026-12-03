[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

& node (Join-Path $PSScriptRoot 'demo\package.js')
if ($LASTEXITCODE -ne 0) {
    throw 'Static demo packaging failed.'
}
