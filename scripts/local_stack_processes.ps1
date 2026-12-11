[CmdletBinding(SupportsShouldProcess)]
param([ValidateSet('Status', 'Stop')][string]$Action = 'Status')

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$launcher = Join-Path $repoRoot 'run_local_stack.bat'
$nodeModules = (Join-Path $repoRoot 'frontend\node_modules\').ToLowerInvariant()
$launcherPattern = '(?i)\s/[kc]\s+call\s+"?' + [regex]::Escape($launcher) + '"?\s+(backend|frontend)\s+\d+'
$processes = @(Get-CimInstance Win32_Process)
$targets = @{}

# Only launcher-owned service windows and this checkout's Next.js processes.
# A port number or a generic "python"/"node" process name is not ownership proof.
foreach ($process in $processes) {
    $command = [string]$process.CommandLine
    $ownedWindow = $process.Name -eq 'cmd.exe' -and $command -match $launcherPattern
    $ownedNode = $process.Name -eq 'node.exe' -and $command.Replace('/', '\').ToLowerInvariant().Contains($nodeModules)
    if ($ownedWindow -or $ownedNode) { $targets[[int]$process.ProcessId] = $process }
}

do {
    $added = $false
    foreach ($process in $processes) {
        $parent = $targets[[int]$process.ParentProcessId]
        if ($parent -and !$targets.ContainsKey([int]$process.ProcessId) -and $process.CreationDate -ge $parent.CreationDate) {
            $targets[[int]$process.ProcessId] = $process
            $added = $true
        }
    }
} while ($added)

if (!$targets.Count) {
    Write-Host '[INFO] No launcher-owned project processes are running.'
    exit 0
}

if ($Action -eq 'Status') {
    Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
        Where-Object { $targets.ContainsKey([int]$_.OwningProcess) } |
        Select-Object LocalPort, OwningProcess -Unique |
        ForEach-Object { Write-Host ('[INFO] Project service: http://localhost:{0} (PID {1})' -f $_.LocalPort, $_.OwningProcess) }
    Write-Host '[INFO] Use run_local_stack.bat restart to reload, or run_local_stack.bat stop to close these services.'
    exit 2
}

# Stop supervisors first so they cannot respawn the server children.
foreach ($process in ($targets.Values | Sort-Object CreationDate)) {
    $current = Get-CimInstance Win32_Process -Filter "ProcessId=$($process.ProcessId)"
    if (!$current -or $current.CreationDate -ne $process.CreationDate -or $current.CommandLine -ne $process.CommandLine) { continue }
    if ($PSCmdlet.ShouldProcess("$($process.Name) PID $($process.ProcessId)", 'Stop project process')) {
        try {
            Stop-Process -Id $process.ProcessId -Force -ErrorAction Stop
            Write-Host "[OK] Stopped $($process.Name) PID $($process.ProcessId)."
        } catch {
            if (Get-Process -Id $process.ProcessId -ErrorAction SilentlyContinue) { throw }
        }
    }
}
