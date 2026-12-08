# RS Reader para Windows

## Para instalar la aplicación

Descarga `RS-Reader-Setup-0.1.0-Windows-x64.exe` desde `release` y ábrelo. El asistente instala la aplicación para tu cuenta, crea un acceso directo en el menú Inicio y ofrece crear otro en el escritorio. No requiere permisos de administrador ni que instales Python o librerías.

Si tienes una instalación anterior, puede quedar en paralelo. Comprueba que RS Reader abra correctamente y luego desinstala la versión anterior desde **Configuración de Windows → Aplicaciones instaladas**. La preferencia de tema se recupera automáticamente.

El instalador contiene la aplicación y su runtime de Python. No necesita conexión a Internet. La app instalada conserva sus preferencias bajo `%APPDATA%\RSReader` al desinstalar.

## Para preparar una versión

La computadora que compila necesita Python 3.11 o posterior, Windows 10/11 y el compilador `csc.exe` de .NET Framework disponible en Windows. Desde PowerShell, en la raíz del proyecto, ejecuta:

```powershell
.\windows-installer\build.ps1
```

El script compila la aplicación con PyInstaller, crea el instalador gráfico autónomo en `release/RS-Reader-Setup-0.1.0-Windows-x64.exe` y publica la versión portable como `RSReader-EEROMS-file-actions-last.zip`. Conserva solo dos versiones ZIP: el `last.zip` actual y la versión anterior sin `last`, que se reemplaza en cada construcción. Quien descarga e instala el `.exe` no necesita Python, pip, NSIS, Inno Setup ni conexión a Internet.

Para crear solo la carpeta portable:

```powershell
.\windows-installer\build.ps1 -SkipInstaller
```

La versión del instalador se puede indicar, por ejemplo:

```powershell
.\windows-installer\build.ps1 -AppVersion 0.1.1
```

El instalador es por usuario y no solicita elevación. Abrir discos físicos puede requerir ejecutar RS Reader como administrador. Windows puede mostrar una advertencia de editor desconocido mientras el instalador no tenga firma digital; para mostrar un editor verificado se requiere firmar el `.exe` con un certificado de firma de código.

Para incluir el puente nativo de escritura ext4 en imágenes, compílalo siguiendo `native/README.md`. Si existe `native/bin/rsreader_ext4.dll`, PyInstaller lo incorpora. Sin esa DLL, la app sigue permitiendo explorar y extraer; la escritura que la necesita queda desactivada.

Distribuye el instalador junto con el código fuente, `LICENSE` GPL-2.0-only y `THIRD_PARTY_NOTICES.md`.

Consulta [BUILD_NOTES.md](BUILD_NOTES.md) para el historial de problemas del empaquetado, verificaciones y limitaciones pendientes.
