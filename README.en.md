# RS Reader

[🇪🇸 Español](README.md) · **🇬🇧 English** · [🇧🇷 Português (Brasil)](README.pt-BR.md)

A Windows app for exploring SD cards and disks with Linux-style partitioning, including media from retro handheld consoles and Raspberry Pi.

Use the **Language** menu next to the themes to switch between Spanish, English, and Brazilian Portuguese. RS Reader saves your choice locally.

## Start here: quick guide

1. Connect the SD card. Run RS Reader as administrator to open a physical disk.
2. Click **Refresh disks**, choose the USB drive by name or capacity, then click **Open disk**.
3. Under **Partitions**, select **EEROMS (FAT32)** and open the system folder, such as `gba` or `psp`.
4. Add games with **Add files…**, by dragging them in, or by pasting with `Ctrl+V`. Confirm the write; existing files are not overwritten.
5. To extract files, select them and click **Extract selection**. To delete one file, right-click it and confirm. FAT extraction rejects names that are invalid on Windows and prevents overwriting existing files.

**When finished**, safely eject the SD card in Windows. On physical cards, the app only copies or deletes individual files in EEROMS; it does not write raw sectors or delete folders.

## Contact and ideas

[Report a bug or suggest an idea](https://github.com/Jsonlm/rsreader/issues/new). Do not attach passwords or files containing personal data.



## Support the project

If RS Reader is useful to you, you can support its development with a voluntary contribution:

[![Donate with PayPal](assets/paypal-donate-en.svg)](https://www.paypal.com/donate/?hosted_button_id=F3CQWC6LWBS2L)

You can also scan this QR code to open the PayPal donation page:

![RS Reader PayPal donation QR code](assets/paypal-donate-qr.png)

## Windows downloads

[Download the Windows installer (.exe)](https://github.com/Jsonlm/rsreader/releases) · [View releases and portable ZIPs](https://github.com/Jsonlm/rsreader/releases)

## External Windows installer review (v0.1.2)

On August 12, 2026, an external package analysis service checked `RS-Reader-Setup-0.1.2-Windows-x64.exe`. The report marked the package clean in its malware check and reported a valid code signature. Silent installation, identification in Add or Remove Programs, and the bundled-software check remained unverified because the service could not identify the app or its publisher.

This result applies only to installer 0.1.2. **It is not a Microsoft Store certification or approval, and it does not cover later versions.**

![Screenshot of the external review report for RS Reader installer 0.1.2](assets/verification/windows-package-validation-0.1.2.jpg)

See [PROJECT_AUDIT.md](PROJECT_AUDIT.md) for the technical review and improvement roadmap (currently in Spanish).

The app detects partitions and lets you browse and extract files. It can also copy files to the physical FAT32 `EEROMS` partition through its Windows-mounted volume, with explicit confirmation. It does not write raw sectors to physical disks.

## Run the app

Python 3.14 (or another recent Python 3 release) with `customtkinter` and `ext2py`:

```text
python app.py
```

If you need to install dependencies and `pip.exe` is blocked by App Control:

```text
python -m pip install -r requirements.txt
```

Automated tests:

```text
python -m unittest discover -s tests -v
```

## Features

- List Windows physical disks (`PhysicalDriveN`) using WMI/CIM and open them as `\\.\PhysicalDriveN` (**run as administrator**).
- Detect USB disk connections and disconnections and refresh the list automatically. **Refresh disks** remains available as a manual option. The app never opens a drive automatically.
- Read **MBR** (including extended partitions / EBR) and **GPT** partition tables.
- Detect ext2/3/4, FAT12/16/32, NTFS, exFAT, Linux swap, LVM (`LABELONE`), XFS, Btrfs, and ISO9660.
- Browse and **extract files** from:
  - **ext2/3/4** (using the `ext2py` library)
  - **FAT** (such as the typical Raspberry Pi boot partition)
- Copy files to the **EEROMS FAT32** partition of a physical SD card using the Windows volume driver. If the partition has no drive letter, the app offers to assign an available one after confirmation. Copying also requires confirmation and does not overwrite existing files. In the destination folder, you can drag files from File Explorer, copy and press `Ctrl+V`, or click **Add files…**. The right-click menu lets you delete individual EEROMS files after confirmation.

## Limitations

- It does not format, resize, repair, or clone disks.
- It does not write raw sectors directly to SD cards or physical disks. For physical media, it only copies or deletes individual files in the Windows-mounted `EEROMS` FAT32 partition; it does not delete folders.
- It cannot browse NTFS, exFAT, XFS, Btrfs, LVM, or swap; it only detects them.
- Assigning a drive letter to `EEROMS` changes its Windows mount point and is done only after you approve it in the app.
- Encrypted LVM, RAID, BitLocker, and ext features unsupported by the writer are outside the supported scope.
- Read-only browsing does not modify or replay the journal.

## Typical use: Raspberry Pi

1. Connect the Raspberry Pi OS microSD card to Windows.
2. You should see a FAT partition (`boot`, with files such as `config.txt` and `kernel*.img`) and an ext4 partition (the Linux root filesystem).
3. Open the partition you need and extract files to a Windows folder.

## License

The project is distributed under **GPL-2.0-only** because it integrates `lwext4`. The original license and notices for `vendor/lwext4` are also preserved.

Physical disks are read using sector-aligned I/O, as required by Windows for `PhysicalDrive`.
