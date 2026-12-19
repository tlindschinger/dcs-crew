-- Minimal DCS stand-ins
LOG = {}
local function log(s) LOG[#LOG+1]=s end
env = { info=function(s) log("INFO "..s) end, error=function(s) log("ERR "..s) end }
local T = 0
local sched = {}
timer = {
  getTime=function() return T end, getAbsTime=function() return 36000+T end,
  scheduleFunction=function(f,a,t) sched[#sched+1]={f=f,a=a,t=t}; return #sched end,
}
function runUntil(t1)
  while true do
    local bi,bt=nil,math.huge
    for i,s in pairs(sched) do if s.t<bt then bi,bt=i,s.t end end
    if not bi or bt>t1 then T=t1 return end
    T=bt; local s=sched[bi]; sched[bi]=nil
    local ok,nt=pcall(s.f,s.a,T)
    if not ok then log("SCHEDERR "..tostring(nt)) elseif nt then sched[#sched+1]={f=s.f,a=s.a,t=nt} end
  end
end
local runUntil0 = runUntil
function runUntil(t1) runUntil0(t1); if MENU_SYNC then MENU_SYNC() end end
-- menus
-- DCSCrew v1.28: the crew scripts make no F10 menu. Middle Way (16 Dec 2026): they show their
-- crew-window tree to the tests through DCSCREW_MENU_TREE_<crew>() (read-only, the crewMenuItems
-- table: id -> {id, parent (0 = top), name, sub, fn, args}). MENU mirrors it (MENU_SYNC, run by
-- children / find / runUntil). missionCommands still works (old script copies in data/) but
-- counts its calls: MC_CALLS must stay 0.
MENU = {}  -- id -> {name, parent, cmd}
local LEGACY, mid = {}, 1000000
local function add(name,parent,cmd)
  MC_CALLS = MC_CALLS + 1
  mid=mid+1; LEGACY[mid]={name=name,parent=parent,cmd=cmd}; return mid
end
MC_CALLS = 0
missionCommands = {
  addSubMenuForGroup=function(g,n,p) return add(n,p,nil) end,
  addCommandForGroup=function(g,n,p,f) return add(n,p,f) end,
  removeItemForGroup=function(g,id)
    MC_CALLS = MC_CALLS + 1
    local function rm(x) for k,v in pairs(LEGACY) do if v.parent==x then rm(k) end end LEGACY[x]=nil end
    rm(id) end,
}
function MENU_SYNC()
  for k in pairs(MENU) do MENU[k]=nil end
  local trees = {}
  for k, f in pairs(_G) do
    if type(k) == "string" and k:find("^DCSCREW_MENU_TREE_") and type(f) == "function" then trees[#trees + 1] = k end
  end
  table.sort(trees)
  for i, k in ipairs(trees) do        -- two crew scripts in one state: ids 1.., 100001.., ...
    local off = (i - 1) * 100000
    for id, it in pairs(_G[k]()) do
      local fn, a = it.fn, it.args
      MENU[id + off] = { name = it.name, parent = (it.parent ~= 0) and (it.parent + off) or nil,
                         cmd = (not it.sub and fn) and ((a and #a > 0) and function() return fn(unpack(a)) end or fn) or nil }
    end
  end
  for id, v in pairs(LEGACY) do MENU[id] = v end
  return MENU
end
function children(p) MENU_SYNC() local r={} for k,v in pairs(MENU) do if v.parent==p then r[#r+1]={id=k,name=v.name,cmd=v.cmd} end end table.sort(r,function(a,b) return a.id<b.id end) return r end
function find(p,name) for _,c in ipairs(children(p)) do if c.name==name then return c end end end
MSG={} FLAGS={}
trigger = { action = {
  outTextForUnit=function(u,m) MSG[#MSG+1]=m end, outSound=function() end,
  setUserFlag=function(f,v) FLAGS[tostring(f)]=v end, markToAll=function() end, markToGroup=function() end,
  removeMark=function() end, signalFlare=function() end },
  misc={getUserFlag=function(f) return FLAGS[tostring(f)] or 0 end},
  flareColor={Green=0} }
-- player unit
FUEL=0.9
local pos={x=0,y=3000,z=0}
local grp={getName=function() return "Huey" end, getID=function() return 11 end}
PLAYER={
  isExist=function() return true end, getName=function() return "Huey-1" end,
  getGroup=function() return grp end, getID=function() return 101 end,
  getPoint=function() return {x=pos.x,y=pos.y,z=pos.z} end,
  getPosition=function() return {p=pos,x={x=1,y=0,z=0},y={x=0,y=1,z=0},z={x=0,y=0,z=1}} end,
  getVelocity=function() return VEL or {x=120,y=0,z=0} end,   -- VEL: tests can set the speed
  getCoalition=function() return 2 end, getPlayerName=function() return "Toni" end,
  getFuel=function() return FUEL end, getDesc=function() return {fuelMassMax=631} end,
  getAmmo=function() return {} end, getLife=function() return 95 end, getLife0=function() return 100 end,
  inAir=function() return true end,
  getTypeName=function() return PLAYER_TYPE or "Mi-8MT" end,   -- v1.02: the Copilot acts only in a Mi-8MT
}
Unit={getByName=function(n) if n=="Huey-1" then return PLAYER end end}
mist={DBs={humansByName={["Huey-1"]={}}}, getGroupRoute=function() return {{x=0,y=0,alt=3000,name="Start"},{x=50000,y=0,alt=3000,name="Target"}} end}
HANDLERS={}
world={addEventHandler=function(h) HANDLERS[#HANDLERS+1]=h end,
  event={S_EVENT_PLAYER_ENTER_UNIT=20,S_EVENT_PLAYER_LEAVE_UNIT=21,S_EVENT_MARK_ADDED=25,S_EVENT_MARK_CHANGE=26,S_EVENT_MARK_REMOVED=27}}
function fire(e) for _,h in ipairs(HANDLERS) do h:onEvent(e) end end
atmosphere={getWind=function() return {x=0,y=0,z=10} end, getTemperatureAndPressure=function() return 288,101325 end}
land={getHeight=function() return 100 end}
coalition={getAirbases=function() return {} end}
Airbase={Category={AIRDROME=0,HELIPAD=1,SHIP=2}}
