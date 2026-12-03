[CmdletBinding()]
param(
    [ValidateRange(1024, 65535)]
    [int] $Port = 4173
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

& (Join-Path $PSScriptRoot 'build-demo.ps1')
& node (Join-Path $PSScriptRoot 'demo\serve.js') $Port
if ($LASTEXITCODE -ne 0) {
    throw 'Static demo preview failed.'
}
