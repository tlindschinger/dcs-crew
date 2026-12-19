# Offline test for R1155.lua v0.13 (DCSCrew v1.02; v0.12 / v1.01 parts kept): finding the map's Radio.lua
# when the terrain folder isn't named like the map (Cold War Germany: map
# "GermanyCW", folder Mods\terrains\GermanyColdWar, file "radio.lua" in lower case).
# Uses the real GermanyColdWar radio.lua (data/GermanyColdWar_radio.lua), which
# has its own dofile(...) and require("i_18n") lines. Stand-ins only, not DCS.
import os, shutil, tempfile
import lupa.luajit21 as L

HERE = os.path.dirname(os.path.abspath(__file__))
R1155 = os.path.abspath(os.path.join(HERE, "../../mod/Mods/Services/DCSCrew/Aircraft/Mosquito/Radio/R1155.lua"))
ok_all = True
def check(name, cond):
    global ok_all
    print(("PASS " if cond else "FAIL ") + name)
    ok_all = ok_all and bool(cond)

# Windows-like lfs: backslash paths, case-insensitive names
LFS = r'''
local real = {}
local function norm(p) return (p:gsub("\\", "/"):gsub("/+$", "")) end
local function resolve(p)        -- case-insensitive walk, as on NTFS
    p = norm(p)
    local parts, cur = {}, ""
    for seg in p:gmatch("[^/]+") do parts[#parts + 1] = seg end
    cur = p:sub(1, 1) == "/" and "" or "."
    for _, seg in ipairs(parts) do
        local found
        for _, name in ipairs(PYDIR(cur == "" and "/" or cur)) do
            if name:lower() == seg:lower() then found = name break end
        end
        if not found then return nil end
        cur = cur .. "/" .. found
    end
    return cur
end
lfs = {
    attributes = function(p, what)
        local r = resolve(p); if not r then return nil end
        local m = PYMODE(r); if what == "mode" then return m end
        return { mode = m }
    end,
    dir = function(p)
        local r = resolve(p); if not r then error("no dir " .. p) end
        local t, i = { ".", ".." }, 0
        for _, name in ipairs(PYDIR(r)) do t[#t + 1] = name end
        return function() i = i + 1; return t[i] end, nil
    end,
}
local rawopen, rawload = io.open, loadfile
io.open = function(p, m) local r = resolve(p); if not r then return nil, "not found" end return rawopen(r, m) end
loadfile = function(p) local r = resolve(p); if not r then return nil, "cannot open " .. p end return rawload(r) end
dofile = function() error("Radio.lua's dofile should be answered by R1155") end
'''

def make(inst, theatre, cfg=""):
    lua = L.LuaRuntime()
    g = lua.globals()
    g.PYDIR = lambda p: lua.table_from(sorted(os.listdir(p)))
    g.PYMODE = lambda p: "directory" if os.path.isdir(p) else ("file" if os.path.isfile(p) else None)
    lua.execute(LFS)
    lua.execute("LOG = {}")
    g.INST, g.THEATRE, g.CFG = inst, theatre, cfg
    mk = lua.execute("return loadfile(...)", R1155)
    m = lua.execute(r'''local mk = ...
        return mk()({ lfs = lfs, log = function(s) LOG[#LOG + 1] = s end, now = function() return 0 end,
            config = { r1155TerrainsFolder = CFG }, Export = {}, installDir = function() return INST .. "\\" end,
            outText = function() end, getTheatre = function() return THEATRE end })''', mk)
    return lua, m

def logs(lua): return list(lua.eval("LOG").values())

base = tempfile.mkdtemp()
inst = base + "/DCS World"
os.makedirs(inst + "/Mods/terrains/GermanyColdWar")
shutil.copy(os.path.join(HERE, "data/GermanyColdWar_radio.lua"), inst + "/Mods/terrains/GermanyColdWar/radio.lua")
os.makedirs(inst + "/Scripts/World/Radio")

print("== 1. Map GermanyCW, folder GermanyColdWar, lower-case radio.lua")
lua, m = make(inst, "GermanyCW")
lst = m.airfieldList()
print("   ", logs(lua))
check("radio.lua found and read", lst is not None and any("airfield frequency sets read from" in s and "GermanyColdWar" in s for s in logs(lua)))
n = sum(1 for _ in lst.keys()) if lst else 0
check("119 airfield sets", n == 119)
f = lst[166] if lst else None
check("Fulda (id 166) HF 4.750 Mc/s", f is not None and abs(f.hf - 4750000) < 1 and f.callsign == "Fulda")
check("Fulda VHF 126.000, UHF 252.000, VHF-FM 40.400", f is not None and abs(f.vhfHi - 126e6) < 1 and abs(f.uhf - 252e6) < 1 and abs(f.vhfLow - 40.4e6) < 1)

print("== 2. Folder found through entry.lua (unknown folder name)")
base2 = tempfile.mkdtemp(); inst2 = base2 + "/DCS"
os.makedirs(inst2 + "/Mods/terrains/SomeOddName")
shutil.copy(os.path.join(HERE, "data/GermanyColdWar_radio.lua"), inst2 + "/Mods/terrains/SomeOddName/Radio.lua")
open(inst2 + "/Mods/terrains/SomeOddName/entry.lua", "w").write('declare_plugin("x", {})\nterrain = { id = "NewMap" }\n')
lua, m = make(inst2, "NewMap")
check("found by entry.lua", m.airfieldList() is not None)
lua, m = make(inst2, "OtherMap")
lst, err = m.airfieldList()
check("other map: clear 'not found', no crash", lst is None and "no Mods" in str(err))

print("== 3. r1155TerrainsFolder pointing straight at the map folder")
lua, m = make(base + "/nowhere", "GermanyCW", cfg=inst + "\\Mods\\terrains\\GermanyColdWar\\")
check("config map folder works", m.airfieldList() is not None)
lua, m = make(base + "/nowhere", "GermanyCW", cfg=inst + "\\Mods\\terrains")
check("config terrains folder works", m.airfieldList() is not None)

print("== 4. TheChannel: Radio.lua with 13 entries, all 'frequency = {}' -> built-in table (v0.13)")
base3 = tempfile.mkdtemp(); inst3 = base3 + "/DCS"
os.makedirs(inst3 + "/Mods/terrains/TheChannel")
shutil.copy(os.path.join(HERE, "data/TheChannel_radio.lua"), inst3 + "/Mods/terrains/TheChannel/Radio.lua")
lua, m = make(inst3, "TheChannel")
lst = m.airfieldList()
print("   ", logs(lua))
ids = sorted(lst.keys()) if lst else []
check("12 airfields from the built-in table", ids == [1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 13, 14])
want = {1: 5, 2: 6, 3: 7, 4: 8, 5: 9, 6: 10, 7: 11, 8: 12, 10: 1, 12: 2, 13: 3, 14: 4}
good = True
for i, k in want.items():
    e = lst[i] if lst else None
    good = good and e is not None and abs(e.hf - (3.750 + 0.025 * k) * 1e6) < 1 and abs(e.vhfLow - (38.40 + 0.05 * k) * 1e6) < 1 \
        and abs(e.vhfHi - (118.00 + 0.05 * k) * 1e6) < 1 and abs(e.uhf - (250.00 + 0.05 * k) * 1e6) < 1
check("HF 3.750+0.025k, FM 38.40+0.05k, VHF 118.00+0.05k, UHF 250.00+0.05k for every k", good)
check("Dunkirk Mardyck HF 3.950", lst is not None and abs(lst[4].hf - 3950000) < 1)
check("log: file lists no frequencies, built-in table used",
      any("lists no airfield frequencies" in s for s in logs(lua)) and any("built-in TheChannel ATC table used" in s for s in logs(lua)))
lua, m = make(inst3, "Channel")
check("map name 'Channel' (folder alias) also gets the table", m.airfieldList() is not None)
os.makedirs(inst3 + "/Mods/terrains/Emptymap")
open(inst3 + "/Mods/terrains/Emptymap/Radio.lua", "w").write("radio = { {radioId = 'airfield1_0'; frequency = {};}; }\n")
lua, m = make(inst3, "Emptymap")
lst, err = m.airfieldList()
check("no frequencies, no built-in table: 'this map lists no airfield frequencies'", lst is None and "this map lists no airfield frequencies" in str(err))

print("ALL PASS" if ok_all else "SOME FAILED")
