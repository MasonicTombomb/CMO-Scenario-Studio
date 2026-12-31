# Changelog

## 1.14.0 — 2026-12-31

- **Order of battle tree:** organise each side as Fleet, Task group, Squadron and so on (*ORBAT tree* tab).
- **Intelligence picture:** record what each side knows about the others, with confidence and false reports
  (*Intelligence* tab). Briefings can use it instead of the truth, and reports can be marked on that side's map.
- **Equipment availability:** units can be Damaged (start the scenario damaged), Under repair or
  Unavailable (not built).
- **Force comparison** of platforms, weapons and sensors, actual or as one side believes it, with ratios per
  capability (*Force comparison* tab), with expected hits and longest ranges from the database. Intelligence
  reports can give an aircraft's loadout.
- **Deployment history:** arrivals and departures from the scenario, plus your own notes (*Deployment* tab).
- The project format is now version 2; older versions of the studio warn before dropping the new fields.
- **NATO map symbols now show what each unit is**, from its database category and type: APP-6 style icons for ground
  units and air defence (including riflemen and combat swimmers), role letters for aircraft, hull codes for ships,
  echelon and installation marks. NATO markers are larger. All are listed in `docs/NATO-symbols.pdf`.
- **Fixed:** the yellow (unknown) NATO frames had holes in the middle.

## 1.13.1 — 2026-12-31

A licensing release. **There is no change you will notice:** your projects, exported scenarios and settings work exactly as
before.

- **The user interface toolkit changed from PyQt6 to PySide6** (Qt for Python). PyQt6 is licensed under the GPLv3 or a
  commercial licence, which does not fit the studio's MIT licence; PySide6 is licensed under the LGPLv3, which does.
  `THIRD_PARTY_NOTICES.md` and the new `licenses` folder (LGPLv3 and GPLv3 texts) ship with the program, and name the exact
  Qt version and where its source is.
- **Fixed: the template, area and callsign library windows could not be closed** with *Esc*, the *Close* button or the
  window's *X*. They now close, and still ask before discarding unsaved changes.
- The build now checks that the window, HTTPS, style and icon plug-ins and the licence texts are in the package.
- Tests: new tests for settings continuity (settings written by the old build read back unchanged), dialog closing, the
  wizard's time zone, the PDF fallback, the map, and the licence files.

## 1.13.0 — 2026-12-30

No project-format or export change: existing projects and exported scenarios work as before.

- **NATO / APP-6 map symbols.** A new *Map symbols* choice in Settings draws units as NATO-style frames: blue for your own
  side, red for hostile, green for neutral and yellow for unknown (from the side postures, as seen from the side chosen
  in *New objects on*), with the frame shape showing air, surface, subsurface or ground. Aircraft also show a small
  plane. It only changes how the map looks; nothing is stored in the project or the export.
- **Terms, privacy and licence.** The studio shows its terms the first time it starts and asks you to accept them
  (*Help > Terms, privacy and licence...* shows them again). They state the MIT licence, that there is no warranty,
  that no data about you is collected, and that the only internet use is map tiles and the update check. If you decline,
  the studio closes without going online. The same text is in `TERMS.md`.

## 1.12.0 — 2026-12-30

A friendlier-interface release. No project-format or export change: your existing projects and exported scenarios
work as before, and nothing was moved or renamed.

- **Tab counts.** Tab names show how many items they hold (*Units (19)*, *Events (8)*, and so on), and *Build & Export*
  turns red or amber and shows the number of errors or warnings, so problems are visible from any tab.
- **Empty lists explain themselves.** Units, Formations, Sides, Areas, Missions, Events, Scripts, Special actions,
  the event trigger, condition and action lists, the Timeline and the file list on *Build & Export* now say what to do
  first instead of showing a blank panel.
- **Greyed-out buttons say why.** Hover over a disabled button or field to see what to select first. Buttons that
  need a selection (for example *Delete selected* or *Duplicate*) are now disabled until you select something.
- **More room on the pages that do not use the Database panel.** The Database panel now opens on *Map*, *Units* and
  *Formations* and hides itself on the other tabs. If you close or open it yourself, the studio leaves it alone.
- **Tooltips** on every tab and on the main buttons, and a one-line note on the Units form telling you to select a
  unit to edit it.
- *Build & Export* warns above the *Export* button when the project still has errors.
- Selected and unselected tab names use the same text colour now; the selected tab is shown by its background and
  accent line, which is what allows the red and amber error colour on *Build & Export*.
- Tests: new tests for the hints, badges, dock behaviour and disabled-button reasons.

## 1.11.3 — 2026-12-30

A reliability patch. It also contains everything listed under 1.11.2 below, which was never released on its own.
**Re-export** scenarios to get the generated-Lua changes; nothing else needs redoing.

- **Safer saving.** Projects and the callsign, area, template and route libraries are written to a temporary file,
  flushed to disk, then swapped in, and a brief lock by antivirus or OneDrive is retried. A failed save leaves no
  stray temporary file and never damages the old one. Two files that differ only by extension no longer share a
  temporary name.
- **Fixed: a failed *Save As* left the window pointing at a file that was never written.** The old file name is
  restored, and a project made by a newer Studio stays protected: *Save* still asks for a new name instead of
  overwriting it, even when the first Save As target was read-only and the file dialog opens a second time.
- **File > New** now offers to recover an unsaved scenario left by a crash before anything can overwrite it.
- **Opening a project that needs a different CMO database** now says so in the status bar (no CMO folder, database
  not found, could not be opened, or a different one is open) instead of silently keeping the open one.
- **Fixed: keyboard zoom (+ / -) at the map's maximum zoom** moved the view and did not update the other panels.
- **Fixed: saving a template, exporting a template library or exporting a zip to a read-only folder or a full disk**
  raised an error instead of showing a message.
- **Generated Lua: a trailing `--` comment in a "Lua expression is true" condition** no longer swallows the closing
  bracket. Every such condition is now written with line breaks around the expression; behaviour is identical for
  expressions that already worked.
- **Generated Lua: a reinforcement that could not be spawned** (CMO refused, or the template was missing) is now
  retried, up to three attempts, then logs one "Giving up" message. A reinforcement that did spawn is never repeated.
- **Updater:** a missing, empty or malformed checksum file gives a clear message, and a download larger than the
  release's advertised size plus a margin (500 MB when unknown) is stopped and its partial file removed.
- **A corrupt or non-SQLite `.db3`** now shows "is not a readable CMO database" instead of a raw SQLite error.
- **Importing a legacy Build_Scenario.lua** no longer stops at one malformed value: bad rows are skipped and listed
  at the end of the import report.
- **Release builds** install exact, hash-checked build tools (`requirements-build.txt`), pin every GitHub Action to a
  commit and keep them current with Dependabot, run the release checks before the long build, grant write access
  only to the publishing job, and attach a build attestation to tagged releases
  (`gh attestation verify <file> --repo MasonicTombomb/CMO-Scenario-Studio`).
- **Error messages instead of crashes** when the area library, callsign library or course library is saved or exported
  to a read-only folder or a full disk.
- **Two windows on the same project** no longer delete each other's autosave on close, discard or save; a recovered
  never-saved scenario is cleaned up once you Save As.
- **A failed write** when saving a newer-format project to another name no longer drops its overwrite protection.
- **Exporting a project made by a newer Studio** stamps the exported `project.cmoproj` copy with the current format and
  the Export tab warns that it lacks the newer fields: keep the original project file.
- **Fixed: a scenario folder name containing `]]`** ended the header comment of the generated variant launcher early.
- Tests: new tests for each fix above. Generated Lua is now syntax-checked in CI without CMO using `lupa` (Lua 5.4),
  and the keyboard-zoom, File > New recovery and library-export error tests can no longer pass or hang on a regression.

## 1.11.2 — 2026-12-30

A reliability patch: nothing new to learn, nothing to re-export except the fixes to generated Lua below.

- **Fixed: a project made by a newer version of Studio could lose data.** It loaded, was relabelled as the current
  format and had the fields this version does not know stripped on the next Save. It now loads, tells you, and Save
  asks for a new file name instead of overwriting the original; autosave only writes the `.autosave` copy.
- **Autosave can now be recovered.** Opening a project that has a newer `.autosave` asks *Recover* or *Discard*; the
  `.autosave` is deleted after a save and on a clean close; projects that have never been saved are autosaved too and
  offered back at the next start if Studio closed unexpectedly; an autosave failure (disk full, no permission) shows in
  the status bar instead of failing silently. A crash leftover from a never-saved project is no longer deleted by
  opening, saving or closing a different project.
- **Fixed: invalid Lua when a script or text ended in `]`.** A long-string literal could be closed one character too
  early. Output for texts that already worked is unchanged.
- **Fixed: an apostrophe in the scenario folder name broke the build.** The folder name sits inside single quotes in
  the generated launchers, event scripts and README; it is now escaped (not rejected, so existing names keep working).
  The *Copy the console command* button and the log hint are escaped too. A `]]` (or `]]]`) in a title, setting or
  variant name no longer ends the header comment of the generated Lua early.
- **Fixed: a CMO folder with `#`, `%` or `?` in its name** could open the database read-write, or create a stray empty
  file. The path is now percent-encoded so the database is always opened read-only.
- **Release builds:** the code-signing certificate and password are only visible to the signing and build steps, not to
  every step of the job. Tests now also run on every push and pull request (Windows, Python 3.10 and 3.13).
- Tests: saved projects from 1.0.0, 1.5.0, 1.8.0, 1.9.0 and 1.11.1 are kept as frozen fixtures and checked to load,
  validate, round-trip and export; new tests for each fix above.

## 1.11.1 — 2026-11-22

- **Fixed: CMO exceptions "An item with the same key has already been added"** during an intercept: the manager could
  give the mission the same target twice (an unexpected answer from CMO, or a lost track returning as a new contact).
  Each aircraft is now added once, and the mission is switched on only when it is off, not every half minute.
- **Fixed: every base's aircraft on one intercept.** The air base box kept the last mission's base and its button only
  added. *Aircraft on call* is now a list of bases with tick boxes that also takes aircraft off, shows which other
  missions they are on, and asks before moving them.
- An aircraft can be on call for one intercept only: reported by the Issues panel, exported once, and never taken by
  two intercepts in play.
- *Go home at*: aircraft return at 30 % fuel (or your figure) and another takes their place.
- Intercept messages no longer show `<P>` tags. `StudioInterceptReport()` prints each intercept's state.

## 1.11.0 — 2026-11-22

- **Fixed: aircraft at template air bases never took off** - they waited for a taxiway for ever. CMO needs a *runway
  access point* (or taxiway) between an aircraft's parking and the runway; all 46 UK air bases, the road base and the
  expeditionary strip had none. The templates now have them, sized for the largest aircraft the base can park.
  **Projects made before this**: the studio offers to add them when you open one (or **Tools > Repair air bases...**,
  one undo), then export and rebuild. The Issues panel and the dry-run name every aircraft that could never take off:
  no access point, one too small, no runway or too short a one, or a base that is not one CMO group.
- **Fixed: RAF Trimingham was not built** (CMO's terrain puts its old position underwater); it is now where CMO's own
  UK radar file has it.
- **Intercept missions.** A new mission class: aircraft on call at a base that launch when the conditions you tick are
  met - inside an area, close to the base, hostile / unfriendly / unknown / neutral, inbound, altitude, speed, not
  identified, emitting, tracked for a time; all or any of them - and, if ticked, a raid size, a time window or a flag.
  Set how many aircraft go for each contact, how many are kept back, their orders, and when they stand down. Presets
  for quick reaction alert, base defence and a bomber raid. Shown on the Timeline and in the briefing pack; checked
  by the Issues panel and played through by the dry-run.
- The Issues panel explains that a *Strike / Air* mission with no targets launches at any air contact.

## 1.10.0 — 2026-11-21

- **Select several units on the map.** Ctrl-click, Shift-drag a box, or Ctrl+A; drag one to move them all; right-click
  for Edit selected, Same course for all, Add to mission, Make formation and Delete; Delete and Esc work too. One
  undo for each.
- **Event recipes.** *New ▾* on the Events tab offers ten recipes (points for kills, victory at a score, end when a
  key unit dies, reinforcements, missions at a time or on a signal, signals, area and timed messages, a warning
  before the end), each filled in from a short form.
- **Flight schedule.** *Insert ▾ > Flight schedule* in the briefing editor adds a table of every routed unit:
  callsign, departure, route, times on target, recovery and codewords.
- **Briefing packs.** *Briefing pack (PDF)...* on the Briefings tab writes a NATO-style operation order for a side:
  heading with DTG and task organisation, the five paragraphs, an intelligence summary (order of battle, air
  defence threat, enemy courses of action), the air tasking schedule with each flight's leg orders, and a weather
  annex. Everything is generated from the scenario; your own text (saved in the project) replaces any part. Printed
  to PDF (with EXERCISE banners on every page), for every side at once, or used as the in-game briefing.
- **New Scenario wizard.** *File > New scenario from wizard...* builds sides, bases, fighters on combat air patrol,
  patrol areas, an enemy bomber probe and standard events from a few choices.

- **Time on target.** Give a course waypoint an *Arrive at* time; the course window, the Timeline and the Issues
  panel show whether the unit is on time, early or late (and the speed a late leg needs). **Time it** sets the
  departure, and adds waits before later waypoints, so the unit arrives on time.
- **Range check.** For aircraft with a loadout the course window compares the route (waits included) with an
  estimated range from the database (combat radius and time on station), marks on the profile where the fuel
  should run out, and the Issues panel warns about routes that are too long.
- **Map clock.** A *Clock* slider under the map shows where units with a course should be at any moment, with the
  weather and the timed events fired so far.
- **Weather on the Timeline.** The forecast is a row of diamonds on the Timeline (double-click to edit it); the
  Issues panel warns about changes after the end, two changes at the same time and changes at 0 minutes.
- **Reusing courses.** *Library ▾* in the course window saves a course (with every leg setting) to `routes.json`,
  uses a saved one (instead, or added to the end), or copies the course to other units in one undo step.
- **Release checklist.** `tools/release_check.py` checks the version everywhere, changelog, release notes, that the
  PDFs match their sources, that every build table reaches the build script, both test runs and the git state; the
  release workflow runs it before publishing.

- **Place several templates at once.** Tick templates in the template placer (or tick a category to take every
  template shown in it) and click **Place *n* templates**: real UK sites such as RAF Fairford, RAF Benson and RAF
  Lossiemouth go to their own positions, and other templates go in a row east of the chosen position without
  overlapping. Ticks survive searching; one undo removes them all; the map zooms out to show every site.

## 1.9.1 — 2026-11-21

- **Fixed: the weather forecast never reached CMO.** In 1.9.0 the forecast was compiled but left out of
  `Build_Scenario.lua`, so no weather change was ever built. It is written now, and the exporter writes every table
  the compiler produces, so new build data cannot be dropped this way again. Re-export and rebuild scenarios that
  use a forecast.
- **Submarine depth on each leg.** The course window has a **Depth** setting for submarines (0 surfaces; *no
  change* keeps the previous leg's), a Depth column in the leg table and a **depth profile** under the map. In CMO
  the depth is set as each leg starts.
- **Ground units stop while they wait** at a waypoint instead of driving a small loop; aircraft, ships and
  submarines still circle.
- Tests: the forecast (table, dry-run build, and a check that every build table reaches the build script),
  submarine depth, and ground units holding still.
- Docs: Chapter 14 (depth, waits by unit type), the export and project format references (forecast and depth),
  README; manuals rebuilt.

## 1.9.0 — 2026-11-21

- **Dynamic weather forecast.** Schedule weather changes at any point after the scenario starts:
  click **Weather Forecast...** on the Scenario tab to open a table of timed changes (temperature,
  rainfall, cloud and sea state), each tied to a number of minutes after the start. The build
  generates a one-shot CMO event per change that fires at the right time and calls
  `ScenEdit_SetWeather`; initial T+0 conditions are still set on the Scenario tab as before.

## 1.8.1 — 2026-11-19

- **Fixed**: a leg's *Targets* setting (leave the course to attack / stay on it) sent CMO `true`/`false`; it now
  sends `yes`/`no`, like the Sides tab's *Ignore plotted course* doctrine.
- Tests: ships, submarines and ground units play a course through the dry-run (departure, leg speed, sensors,
  weapons, wait and signal), not only aircraft.
- Docs: README feature list, architecture notes, glossary (course, leg, waypoint, signal), FAQ and keyboard table
  cover courses; the manual lists which leg settings each kind of unit uses.

## 1.8.0 — 2026-11-19

- **The course window.** Courses now open in their own window (**Edit course...** in the inspector, **Course...**
  on the map toolbar, or right-click a unit) instead of a box in the inspector:
  - a map to plot, insert, drag, reorder and reverse waypoints, with the selected waypoint ringed;
  - a table of legs with the altitude, speed, radar and weapons in force, waits, leg length and estimated arrival;
  - a **flight profile**: altitude and speed along the route, with radar, jammer (or sonar) and weapons strips,
    waypoint numbers, waits and signals; click a leg to select it;
  - **settings for each leg**: name, altitude, speed, radar, sonar, jammers, weapons free / tight / hold, whether to
    leave the course to attack, a **wait** (circle the waypoint for some minutes) and a **signal** (a flag set on
    arrival that events can react to); **Same for every leg** copies one leg's settings to all;
  - OK keeps the course as one undoable change; Cancel throws it away.
- In CMO the course event applies each leg's settings as the leg starts (altitude, speed, EMCON, weapon control,
  attack behaviour), circles at waypoints with a wait, and sets signals on arrival. The dry-run plays this through.
- The inspector's Course box is now a one-line summary with **Edit course...** and **Clear**. The Timeline,
  inspector and Issues panel use the same estimates; new checks for signal names and altitudes on ships.

## 1.7.0 — 2026-11-19

- **Plotted courses.** Give any unit a route to follow, waypoint by waypoint, to script a computer side's
  movements without a mission:
  - select a unit and click **Plot course** on the map toolbar (or right-click > **Plot course...**), then click the
    waypoints; the course is drawn on the map with numbered waypoints you can drag; a **Courses** layer shows or
    hides them;
  - a **Course** box in the unit inspector lists the waypoints with optional altitude and speed per leg, reorders,
    reverses or clears them, and sets **Depart** (minutes after the start) and **At the end**: carry on, return to
    base, **land at another base**, or fly the course again (loop);
  - aircraft in a base take off at their departure time, fly the course, then return or land at the chosen base -
    for example *take off from Lossiemouth at H+30, fly the route, land at Coningsby*; units already moving get their
    course at the build; reinforcements get theirs when they arrive;
  - in CMO a new event, **Studio: unit courses**, runs each minute and keeps each unit's progress in key values, so
    saved games carry on correctly; the dry-run plays it through;
  - the Timeline shows when each unit departs, and the Issues panel checks courses (facilities with a course,
    waypoints off the map, departures after the end, landing bases of another side or without room, units that also
    have a mission or follow a formation lead).

## 1.6.2 — 2026-11-19

- **Fixed: aircraft missing after the build when their base cannot hold them.** Aircraft based on a runway,
  taxiway or tower (for example a part of a template air base), on a facility too small for them, or on a full
  shelter, failed with a .NET exception and the build wrongly reported *loadout refused, placed in reserve*. Now:
  - the build tries the other hangars, shelters and aprons of the same site and reports *X cannot take it, based at Y
    instead*; it only reports a refused loadout when the reserve loadout is what made it work, and otherwise names
    the base as the cause;
  - the Issues panel shows an error for aircraft whose base has no hangar, shelter or parking that fits them, and a
    warning when more aircraft start at a base than it has room for (from CMO's database);
  - **Add to selected base** will not put aircraft into a unit that cannot hold them; on a template site it offers
    the site's hangars, shelters and aprons with room, and suggests a squadron size that fits;
  - the dry-run (F5 and `--dry-run`) checks aircraft space like CMO does, so this shows up before building in CMO.

## 1.6.1 — 2026-11-19

- **PDF manuals**: a new 85-page **User Manual** written for complete beginners - installing, a tour of the window,
  a step-by-step first scenario from nothing to playing it in CMO, every tab and dialog with annotated screenshots,
  troubleshooting, questions and answers, keyboard shortcuts, glossary and menu reference - and a 53-page
  **Reference Manual** (formats, exported Lua and runtime API, events in depth, formation layouts, library formats and
  catalogues, database, command line, releasing). Open them from **Help** (F1) or the Start menu; they are also
  attached to every release. Built from Markdown in `docs/manual/` with `tools/make_manuals.py`; annotated
  screenshots from `tools/make_manual_shots.py`.

## 1.6.0 — 2026-11-15

- **Windows installer** (`CMO-Scenario-Studio-<version>-setup.exe`, Inno Setup): installs into Program Files with
  Start-menu shortcuts, optional desktop icon, `.cmoproj` file association and an uninstaller; upgrades replace the
  old program files cleanly. User data stays in the profile. The portable zip is still published.
- **Updates from GitHub**: the installed studio checks the latest GitHub release at start-up (optional) and from
  Help > Check for updates, shows the release notes, downloads the setup, verifies its SHA-256 checksum (and the
  publisher's signature once releases are signed), installs it and restarts. Portable copies link to the release
  page.
- **Code signing support**: the build signs the exe, setup and uninstaller when a certificate is configured
  (`CMO_SIGN_PFX` / `CMO_SIGN_ARGS`, or the `SIGN_PFX_BASE64` / `SIGN_PFX_PASSWORD` secrets in GitHub Actions).
- Saving a project into a read-only folder (such as an example in Program Files) asks where to save instead of
  failing; Save As defaults to Documents.

## 1.5.2 — 2026-11-15

- **UK military sites**: 101 templates of real UK sites at their actual positions (1575 units). 46 air bases
  laid out from OpenStreetMap - 82 runways at their real position, heading and length, 108 hardened aircraft
  shelters, 286 hangars, aprons, control towers, radars, fuel farms and munitions bunkers - plus naval bases
  (Faslane, Coulport, Devonport, Portsmouth, Rosyth, Barrow...), radar heads and Fylingdales, Air Command,
  Northwood, comms and intelligence sites, AWE, munitions depots and garrisons. The placer's **At the real site**
  puts a site where it really is.
- **UK airspace areas**: a new *United Kingdom* region with 74 areas. Official UK AIP boundaries (AIRAC
  2026-10-29) for the London and Scottish FIRs (QRA South and North areas), the danger areas of nine ranges
  (Spadeadam, Tain, Cape Wrath, Hebrides, Holbeach, Donna Nook, Aberporth, Salisbury Plain, Otterburn) and the
  air-to-air refuelling areas AARA 1-14; notional interception sectors (eight, tiling the whole FIR), approach
  zones, 18 CAP stations, AEW orbits, low-flying areas and UK sea exercise areas.
- Templates: real-world `location`, `heading` and `site`; per-part `hdg` (crossing runways) and real runway
  `length`; bundled packs (`templates_*.json`). Save-as-template keeps each unit's heading.
- New built-in templates and areas are merged into your own library files after an update (deleted ones stay
  deleted).

## 1.5.1 — 2026-11-14

- **Patrol area library**: 134 predefined sea and air patrol areas (94 sea, 40 air) in eight regions -
  Europe, Arctic, Middle East, Africa, Asia, Oceania, North America and South America - from the Bay of Biscay,
  GIUK gaps and Baltic to Hormuz, the Taiwan Strait, the South China Sea and the Falklands TEZ, plus CAP and QRA
  boxes, AEW orbits and tanker tracks. Browse by region and sea/air with a map preview and add one or several as
  areas, optionally with a suggested patrol or support mission (Ctrl+Shift+A, map toolbar and right-click, Areas
  tab, Ctrl+K search). Editable JSON library with an editor (drag corners on the map), and "Save to area library"
  for areas you draw.

## 1.5.0 — 2026-11-14

- **Unit templates**: 80 pre-grouped sites (670 units) from generic DB3000 facilities - single-unit airfields of
  every size; tactical, main-operating, bomber, mountain, helicopter, road, expeditionary and civil air bases; FARPs;
  command posts and bunkers; communications, intelligence and EW sites; radar and air defence; barracks, FOBs and
  outposts; ammunition, fuel and supply depots; naval, submarine and commercial ports; missile and drone sites;
  ground force positions; power, oil and civil infrastructure. Place with a name, side, position and orientation
  (Ctrl+T, map toolbar or right-click); sites are CMO groups that move and rotate together. Components resolve by
  database name with a DBID hint and search fallback. Editable JSON library with an editor, and "Save as unit
  template" from any selection.
- Formations can now be grouped in CMO without formation stations (used for fixed sites).

## 1.4.0 — 2026-11-14

- **Callsigns**: a standalone, editable JSON callsign library (38 air arms, ~365 squadrons, 1,100+ words) and an
  *Assign callsigns* dialog that detects each aircraft's country and role from the database and names it in flights
  (`TARTAN 11-14`), optionally splitting counted units into single aircraft and tagging the squadron. A library
  editor (Tools > Callsign library) adds, renames and removes countries, squadrons, roles and words, and imports,
  exports or resets the file.

## 1.3.0 — 2026-11-14

- **Event timeline** tab: events (one-shot, random window, repeating, on condition) and missions (active periods,
  switches) on the scenario clock, with zoom, tooltips, double-click to edit, and timing problems flagged.
- **Search everything** (Ctrl+K) across units, sides, missions, events, areas, reference points, formations, special
  actions, variants, scripts and every script line, plus studio commands.
- **Edit many units at once** (Units tab, Ctrl+Shift+E): rename patterns, side, group, count, proficiency, EMCON,
  hold, auto-detect, reinforcement, heading, speed, altitude, depth, base, loadout and extra fields, as one undo step.
- Issues panel and timeline double-clicks now open objects in the tab that edits them.

## 1.2.0 — 2026-11-14

Includes the Loadout Viewer from 1.1.0, whose release build never published.

- **Formations**: a Formations tab and a "Create units in formation" creator with 40 layouts across naval, air and
  ground (columns, line abreast, echelons, wedges, diamond, box, convoy, circular and double screens, ASW bent-line,
  picket line, finger four, vic, ladder, wall, bomber stream, road column, herringbone, coil, SAM dispersal,
  perimeter, random dispersal and custom stations), with spacing, orientation, altitude step, mirror, jitter and
  per-layout settings, a live preview and station table. Formations are built as CMO groups with formation stations;
  moving a kept formation's lead or member on the map moves the whole group. The example scenario's Russian surface
  action group is now a formation.
- Fixed the release tests hanging on GitHub Actions (first-run prompt on a headless display); the release job and its
  test step now have timeouts.

## 1.1.0 — 2026-11-14 (tagged, not published; shipped in 1.2.0)

- **Loadout Viewer** (Tools > Loadout viewer, Ctrl+L; also from the Database dock and the aircraft inspector):
  loadout parameters, stores with quantities and ranges, per-weapon ranges/PoK/warheads/seekers/targets/capabilities,
  which aircraft carry a loadout, which loadouts carry a weapon, project units using it, back/forward navigation and
  one-click "use for selected aircraft".

## 1.0.0 — 2026-11-14

First release ("Version 1"), including a Windows exe (`CMO-Scenario-Studio-1.0.0-win64.zip`).

- Project model (`.cmoproj` JSON) with sides, units, hosted squadrons, reinforcements, reference points, areas,
  missions, events, special actions, scripts, briefings, variants and key values; undo/redo and autosave.
- Read-only DB3000/CWDB browser with images, sensors, weapons, loadouts, facilities and descriptions.
- Map editor on Web-Mercator tiles (Esri, OpenStreetMap, OpenTopoMap, custom, offline grid).
- Event editor with templates, studio date/delay triggers, Lua guards and a generated-Lua preview.
- Exporter producing the *If Russia Wins* / official-scenario layout, with manifest-based safe re-exports and backups.
- Validation (including DBIDs and loadouts against the database) and dry-run builds in CMO's own `lua54.dll`.
- Importer for *If Russia Wins*-style `Build_Scenario.lua` orders of battle.
- Headless `--export` and `--dry-run` command line.
- Example project *Baltic Sentinel* and its exported output.
- PyInstaller build (`packaging/build_release.py`) with a smoke test, version metadata and icon; GitHub Actions
  release workflow on version tags.
- Unhandled errors are logged to `error.log` in the studio's data folder and shown in a dialog instead of closing
  the app.
