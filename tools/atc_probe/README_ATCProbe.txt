DCSCrew ATC probe v0.01 (diagnostic only, untested in DCS)

Install: copy Scripts\Hooks\DCSCrew_ATCProbe.lua to E:\Saved Games\DCS\Scripts\Hooks\
(next to DCSCrew_hook.lua). DCSCrew v1.20 stays installed and unchanged.
It only writes lines tagged DCSCrewProbe to dcs.log. Delete the file to remove it.

Test flight (single player, English game language):
1. Any aircraft, air start or after take-off, 20-40 nm from an airfield with ATC.
2. Comms menu: F1 ATC > the airfield > Inbound. Wait for ATC's heading/QFE reply.
3. Also try it once with a different airfield, and if possible once at a carrier (Supercarrier) and in an FC3 aircraft.
4. Optional: land, so the landing event is logged too.
5. Exit the mission and send Saved Games\DCS\Logs\dcs.log.
