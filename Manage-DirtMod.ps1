param([ValidateSet('Install','Verify','Uninstall')][string]$Mode='Install',[ValidateSet('Original','2K','4K')][string]$Texture='Original',[string]$GameDir='C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\games\Ghost Recon Breakpoint')
$ErrorActionPreference='Stop'
$GameDir=(Resolve-Path -LiteralPath $GameDir).Path.TrimEnd('\')
if (-not (Test-Path -LiteralPath (Join-Path $GameDir 'GRB.exe') -PathType Leaf)){throw 'Select your Breakpoint game folder.'}
if($Mode -ne 'Verify' -and (Get-Process -Name 'GRB','GRB_UPP','GRB_vulkan','GRB_UPP_vulkan' -ErrorAction SilentlyContinue)){throw 'Close Breakpoint first.'}
$m=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'manifest.json') -Raw | ConvertFrom-Json
$allowed=@{};$desired=@{};$source=@{}
foreach($p in $m.base.PSObject.Properties){$allowed[$p.Name]=@($p.Value);$desired[$p.Name]=$p.Value;$source[$p.Name]=Join-Path (Join-Path $PSScriptRoot 'Payload') $p.Name}
foreach($variant in $m.optional_hd.PSObject.Properties){foreach($p in $variant.Value.PSObject.Properties){$allowed[$p.Name]=@($allowed[$p.Name] | Where-Object {$_})+@($p.Value);if($Texture -eq $variant.Name){$desired[$p.Name]=$p.Value;$source[$p.Name]=Join-Path (Join-Path $PSScriptRoot ('Optional HD\'+$variant.Name)) ([IO.Path]::GetFileName($p.Name))}}}
function Target([string]$rel){if($rel -notmatch '^(ShaderFixes|modCustomUI)/[A-Za-z0-9_.-]+$'){throw "Unexpected manifest path: $rel"};$p=[IO.Path]::GetFullPath((Join-Path $GameDir $rel));if(-not $p.StartsWith($GameDir+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Path escaped destination'};return $p}
function Hash($p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
if($Mode -eq 'Install'){$ini=Join-Path $GameDir 'd3dx.ini';if(-not(Test-Path -LiteralPath $ini)){throw 'Install compatible 3DMigoto first.'};if(-not(Select-String -LiteralPath $ini -Pattern '^\s*include_recursive\s*=\s*modCustomUI\s*(?:;.*)?$' -Quiet)){throw '3DMigoto must include modCustomUI; see README.'};foreach($rel in $desired.Keys){if((Hash $source[$rel]) -ne $desired[$rel]){throw "Package hash mismatch: $rel"}}}
foreach($rel in $allowed.Keys){$t=Target $rel;if(Test-Path -LiteralPath $t){if(-not(Test-Path -LiteralPath $t -PathType Leaf)){throw "Not a file: $rel"};if((Hash $t) -notin $allowed[$rel]){throw "Conflicting/changed file: $rel. Resolve conflict first; nothing changed."}}}
if($Mode -eq 'Verify'){foreach($rel in $desired.Keys){$t=Target $rel;if(-not(Test-Path -LiteralPath $t) -or (Hash $t) -ne $desired[$rel]){throw "Missing/different: $rel"}};foreach($rel in $allowed.Keys){if(-not $desired.ContainsKey($rel) -and (Test-Path -LiteralPath (Target $rel))){throw "Unexpected optional file: $rel"}};Write-Host "Verified $($desired.Count) files ($Texture).";exit}
if($Mode -eq 'Uninstall'){foreach($rel in $allowed.Keys){$t=Target $rel;if(Test-Path -LiteralPath $t){Remove-Item -LiteralPath $t}};Write-Host 'Removed only exact recognized Dirt Mod files.';exit}
foreach($rel in $desired.Keys){$t=Target $rel;$dir=Split-Path -Parent $t;if(-not(Test-Path -LiteralPath $dir)){New-Item -ItemType Directory -Path $dir | Out-Null};if(-not(Test-Path -LiteralPath $t) -or (Hash $t) -ne $desired[$rel]){Copy-Item -LiteralPath $source[$rel] -Destination $t -Force};if((Hash $t) -ne $desired[$rel]){throw "Copy verification failed: $rel"}}
foreach($rel in $allowed.Keys){if(-not $desired.ContainsKey($rel)){$t=Target $rel;if(Test-Path -LiteralPath $t){Remove-Item -LiteralPath $t}}}
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'game-path.txt'),$GameDir)
Write-Host "Installed/verified $($desired.Count) Dirt Mod files ($Texture)."
