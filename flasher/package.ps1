param(
    [Parameter(Mandatory=$true)][string]$DriverFolder,
    [string]$Python='python',
    [string]$Destination='dist'
)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$dist=Join-Path $Destination 'esp01s-dht22-Windows-x64'
if(Test-Path -LiteralPath $dist){throw 'Use a fresh output directory.'}
if((Get-AuthenticodeSignature (Join-Path $DriverFolder 'CH341SER.EXE')).Status -ne 'Valid'){throw 'Invalid WCH installer signature.'}
$runtime=Join-Path $dist 'runtime'
$drv=Join-Path $dist 'drivers'
New-Item -ItemType Directory -Force $runtime,$drv | Out-Null
Copy-Item -LiteralPath (Join-Path $DriverFolder 'CH341SER.EXE') -Destination $drv
Copy-Item -LiteralPath "$PSScriptRoot/image.py","$PSScriptRoot/worker.py","$root/firmware/release-input/sensor.dat" -Destination $runtime
Copy-Item -LiteralPath "$PSScriptRoot/使用说明.txt","$root/LICENSE","$root/NOTICE.md" -Destination $dist
$photos=Join-Path $dist '选购对照图'
New-Item -ItemType Directory -Path $photos | Out-Null
foreach($name in 'esp01s.jpg','dht22.jpg','board-front.jpg','board-back.jpg'){
    Copy-Item -LiteralPath "$root/docs/guide/$name" -Destination $photos
}
& $Python -X utf8 "$PSScriptRoot/runtime.py" $runtime
if($LASTEXITCODE){throw 'Failed to assemble runtime.'}
$exe=Join-Path (Resolve-Path $dist).Path '温湿度传感器刷写工具.exe'
& "$env:WINDIR/Microsoft.NET/Framework64/v4.0.30319/csc.exe" /nologo /codepage:65001 /optimize+ /target:winexe /platform:x64 /r:System.Drawing.dll /r:System.Windows.Forms.dll "/out:$exe" "$PSScriptRoot\Launcher.cs"
if($LASTEXITCODE){throw 'Compiler failed.'}
$p=Start-Process -FilePath $exe -ArgumentList '--check' -PassThru -Wait -WindowStyle Hidden
if($p.ExitCode){throw 'Check failed. Check driver file hashes in Launcher.cs.'}
& $Python -X utf8 -c 'import shutil,sys;shutil.make_archive(sys.argv[1],"zip",sys.argv[1])' $dist
if($LASTEXITCODE){throw 'Zip failed.'}
Get-FileHash -LiteralPath "$dist.zip"
