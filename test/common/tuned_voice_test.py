# Offline test for DCSCrew v1.29 (minor fix 12): the crew's spoken read-back after it tuned a
# radio - Common\Radio\TunedVoice.lua and the glue in the four profiles and the core.
#   1. TunedVoice: the pieces for comm (MHz, two decimals, a third / fourth only when not zero),
#      ADF (kHz, decimal kHz), R1155 / T1154 (Mc/s from 1.6 MHz up, else kc/s + kilohertz).
#   2. say(): nothing without a voice, nothing when stood down, one call otherwise.
#   3. Every crew, on a multiplayer client (and the profile glue): the radio modules get
#      tunedVoicePath + down + voice; the read-back plays as one queued line of clips;
#      stood down (own-aircraft export off) -> none.
#   4. The clips are in the mod (real Ogg, not LFS pointers) with vol80/60/40/20 copies, in the
#      voices the crews use (algenib in Common\Sounds, Dmitry in Aircraft\Mi-8MT\Sounds).
# Stand-ins only (client_sandbox_test.py's client world), not DCS.
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import env as E
from env import check, done
import lupa.lua51 as L

MOD = os.path.join(E.TOP, "mod", "Mods", "Services", "DCSCrew")
TV_PATH = os.path.join(MOD, "Common", "Radio", "TunedVoice.lua")

print("== 1. TunedVoice pieces")
lua = L.LuaRuntime(unpack_returned_tuples=True)
T = lua.execute("return dofile(...)", TV_PATH)
def pieces(kind, hz, dec=None):
    r = T.pieces(kind, hz, dec)
    if r is None or r[0] is None: return None
    return " ".join(r[0].values())
cases = [
    ("comm", 124.5e6, 3, "radio_tuned_to.ogg d_1.ogg d_2.ogg d_4.ogg decimal.ogg d_5.ogg d_0.ogg"),
    ("comm", 124.525e6, 3, "radio_tuned_to.ogg d_1.ogg d_2.ogg d_4.ogg decimal.ogg d_5.ogg d_2.ogg d_5.ogg"),
    ("comm", 251e6, 2, "radio_tuned_to.ogg d_2.ogg d_5.ogg d_1.ogg decimal.ogg d_0.ogg d_0.ogg"),
    ("comm", 3.5615e6, 4, "radio_tuned_to.ogg d_3.ogg decimal.ogg d_5.ogg d_6.ogg d_1.ogg d_5.ogg"),
    ("comm", 41.3e6, None, "radio_tuned_to.ogg d_4.ogg d_1.ogg decimal.ogg d_3.ogg d_0.ogg"),
    ("adf", 395e3, None, "adf_tuned_to.ogg d_3.ogg d_9.ogg d_5.ogg kilohertz.ogg"),
    ("adf", 395.5e3, None, "adf_tuned_to.ogg d_3.ogg d_9.ogg d_5.ogg decimal.ogg d_5.ogg kilohertz.ogg"),
    ("adf", 1035e3, None, "adf_tuned_to.ogg d_1.ogg d_0.ogg d_3.ogg d_5.ogg kilohertz.ogg"),
    ("r1155", 395e3, 3, "r1155_tuned_to.ogg d_3.ogg d_9.ogg d_5.ogg kilohertz.ogg"),
    ("r1155", 4.6e6, 3, "r1155_tuned_to.ogg d_4.ogg decimal.ogg d_6.ogg d_0.ogg"),
    ("r1155", 1.2e6, 3, "r1155_tuned_to.ogg d_1.ogg d_2.ogg d_0.ogg d_0.ogg kilohertz.ogg"),
    ("t1154", 4.25e6, 3, "radio_tuned_to.ogg d_4.ogg decimal.ogg d_2.ogg d_5.ogg"),
    ("t1154", 375e3, 3, "radio_tuned_to.ogg d_3.ogg d_7.ogg d_5.ogg kilohertz.ogg"),
]
for kind, hz, dec, want in cases:
    got = pieces(kind, hz, dec)
    check(f"{kind} {hz:g} Hz -> {want}", got == want)
    if got != want: print("    got", got)
check("no frequency: nothing", pieces("comm", None) is None and pieces("adf", 0) is None)

print("== 2. say(): voice, stood down")
lua.execute("VOICE = {}; LOGS = {}; DOWN = false\n"
            "CTX = { log = function(s) LOGS[#LOGS + 1] = s end, down = function() return DOWN end,\n"
            "        voice = function(l) VOICE[#VOICE + 1] = table.concat(l, ' ') end }")
G = lua.globals()
check("queued once", T.say(G.CTX, "adf", 395e3) is True and len(G.VOICE) == 1)
lua.execute("DOWN = true")
check("stood down: not queued, logged", T.say(G.CTX, "adf", 395e3) is False and len(G.VOICE) == 1
      and any("stood down" in s for s in G.LOGS.values()))
lua.execute("CTX.down = function() error('boom') end")
check("down() raising: treated as not down", T.say(G.CTX, "comm", 124.5e6, 3) is True and len(G.VOICE) == 2)
check("no voice function: nothing, no error", T.say(lua.eval("{ log = function() end }"), "comm", 124.5e6, 3) is False)

print("== 3. Every crew on a multiplayer client: profile glue, one queued line, none when stood down")
_S = open(os.path.join(HERE, "client_sandbox_test.py"), encoding="utf-8").read()
exec(_S[_S.index("CLIENT = r'''"):_S.index("\nfor key, typ, crew, glob, uid in PROFILES:")])   # CLIENT, PROFILES, errors()

# the radio factories are wrapped so the test sees the ctx each profile gives them
CAPTURE = r'''
CAP = {}
local df = dofile
dofile = function(p, ...)
  local r = df(p, ...)
  local name = type(p) == "string" and p:match("([%w_]+)%.lua$")
  if type(r) == "function" and (name == "HueyRadios" or name == "Mi8Radios" or name == "OH6Radios"
                                or name == "R1155" or name == "T1154") then
    return function(ctx) CAP[name] = ctx; return r(ctx) end
  end
  return r
end
'''
CLIPS = ["radio_tuned_to.ogg", "adf_tuned_to.ogg", "r1155_tuned_to.ogg", "decimal.ogg", "kilohertz.ogg"] + \
        [f"d_{i}.ogg" for i in range(10)]
MODS = {"UH-1H": ["HueyRadios"], "Mi-8MT": ["Mi8Radios"], "OH-6A": ["OH6Radios"], "Mosquito": ["R1155", "T1154"]}
SAY = {"HueyRadios": ("adf", 395e3, "adf_tuned_to.ogg d_3.ogg d_9.ogg d_5.ogg kilohertz.ogg"),
       "Mi8Radios": ("comm", 124.5e6, "radio_tuned_to.ogg d_1.ogg d_2.ogg d_4.ogg decimal.ogg d_5.ogg d_0.ogg"),
       "OH6Radios": ("adf", 305e3, "adf_tuned_to.ogg d_3.ogg d_0.ogg d_5.ogg kilohertz.ogg"),
       "R1155": ("r1155", 395e3, "r1155_tuned_to.ogg d_3.ogg d_9.ogg d_5.ogg kilohertz.ogg"),
       "T1154": ("t1154", 4.25e6, "radio_tuned_to.ogg d_4.ogg decimal.ogg d_2.ogg d_5.ogg")}

def env_for(key, typ, uid):
    root = E.make_root([key], common_sounds=CLIPS)
    e = E.Env(root, run_hook=False)
    e.run(CLIENT)
    e.run(CAPTURE)
    e.run(f'TYPE = "{typ}"; UNIT_ID = "{uid}"; FL.born = true')
    e.run(f'MISSION.mission.coalition.blue.country[1].helicopter.group[1].units[1].type = "{typ}"')
    e.load_hook()
    e.run("HANDLER.onMissionLoadEnd()")
    e.frames(6)
    return e

import re
def played(e):   # on a client the core plays through its client sound path and logs "played <clip> (..."
    return [m.group(1) for l in e.log() for m in [re.match(r"played (\S+\.ogg) \(", l)] if m]

for key, typ, crew_, glob, uid in PROFILES:
    e = env_for(key, typ, uid)
    check(f"{key}: crew running on the client", e.ev("W().up()") is True)
    for m in MODS[key]:
        kind, hz, want = SAY[m]
        ok = e.ev(f"CAP.{m} ~= nil")
        check(f"{key}: {m} loaded through the profile", ok)
        if not ok: continue
        check(f"{key}: {m} ctx has tunedVoicePath (Common\\Radio\\TunedVoice.lua), down, voice",
              str(e.ev(f"CAP.{m}.tunedVoicePath")).endswith("Common\\Radio\\TunedVoice.lua")
              and e.ev(f"type(CAP.{m}.down) == 'function' and type(CAP.{m}.voice) == 'function'"))
        check(f"{key}: {m} not stood down while the crew runs", e.ev(f"CAP.{m}.down()") is False)
        e.run(f"LOG = {{}}; TVM = dofile(CAP.{m}.tunedVoicePath); TVOK = TVM.say(CAP.{m}, '{kind}', {hz})")
        e.frames(12)
        got = " ".join(played(e))
        check(f"{key}: {m} read-back played as one line: {want}", e.ev("TVOK") is True and got == want)
        if got != want: print("    played:", got)
    e.run("FL.allow = false")
    e.frames(4)
    check(f"{key}: own-aircraft export off -> stood down", e.ev("W().up()") is False)
    for m in MODS[key]:
        if not e.ev(f"CAP.{m} ~= nil"): continue
        kind, hz, _ = SAY[m]
        check(f"{key}: {m} down() true when stood down", e.ev(f"CAP.{m}.down()") is True)
        e.run(f"LOG = {{}}; TVOK = TVM.say(CAP.{m}, '{kind}', {hz})")
        e.frames(8)
        check(f"{key}: {m} stood down: no read-back", e.ev("TVOK") is False and played(e) == [])
    check(f"{key}: no errors", not errors(e))
    if errors(e): print("    ", errors(e)[:5])

print("== 4. The clips in the mod")
def real_ogg(p):
    if not os.path.isfile(p): return False
    with open(p, "rb") as f: head = f.read(64)
    return head[:4] == b"OggS"
sets = [("Common/Sounds", ["radio_tuned_to", "adf_tuned_to", "decimal", "kilohertz"] + [f"d_{i}" for i in range(10)]),
        ("Aircraft/Mosquito/Sounds", ["r1155_tuned_to"]),
        ("Aircraft/Mi-8MT/Sounds", ["radio_tuned_to", "adf_tuned_to", "decimal", "kilohertz"] + [f"d_{i}" for i in range(10)])]
for folder, names in sets:
    for n in names:
        paths = [os.path.join(MOD, folder, n + ".ogg")] + [os.path.join(MOD, folder, f"vol{v}", n + ".ogg") for v in (80, 60, 40, 20)]
        check(f"{folder}/{n}.ogg + vol80/60/40/20: real Ogg (not LFS pointers)", all(real_ogg(p) for p in paths))
readme = open(os.path.join(MOD, "Aircraft", "Mi-8MT", "Sounds", "README.txt"), encoding="utf-8").read()
check("Mi-8 Sounds README names the new Dmitry clips", "radio_tuned_to" in readme and "kilohertz" in readme)
done()
