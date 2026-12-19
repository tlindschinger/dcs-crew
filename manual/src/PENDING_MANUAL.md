# Pending manual changes (on hold, requested by Toni 18 Dec 2026)

These changes are on hold. `DCSCrew_Manual_1.0.docx` and `.pdf` are back to the v1.38 state.
A draft with all three changes already made is kept in `../DCSCrew_Manual_1.0_draft2.docx` and `.pdf` (40 pages, docx passed `asi-validate --repair`). Its source is in `../src_draft2/`.

## 1. autoexec.cfg is required
- Ch 2.2: make it a numbered install step. Add to `Saved Games\DCS\Config\autoexec.cfg` (create the file if it is missing):
  - `net.allow_dostring_in("server")`
  - `net.allow_dostring_in("mission")`
- Remove the `"export"` line everywhere.
- Explain: "mission" + "server" carry the mission bridge (F10 marks, signal flares, DF beacons, hit calls). "server" also feeds world data to the ATC vectors and to the strip-map coordinate fallback. Without the lines the crew still runs, but without those extras.
- Ch 7: add matching Troubleshooting rows.

## 2. Mission scripting mode removed (v1.39)
- Describe the v1.39 state: Sandbox with the bridge is the only mode. There is no "Crew runs in" selector on the Special page.
- Remove the Auto / Mission scripting / Sandbox table and explanations (3.1), the "Mission scripting" column in 3.4, and the Crew runs in row in 4.5.2. Also remove the related log lines from Appendix C.
- Keep: no bridge on a multiplayer client or in a protected mission, with a "not available" note shown once per mission.
- Describe the public-release configuration without referring to earlier builds or presenting it as a change from them.

## 3. Appendix C: planned v1.39 log line
- A log line that names the missing `net.allow_dostring_in` line(s).
- An on-screen note, once per mission: "DCSCrew: add net.allow_dostring_in("server") and ("mission") to Saved Games\DCS\Config\autoexec.cfg for map marks, flares, DF beacons and hit calls."

## 4. Initial public release framing
- No references to previous versions in the manual. When the hold is lifted, check the cover, revision/applicability page, footers, chapters and appendices for Alpha build history and version comparisons. Keep the manual title/version as 1.0 Public Release.
- Toni will rewrite the first section. Use his rewrite when he sends it; do not revise or rebuild the manual in the meantime.
