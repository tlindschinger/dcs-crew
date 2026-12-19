# DCSCrew v1.02 offline test (item 6): every F10 / wheel label of both crew scripts fits one
# wheel line: commands up to 15 characters, submenus up to 13 (the wheel adds " >").
#   1. string literals in addCommandForGroup / addSubMenuForGroup calls of both scripts
#   2. the menus as built at run time (harness.lua stand-ins), with F10 markers (IP, TGT, LZ,
#      PZ, HOME, DF<freq>, a long free-text mark), airfields with long names and waypoints.
#      The F10 menu keeps the full labels (bearing, distance, frequency); the names checked are
#      the ones exported to the window / wheel: CREW_TEXT.wheelName(name, isSub), taken from the
#      script source as in crew_slot_test.py section 5 (length in bytes, UTF-8 safe).
# The hook cuts anything longer with ".." (wheel_test.py); this test makes sure nothing needs it.
import os, re, lupa.lua51 as L
from env import check, done

TOP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Aircraft")
SCRIPTS = {"Mosquito": ("Mosquito_NavigatorAI.lua", "mosquito", "Navigator"),
           "UH-1H": ("Huey_CopilotAI.lua", "huey", "Copilot"),
           "Mi-8MT": ("Mi8_CopilotAI.lua", "mi8", "Copilot"),    # v1.08
           "OH-6A": ("OH6_CopilotAI.lua", "oh6", "Copilot")}     # v1.10
CMD_MAX, SUB_MAX = 15, 13
# v1.24: menu labels longer than a wheel line that CREW_TEXT.wheelName shortens on purpose
# (no ".." cut; section 2 checks the wheel name fits)
WHEEL_SHORT = {"R1155 to DF Mark": "R1155 DF Mark"}

print("== 1. Label literals in the scripts")
CALL = re.compile(r'add(Command|SubMenu)ForGroup\s*\(\s*[\w.]+\s*,\s*"([^"]*)"', re.S)
for a, (f, _, _) in SCRIPTS.items():
    text = open(os.path.join(SRC, a, f), encoding="utf-8").read()
    found = [(k, n) for k, n in CALL.findall(text)]
    long_ = [(k, n, len(n)) for k, n in found if len(n) > (CMD_MAX if k == "Command" else SUB_MAX) and n not in WHEEL_SHORT]
    print(f"    {a}: {len(found)} literal labels")
    if long_: print("    too long:", long_)
    check(f"{a}: literal labels fit (commands <= {CMD_MAX}, submenus <= {SUB_MAX})", found and not long_)

print("== 2. Menus at run time, with markers, airfields and waypoints")
AIRBASES = """
local function ab(id, name, x, z)
  return {getID=function() return id end, getName=function() return name end, getCallsign=function() return name end,
          getPoint=function() return {x=x, y=0, z=z} end, getDesc=function() return {category=0, attributes={Airfields=true}} end,
          getRunways=function() return {{length=1800, course=0, position={x=x, y=0, z=z}}} end,
          getCategory=function() return 4 end, getCoalition=function() return 0 end}
end
coalition.getAirbases = function() return {ab(21, 'Kutaisi', 20000, 0), ab(22, 'Senaki-Kolkhi', 40000, 0),
  ab(23, 'Saint-Pierre-du-Mont', 60000, 0), ab(24, 'Mineralnye Vody International', 80000, 0)} end
"""
MARKS = ["TGT", "IP", "LZ", "PZ", "HOME", "DF250", "Bridge near the long river crossing"]
for a, (f, d, crew) in SCRIPTS.items():
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(open(os.path.join(TOP, "test", d, "harness.lua"), encoding="utf-8").read())
    try: lua.execute(AIRBASES)
    except Exception as ex: print("    airbases stand-in:", ex)
    lua.execute(open(os.path.join(SRC, a, f), encoding="utf-8").read())
    lua.execute("runUntil(3)")
    for i, m in enumerate(MARKS):
        try: lua.execute(f"fire({{id=25, idx={100 + i}, text={m!r}, pos={{x={30000 + 1000 * i}, y=0, z=5000}}, coalition=2, groupID=-1}})")
        except Exception as ex: print("    mark", m, ex)
    lua.execute("runUntil(6)")
    # refresh lists that are built on demand (any command named Refresh ...)
    for it in list(lua.eval("MENU").values()):
        if it.cmd and it.name.startswith("Refresh"):
            try: it.cmd()
            except Exception as ex: print("    refresh", it.name, ex)
    lua.execute("runUntil(8)")
    src_ = open(os.path.join(SRC, a, f), encoding="utf-8").read()
    w = L.LuaRuntime(unpack_returned_tuples=True); w.execute("CREW_TEXT = {}")
    w.execute(src_[src_.index("function CREW_TEXT.wheelName"):src_.index("local function crewMenuText()")])
    wn = w.eval("function(n, sub) return CREW_TEXT.wheelName((n:gsub('[\\r\\n]', ' ')), sub) end")
    items = [(it.name, it.cmd is not None) for it in lua.eval("MENU").values()]
    f10long = [n for n, c in items if len(n) > (CMD_MAX if c else SUB_MAX)]
    items = [(wn(n, not c), c) for n, c in items]
    long_ = [(n, len(n.encode())) for n, c in items if len(n.encode()) > (CMD_MAX if c else SUB_MAX)]
    print(f"    {a}: {len(f10long)} long labels kept in the menu tree (shortened on the wheel), e.g. {f10long[:3]}")
    names = [n for n, _ in items]
    print(f"    {a}: {len(items)} menu items")
    if long_: print("    too long:", long_)
    check(f"{a}: {crew} menu built with markers listed", crew in names and "TGT" in " ".join(names))
    if a == "Mosquito":
        check("v1.24: R1155 to DF Mark -> wheel R1155 DF Mark (no cut)", wn("R1155 to DF Mark", False) == "R1155 DF Mark"
              and "R1155 DF Mark" in names)
    check(f"{a}: every exported run-time name fits (commands <= {CMD_MAX}, submenus <= {SUB_MAX})", not long_)
done()
