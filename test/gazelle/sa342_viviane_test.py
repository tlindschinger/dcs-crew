# Offline test for DCSCrew Aircraft/SA342/Nav/SA342Viviane.lua v0.01 (v1.39, Toni 18 Dec 2026):
# the Gazelle Viviane heading probe - log only. Stand-ins only, not DCS: list_indication(n) is a
# Lua table of texts the test changes (the Viviane off, on, slewed, the other page on another id).
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "common")))
import lupa.lua51 as L
from env import check, done

DC = os.path.join(HERE, "..", "..", "mod", "Mods", "Services", "DCSCrew")
MODULE = os.path.join(DC, "Aircraft", "SA342", "Nav", "SA342Viviane.lua")
PROFILE = os.path.join(DC, "Aircraft", "SA342", "profile.lua")

lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.globals().MODULE = MODULE
lua.execute(r'''
T = 0
IND = {}
function block(t) local o = { "-----------------------------------------" }
  for _, kv in ipairs(t) do o[#o + 1] = kv[1]; o[#o + 1] = kv[2]; o[#o + 1] = "-----------------------------------------" end
  return table.concat(o, "\n") .. "\n" end
function make(cfg)
  LOG = {}
  V = dofile(MODULE)({ log = function(s) LOG[#LOG + 1] = s end, now = function() return T end, config = cfg or {},
    Export = function() return { list_indication = function(i) return IND[i] or "" end } end })
end
function run(sec) local t1 = T + sec; while T < t1 - 1e-9 do T = T + 0.02; V.frame() end end
function count(p) local n = 0 for _, s in ipairs(LOG) do if s:find(p, 1, true) then n = n + 1 end end return n end
function tv(brg, caz) return block({ { "W_hgisement", brg }, { "W_caz", caz }, { "Zoom", "x1" } }) end
''')
ev, run = lua.eval, lua.execute
def logs(): return list(ev("LOG").values())
def n(p): return ev(f"count({p!r})")

SRC = open(MODULE, encoding="utf-8").read()
print("== 1. Source")
check("ASCII only, log only (no say / voice / outText / LoSetCommand / performClickableAction), NOT TESTED IN DCS",
      all(ord(c) < 128 for c in SRC) and "NOT TESTED IN DCS" in SRC
      and not any(x in SRC for x in ["ctx.say", "ctx.voice", "outText", "LoSetCommand", "performClickableAction"]))
run("make()")
t = ev("(V.parse(tv('D045', '123')))")
check("parse: W_hgisement = D045, W_caz = 123", t.W_hgisement == "D045" and t.W_caz == "123")
check("compact: the TV strings first", ev("V.compact(block({ { 'Zoom', 'x1' }, { 'B_caz', '010' }, { 'B_hgisement', 'G010' } }))")
      == "B_caz=010; B_hgisement=G010 | Zoom=x1")

print("== 2. Viviane off: one scan summary, no TV yet")
run("IND = { [3] = block({ { 'F_unit', '9' }, { 'DixMille', '4' } }), [6] = block({ { 'TORQUE', '40' } }) }; T = 0; make()")
run("run(12)")
L_ = logs()
check("all lines start with 'Gazelle: viviane probe:'", L_ and all(s.startswith("Gazelle: viviane probe: ") for s in L_))
check("scan summary once: ids with text 3 (F_unit, DixMille) and 6 (TORQUE)", n("scan 0..20: no TV strings yet") == 1
      and n("3 (F_unit, DixMille)") == 1 and n("6 (TORQUE)") == 1)
check("no 'Viviane on' while off", n("Viviane on (") == 0 and ev("V.idx") is None)

print("== 3. Switched on: found, logged once a second for 2 min, plus each change")
run("IND[11] = tv('D045', '123')"); run("run(6)")
check("TV display found at list_indication(11)", n("TV display found at list_indication(11)") == 1 and ev("V.idx") == 11)
check("Viviane on - logging for 120 s", n("Viviane on (list_indication(11)) - logging for 120 s") == 1)
first = [s for s in logs() if "change: W_hgisement=D045; W_caz=123" in s]
check("first reading logged as a change", len(first) == 1)
run("LOG = {}"); run("run(10)")
per = [s for s in logs() if ": W_hgisement=D045" in s and "change" not in s]
check("steady: about one line a second (9-11 in 10 s)", 9 <= len(per) <= 11)
run("LOG = {}"); run("IND[11] = tv('D046', '124')"); run("run(0.5)"); run("IND[11] = tv('D047', '125')"); run("run(0.5)")
check("slew: each change logged at once", n("change: W_hgisement=D046; W_caz=124") == 1 and n("change: W_hgisement=D047; W_caz=125") == 1)
run("LOG = {}"); run("run(120)")
check("after 120 s: 'done' once, then quiet", n("120 s done") == 1 and len(logs()) <= 110)
run("LOG = {}"); run("run(10)")
check("  nothing more while still on", len(logs()) == 0)

print("== 4. Off and on again: a new 2 min; the other page on another id")
run("IND[11] = nil"); run("run(1)")
check("off logged", n("Viviane off (no TV strings at list_indication(11))") == 1)
run("IND[12] = block({ { 'B_hgisement', 'G010' }, { 'B_caz', '010' } })"); run("run(6)")
check("rescan while off: the other page found at list_indication(12), on again",
      n("TV display found at list_indication(12)") == 1 and n("Viviane on (list_indication(12))") == 1
      and n("change: B_hgisement=G010; B_caz=010") == 1)

print("== 5. Config")
run("IND = { [11] = tv('D045', '1') }; T = 0; make({ vivianeProbe = false })"); run("run(20)")
check("vivianeProbe = false: nothing logged, nothing read", len(logs()) == 0)
run("IND = { [4] = tv('D045', '1'), [11] = tv('D045', '1') }; T = 0; make({ vivianeIndication = 11 })"); run("run(2)")
check("vivianeIndication = 11: that id, no scan", n("fixed by config: list_indication(11)") == 1 and n("scan 0..20") == 0
      and n("Viviane on (list_indication(11))") == 1)
run("V.missionStart()")
check("missionStart: starts over (config id kept)", ev("V.idx") == 11)

print("== 6. The Gazelle profile")
PS = open(PROFILE, encoding="utf-8").read()
check("profile loads Nav\\SA342Viviane.lua, frames it only in the Gazelle (active), resets per mission",
      "Nav\\SA342Viviane.lua" in PS and "if viviane and active then" in PS
      and "pcall(viviane.missionStart)" in PS and "pcall(viviane.missionStop)" in PS)
done()
