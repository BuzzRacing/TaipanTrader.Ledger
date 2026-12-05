@echo off
setlocal
set "SEATRADER_PORT_DIR=%~dp0.."
set "SEATRADER_PORT_ID=%~1"
powershell.exe -NoProfile -Command "$page = [Uri]::new((Resolve-Path -LiteralPath (Join-Path $env:SEATRADER_PORT_DIR 'index.html')).Path); $url = $page.AbsoluteUri + '#' + $env:SEATRADER_PORT_ID; $edge = Join-Path ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) 'Microsoft\Edge\Application\msedge.exe'; $chrome = Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe'; $browser = @($edge, $chrome) | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1; if ($browser) { Start-Process -FilePath $browser -ArgumentList $url } else { Start-Process -FilePath $url }"
exit /b %errorlevel%
