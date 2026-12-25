-- DCSCrew v1.23: the mod entry for Saved Games\DCS\Mods\Services\DCSCrew\ (DCS-ROLEX pattern).
-- It gives DCSCrew its page under DCS Options > Special (Options\optionsDb.lua, options.dlg,
-- optionsData.lua). The crew itself runs from the hook Scripts\Hooks\DCSCrew_hook.lua (a small loader that runs Common\DCSCrew_loader.lua here).
-- version = the hook's VERSION (test/common/special_page_test.py checks that they match).
-- ASSUMED (not tested in DCS): DCS reads Mods\Services\*\entry.lua of Saved Games at start-up and
-- lists the Options page of a plugin declared with Options = { { ..., dir = "Options" } }.
declare_plugin("DCSCrew", {
	installed = true,
	dirName = current_mod_path,
	developerName = _("DCSCrew"),
	displayName = _("DCSCrew"),
	version = "1.49",
	state = "installed",
	info = _("DCSCrew: AI crews for the Mosquito, UH-1H, Mi-8MTV2, OH-6A and SA342 Gazelle, strip maps for any aircraft."),
	load_immediate = true,
	Skins = {   -- v1.45: the DCSCrew icon (Theme\icon*.png: main menu and Special page), as DCS-SRS / DCS-ROLEX do
		{ name = "DCSCrew", dir = "Theme" },
	},
	Options = {
		{ name = "DCSCrew", nameId = "DCSCrew", dir = "Options", allow_in_simulation = true; },
	},
})

plugin_done()
