"""Terms of use, privacy notice, licence and warranty statement.

One text, shown in the studio (first start, and Help > Terms, privacy and licence...) and copied to TERMS.md in the
repository (a test keeps the two identical). Change the text -> change TERMS_VERSION, so everyone is asked again.
"""

TERMS_VERSION = "2026-12-30"

TERMS_MD = """\
# CMO Scenario Studio: terms, privacy and licence

Version %(version)s. Please read this once. In short: the studio is free, comes with **no warranty**, collects
**nothing about you**, and only goes online for the two things listed under *Privacy*.

## 1. What this is

CMO Scenario Studio ("the studio") is a free, open-source editor for scenarios for *Command: Modern Operations*
("CMO"). It is made by an individual, the GitHub user MasonicTombomb, and is **not affiliated with or endorsed by** Matrix Games,
Slitherine or WarfareSims. *Command: Modern Operations* and its databases belong to their owners. The studio reads
the databases from **your own** CMO installation and does not copy or share them. You need your own licence for CMO.

## 2. Licence

The studio's source code is released under the **MIT License** (the `LICENSE` file in the program folder and on
GitHub). You may use, copy, modify and share it under those terms. The UK air base layouts in `templates_uk.json`
come from OpenStreetMap and are under the ODbL 1.0, and the studio includes other open-source components under their
own licences: see `THIRD_PARTY_NOTICES.md`. Nothing in these terms takes away a right those licences give you.

## 3. No warranty

**The studio is provided "as is", without warranty of any kind**, express or implied, including any warranty of
merchantability, fitness for a particular purpose, accuracy, reliability or non-infringement. There is no support
agreement. Generated scenarios may contain mistakes, may not run in every version of CMO, and database values may be
out of date. Check what you build.

## 4. Limit of liability

To the fullest extent the law allows, the author and contributors are **not liable** for any claim, loss or damage
(including lost or damaged files, projects, scenarios, game installations or time) arising from the use of the
studio, whether in contract, tort or otherwise. **Keep your own backups.** The studio writes autosaves and export
backups to help, but they are not a guarantee. Nothing here limits liability that cannot be limited by law.

## 5. Your files and how you use it

Your projects, scenarios and exports are yours. The studio claims no rights over them. You are responsible for what
you put in them, and for having the right to use any text, images or data you add. The studio writes only to the
project files you choose and, when you export, to the folders you choose (including your CMO `Lua` and `Scenarios`
folders). Use it for scenario design, entertainment and education. It is not a tool for real-world operational
planning, and you must not use it unlawfully.

## 6. Privacy

**The author does not collect, receive or store any data about you.** The studio has no accounts, no analytics, no
telemetry and no advertising, and it never uploads your projects. The only times it connects to the internet are:

| What | When | Who receives it | What they can see |
|---|---|---|---|
| Map tiles | While a map source other than *None (offline grid)* is selected (the first start uses *Esri Dark Gray*), or the custom tile address you set | The map provider: Esri, OpenStreetMap, OpenTopoMap or the address you chose | Your IP address, the tiles you view (so roughly the area on screen), and the studio's name and version |
| Update check | At start-up of the installed program if *Check GitHub for a new version* is ticked in Settings, and when you choose *Help > Check for updates* | GitHub (api.github.com) | Your IP address and the studio's name and version |
| Update download | Only when you choose to install an update | GitHub (github.com) | Your IP address |

Those services have their own privacy policies, which apply to the data they receive: Esri, the OpenStreetMap
Foundation, OpenTopoMap and GitHub. If you do not want these connections, untick the update check and choose
*None (offline grid)* for the map. Everything else works offline.

**What stays on your computer:** your settings (in the Windows registry under *CMO Scenario Studio*), recently opened
files, autosave copies, export backups, downloaded map tiles (in the cache) and an `error.log` file if the studio
hits an unexpected error. The log can contain file paths and technical details; it is never sent anywhere, so check
it before you attach it to a bug report. You can delete all of this by uninstalling and removing the studio's folders
under `%%APPDATA%%` and `%%LOCALAPPDATA%%`.

If you report a problem on GitHub, what you post there is public and handled under GitHub's terms.

## 7. Third parties

Map providers' terms apply to the tiles you view; if you enter a custom tile address, you are responsible for having
the right to use that service. Links in the studio (the manuals, release notes and the project page) open in your
browser and are governed by the sites they lead to.

## 8. Changes and ending

These terms may change with a new version of the studio. If they change, the studio shows them again and asks you to
accept them before you carry on; the version of the terms you accepted is stored on your computer. You can stop at
any time by uninstalling the studio. The MIT licence of the code does not end.

## 9. Contact

Questions and reports: <https://github.com/MasonicTombomb/CMO-Scenario-Studio/issues>

By choosing **I accept** you confirm that you have read and agree to these terms. If you do not agree, choose
**Decline**: the studio closes without going online.
""" % {"version": TERMS_VERSION}
