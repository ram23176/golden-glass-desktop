# Third-party notices

Golden Glass Desktop itself is released under the [MIT License](LICENSE).
The Windows build (`GoldenGlass.exe` and its `_internal` folder) also contains the following
open source components. All of them are unmodified upstream binaries.

| Component | Version | License | Source |
|---|---|---|---|
| Python runtime | 3.13 | PSF License 2.0 | https://www.python.org/ |
| Qt 6 (QtCore, QtGui, QtQml, QtQuick, Qt Quick Controls, QtSvg, …) | 6.12 | LGPL-3.0 | https://download.qt.io/official_releases/qt/ |
| PySide6 / Shiboken6 (Qt for Python) | 6.12 | LGPL-3.0 | https://code.qt.io/cgit/pyside/pyside-setup.git/ |
| psutil | 7.2 | BSD-3-Clause | https://github.com/giampaolo/psutil |
| PyInstaller bootloader | 6.22 | GPL-2.0 with the PyInstaller bootloader exception | https://github.com/pyinstaller/pyinstaller |

## LGPL-3.0 (Qt and PySide6)

Qt and PySide6 are dynamically linked: they ship as separate DLL / `.pyd` files inside
`_internal\PySide6\` and `_internal\shiboken6\`. You may replace them with your own compatible
builds. The full license text is at https://www.gnu.org/licenses/lgpl-3.0.html, and the
corresponding source code is available from the links above (or on request through the
project's issue tracker).

## PyInstaller bootloader

The bootloader inside `GoldenGlass.exe` is licensed under the GPL-2.0 with an exception that
allows it to be distributed with programs under any license:
https://github.com/pyinstaller/pyinstaller/blob/develop/COPYING.txt

## Project assets

- Icons in `assets/icons/`, the logo and the installer images were created for this project
  and are covered by the MIT License.
- Bundled wallpapers: see [assets/wallpapers/CREDITS.txt](assets/wallpapers/CREDITS.txt).
