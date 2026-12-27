# Creates .env with fresh random secrets. Never overwrites an existing one.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$target = Join-Path $root '.env'
if (Test-Path $target) { Write-Output '.env already exists, left unchanged.'; exit 0 }
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$lines = foreach ($line in [System.IO.File]::ReadAllLines((Join-Path $PSScriptRoot 'env.template'))) {
    if ($line.EndsWith('=__RANDOM__')) {
        $bytes = New-Object byte[] 32
        $rng.GetBytes($bytes)
        $line.Replace('__RANDOM__', -join ($bytes | ForEach-Object { $_.ToString('x2') }))
    } else { $line }
}
[System.IO.File]::WriteAllText($target, (($lines -join "`n") + "`n"), (New-Object System.Text.UTF8Encoding $false))
Write-Output 'Created .env. Next: paste your Gemini key into it.'
