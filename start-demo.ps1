[CmdletBinding()]
param(
    [ValidateRange(1024, 65535)]
    [int] $Port = 4173
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

if ($IsWindows) {
    while ($true) {
        $processIds = @(
            Get-NetTCPConnection -State Listen |
                Where-Object {
                    $_.LocalPort -eq $Port -and
                    $_.LocalAddress -in @('127.0.0.1', '0.0.0.0', '::', '::ffff:127.0.0.1')
                } |
                Select-Object -ExpandProperty OwningProcess -Unique
        )
        if ($processIds.Count -eq 0) {
            break
        }

        foreach ($processId in $processIds) {
            $ownerProcess = Get-Process -Id $processId
            Write-Host "Port $Port is already used by $($ownerProcess.ProcessName) (PID $processId)."
            $answer = Read-Host 'Stop this process before starting the demo? [y/N]'
            if ($answer -notin @('y', 'yes')) {
                Write-Host "Demo startup cancelled. Use -Port with another port to leave this process running."
                return
            }

            Stop-Process -Id $processId -Confirm:$false
            Wait-Process -InputObject $ownerProcess -Timeout 5
        }
    }
}

& (Join-Path $PSScriptRoot 'build-demo.ps1')
& node (Join-Path $PSScriptRoot 'demo\serve.js') $Port
if ($LASTEXITCODE -ne 0) {
    throw 'Static demo preview failed.'
}
