# RS Reader

**🇪🇸 Español** · [🇬🇧 English](README.en.md) · [🇧🇷 Português (Brasil)](README.pt-BR.md)

Explorador para Windows de tarjetas SD y discos con particionado estilo Linux, como los de consolas portátiles y Raspberry Pi.

Usa el selector **Idioma** junto a los temas para cambiar entre español, inglés y portugués de Brasil. RS Reader guarda tu elección localmente.

## Empieza aquí: guía rápida

1. Conecta la SD. Para abrir un disco físico, ejecuta RS Reader como administrador.
2. Pulsa **Actualizar discos**, elige la unidad USB por nombre o capacidad y pulsa **Abrir disco**.
3. En **Particiones**, selecciona **EEROMS (FAT32)** y abre la carpeta del sistema, por ejemplo `gba` o `psp`.
4. Agrega juegos con **Agregar archivos…**, arrastrándolos o pegándolos con `Ctrl+V`. Confirma la escritura; no se reemplazan archivos existentes.
5. Para extraer, selecciona archivos y pulsa **Extraer selección**. Para borrar uno, haz clic derecho y confirma. La extracción FAT rechaza nombres incompatibles con Windows y evita sobrescribir archivos existentes.

**Al terminar**, expulsa la SD desde Windows. En tarjetas físicas la app solo copia o elimina archivos individuales de EEROMS; no escribe sectores ni borra carpetas.

## Contacto e ideas

[Reportar un problema o proponer una idea](https://github.com/Jsonlm/rsreader/issues/new). No adjuntes contraseñas ni archivos con datos personales.



## Apoya el proyecto

Si RS Reader te resulta útil, puedes apoyar su desarrollo con una aportación voluntaria:

[![Donar con PayPal](assets/paypal-donate-es.svg)](https://www.paypal.com/donate/?hosted_button_id=F3CQWC6LWBS2L)

También puedes escanear este código QR para abrir la página de donaciones de PayPal:

![Código QR de donaciones de RS Reader](assets/paypal-donate-qr.png)

## Descargas para Windows

[Descargar el instalador de Windows (.exe)](https://github.com/Jsonlm/rsreader/releases) · [Ver versiones y ZIP portables](https://github.com/Jsonlm/rsreader/releases)

## Revisión externa del instalador de Windows (v0.1.2)

El 12 de agosto de 2026, un servicio externo de análisis de paquetes revisó `RS-Reader-Setup-0.1.2-Windows-x64.exe`. El informe indicó que el paquete estaba limpio en la comprobación de malware y que tenía una firma de código válida. La instalación silenciosa, la identificación en «Agregar o quitar programas» y la comprobación de software incluido quedaron sin verificar porque el servicio no pudo identificar la aplicación o al editor.

Este resultado corresponde únicamente al instalador 0.1.2. **No es una certificación ni una aprobación de Microsoft Store y no cubre versiones posteriores.**

![Captura del informe externo de revisión del instalador RS Reader 0.1.2](assets/verification/windows-package-validation-0.1.2.jpg)

Consulta [PROJECT_AUDIT.md](PROJECT_AUDIT.md) para ver el análisis técnico y la hoja de ruta de mejoras.

La app detecta particiones y permite navegar y extraer archivos. También puede copiar archivos a la partición física FAT32 `EEROMS` mediante el volumen montado de Windows, con confirmación explícita. No escribe sectores crudos de discos físicos.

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
- Copiar archivos a **EEROMS FAT32** de una SD física con el controlador de volúmenes de Windows. Si no tiene letra, la app ofrece asignar una letra libre (con confirmación); la copia también requiere confirmación y no reemplaza archivos existentes. En la carpeta de destino puedes arrastrar archivos desde el Explorador, copiarlos y usar `Ctrl+V`, o usar el botón **Agregar archivos…**. El menú de clic derecho permite eliminar archivos individuales de EEROMS después de confirmar.
- Imágenes de prueba listas en `samples/sample_mbr.img` y `samples/sample_gpt.img`, o el botón «Crear muestras».

## Qué no hace

- No formatea, no redimensiona, no repara ni clona.
- No escribe sectores crudos directamente en tarjetas SD o discos físicos. Para medios físicos solo admite copia/eliminación de archivos individuales en `EEROMS` FAT32 montado por Windows; no elimina carpetas.
- No recorre NTFS, exFAT, XFS, Btrfs, LVM ni swap: solo los **detecta**.
- La asignación de una letra a `EEROMS` cambia el punto de montaje de Windows y solo se hace tras aceptarlo en la app.
- LVM cifrado, RAID, BitLocker quedan fuera.
- La exploración de solo lectura no modifica ni reejecuta el diario.

## Uso típico (Raspberry Pi)

1. Conecta a Windows la tarjeta microSD de Raspberry Pi OS.
2. Verás una partición FAT (boot: `config.txt`, `kernel*.img`) y otra ext4 (raíz Linux).
3. Entra en la que quieras y extrae archivos a una carpeta de Windows.

## Licencia

El proyecto se distribuye bajo GPL-2.0-only por la integración de `lwext4`. Se conservan también la licencia y los avisos originales de `vendor/lwext4`.

Los discos físicos se leen con I/O alineado a sector, que Windows exige en `PhysicalDrive`.
