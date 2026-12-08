# RS Reader

**🇪🇸 Español** · [🇬🇧 English](README.en.md) · [🇧🇷 Português (Brasil)](README.pt-BR.md)

Explorador para Windows de tarjetas SD e imágenes `dd`/`img` con particionado estilo Linux (consolas portátiles, Raspberry Pi, distros, etc.). La lectura sigue siendo segura por defecto; la escritura ext4 está en fase experimental y solo se habilita para imágenes de disco.

## Empieza aquí: guía rápida

1. Conecta la SD. Para abrir un disco físico, ejecuta RS Reader como administrador.
2. Pulsa **Actualizar discos**, elige la unidad USB por nombre o capacidad y pulsa **Abrir disco**.
3. En **Particiones**, selecciona **EEROMS (FAT32)** y abre la carpeta del sistema, por ejemplo `gba` o `psp`.
4. Agrega juegos con **Agregar archivos…**, arrastrándolos o pegándolos con `Ctrl+V`. Confirma la escritura; no se reemplazan archivos existentes.
5. Para extraer, selecciona archivos y pulsa **Extraer selección**. Para borrar uno, haz clic derecho y confirma.

**Imágenes .img o .dd:** pulsa **Abrir imagen** y elige la partición. Haz una copia antes de modificarla. La escritura ext4 es experimental y el instalador actual no incluye el puente nativo.

**Al terminar**, expulsa la SD desde Windows. En tarjetas físicas la app solo copia o elimina archivos individuales de EEROMS; no escribe sectores ni borra carpetas.

## Contacto e ideas

[Reportar un problema o proponer una idea](https://github.com/Jsonlm/rsreader/issues/new). No adjuntes contraseñas ni imágenes de disco con datos personales.



## Apoya el proyecto

Si RS Reader te resulta útil, puedes apoyar su desarrollo con una aportación voluntaria:

[![Donar con PayPal](assets/paypal-donate-es.svg)](https://www.paypal.com/donate/?hosted_button_id=F3CQWC6LWBS2L)

También puedes escanear este código QR para abrir la página de donaciones de PayPal:

![Código QR de donaciones de RS Reader](assets/paypal-donate-qr.png)

## Descargas para Windows

[Descargar el instalador de Windows (.exe)](https://github.com/Jsonlm/rsreader/releases) · [Ver versiones y ZIP portables](https://github.com/Jsonlm/rsreader/releases)

Consulta [PROJECT_AUDIT.md](PROJECT_AUDIT.md) para ver el análisis técnico y la hoja de ruta de mejoras.

La app detecta particiones y permite navegar y extraer archivos. También puede copiar archivos a la partición física FAT32 `EEROMS` mediante el volumen montado de Windows, con confirmación explícita. Con el puente nativo compilado, puede agregar archivos a imágenes ext2/3/4 compatibles. No escribe sectores crudos de discos físicos.

## Cómo ejecutarlo

Python 3.14 (u otro 3.x reciente) con `customtkinter` y `ext2py`:

```text
python app.py
```

Si hace falta instalar dependencias y `pip.exe` está bloqueado por App Control:

```text
python -m pip install -r requirements.txt
```

Pruebas automáticas:

```text
python -m unittest discover -s tests -v
```

## Qué puedes hacer

- Abrir imágenes `.img`, `.dd`, `.raw`, `.iso`, `.bin`.
- Listar discos físicos de Windows (`PhysicalDriveN`) con WMI/CIM y abrirlos como `\\.\PhysicalDriveN` (hace falta **ejecutar como administrador**).
- Detectar la conexión o desconexión de discos USB y actualizar la lista automáticamente; **Actualizar discos** sigue disponible como opción manual. La app no abre automáticamente ninguna unidad.
- Interpretar **MBR** (incluidas particiones extendidas / EBR) y **GPT**.
- Detectar: ext2/3/4, FAT12/16/32, NTFS, exFAT, swap de Linux, LVM (`LABELONE`), XFS, Btrfs, ISO9660.
- Recorrer y **extraer archivos** de:
  - **ext2/3/4** (biblioteca `ext2py`)
  - **FAT** (partición de arranque típica de Raspberry Pi)
- Agregar archivos desde Windows a una partición **ext2/3/4 de una imagen**. Se pide confirmación explícita, se bloquean las características ext no compatibles y no se reemplazan archivos existentes.
- Copiar archivos a **EEROMS FAT32** de una SD física con el controlador de volúmenes de Windows. Si no tiene letra, la app ofrece asignar una letra libre (con confirmación); la copia también requiere confirmación y no reemplaza archivos existentes. En la carpeta de destino puedes arrastrar archivos desde el Explorador, copiarlos y usar `Ctrl+V`, o usar el botón **Agregar archivos…**. El menú de clic derecho permite eliminar archivos individuales de EEROMS después de confirmar.
- Imágenes de prueba listas en `samples/sample_mbr.img` y `samples/sample_gpt.img`, o el botón «Crear muestras».

## Qué no hace

- No formatea, no redimensiona, no repara ni clona.
- No escribe sectores crudos directamente en tarjetas SD o discos físicos. Para medios físicos solo admite copia/eliminación de archivos individuales en `EEROMS` FAT32 montado por Windows; no elimina carpetas.
- La escritura ext4 es experimental. Haz una copia del `.img`/`.dd` primero; el motor rechaza sistemas sucios o con funciones ext que no soporta.
- No recorre NTFS, exFAT, XFS, Btrfs, LVM ni swap: solo los **detecta**.
- La asignación de una letra a `EEROMS` cambia el punto de montaje de Windows y solo se hace tras aceptarlo en la app.
- LVM cifrado, RAID, BitLocker y ext con funciones no soportadas por el motor de escritura quedan fuera.
- La exploración de solo lectura no modifica ni reejecuta el diario; el importador solo acepta particiones ext limpias.

## Uso típico (Raspberry Pi)

1. Extrae la microSD o abre el `.img` de Raspberry Pi OS.
2. Verás una partición FAT (boot: `config.txt`, `kernel*.img`) y otra ext4 (raíz Linux).
3. Entra en la que quieras y extrae archivos a una carpeta de Windows.

Para agregar juegos a una imagen compatible, selecciona la partición ext, navega a la carpeta de ROMs y usa el botón «Agregar archivos…». El puente se compila desde la guía `native/README.md`. Después de escribir, revisa la imagen en Linux antes de usarla.

## Licencia

El proyecto se distribuye bajo GPL-2.0-only por la integración de `lwext4`. Se conservan también la licencia y los avisos originales de `vendor/lwext4`.

Los discos físicos se leen con I/O alineado a sector, que Windows exige en `PhysicalDrive`.
