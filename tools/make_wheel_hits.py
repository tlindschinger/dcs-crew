"""DCSCrew v1.41 / v1.42 (Toni, 19 Dec: the wheel hover / click worked only over a slice's text box):
adds invisible "WheelHit<k>" buttons to Common/CrewWindow.dlg that tile the wheel ring, so the
whole slice takes the mouse. Re-runnable: old WheelHit entries are removed first.
Cells are CELL x CELL px squares whose centre is in the ring (HUB < r < R); the hook works out each
cell's slice from its bounds (DCSCrew_core.lua WH.hits), so nothing else needs to match this file.
Run from the repo root:  python3 tools/make_wheel_hits.py
"""
import math, os, re
DLG = os.path.join(os.path.dirname(__file__), "..", "mod", "Mods", "Services", "DCSCrew", "Common", "CrewWindow.dlg")
X, Y, D = 30, 28, 420          # WH.X, WH.Y, WH.D (DCSCrew_core.lua)
HUB, R = 64, 206               # make_wheel.py --hub 64; the rim (D/2 - 4)
BOTTOM = 452                   # v1.42: the radio row starts at y 454 (WH.RADIO_Y)
CELL = 24                      # v1.42: 24 (was 28) - finer slice edges

def cells():
    cx, cy = X + D / 2, Y + D / 2
    out = []
    n = D // CELL + 1
    for j in range(n):
        for i in range(n):
            x, y = X + i * CELL, Y + j * CELL
            r = math.hypot(x + CELL / 2 - cx, y + CELL / 2 - cy)
            if HUB - 14 <= r <= R + 14:  # v1.42: also the cells reaching into the hub and over the rim (no gaps)
                out.append((x, y, min(CELL, BOTTOM - y)))   # v1.42: stop above the radio row
    return out

def entry(k, x, y, h, nl, ind):
    p = " " * ind
    return (f'{p}["WheelHit{k}"] = {{{nl}'
            f'{p}    ["params"] = {{{nl}'
            f'{p}        ["bounds"] = {{ ["h"] = {h}, ["w"] = {CELL}, ["x"] = {x}, ["y"] = {y} }},{nl}'
            f'{p}        ["enabled"] = true,{nl}'
            f'{p}        ["tabOrder"] = 0,{nl}'
            f'{p}        ["text"] = "",{nl}'
            f'{p}        ["tooltip"] = "",{nl}'
            f'{p}        ["visible"] = false,{nl}'
            f'{p}        ["zindex"] = 1{nl}'
            f'{p}    }},{nl}'
            f'{p}    ["skin"] = {{ ["params"] = {{ ["name"] = "buttonSkinAwacs" }} }},{nl}'
            f'{p}    ["type"] = "Button"{nl}'
            f'{p}}},{nl}')

def main():
    s = open(DLG, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = re.sub(r'^([ ]*)\["WheelHit\d+"\] = \{\r?\n.*?^\1\},\r?\n', "", s, flags=re.S | re.M)
    i = s.index('["Menu1"] = {')
    ls = s.rindex("\n", 0, i) + 1
    ind = i - ls
    cs = cells()
    s = s[:ls] + "".join(entry(k + 1, x, y, h, nl, ind) for k, (x, y, h) in enumerate(cs)) + s[ls:]
    # v1.42 (Toni's v1.41 video: parts of slices didn't react): DCS makes a panel's children in table
    # order (not the file's), so some cells landed under the wheel picture (zindex 0). Cells are zindex 1
    # now, the slice text buttons and the hub button 2, so: picture < cells < text / Close.
    for name in [f"Menu{i}" for i in range(1, 10)] + ["BtnBack", "BtnLess"]:
        k = s.index(f'["{name}"] = {{')
        z = s.index('["zindex"] = ', k)
        e = s.index(nl, z)
        s = s[:z] + '["zindex"] = 2' + s[e:]
    open(DLG, "w", encoding="utf-8", newline="").write(s)
    print(f"{len(cs)} WheelHit cells ({CELL} px) written to CrewWindow.dlg")

if __name__ == "__main__":
    main()
