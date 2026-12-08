# Puente ext4 nativo

El puente conecta Python con `lwext4` mediante una DLL de Windows. Esta primera
etapa solo escribe dentro de imágenes de disco (`.img`, `.dd` o `.raw`) y
rechaza características ext que el motor no declara compatibles. No escribe
directamente en `PhysicalDrive`.

## Compilar en Windows

Instala CMake y MSYS2 MinGW-w64, abre una terminal MinGW de 64 bits y ejecuta:

```powershell
& ./native/build.ps1
```

La DLL se genera en `native/bin/rsreader_ext4.dll`. Se distribuye el código
fuente de `lwext4` en `vendor/lwext4`; consulta sus avisos de licencia además
de la licencia raíz del proyecto.

El soporte de escritura es experimental. Tras compilar la DLL, reinicia la app
para habilitar el botón. Trabaja sobre una copia de la imagen, conserva el
original y valida el resultado con `e2fsck -fn` en Linux antes de usarla. No
edites a la vez la misma imagen con otro programa. El flujo no reemplaza
archivos existentes; si ya existe el nombre, cancela para evitar pérdida.
