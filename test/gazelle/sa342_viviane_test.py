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
  V = dofile(MODULE)({ log = function(s) LOG[#LOG + 1] = s end, now = function() return T end, config = cfg or { vivianeProbe = true },
    Export = function() return { list_indication = function(i) return IND[i] or "" end } end })
end
function run(sec) local t1 = T + sec; while T < t1 - 1e-9 do T = T + 0.02; V.frame() end end
function count(p) local n = 0 for _, s in ipairs(LOG) do if s:find(p, 1, true) then n = n + 1 end end return n end
function tv(brg, caz) return block({ { "W_hgisement", brg }, { "W_caz", caz }, { "Zoom", "x1" } }) end
''')
ev, run = lua.eval, lua.execute
def logs(): return list(ev("LOG").values())
def n(p): return ev(f"count({p!r})")
import re as _re
V2 = _re.compile(r"t\+\d+ ids with text|changed: |readers: |: model |arguments|using net.dostring_in")   # v0.02 lines
def v1logs(): return [x for x in logs() if not V2.search(x)]
def sums(): return len([x for x in logs() if _re.search(r"t\+\d+ ids with text", x)])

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
_v1 = " ".join(v1logs())
check("scan summary once: ids with text 3 (F_unit, DixMille) and 6 (TORQUE)", n("scan 0..20: no TV strings yet") == 1
      and _v1.count("3 (F_unit, DixMille)") == 1 and _v1.count("6 (TORQUE)") == 1)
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
check("after 120 s: 'done' once, then quiet", n("120 s done") == 1 and len(v1logs()) <= 110)
run("LOG = {}"); run("run(10)")
check("  nothing more while still on (v0.01 lines)", len(v1logs()) == 0)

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
run("T = 0; LOG = {}; V = dofile(MODULE)({ log = function(s) LOG[#LOG + 1] = s end, now = function() return T end, config = {}, Export = function() return { list_indication = function(i) return IND[i] or '' end } end })"); run("run(20)")
check("v1.43: no vivianeProbe setting = off (the data for Follow is in)", len(logs()) == 0)
run("IND = { [4] = tv('D045', '1'), [11] = tv('D045', '1') }; T = 0; make({ vivianeIndication = 11, vivianeProbe = true })"); run("run(2)")
check("vivianeIndication = 11: that id, no scan", n("fixed by config: list_indication(11)") == 1 and n("scan 0..20") == 0
      and n("Viviane on (list_indication(11))") == 1)
run("V.missionStart()")
check("missionStart: starts over (config id kept)", ev("V.idx") == 11)

print("== 7. v0.02: readers, model, summaries, changed ids, cockpit arguments")
run(r'''
ARGS = {}
function make2(name, dost)
  LOG = {}
  V = dofile(MODULE)({ log = function(s) LOG[#LOG + 1] = s end, now = function() return T end, config = { vivianeProbe = true },
    Export = function() return { list_indication = DIRECT and function(i) return IND[i] or "" end or nil,
                                 LoGetSelfData = function() return { Name = MODEL or name } end } end,
    argument = function(n) return ARGS[n] or 0 end, dostring = dost })
end
''')
run("IND = { [6] = block({ { 'TORQUE', '40' } }) }; ARGS = { [50] = 0.2, [700] = 0.5 }; DIRECT = true; T = 0")
run("make2('SA342L', function(st, c) return 'ok', true end)")
run("run(1)")
check("v0.02: readers logged once (direct yes, export yes)", n("readers: Export.list_indication yes") == 1 and n("net.dostring_in('export') yes") == 1)
check("v0.02: SA342L -> the Athos periscope sight", n("model SA342L: watching the Athos periscope sight") == 1)
check("v0.02: first id summary at once", n("t+0 ids with text: 6 (TORQUE)") == 1)
run("for i = 1, 600 do T = T + 0.02; ARGS[50] = (T * 7) % 1; V.frame() end")          # rotor-like, first 12 s
check("v0.02: an argument moving in the first 10 s is left out (logged count)", n("arguments: 1 move on their own") == 1
      and n("50=") == 0)
run("ARGS[700] = 0.62; run(1.5)")
check("v0.02: Athos slewed (argument 700 0.500 -> 0.620): first change, logged with the old value",
      n("arguments: first change - logging changes for 120 s") == 1 and n("700=0.620 (was 0.500)") == 1)
run("ARGS[700] = 0.70; run(1.5)")
check("  each later change logged", n("700=0.700 (was 0.620)") == 1)
run("IND[6] = block({ { 'TORQUE', '55' } }); run(6)")
check("v0.02: a changed id logged with its text", n("list_indication(6) changed: ") == 1 and n("TORQUE / 55") == 1)
run("run(25)")
check("v0.02: summary again after 30 s", sums() == 2)
run("run(200)")
k = sums()
check(f"v0.02: summaries only for the first 3 min ({k}: t+0 .. t+150 or t+180)", k in (6, 7))
run("ARGS[700] = 0.9; run(1.5)")
check("v0.02: past the 2 min run, a change after 30 s quiet starts a new run", n("arguments: first change") == 2 and n("700=0.900") == 1)

run("IND = { [6] = block({ { 'TORQUE', '40' } }) }; DIRECT = false; T = 0")
run("make2('SA342M', function(st, c) if c:find('list_indication') then return IND[tonumber(c:match('f%((%d+)%)'))] or '', true end return 'ok', true end)")
run("run(1)")
check("v0.02: SA342M -> the Viviane", n("model SA342M: watching the Viviane") == 1)
check("v0.02: no direct reader, export gives text -> switches to export", n("Export.list_indication no") == 1
      and n("using net.dostring_in('export')") == 1 and n("t+0 ids with text: 6 (TORQUE)") == 1)
run("IND = {}; DIRECT = true; T = 0")
run("make2('SA342M', function(st, c) return 'Invalid state name', false end)")
run("run(1)")
check("v0.02: export not allowed: logged with the reason, nothing switched", n("net.dostring_in('export') no (Invalid state name)") == 1
      and n("using net.dostring_in") == 0 and n("t+0 ids with text: none") == 1)
run("IND = {}; DIRECT = true; T = 0; ARGS = { [700] = 0.5 }")
run("make2('SA342L', function(st, c) return 'ok', true end)")
run("run(12)")
run("ARGS[700] = 0.6; run(1.5)")
check("v0.03: model logged once while it stays the same", n("model SA342L") == 1)
run("for i = 1, 140 do ARGS[700] = (i % 2 == 0) and 0.7 or 0.8; run(1) end")
check("v0.03: past 2 min with changes going on: a new run starts at once", n("arguments: first change") == 2)
run("MODEL = 'SA342M'; run(6); ARGS[700] = 0.1; run(1.5)")
check("v0.03: another Gazelle in the same mission: model logged, a new run", n("model SA342M: watching the Viviane") == 1
      and n("new model - a new run") == 1 and n("arguments: first change") == 3)
run("MODEL = nil")
run("IND = {}; DIRECT = true; T = 0; ARGS = { [118] = 0, [552] = 0 }")
run("make2('SA342M', function(st, c) return 'ok', true end)")
run("for i = 1, 600 do T = T + 0.02; ARGS[118] = (T * 3) % 1; V.frame() end")
run("ARGS[118] = 0.25; ARGS[552] = 0.4; run(1.5)")
check("v0.03: the ADI vertical bar (118) is logged although it moved at the start, named; the mic lamp (552) is not",
      n("118[VerBar]=0.250") == 1 and n("552=") == 0)
run("ARGS[218] = 0.33; run(1.5)")
check("v0.03: the ADI source selector (218) named", n("218[ADI source]=0.330 (was 0.000)") == 1)
check("v0.03 source: version 0.03, still log only", 'VERSION = "0.03"' in open(MODULE).read())

print("== 6. The Gazelle profile")
PS = open(PROFILE, encoding="utf-8").read()
check("profile loads Nav\\SA342Viviane.lua, frames it only in the Gazelle (active), resets per mission",
      "Nav\\SA342Viviane.lua" in PS and "if viviane and active then" in PS
      and "pcall(viviane.missionStart)" in PS and "pcall(viviane.missionStop)" in PS)
done()
