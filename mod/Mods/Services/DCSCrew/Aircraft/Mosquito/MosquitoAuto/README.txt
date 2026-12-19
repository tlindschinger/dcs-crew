MosquitoAuto, loaded by the MosquitoCrew hook (v0.6+):
  MosquitoAuto.lua        - watches flag 7701 and runs the bomb-panel setup
  mosquito_bomb_panel.lua - cover, change-over to bombs, fuzes, stations 1-4
  MosquitoMagVar.lua      - magnetic variation for the Navigator (flags 7710-7714)
While Scripts\Hooks\MosquitoAuto_Loader.lua is still installed, the mod leaves the old copy in charge and
loads nothing from here. Delete the old loader and the Scripts\Hooks\MosquitoAuto\ folder to switch over.
