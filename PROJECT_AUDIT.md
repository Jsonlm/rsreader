# Auditoría técnica y plan de mejora

**Fecha:** 7 de diciembre de 2026  
**Alcance:** app, lectores, escritura, acceso a discos, dependencias, pruebas y empaquetado de Windows.

## Resumen

RS Reader ya resuelve el caso principal: detectar MBR/GPT, identificar particiones comunes, explorar ext y FAT, extraer archivos, copiar a la partición física FAT32 `EEROMS` a través del controlador de Windows y escribir en imágenes ext compatibles mediante el puente nativo existente. La protección contra escritura física cruda y la confirmación de operaciones son buenas decisiones de base.

La aplicación que se distribuye ya agrupa Python y sus paquetes con PyInstaller; quien usa el instalador no tiene que instalar Python. El código fuente, sin embargo, todavía depende de CustomTkinter, tkinterdnd2 y ext2py. Además, `lwext4` está incluido en `vendor` para la escritura ext4. Por eso hay que separar dos metas: que el usuario no instale componentes —ya se cumple— y eliminar del código todo componente de terceros —requiere una migración grande—.

El cambio de tema tenía un motivo concreto para parpadear: se cambiaba el modo global de CustomTkinter, que notifica y redibuja sus widgets, y enseguida la aplicación aplicaba otra vez su paleta control por control. Ya quité ese cambio global: la app mantiene un modo interno fijo y cambia solo los colores de RS Reader. El arreglo es pequeño y conserva los tres temas. Todavía requiere una comprobación visual en la computadora donde corre la interfaz. En la reconstrucción, PyInstaller avisó que no pudo cargar su fuente de formas y eligió `circle_shapes`; la fuente está presente en la salida compilada, por lo que hay que comprobar si este aviso afecta a la app en ejecución.

## Arquitectura actual

- `app.py` concentra la ventana, los diálogos, el estado de sesión, operaciones en segundo plano y los flujos de copia/eliminación en unas 1.273 líneas.
- `diskreader/partitions.py` lee MBR, EBR y GPT; `fsdetect.py` identifica firmas; `fat.py` implementa la lectura FAT; `ext.py` adapta ext2py; `io.py` abre imágenes y dispositivos físicos; `disks.py` consulta y monta medios en Windows; `device_notifications.py` escucha los eventos nativos de conexión y desconexión de discos.
- `native/ext4_bridge.c` enlaza la escritura de imágenes con `vendor/lwext4`. No habilita escritura ext4 directa a discos físicos.
- `windows-installer/Bootstrapper.cs` y `build.ps1` producen el setup para Windows. `installer.iss` conserva una definición antigua de Inno Setup que puede confundirse con el proceso actual.
- Encontré cuatro pruebas Python, centradas en imágenes pequeñas de muestra MBR/GPT y lectura FAT. No cubren los límites de escritura ext4, daños de tablas, medios reales ni la interfaz.
- No encontré una carpeta `.git` en la raíz de este proyecto. Antes de hacer cambios públicos conviene versionar el estado actual y producir releases desde etiquetas identificables.

## Mejoras prioritarias

### 1. Blindar las lecturas de tablas de partición

`partitions.py` lee los campos CRC de GPT, pero no comprueba el CRC de la cabecera ni el CRC de las entradas. También conviene validar rangos contra el tamaño real del medio, particiones solapadas y límites de la partición extendida. El parámetro `ext_size_lba` de `_parse_ebr` está recibido, pero no se usa para limitar los enlaces EBR.

**Propuesta:** validar CRC y límites antes de mostrar o abrir particiones. En caso de datos inconsistentes, mostrar diagnóstico y dejar la operación en solo lectura. Esto mejora la compatibilidad y evita confiar en offsets corruptos de imágenes descargadas o dañadas.

### 2. Serializar el acceso a cada medio

`diskreader/io.py` mantiene un cursor compartido y hace `SetFilePointer` seguido de `ReadFile`. Sin un bloqueo por medio, dos operaciones simultáneas sobre el mismo handle podrían mover el cursor entre ambas llamadas. Para archivos normales también se comparte el objeto y su cursor.

**Propuesta:** proteger `pread` con un lock por medio o usar lecturas posicionadas/overlapped; declarar explícitamente las firmas de las APIs Win32. En el puente C, mover `g_image_path`, offsets y handle globales a un contexto por operación, o bloquear la DLL. El estado global puede causar colisiones si en el futuro se permiten trabajos concurrentes.

### 3. Escribir con recuperación y verificación

La escritura ext4 está protegida por máscaras de funciones y rechaza sistemas sucios, pero sigue siendo experimental. Una importación con varios archivos puede quedar parcialmente aplicada si falla un elemento posterior. La guía pide trabajar sobre una copia, pero la app no crea automáticamente un respaldo.

**Propuesta:** ofrecer “crear copia de seguridad” antes de escribir una imagen, describir el plan de archivos y espacio requerido, reportar cada archivo completado y comparar el resultado al volver a leerlo. Mantener la escritura física limitada al FAT32 montado por Windows; no abrir `PhysicalDrive` con permisos de escritura.

### 4. Reducir consumo de memoria al copiar y extraer

`FatFS._read_chain` acumula el archivo completo en memoria. `iter_read` llama primero a `read_file`, por lo que actualmente no proporciona lectura en streaming. Archivos grandes pueden consumir mucha memoria.

**Propuesta:** recorrer clusters en bloques y escribirlos directamente al destino. Aplicar el mismo patrón a la copia de juegos, con progreso, cancelación y limpieza del archivo incompleto.

### 5. Dividir la aplicación y consolidar operaciones

`app.py` contiene varias responsabilidades y conserva `_import_files_image_legacy`, además del flujo actual `import_files`. Tener dos rutas de importación aumenta el riesgo de que las reglas de seguridad diverjan.

**Propuesta:** separar interfaz, estado de sesión, operaciones de archivo y acceso a Windows. Retirar el flujo legado cuando se confirme que ya no hay llamadas a él. Un único coordinador de trabajos puede centralizar progreso, cancelación, errores y cierre seguro.

### 6. Aumentar cobertura antes de publicar

Las pruebas de hoy validan caminos simples, pero no errores adversos ni las escrituras. Recomiendo añadir, antes de activar más escrituras:

- GPT con CRC correcto/incorrecto, cabecera primaria dañada y respaldo, rangos truncados y particiones solapadas.
- MBR/EBR con ciclos, entradas fuera de la partición extendida y offsets fuera del disco.
- FAT12/16/32 con cadenas truncadas, ciclos, LFN corruptos, archivos grandes y falta de espacio.
- Imágenes ext4 con cada característica aceptada y rechazada; fallas de I/O y errores parciales.
- Pruebas de integración que solo escriban sobre copias temporales de imágenes, nunca sobre el disco principal.

### 7. Hacer las compilaciones repetibles

`requirements.txt` usa intervalos amplios y no hay archivo de bloqueo con hashes; un build de mañana puede resolver versiones distintas. También hay definiciones de instalador antiguas y actuales.

**Propuesta:** fijar y bloquear dependencias, conservar avisos/licencias, unificar el instalador vigente y hacer que CI compile app, puente nativo y setup desde una versión etiquetada. Antes de compartir el proyecto, inicializar Git y confirmar qué artefactos van en el repositorio frente a `release`.

## Qué significa “nativo” para este proyecto

Hay tres niveles diferentes:

1. **Sin instalaciones para quien lo usa:** el instalador actual ya empaqueta la aplicación y su runtime.
2. **Interfaz propia de Windows, sin Python ni paquetes de GUI de terceros:** una migración a WPF con C# es una ruta razonable. WPF es una tecnología de interfaz de Windows documentada por Microsoft; admite estilos y plantillas propios ([documentación de WPF](https://learn.microsoft.com/en-us/dotnet/desktop/wpf)).
3. **Cero código de terceros en todo el producto:** también habría que sustituir ext2py y lwext4. Reimplementar escritura ext4 desde cero tiene riesgo real de corrupción; no lo recomiendo como primer paso.

Para la opción 2, usaría .NET 10 LTS y publicación `win-x64` autocontenida de un solo archivo. Microsoft indica que la publicación autocontenida incluye el runtime y que el archivo único puede contener las dependencias; el costo es un ejecutable más grande y específico de Windows/arquitectura ([publicación autocontenida y archivo único](https://learn.microsoft.com/en-us/dotnet/core/deploying/single-file/)). .NET 10 está en soporte LTS hasta noviembre de 2028 según el ciclo publicado por Microsoft ([versiones y soporte de .NET](https://learn.microsoft.com/en-us/dotnet/core/releases-and-support)). Así el usuario no tendría que instalar .NET por separado.

La migración debería conservar temporalmente el puente `lwext4` compilado dentro del paquete, con avisos GPL, mientras se portan y validan los lectores. Eliminar también ese código se puede estudiar después, empezando con lectura ext de solo lectura y un conjunto grande de imágenes verificables. No habilitaría una escritura nueva hasta probar fallas de alimentación, disco lleno, journal y recuperación sobre copias.

## Hoja de ruta sugerida

1. **Estabilidad inmediata:** probar visualmente el cambio de tema; corregir CRC/límites GPT y EBR; sincronizar lecturas; hacer streaming FAT.
2. **Seguridad de escritura:** respaldos, plan previo, progreso/cancelación y comprobación posterior; pruebas sobre imágenes temporales.
3. **Mantenimiento:** retirar importador legado, dividir `app.py`, bloquear dependencias, agregar logs locales y CI de release.
4. **Interfaz Windows:** crear un prototipo WPF autocontenido con la ventana actual, temas y navegación; comparar tamaño y respuesta con la app actual.
5. **Portado del motor:** mover detección, MBR/GPT y FAT a código propio; conservar lwext4 para ext4 hasta tener una alternativa suficientemente probada.
6. **Distribución pública:** versionado Git, paquetes por arquitectura, firma de código y publicación junto con fuentes y avisos de licencia.
7. **Primera conexión de una SD:** guiar al usuario desde la detección de la tarjeta hasta la primera copia a `EEROMS`. Explicar cuándo se requieren permisos de administrador y cómo asignar una letra si Windows no lo ha hecho. Validar el flujo con una tarjeta física y una persona que use RS Reader por primera vez, desde la conexión hasta comprobar que el archivo copiado aparece en la carpeta elegida.
