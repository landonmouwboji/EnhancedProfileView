$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$secret = Read-Host 'Enter your approved EnhancedProfileView API key (or leave blank for demo)' -AsSecureString
$env:HYPIXEL_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
if (-not $env:HYPIXEL_API_KEY) { $env:EPV_DEMO = '1' } else { $env:EPV_DEMO = '0' }
try { python backend/server.py } finally { Remove-Item Env:HYPIXEL_API_KEY -ErrorAction SilentlyContinue; Remove-Item Env:EPV_DEMO -ErrorAction SilentlyContinue }
