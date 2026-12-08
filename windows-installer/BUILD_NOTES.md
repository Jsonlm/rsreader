# Notas de construcción del instalador

Este documento registra los problemas encontrados al preparar el instalador de RS Reader para Windows, cómo se resolvieron y qué queda pendiente. Está pensado para mantener el proceso reproducible y evitar repetir los intentos fallidos.

## Resultado actual

- Instalador: `release/RS-Reader-Setup-0.1.0-Windows-x64.exe`
- Arquitectura: Windows x64.
- Tamaño: 17.895.424 bytes (17,07 MiB).
- SHA-256: `269430A02F075BE29AB2945116947F46D9ECA09673808ADC956D5DEE99107362`
- ZIP portable actual: `release/RSReader-EEROMS-file-actions-last.zip` (17.854.046 bytes; SHA-256 `42999DF4FB2ACF3EC162C7095D1D4D509D25FC085A3EB3CF8DFC562A0140439A`).
- ZIP portable anterior: `release/RSReader-EEROMS-file-actions.zip` (17.853.652 bytes; SHA-256 `B3EE484ECB5DCFE654218933056F5AD8E5BCAC6613A86E2AF6FC30ECFE1B9CB6`).
- El paquete incluye el cambio de marca a RS Reader, el ejecutable `RSReader.exe`, la migración de preferencias de tema, la corrección para evitar el redibujado global al cambiar de tema, el fondo unificado de las esquinas redondeadas, el selector con texto blanco en negrita, la detección de eventos USB, la protección contra el cierre al arrancar sin consola, las barras de desplazamiento temáticas y el centrado de ventana al abrir un medio.
- El paquete embebe la versión portable actual, con la aplicación y sus dependencias, y la licencia GPL-2.0-only.
- El asistente instala para el usuario actual, crea un acceso en el menú Inicio y permite crear uno en el escritorio. Registra la desinstalación en Windows y conserva las preferencias personales al desinstalar.
- La instalación no requiere permisos de administrador ni que la persona usuaria instale Python, pip, NSIS, Inno Setup o bibliotecas.
- `build.ps1` conserva solo dos ZIP portables: mueve el `last.zip` anterior a la versión sin `last` y publica la compilación nueva con `last`.

## Problemas y soluciones

### NSIS no podía ejecutarse en el entorno de compilación

Al ejecutar `makensis.exe`, Windows devolvió **“Illegal System DLL Relocation”**, error 623. El fallo ocurría al iniciar el compilador dentro del entorno de Codex. No se cambió ni se eludió la política de seguridad del equipo.

**Solución:** se dejó de depender de NSIS y se creó un instalador propio en C# usando el compilador de .NET Framework disponible en Windows.

### El ejecutable sin consola se cerraba al iniciar

PyInstaller deja `sys.stderr` como `None` en ejecutables GUI. Cuando CustomTkinter no puede cargar la fuente opcional de formas, intenta escribir un aviso en `sys.stderr` y la importación termina con `AttributeError` antes de mostrar la ventana.

**Solución:** `app.py` configura flujos de texto seguros antes de importar CustomTkinter. La app continúa usando el renderizado alternativo de formas si Windows no puede cargar esa fuente.

### IExpress generaba archivos intermedios, pero no el instalador final

IExpress creó el archivo DDF y MakeCab produjo un CAB de aproximadamente 16 MB. La segunda ejecución de IExpress no produjo el `.exe`. No se pudo confirmar la causa exacta; por eso esos archivos intermedios no se distribuyen.

**Solución:** el instalador C# incorpora el ZIP portable y la licencia como recursos dentro de un solo `.exe`, sin usar el empaquetado SED/CAB de IExpress. Los archivos DDF, CAB y SED temporales se retiraron de `release`.

### La política de PowerShell bloqueó la ejecución directa del script de construcción

En el entorno de trabajo, PowerShell impidió ejecutar directamente un archivo `.ps1` por la política de ejecución vigente. No se cambió ni se eludió esa política.

**Solución aplicada para esta versión:** se analizó la sintaxis de `build.ps1` y se compilaron sus mismos componentes directamente con `csc.exe`. Después se verificó el instalador generado. Por ello, **el script completo `build.ps1` todavía debe probarse de extremo a extremo en una máquina de desarrollo con una política que permita ejecutar scripts locales**.

### El instalador no tiene firma digital

El `.exe` se creó correctamente, pero no se firmó. No se disponía de un certificado de firma de código.

**Pendiente:** antes de distribuirlo ampliamente o cobrar por él, firmar el instalador con un certificado de firma de código emitido para el editor. Mientras siga sin firma, Windows puede mostrar avisos de editor desconocido o SmartScreen. No se recomienda desactivar las protecciones de Windows para evitar esos avisos.

## Diseño del instalador actual

El código fuente del asistente está en `Bootstrapper.cs`; el proceso reproducible está en `build.ps1`.

- Extrae la aplicación a `%LOCALAPPDATA%\Programs\RS Reader` por defecto.
- No solicita elevación de administrador.
- La persona usuaria acepta la licencia GPL-2.0-only antes de continuar.
- Ofrece elegir carpeta, crear acceso directo en el escritorio y abrir la aplicación al terminar.
- Crea los accesos del menú Inicio y una entrada en “Aplicaciones instaladas”.
- Incluye un desinstalador. Las preferencias de `%APPDATA%\RSReader` se conservan.
- Comprueba las rutas del ZIP antes de extraerlas para impedir que una ruta del paquete escriba fuera de la carpeta seleccionada.
- Incluye la aplicación portable con `_internal`; no instala Python por separado.

El asistente usa Windows Forms y ZIP de .NET Framework, componentes disponibles en Windows 10/11. La aplicación de escritorio empaqueta su propio runtime de Python mediante PyInstaller.

## Verificación realizada

El instalador se ejecutó en modo interno `--verify-package`, que lee todos los archivos del ZIP embebido y confirma que el ejecutable principal y la carpeta `_internal` estén presentes. La reconstrucción actual terminó esa verificación con código 0. No se hizo una revisión visual en esta sesión ni se probó la detección conectando una USB física.

**No se hizo una instalación interactiva en esta computadora.** La verificación cubre la compilación y lectura íntegra del paquete, no el flujo visual completo de instalar y desinstalar en una cuenta real.

Durante PyInstaller apareció un aviso de CustomTkinter porque no cargó su fuente de formas y seleccionó `circle_shapes`. Los archivos están incluidos en `dist`; la aplicación ahora maneja el aviso sin cerrarse, aunque la calidad visual de esa ruta alternativa no se revisó en esta sesión.

## Limitaciones que no resuelve el instalador

La compilación actual no contiene `native/bin/rsreader_ext4.dll`. La escritura que depende del puente nativo ext4 seguirá desactivada en esta versión de la aplicación. Para habilitarla, hay que compilar esa DLL siguiendo `native/README.md` y luego volver a generar el paquete con `windows-installer/build.ps1`.

Abrir discos físicos puede requerir ejecutar la aplicación como administrador; esto no afecta la instalación por usuario.

## Volver a construir

Desde la raíz del proyecto:

```powershell
.\windows-installer\build.ps1
```

La máquina de desarrollo necesita Python 3.11 o posterior y `csc.exe` de .NET Framework disponible en Windows, además de las herramientas indicadas en `windows-installer/README.md`. Python y PyInstaller se usan solo para preparar la versión; no se requieren para instalar o usar el `.exe` generado.
