# DCSCrew strip maps (MBTiles)

Map tiles for the DCSCrew strip map, most of them made with MapReader from the DCS F10 map. These are a separate
download from the mod: get the files for the terrains you fly, you don't need them all.

## Install

1. Download the `.mbtiles` files you want from **Assets** below.
2. Put them in `Saved Games\DCS\DCSCrew\Maps\` (make the folder if it isn't there),
   or in the Second maps folder set on the Special page.
3. In DCS, open the strip map and press **Rebuild**. DCSCrew picks the file that covers your
   route best; you can choose another under **Options** (manual 5.1.3).

## Maps

| File | Theatre | DCS F10 map mode | Area, zoom | Size |
|---|---|---|---|---|
| map-caucasus.mbtiles | Caucasus | Map | Whole map, zoom 12 | 388 MB |
| Topo_Caucasus_South_Zoom13.mbtiles | Caucasus | OpenTopoMap (not DCS) | South, zoom 13 | 858 MB |
| map-normandy.mbtiles | Normandy | Map | Whole map | 225 MB |
| map-syria.mbtiles | Syria | Map (1:500,000 chart) | Whole map, zoom 11 | 203 MB |
| alt-syria-levant.mbtiles | Syria | Alt | Levant, zoom 12 | 257 MB |
| Topo_Syria_Zoom12.mbtiles | Syria | OpenTopoMap (not DCS) | Zoom 12 | 783 MB |
| map-afghanistan-rcsouthmap.mbtiles | Afghanistan | Map (TPC chart) | RC South | 422 MB |
| map-afghanistan-rceastandcapitalmap.mbtiles | Afghanistan | Map (TPC chart) | RC East and Capital | 250 MB |
| map-germanycoldwar.mbtiles | Germany Cold War | Map | Whole map, zoom 11 | 312 MB |
| alt-germanycoldwar-central.mbtiles | Germany Cold War | Alt | Central Germany, zoom 12 | 134 MB |
| map-marianaislandsWW2_zoom14.mbtiles | Marianas WWII | Map | Zoom 14 | 725 MB |
| map-nevada-nevada.mbtiles | Nevada | Map | Zoom 12 | 219 MB |

Map = the DCS F10 map in Map mode; Alt = Alt (terrain height) mode. "Whole map" files cover the full
DCS terrain; the others cover the area named.

The two `Topo_` maps are made from OpenTopoMap tiles: © [OpenTopoMap](https://opentopomap.org) (CC BY-SA 3.0),
map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) (ODbL), elevation SRTM.
They are shared under the same licence, CC BY-SA 3.0.

For other terrains, or to make your own maps from chart scans with QGIS, see Appendix D of the
DCSCrew manual.
