param(
    [switch]$SkipInstaller,
    [string]$DistDirName = "dist",
    [string]$AppVersion = "0.1.0"
)

$ErrorActionPreference = "Stop"
$packageDir = $PSScriptRoot
$rootDir = Split-Path -Parent $packageDir
$venvDir = Join-Path $packageDir ".venv"
$python = Join-Path $venvDir "Scripts\python.exe"
$distDir = Join-Path $packageDir $DistDirName
$outputDir = Join-Path $rootDir "release"
$sourceDir = Join-Path $distDir "RSReader"

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw "Falta Python para compilar la aplicación. Solo se necesita en la computadora que prepara la versión; quienes la instalan no necesitan Python."
}
if (-not (Test-Path $python)) {
    py -3 -m venv $venvDir
    if ($LASTEXITCODE -ne 0) { throw "No se pudo crear el entorno temporal de compilación." }
}

& $python -m pip install -r (Join-Path $rootDir "requirements.txt") pyinstaller
if ($LASTEXITCODE -ne 0) { throw "No se pudieron instalar las dependencias de compilación." }

New-Item -ItemType Directory -Force -Path $distDir, $outputDir | Out-Null
& $python -m PyInstaller --noconfirm --clean --distpath $distDir --workpath (Join-Path $packageDir "build") (Join-Path $packageDir "RSReader.spec")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller no pudo crear la aplicación autónoma." }

if (-not $SkipInstaller) {
    if ($AppVersion -notmatch '^\d+(\.\d+){1,3}$') { throw "AppVersion debe tener el formato numérico, por ejemplo 0.1.0." }
    if (-not (Test-Path (Join-Path $sourceDir "RSReader.exe"))) { throw "No se encontró RSReader.exe en la carpeta compilada." }

    $buildDir = Join-Path $packageDir "build"
    New-Item -ItemType Directory -Force -Path $buildDir | Out-Null
    $payload = Join-Path $buildDir "RSReader-Payload.zip"
    $license = Join-Path $buildDir "LICENSE.txt"
    $versionSource = Join-Path $buildDir "BuildInfo.cs"
    $versionAttributesSource = Join-Path $buildDir "AssemblyVersion.cs"
    $installer = Join-Path $outputDir "RS-Reader-Setup-$AppVersion-Windows-x64.exe"
    foreach ($temporaryFile in @($payload, $license, $versionSource, $versionAttributesSource)) {
        if (Test-Path $temporaryFile) { Remove-Item -LiteralPath $temporaryFile -Force }
    }
    if (Test-Path $installer) { Remove-Item -LiteralPath $installer -Force }

    Compress-Archive -Path (Join-Path $sourceDir "*") -DestinationPath $payload -CompressionLevel Optimal
    Copy-Item -LiteralPath (Join-Path $rootDir "LICENSE") -Destination $license
    $versionLiteral = $AppVersion.Replace('\', '\\').Replace('"', '\"')
    Set-Content -LiteralPath $versionSource -Value "internal static class BuildInfo { public const string Version = `"$versionLiteral`"; }" -Encoding ASCII

    $versionParts = @($AppVersion.Split('.'))
    while ($versionParts.Count -lt 4) { $versionParts += "0" }
    $assemblyVersion = $versionParts -join "."
    $versionAttributes = @"
using System.Reflection;
[assembly: AssemblyVersion("$assemblyVersion")]
[assembly: AssemblyFileVersion("$assemblyVersion")]
[assembly: AssemblyInformationalVersion("$AppVersion")]
"@
    Set-Content -LiteralPath $versionAttributesSource -Value $versionAttributes -Encoding ASCII

    $compilerCandidates = @(
        (Join-Path $env:WINDIR "Microsoft.NET\Framework64\v4.0.30319\csc.exe"),
        (Join-Path $env:WINDIR "Microsoft.NET\Framework\v4.0.30319\csc.exe")
    )
    $compiler = $compilerCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (-not $compiler) { throw "No se encontró el compilador C# incluido con Windows/.NET Framework." }

    $compileArgs = @(
        "/nologo", "/target:winexe", "/platform:x64", "/optimize+", "/codepage:65001",
        "/out:$installer",
        "/reference:System.Windows.Forms.dll", "/reference:System.Drawing.dll",
        "/reference:System.IO.Compression.dll", "/reference:System.IO.Compression.FileSystem.dll",
        "/resource:$payload,RSReader.Payload.zip",
        "/resource:$license,RSReader.License.txt",
        (Join-Path $packageDir "Bootstrapper.cs"), $versionSource, $versionAttributesSource
    )
    & $compiler $compileArgs
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $installer)) { throw "No se pudo compilar el instalador gráfico." }

    $verification = Start-Process -FilePath $installer -ArgumentList "--verify-package" -Wait -PassThru -WindowStyle Hidden
    if ($verification.ExitCode -ne 0) { throw "El paquete integrado no pasó la verificación (código $($verification.ExitCode))." }
    Write-Host "Instalador autónomo creado y verificado: $installer"
}

# Keep only the current portable ZIP and its immediate predecessor. Stage the
# new archive first so a failed compression never replaces the last good build.
$portableLatest = Join-Path $outputDir "RSReader-EEROMS-file-actions-last.zip"
$portablePrevious = Join-Path $outputDir "RSReader-EEROMS-file-actions.zip"
$portableStaged = Join-Path $outputDir "RSReader-EEROMS-file-actions-staged.zip"
if (Test-Path $portableStaged) { Remove-Item -LiteralPath $portableStaged -Force }
Compress-Archive -Path (Join-Path $sourceDir "*") -DestinationPath $portableStaged -CompressionLevel Optimal
if (Test-Path $portableLatest) {
    Move-Item -LiteralPath $portableLatest -Destination $portablePrevious -Force
}
Move-Item -LiteralPath $portableStaged -Destination $portableLatest -Force
Write-Host "ZIP portable actual: $portableLatest"
Write-Host "ZIP portable anterior: $portablePrevious"

Write-Host "Aplicación portable: $sourceDir\RSReader.exe"
