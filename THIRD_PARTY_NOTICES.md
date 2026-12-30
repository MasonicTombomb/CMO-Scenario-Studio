# Third-party notices

## OpenStreetMap data (UK air base templates)

`src/cmo_studio/data/templates_uk.json` contains UK air base layouts (runway positions, headings and lengths,
hardened aircraft shelters, hangars, aprons, control towers, radars, fuel and munitions storage) derived from
OpenStreetMap data.

> © OpenStreetMap contributors. Available under the
> [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
> See <https://www.openstreetmap.org/copyright>.

`templates_uk.json` is a derivative database and is made available under the ODbL 1.0. This applies only to that
data file; the CMO Scenario Studio source code remains under the MIT License (see `LICENSE`). The other UK sites
in the same file (naval bases, radar heads, headquarters, garrisons) are schematic layouts at the real positions
built from public sources.

## Map tiles

Map tiles shown in the studio come from the selected provider (Esri, OpenStreetMap, OpenTopoMap) under that
provider's terms; attribution is shown on the map.

## PySide6 / Qt for Python (user interface toolkit)

CMO Scenario Studio's user interface uses **PySide6** (Qt for Python) and the **Qt** libraries it wraps, supplied by
the `PySide6-Essentials` and `shiboken6` packages. They are used under the
[GNU Lesser General Public License, version 3 (LGPLv3)](https://www.gnu.org/licenses/lgpl-3.0.html).

- The Qt libraries are linked dynamically. In the installed and zipped one-folder builds they are shipped as
  separate DLLs and plugins (`Qt6Core.dll`, `Qt6Gui.dll`, `Qt6Widgets.dll` and others, under `_internal\PySide6`),
  so you may replace them with a compatible build of the same libraries.
- The source code of PySide6 and Qt is available from <https://code.qt.io> and <https://download.qt.io>.
- The exact version shipped is PySide6-Essentials, shiboken6 and Qt **6.12.1** (see `requirements-build.txt`). Its
  source is at <https://download.qt.io/official_releases/QtForPython/> (PySide6) and
  <https://download.qt.io/official_releases/qt/> (Qt), and is offered under the LGPLv3 on request through
  <https://github.com/MasonicTombomb/CMO-Scenario-Studio/issues>.
- The full text of the LGPLv3, and of the GPLv3 it refers to, is in the `licenses` folder next to the program
  (`licenses\LGPL-3.0.txt`, `licenses\GPL-3.0.txt`) and online at <https://www.gnu.org/licenses/lgpl-3.0.html>. This licence
  applies to PySide6 and Qt only; CMO Scenario Studio itself remains under the MIT License (see `LICENSE`).
- Qt contains and ships some third-party components that have their own notices; they are listed in Qt's own
  documentation at <https://doc.qt.io/qt-6/licenses-used-in-qt.html>.
- Qt is a registered trademark of The Qt Company Ltd. and is used here only to name the toolkit.

Earlier versions of CMO Scenario Studio (up to and including 1.13.0) used **PyQt6** (licensed under the GPLv3 or a
commercial licence) instead of PySide6. Later releases no longer include or depend on PyQt6.
