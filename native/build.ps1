param(
    [string]$Generator = "MinGW Makefiles"
)

$ErrorActionPreference = "Stop"
$nativeDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$buildDir = Join-Path $nativeDir "build"

if (-not (Get-Command cmake -ErrorAction SilentlyContinue)) {
    throw "Instala CMake y un compilador C compatible (MSYS2 MinGW-w64 recomendado)."
}
if ($Generator -like "MinGW*" -and -not (Get-Command gcc -ErrorAction SilentlyContinue)) {
    throw "No se encontró gcc. Abre PowerShell desde MSYS2 MinGW 64-bit o agrega su carpeta bin al PATH."
}

cmake -S $nativeDir -B $buildDir -G $Generator -DCMAKE_BUILD_TYPE=Release
if ($LASTEXITCODE -ne 0) { throw "Falló la configuración de CMake." }
cmake --build $buildDir --config Release --target rsreader_ext4
if ($LASTEXITCODE -ne 0) { throw "Falló la compilación del puente ext4." }
