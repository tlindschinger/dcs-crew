dofile('Scripts/World/Radio/ModulationTypes.lua')
dofile('Scripts/World/Radio/FrequencyBands.lua')

local gettext = require("i_18n")
local       _ = gettext.translate

--WORLD RADIO

radioTableFormat = 3
radio = {
	{
		-- Airracing Frankfurt
		radioId = 'airfield204_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("AirracingFrankfurt"), "AirracingFrankfurt"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4000000.000000}, [UHF] = {MODULATIONTYPE_AM, 252650000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118400000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41050000.000000}};
		sceneObjects = {'t:253247987'};
	};
	{
		-- Airracing Koblenz
		radioId = 'airfield123_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("AirracingKoblenz"), "AirracingKoblenz"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4275000.000000}, [UHF] = {MODULATIONTYPE_AM, 251050000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118250000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39450000.000000}};
		sceneObjects = {'t:273940789'};
	};
	{
		-- Airracing Lubeck
		radioId = 'airfield201_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("AirracingLubeck"), "AirracingLubeck"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4475000.000000}, [UHF] = {MODULATIONTYPE_AM, 252600000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118350000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41000000.000000}};
		sceneObjects = {'t:589447361'};
	};
	{
		-- Adelsheim
		radioId = 'airfield52_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Adelsheim"), "Adelsheim"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 5000000.000000}, [UHF] = {MODULATIONTYPE_AM, 256150000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42000000.000000}};
		sceneObjects = {'t:213860385'};
	};
	{
		-- Bornholm
		radioId = 'airfield33_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Ronne"), "Ronne"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3775000.000000}, [UHF] = {MODULATIONTYPE_AM, 257800000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118350000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42150000.000000}};
		sceneObjects = {'t:72935671'};
	};
	{
		-- Brand
		radioId = 'airfield34_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("ZWEROBOJ"), "ZWEROBOJ"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3800000.000000}, [UHF] = {MODULATIONTYPE_AM, 255100000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 122300000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42200000.000000}};
		sceneObjects = {'t:46319750'};
	};
	{
		-- Brandis
		radioId = 'airfield35_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("ZAPAIKA"), "ZAPAIKA"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3900000.000000}, [UHF] = {MODULATIONTYPE_AM, 255150000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118150000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42250000.000000}};
		sceneObjects = {'t:111715687'};
	};
	{
		-- Chojna
		radioId = 'airfield36_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("ANTRAKT"), "ANTRAKT"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 5000000.000000}, [UHF] = {MODULATIONTYPE_AM, 225000000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 38400000.000000}};
		sceneObjects = {'t:57788840'};
	};
	{
		-- Cologne
		radioId = 'airfield37_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Cologne"), "Cologne"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3925000.000000}, [UHF] = {MODULATIONTYPE_AM, 255200000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119700000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42300000.000000}};
		sceneObjects = {'t:39618431'};
	};
	{
		-- Dusseldorf
		radioId = 'airfield38_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Dusseldorf"), "Dusseldorf"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4100000.000000}, [UHF] = {MODULATIONTYPE_AM, 255250000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118300000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42400000.000000}};
		sceneObjects = {'t:1035713'};
	};
	{
		-- Falkenberg
		radioId = 'airfield39_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("BAIKAL"), "BAIKAL"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4100000.000000}, [UHF] = {MODULATIONTYPE_AM, 255300000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118400000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42350000.000000}};
		sceneObjects = {'t:41093156'};
	};
	{
		-- Heidelberg
		radioId = 'airfield40_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Heidelberg"), "Heidelberg"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3850000.000000}, [UHF] = {MODULATIONTYPE_AM, 257800000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 142200000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42000000.000000}};
		sceneObjects = {'t:79447021'};
	};
	{
		-- Kastrup
		radioId = 'airfield41_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Kastrup"), "Kastrup"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4150000.000000}, [UHF] = {MODULATIONTYPE_AM, 255400000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39650000.000000}};
		sceneObjects = {'t:75041014'};
	};
	{
		-- Kiel
		radioId = 'airfield42_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Kiel"), "Kiel"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4625000.000000}, [UHF] = {MODULATIONTYPE_AM, 255450000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119900000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41850000.000000}};
		sceneObjects = {'t:196741061'};
	};
	{
		-- Landstuhl
		radioId = 'airfield43_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Landstuhl"), "Landstuhl"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3750000.000000}, [UHF] = {MODULATIONTYPE_AM, 266650000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 138600000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 38450000.000000}};
		sceneObjects = {'t:81176668'};
	};
	{
		-- Mainz Finthen
		radioId = 'airfield44_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Mainz Finthen"), "Mainz Finthen"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4100000.000000}, [UHF] = {MODULATIONTYPE_AM, 230000000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 124000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 38800000.000000}};
		sceneObjects = {'t:31075053'};
	};
	{
		-- Malmo
		radioId = 'airfield45_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Sturup"), "Sturup"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 5000000.000000}, [UHF] = {MODULATIONTYPE_AM, 255600000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118800000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39900000.000000}};
		sceneObjects = {'t:26583503'};
	};
	{
		-- Neuhardenberg
		radioId = 'airfield46_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("BERGBAU"), "BERGBAU"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 5000000.000000}, [UHF] = {MODULATIONTYPE_AM, 255650000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 120500000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41850000.000000}};
		sceneObjects = {'t:54273364'};
	};
	{
		-- Nordholz
		radioId = 'airfield47_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Nordholz"), "Nordholz"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4750000.000000}, [UHF] = {MODULATIONTYPE_AM, 315700000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 142900000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40850000.000000}};
		sceneObjects = {'t:69356014'};
	};
	{
		-- Norvenich
		radioId = 'airfield48_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Norvenich"), "Norvenich"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 5000000.000000}, [UHF] = {MODULATIONTYPE_AM, 365000000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 123000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41200000.000000}};
		sceneObjects = {'t:39505046'};
	};
	{
		-- Obermehler Schlotheim
		radioId = 'airfield51_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("PESTRIJ"), "PESTRIJ"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4775000.000000}, [UHF] = {MODULATIONTYPE_AM, 252050000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 122900000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40450000.000000}};
		sceneObjects = {'t:39889171'};
	};
	{
		-- Oranienburg
		radioId = 'airfield49_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("ZADAR"), "ZADAR"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4650000.000000}, [UHF] = {MODULATIONTYPE_AM, 365500000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 124000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41200000.000000}};
		sceneObjects = {'t:56354853'};
	};
	{
		-- Perwenitz
		radioId = 'airfield125_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Perwenitz"), "Perwenitz"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 5000000.000000}, [UHF] = {MODULATIONTYPE_AM, 255850000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42000000.000000}};
		sceneObjects = {'t:467066901'};
	};
	{
		-- Revinge
		radioId = 'airfield79_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Revinge"), "Revinge"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4775000.000000}, [UHF] = {MODULATIONTYPE_AM, 315700000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 142900000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40250000.000000}};
		sceneObjects = {'t:653705221'};
	};
	{
		-- Sittensen
		radioId = 'airfield131_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Sittensen"), "Sittensen"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 5000000.000000}, [UHF] = {MODULATIONTYPE_AM, 255900000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42000000.000000}};
		sceneObjects = {'t:560144507'};
	};
	{
		-- Sprendlingen
		radioId = 'airfield135_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Sprendlingen"), "Sprendlingen"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 5000000.000000}, [UHF] = {MODULATIONTYPE_AM, 255950000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42000000.000000}};
		sceneObjects = {'t:245448733'};
	};
	{
		-- Szczecin-Goleniow
		radioId = 'airfield50_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Coral"), "Coral"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4700000.000000}, [UHF] = {MODULATIONTYPE_AM, 256100000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 121250000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42000000.000000}};
		sceneObjects = {'t:63727462'};
	};
	{
		-- Tagra
		radioId = 'airfield87_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Tagra"), "Tagra"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 5000000.000000}, [UHF] = {MODULATIONTYPE_AM, 255900000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42000000.000000}};
		sceneObjects = {'t:650879016'};
	};
	{
		-- Thurland
		radioId = 'airfield136_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Thurland"), "Thurland"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 5000000.000000}, [UHF] = {MODULATIONTYPE_AM, 256000000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42000000.000000}};
		sceneObjects = {'t:367624232'};
	};
	{
		-- Zollschen
		radioId = 'airfield137_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Zollschen"), "Zollschen"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 5000000.000000}, [UHF] = {MODULATIONTYPE_AM, 256050000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42000000.000000}};
		sceneObjects = {'t:322461819'};
	};
	{
		-- Bad Durkheim
		radioId = 'airfield242_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("BadDurkheim"), "BadDurkheim"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3975000.000000}, [UHF] = {MODULATIONTYPE_AM, 253050000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 134500000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41450000.000000}};
		sceneObjects = {'t:81274117'};
	};
	{
		-- Bienenfarm
		radioId = 'airfield110_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Bienenfarm"), "Bienenfarm"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4025000.000000}, [UHF] = {MODULATIONTYPE_AM, 250550000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 134700000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 38950000.000000}};
		sceneObjects = {'t:151184049'};
	};
	{
		-- Dedelow
		radioId = 'airfield103_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Dedelow"), "Dedelow"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3850000.000000}, [UHF] = {MODULATIONTYPE_AM, 250200000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 38600000.000000}};
		sceneObjects = {'t:169141271'};
	};
	{
		-- Gardelegen
		radioId = 'airfield112_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Gardelegen"), "Gardelegen"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4075000.000000}, [UHF] = {MODULATIONTYPE_AM, 250650000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39050000.000000}};
		sceneObjects = {'t:149948593'};
	};
	{
		-- Gelnhausen
		radioId = 'airfield243_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Gelnhausen"), "Gelnhausen"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3950000.000000}, [UHF] = {MODULATIONTYPE_AM, 253100000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41500000.000000}};
		sceneObjects = {'t:91587424'};
	};
	{
		-- Glindbruchkippe
		radioId = 'airfield113_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Glindbruchkippe"), "Glindbruchkippe"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4100000.000000}, [UHF] = {MODULATIONTYPE_AM, 250700000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39100000.000000}};
		sceneObjects = {'t:146367716'};
	};
	{
		-- Grosse Wiese
		radioId = 'airfield141_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("GrosseWiese"), "GrosseWiese"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4375000.000000}, [UHF] = {MODULATIONTYPE_AM, 251250000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 134600000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39650000.000000}};
		sceneObjects = {'t:139608895'};
	};
	{
		-- Hasselfelde
		radioId = 'airfield140_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Hasselfelde"), "Hasselfelde"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4350000.000000}, [UHF] = {MODULATIONTYPE_AM, 251200000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39600000.000000}};
		sceneObjects = {'t:127008940'};
	};
	{
		-- Herrenteich
		radioId = 'airfield244_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Herrenteich"), "Herrenteich"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4300000.000000}, [UHF] = {MODULATIONTYPE_AM, 253150000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 127400000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41550000.000000}};
		sceneObjects = {'t:217202808'};
	};
	{
		-- Hockenheim
		radioId = 'airfield245_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Hockenheim"), "Hockenheim"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4050000.000000}, [UHF] = {MODULATIONTYPE_AM, 253200000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 134600000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41600000.000000}};
		sceneObjects = {'t:79045479'};
	};
	{
		-- Kammermark
		radioId = 'airfield104_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Kammermark"), "Kammermark"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3875000.000000}, [UHF] = {MODULATIONTYPE_AM, 250250000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 38650000.000000}};
		sceneObjects = {'t:167879413'};
	};
	{
		-- Langenselbold
		radioId = 'airfield246_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Langenselbold"), "Langenselbold"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3875000.000000}, [UHF] = {MODULATIONTYPE_AM, 253250000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 126100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41650000.000000}};
		sceneObjects = {'t:256950765'};
	};
	{
		-- Luneburg
		radioId = 'airfield89_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Luneburg"), "Luneburg"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4350000.000000}, [UHF] = {MODULATIONTYPE_AM, 254550000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 136500000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41450000.000000}};
		sceneObjects = {'t:172983419'};
	};
	{
		-- Northeim
		radioId = 'airfield90_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Northeim"), "Northeim"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4150000.000000}, [UHF] = {MODULATIONTYPE_AM, 254650000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 134600000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41250000.000000}};
		sceneObjects = {'t:163570398'};
	};
	{
		-- Ober-Morlen
		radioId = 'airfield248_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Ober-Morlen"), "Ober-Morlen"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4400000.000000}, [UHF] = {MODULATIONTYPE_AM, 253350000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 134600000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41750000.000000}};
		sceneObjects = {'t:95224064'};
	};
	{
		-- Pinnow
		radioId = 'airfield111_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Pinnow"), "Pinnow"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4050000.000000}, [UHF] = {MODULATIONTYPE_AM, 250600000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39000000.000000}};
		sceneObjects = {'t:180355829'};
	};
	{
		-- Pottschutthohe
		radioId = 'airfield249_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Pottschutthohe"), "Pottschutthohe"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4025000.000000}, [UHF] = {MODULATIONTYPE_AM, 253400000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 134600000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41800000.000000}};
		sceneObjects = {'t:79291142'};
	};
	{
		-- Rinteln
		radioId = 'airfield117_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Rinteln"), "Rinteln"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4200000.000000}, [UHF] = {MODULATIONTYPE_AM, 250900000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 134800000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39300000.000000}};
		sceneObjects = {'t:144983727'};
	};
	{
		-- Uelzen
		radioId = 'airfield102_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Uelzen"), "Uelzen"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3825000.000000}, [UHF] = {MODULATIONTYPE_AM, 250150000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 38550000.000000}};
		sceneObjects = {'t:165568933'};
	};
	{
		-- Uetersen
		radioId = 'airfield86_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Uetersen"), "Uetersen"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4500000.000000}, [UHF] = {MODULATIONTYPE_AM, 254500000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41550000.000000}};
		sceneObjects = {'t:185304070'};
	};
	{
		-- Ummern
		radioId = 'airfield114_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Ummern"), "Ummern"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4125000.000000}, [UHF] = {MODULATIONTYPE_AM, 250750000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 134200000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39150000.000000}};
		sceneObjects = {'t:155067027'};
	};
	{
		-- Verden-Scharnhorst
		radioId = 'airfield116_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Verden-Scharnhorst"), "Verden-Scharnhorst"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4175000.000000}, [UHF] = {MODULATIONTYPE_AM, 250850000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 127700000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39250000.000000}};
		sceneObjects = {'t:528195814'};
	};
	{
		-- Walldorf
		radioId = 'airfield247_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Walldorf"), "Walldorf"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4925000.000000}, [UHF] = {MODULATIONTYPE_AM, 253300000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 134600000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41700000.000000}};
		sceneObjects = {'t:78693463'};
	};
	{
		-- Waren Vielist
		radioId = 'airfield109_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Waren_Vielist"), "Waren_Vielist"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3975000.000000}, [UHF] = {MODULATIONTYPE_AM, 250450000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 134800000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 38850000.000000}};
		sceneObjects = {'t:177464138'};
	};
	{
		-- Weser Wumme
		radioId = 'airfield106_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("WeserWumme"), "WeserWumme"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3900000.000000}, [UHF] = {MODULATIONTYPE_AM, 250300000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 38700000.000000}};
		sceneObjects = {'t:170648451'};
	};
	{
		-- Wismar
		radioId = 'airfield108_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Wismar"), "Wismar"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3950000.000000}, [UHF] = {MODULATIONTYPE_AM, 250400000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 134300000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 38800000.000000}};
		sceneObjects = {'t:188425918'};
	};
	{
		-- Worms
		radioId = 'airfield250_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Worms"), "Worms"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4950000.000000}, [UHF] = {MODULATIONTYPE_AM, 253500000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 127100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41900000.000000}};
		sceneObjects = {'t:228958268'};
	};
	{
		-- Allstedt
		radioId = 'airfield157_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("WADAJOM"), "WADAJOM"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4500000.000000}, [UHF] = {MODULATIONTYPE_AM, 251500000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 132500000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39900000.000000}};
		sceneObjects = {'t:40896191'};
	};
	{
		-- Altes Lager
		radioId = 'airfield2_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("LEXIJA"), "LEXIJA"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4750000.000000}, [UHF] = {MODULATIONTYPE_AM, 253800000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 122500000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42200000.000000}};
		sceneObjects = {'t:46925916'};
	};
	{
		-- Barth
		radioId = 'airfield3_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Barth"), "Barth"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4625000.000000}, [UHF] = {MODULATIONTYPE_AM, 254000000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 124100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41800000.000000}};
		sceneObjects = {'t:70855394'};
	};
	{
		-- Bindersleben
		radioId = 'airfield164_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("PROIMA"), "PROIMA"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4700000.000000}, [UHF] = {MODULATIONTYPE_AM, 251900000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 122100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40300000.000000}};
		sceneObjects = {'t:105235285'};
	};
	{
		-- Bitburg
		radioId = 'airfield200_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Bitburg"), "Bitburg"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4325000.000000}, [UHF] = {MODULATIONTYPE_AM, 252550000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118700000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40950000.000000}};
		sceneObjects = {'t:15646839'};
	};
	{
		-- Braunschweig
		radioId = 'airfield107_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Braunschweig"), "Braunschweig"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3925000.000000}, [UHF] = {MODULATIONTYPE_AM, 250350000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 120050000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 38750000.000000}};
		sceneObjects = {'t:52250966'};
	};
	{
		-- Bremen
		radioId = 'airfield5_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Bremen"), "Bremen"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4225000.000000}, [UHF] = {MODULATIONTYPE_AM, 254100000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118450000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41700000.000000}};
		sceneObjects = {'t:62400792'};
	};
	{
		-- Briest
		radioId = 'airfield6_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("UNRECHT"), "UNRECHT"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4175000.000000}, [UHF] = {MODULATIONTYPE_AM, 254150000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 135550000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40200000.000000}};
		sceneObjects = {'t:52415626'};
	};
	{
		-- Buchel
		radioId = 'airfield235_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("BUCHEL"), "BUCHEL"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4575000.000000}, [UHF] = {MODULATIONTYPE_AM, 252900000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 122100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41300000.000000}};
		sceneObjects = {'t:33063832'};
	};
	{
		-- Buckeburg
		radioId = 'airfield7_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Buckeburg"), "Buckeburg"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4900000.000000}, [UHF] = {MODULATIONTYPE_AM, 254200000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118050000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39550000.000000}};
		sceneObjects = {'t:54592684'};
	};
	{
		-- Celle
		radioId = 'airfield8_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Celle"), "Celle"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4075000.000000}, [UHF] = {MODULATIONTYPE_AM, 254600000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 122100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41900000.000000}};
		sceneObjects = {'t:57436853'};
	};
	{
		-- Cochstedt
		radioId = 'airfield9_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("SADOVIJ"), "SADOVIJ"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4125000.000000}, [UHF] = {MODULATIONTYPE_AM, 254700000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 126000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 38450000.000000}};
		sceneObjects = {'t:46130571'};
	};
	{
		-- Damgarten
		radioId = 'airfield10_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("MELODRAMA"), "MELODRAMA"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4000000.000000}, [UHF] = {MODULATIONTYPE_AM, 250500000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 127100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 38900000.000000}};
		sceneObjects = {'t:70838784'};
	};
	{
		-- Dessau
		radioId = 'airfield83_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Wurzen"), "Wurzen"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3825000.000000}, [UHF] = {MODULATIONTYPE_AM, 254400000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 127500000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41300000.000000}};
		sceneObjects = {'t:45369636'};
	};
	{
		-- Fassberg
		radioId = 'airfield11_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Fassberg"), "Fassberg"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4250000.000000}, [UHF] = {MODULATIONTYPE_AM, 251000000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 122100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39400000.000000}};
		sceneObjects = {'t:59937076'};
	};
	{
		-- Finow
		radioId = 'airfield12_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("NARSAN"), "NARSAN"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4300000.000000}, [UHF] = {MODULATIONTYPE_AM, 251100000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 125800000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39500000.000000}};
		sceneObjects = {'t:154471059'};
	};
	{
		-- Frankfurt
		radioId = 'airfield163_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("FRANKFURT"), "FRANKFURT"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4675000.000000}, [UHF] = {MODULATIONTYPE_AM, 251850000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 127300000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40250000.000000}};
		sceneObjects = {'t:4974995'};
	};
	{
		-- Fritzlar
		radioId = 'airfield154_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Fritzlar"), "Fritzlar"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4425000.000000}, [UHF] = {MODULATIONTYPE_AM, 251350000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 126500000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39750000.000000}};
		sceneObjects = {'t:39793741'};
	};
	{
		-- Fulda
		radioId = 'airfield166_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Fulda"), "Fulda"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4750000.000000}, [UHF] = {MODULATIONTYPE_AM, 252000000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 126000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40400000.000000}};
		sceneObjects = {'t:34194654'};
	};
	{
		-- Garz
		radioId = 'airfield13_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("GESETZ"), "GESETZ"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4325000.000000}, [UHF] = {MODULATIONTYPE_AM, 251150000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 132800000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39550000.000000}};
		sceneObjects = {'t:66784009'};
	};
	{
		-- Gatow
		radioId = 'airfield14_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Gatow"), "Gatow"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4400000.000000}, [UHF] = {MODULATIONTYPE_AM, 251300000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 122100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39700000.000000}};
		sceneObjects = {'t:52490890'};
	};
	{
		-- Giebelstadt
		radioId = 'airfield159_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Giebelstadt"), "Giebelstadt"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4550000.000000}, [UHF] = {MODULATIONTYPE_AM, 251600000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 135900000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40000000.000000}};
		sceneObjects = {'t:28715483'};
	};
	{
		-- Gross Mohrdorf
		radioId = 'airfield80_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("GREIF"), "GREIF"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4700000.000000}, [UHF] = {MODULATIONTYPE_AM, 254250000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 127000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40350000.000000}};
		sceneObjects = {'t:623689877'};
	};
	{
		-- Gutersloh
		radioId = 'airfield16_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Gutersloh"), "Gutersloh"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4850000.000000}, [UHF] = {MODULATIONTYPE_AM, 252200000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 122100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40600000.000000}};
		sceneObjects = {'t:49422544'};
	};
	{
		-- Hahn
		radioId = 'airfield155_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Hahn"), "Hahn"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4450000.000000}, [UHF] = {MODULATIONTYPE_AM, 251400000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119500000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39800000.000000}};
		sceneObjects = {'t:15671427'};
	};
	{
		-- Haina
		radioId = 'airfield161_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Haina"), "Haina"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4625000.000000}, [UHF] = {MODULATIONTYPE_AM, 251750000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119750000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40150000.000000}};
		sceneObjects = {'t:107184687'};
	};
	{
		-- Hamburg
		radioId = 'airfield17_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Hamburg"), "Hamburg"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4925000.000000}, [UHF] = {MODULATIONTYPE_AM, 252350000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 126850000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40750000.000000}};
		sceneObjects = {'t:67322291'};
	};
	{
		-- Hamburg Finkenwerder
		radioId = 'airfield18_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("HamburgFinkenwerder"), "HamburgFinkenwerder"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4950000.000000}, [UHF] = {MODULATIONTYPE_AM, 252400000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 123200000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40800000.000000}};
		sceneObjects = {'t:66077026'};
	};
	{
		-- Hannover
		radioId = 'airfield19_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Hannover"), "Hannover"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4525000.000000}, [UHF] = {MODULATIONTYPE_AM, 252450000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 120200000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40850000.000000}};
		sceneObjects = {'t:56009265'};
	};
	{
		-- Hildesheim
		radioId = 'airfield115_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("HildesHeim"), "HildesHeim"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4150000.000000}, [UHF] = {MODULATIONTYPE_AM, 250800000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118300000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39200000.000000}};
		sceneObjects = {'t:50681558'};
	};
	{
		-- Holzdorf
		radioId = 'airfield118_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("HALIFAX"), "HALIFAX"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4225000.000000}, [UHF] = {MODULATIONTYPE_AM, 250950000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118200000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39350000.000000}};
		sceneObjects = {'t:123832035'};
	};
	{
		-- Kothen
		radioId = 'airfield82_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("SEMELNI"), "SEMELNI"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4250000.000000}, [UHF] = {MODULATIONTYPE_AM, 254350000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 125900000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39800000.000000}};
		sceneObjects = {'t:124856420'};
	};
	{
		-- Laage
		radioId = 'airfield20_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("LEKTORSTART"), "LEKTORSTART"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4650000.000000}, [UHF] = {MODULATIONTYPE_AM, 252700000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 129500000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41100000.000000}};
		sceneObjects = {'t:68415223'};
	};
	{
		-- Larz
		radioId = 'airfield21_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("GUSAR"), "GUSAR"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4450000.000000}, [UHF] = {MODULATIONTYPE_AM, 252750000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 129900000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41150000.000000}};
		sceneObjects = {'t:61399886'};
	};
	{
		-- Leipzig Halle
		radioId = 'airfield171_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("LATEX"), "LATEX"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4900000.000000}, [UHF] = {MODULATIONTYPE_AM, 252300000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 129000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40700000.000000}};
		sceneObjects = {'t:17711429'};
	};
	{
		-- Leipzig Mockau
		radioId = 'airfield236_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("MOCKAU"), "MOCKAU"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4800000.000000}, [UHF] = {MODULATIONTYPE_AM, 252950000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119750000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41350000.000000}};
		sceneObjects = {'t:40083579'};
	};
	{
		-- Lubeck
		radioId = 'airfield81_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Lubeck"), "Lubeck"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4825000.000000}, [UHF] = {MODULATIONTYPE_AM, 254300000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 128700000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41600000.000000}};
		sceneObjects = {'t:68308594'};
	};
	{
		-- Mahlwinkel
		radioId = 'airfield22_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("OSENNIY"), "OSENNIY"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3775000.000000}, [UHF] = {MODULATIONTYPE_AM, 252800000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 126100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41200000.000000}};
		sceneObjects = {'t:144222545'};
	};
	{
		-- Mendig
		radioId = 'airfield168_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Mendig"), "Mendig"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4800000.000000}, [UHF] = {MODULATIONTYPE_AM, 252100000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 122100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40500000.000000}};
		sceneObjects = {'t:34555605'};
	};
	{
		-- Merseburg
		radioId = 'airfield169_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("MUSKAT"), "MUSKAT"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4825000.000000}, [UHF] = {MODULATIONTYPE_AM, 252150000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 127200000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40550000.000000}};
		sceneObjects = {'t:39996403'};
	};
	{
		-- Neubrandenburg
		radioId = 'airfield23_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("DEFEKT"), "DEFEKT"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4275000.000000}, [UHF] = {MODULATIONTYPE_AM, 253000000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 124500000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41400000.000000}};
		sceneObjects = {'t:64442121'};
	};
	{
		-- Neuruppin
		radioId = 'airfield24_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("GIDROSTAT"), "GIDROSTAT"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4875000.000000}, [UHF] = {MODULATIONTYPE_AM, 253450000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 123500000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41850000.000000}};
		sceneObjects = {'t:58279861'};
	};
	{
		-- Parchim
		radioId = 'airfield84_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("KLEJONKA"), "KLEJONKA"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4775000.000000}, [UHF] = {MODULATIONTYPE_AM, 254450000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 129000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39850000.000000}};
		sceneObjects = {'t:63490860'};
	};
	{
		-- Peenemunde
		radioId = 'airfield25_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Narcoze"), "Narcoze"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4675000.000000}, [UHF] = {MODULATIONTYPE_AM, 253550000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 124000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41950000.000000}};
		sceneObjects = {'t:69765274'};
	};
	{
		-- Pferdsfeld
		radioId = 'airfield232_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Pferdsfeld"), "Pferdsfeld"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3850000.000000}, [UHF] = {MODULATIONTYPE_AM, 252850000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 132650000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 41250000.000000}};
		sceneObjects = {'t:30639962'};
	};
	{
		-- Ramstein
		radioId = 'airfield165_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("RAMSTEIN"), "RAMSTEIN"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4725000.000000}, [UHF] = {MODULATIONTYPE_AM, 251950000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 133200000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40350000.000000}};
		sceneObjects = {'t:14804958'};
	};
	{
		-- Schonefeld
		radioId = 'airfield26_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Schonefeld"), "Schonefeld"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4550000.000000}, [UHF] = {MODULATIONTYPE_AM, 253600000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 121300000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42000000.000000}};
		sceneObjects = {'t:50079538'};
	};
	{
		-- Schweinfurt
		radioId = 'airfield160_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Schweinfurt"), "Schweinfurt"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4600000.000000}, [UHF] = {MODULATIONTYPE_AM, 251700000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119950000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40100000.000000}};
		sceneObjects = {'t:87099507'};
	};
	{
		-- Sembach
		radioId = 'airfield156_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("SEMBACH"), "SEMBACH"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4475000.000000}, [UHF] = {MODULATIONTYPE_AM, 251450000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 121500000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39850000.000000}};
		sceneObjects = {'t:14843973'};
	};
	{
		-- Spangdahlem
		radioId = 'airfield162_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Spangdahlem"), "Spangdahlem"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4650000.000000}, [UHF] = {MODULATIONTYPE_AM, 251800000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 122200000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40200000.000000}};
		sceneObjects = {'t:15646840'};
	};
	{
		-- Sperenberg
		radioId = 'airfield101_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("SOUVENIR"), "SOUVENIR"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3800000.000000}, [UHF] = {MODULATIONTYPE_AM, 250100000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 123100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 38500000.000000}};
		sceneObjects = {'t:47705208'};
	};
	{
		-- Stendal
		radioId = 'airfield27_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("KUKAN"), "KUKAN"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4600000.000000}, [UHF] = {MODULATIONTYPE_AM, 253650000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 122000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42050000.000000}};
		sceneObjects = {'t:56247884'};
	};
	{
		-- Tegel
		radioId = 'airfield28_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Tegel"), "Tegel"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3750000.000000}, [UHF] = {MODULATIONTYPE_AM, 253700000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 124500000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42100000.000000}};
		sceneObjects = {'t:21726629'};
	};
	{
		-- Tempelhof
		radioId = 'airfield29_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Tempelhof"), "Tempelhof"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4850000.000000}, [UHF] = {MODULATIONTYPE_AM, 253750000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119500000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42150000.000000}};
		sceneObjects = {'t:10079310'};
	};
	{
		-- Templin
		radioId = 'airfield15_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("LEOPARD"), "LEOPARD"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4575000.000000}, [UHF] = {MODULATIONTYPE_AM, 251650000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 128000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40050000.000000}};
		sceneObjects = {'t:58967881'};
	};
	{
		-- Tutow
		radioId = 'airfield30_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("BAATH"), "BAATH"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4425000.000000}, [UHF] = {MODULATIONTYPE_AM, 253850000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 125500000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42250000.000000}};
		sceneObjects = {'t:67816226'};
	};
	{
		-- Werneuchen
		radioId = 'airfield31_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Werneuchen"), "Werneuchen"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4200000.000000}, [UHF] = {MODULATIONTYPE_AM, 253900000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 122600000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 42300000.000000}};
		sceneObjects = {'t:54243895'};
	};
	{
		-- Wiesbaden
		radioId = 'airfield170_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Wiesbaden"), "Wiesbaden"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4875000.000000}, [UHF] = {MODULATIONTYPE_AM, 252250000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40650000.000000}};
		sceneObjects = {'t:31598470'};
	};
	{
		-- Wittstock
		radioId = 'airfield1_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("GAZOVIJ"), "GAZOVIJ"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4725000.000000}, [UHF] = {MODULATIONTYPE_AM, 252500000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 118500000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40900000.000000}};
		sceneObjects = {'t:166898429'};
	};
	{
		-- Wunstorf
		radioId = 'airfield32_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Wunstorf"), "Wunstorf"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3800000.000000}, [UHF] = {MODULATIONTYPE_AM, 253950000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 121100000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39950000.000000}};
		sceneObjects = {'t:56691766'};
	};
	{
		-- Zerbst
		radioId = 'airfield4_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Zerbst"), "Zerbst"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 3900000.000000}, [UHF] = {MODULATIONTYPE_AM, 254050000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 119800000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 40950000.000000}};
		sceneObjects = {'t:132645504'};
	};
	{
		-- Zweibrucken
		radioId = 'airfield158_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Zweibrucken"), "Zweibrucken"}}};
		frequency = {[HF] = {MODULATIONTYPE_AM, 4525000.000000}, [UHF] = {MODULATIONTYPE_AM, 251550000.000000}, [VHF_HI] = {MODULATIONTYPE_AM, 123000000.000000}, [VHF_LOW] = {MODULATIONTYPE_AM, 39950000.000000}};
		sceneObjects = {'t:27780214'};
	};
}
