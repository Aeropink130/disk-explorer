# Aeropink Disk Explorer — 0.1.0-beta

Find large files and folders without deleting anything. Built out of curiosity.

## Quick start / Inicio rápido

Requires Python 3.10+; no Python dependencies. Windows is the primary target; the initial automated tests ran on Linux.

```powershell
python disk_explorer.py C:\ --top 30
python disk_explorer.py --appdata --report appdata.html
python disk_explorer.py "$HOME\Downloads" --report downloads.csv
python disk_explorer.py C:\ --exclude node_modules --exclude .git
```

- Logical sizes, volume capacity/free space, top-level directories, largest nested directories and files.
- Cache/dependency name hints; no automatic cleanup or deletion advice. `node_modules` is included unless excluded explicitly.
- Skip symlinks and Windows reparse points encountered during traversal; permission failures counted. Not a security boundary against concurrent changes or ancestor links.
- TXT, HTML, CSV or JSON output only when requested. Existing reports are never overwritten.
- Folder totals overlap. Logical sizes do not equal allocated space; hard links can be counted repeatedly. Results are not a filesystem snapshot. Reports may include sensitive file paths; review before sharing.

## Español

Analiza el almacenamiento local sin borrar ni modificar los archivos analizados. Detecta los archivos y carpetas más grandes, muestra candidatos por nombre de caché o dependencias y genera reportes opcionales. Las carpetas inaccesibles, excluidas y los enlaces omitidos no se incluyen en el total. Los tamaños son lógicos y las carpetas pueden solaparse. No borres una carpeta solo por su tamaño.

## Tests / Pruebas

```shell
python -m unittest -v
```

Beta: Windows junctions, permission failures and large-disk behavior require further validation. No telemetry. Licensed under MIT (see LICENSE).

## Downloads / Descargas

Windows x64 portable builds are prepared by CI; releases are published separately after validation. Extract the ZIP and check the SHA-256 checksum. The executable is unsigned; verify its origin and do not bypass organizational security controls. No Python installation is needed for the bundled executable. Other platforms can run the Python source.

Los ejecutables portables de Windows x64 se preparan mediante CI. Extrae el ZIP y verifica su SHA-256. El ejecutable no tiene firma digital. Para otras plataformas utiliza el código Python.

Double-click `Start-Disk-Explorer.cmd` in the extracted folder to enter a directory and optional report path, or run `disk-explorer.exe --help` in PowerShell. / Abre el archivo CMD para iniciar el modo interactivo.

## Support / Apoyo

Free to use, no telemetry. [Aeropink](https://aeropink.dev) · [Buy Me a Coffee](https://buymeacoffee.com/aeropink) (optional).
