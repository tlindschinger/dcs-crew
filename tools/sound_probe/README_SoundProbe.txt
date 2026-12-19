DCSCrew Sound Probe v0.01 (diagnostic only, not part of DCSCrew)

Question: can the Hooks side of DCS play our voice clips without the mission
environment? A multiplayer-client crew would need that. Method tested:
DCS's GUI sound module, require('sound').playSound(full path).

Install: copy the Scripts folder into Saved Games\DCS (merge). Adds
  Scripts\Hooks\DCSCrew_SoundProbe.lua
  Scripts\DCSCrewSoundProbe\ (4 short clips)
Remove: delete those two. It changes nothing in the game.

What you hear, in mission time after the mission starts (and again after
every slot you take in multiplayer):
  10 s  A : copilot greeting (.ogg)
  16 s  A2: the same greeting (other path form)
  22 s  B : short beep (.wav)
  28 s  C : "sink rate" and "500", 0.3 s apart (overlap, queue or cut-off?)
  36 s  D : the greeting again

Fly it twice: single player, and as a client on someone else's server
(any public server; player export on or off does not matter for this).
Note for each test: heard or not, and whether the volume follows a DCS
volume slider. Then send dcs.log (lines tagged DCSCrewSoundProbe).
