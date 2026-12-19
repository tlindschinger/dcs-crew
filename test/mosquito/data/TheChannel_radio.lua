dofile('Scripts/World/Radio/ModulationTypes.lua')
dofile('Scripts/World/Radio/FrequencyBands.lua')

local gettext = require("i_18n")
local       _ = gettext.translate

--WORLD RADIO

radioTableFormat = 3
radio = {
	{
		radioId = 'airfield1_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Abelville"), "Abelville"}}};
		frequency = {};
		sceneObjects = {'t:25759067'};
	};
	{
		radioId = 'airfield14_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("ĲBigginHill"), "ĲBigginHill"}}};
		frequency = {};
		sceneObjects = {'t:354550833'};
	};
	{
		radioId = 'airfield8_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Detling"), "Detling"}}};
		frequency = {};
		sceneObjects = {'t:145329362'};
	};
	{
		radioId = 'airfield4_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Dunkirk"), "Dunkirk"}}};
		frequency = {};
		sceneObjects = {'t:62588316'};
	};
	{
		radioId = 'airfield10_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("ĲEastchurch"), "ĲEastchurch"}}};
		frequency = {};
		sceneObjects = {'t:149161816'};
	};
	{
		radioId = 'airfield6_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Hawkinge"), "Hawkinge"}}};
		frequency = {};
		sceneObjects = {'t:326342798'};
	};
	{
		radioId = 'airfield13_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Headcorn"), "Headcorn"}}};
		frequency = {};
		sceneObjects = {'t:336628127'};
	};
	{
		radioId = 'airfield12_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("High Halden"), "High Halden"}}};
		frequency = {};
		sceneObjects = {'t:135790930'};
	};
	{
		radioId = 'airfield7_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Lympne"), "Lympne"}}};
		frequency = {};
		sceneObjects = {'t:132847619'};
	};
	{
		radioId = 'airfield5_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Manston"), "Manston"}}};
		frequency = {};
		sceneObjects = {'t:147816567'};
	};
	{
		radioId = 'Merville_Calonne1';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("Merville"), "Merville"}}};
		frequency = {};
		sceneObjects = {'t:114263236'};
	};
	{
		radioId = 'airfield2_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("ĲMervilleCalonne"), "ĲMervilleCalonne"}}};
		frequency = {};
		sceneObjects = {'t:248611968'};
	};
	{
		radioId = 'airfield3_0';
		role = {"ground", "tower", "approach"};
		callsign = {{["common"] = {_("SaintOmer"), "SaintOmer"}}};
		frequency = {};
		sceneObjects = {'t:117671605'};
	};
}
