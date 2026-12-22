# SlopForge for KSP

Turns an OBJ or STL model into BDArmory mesh armour inside the VAB or SPH, with a see-through preview.

## Install
Copy `GameData/SlopForge` into KSP's `GameData` folder. It needs KSP 1.12 and these mods:
* BDArmory
* BDArmoryProcPanels 1.1 or later, which has the mesh armour part. Without it, KSP doesn't load SlopForge.

Crafts you've imported only use the armour mod's part, so they load without SlopForge.

## Use
1. Click the **S** button in the editor's toolbar. The first time, this makes a `SlopForge` folder in your KSP folder.
2. Copy your models into it (**Open** shows the folder), press **Refresh** and pick one.
3. A see-through preview appears, with one colour per part. Set its **Scale**, **Turn**, **Move** and **Armour mm**. It
   follows as you drag the sliders, and you can type exact values. **Mirror left/right** flips a model that comes out backwards.
4. Press **Import**. The biggest part attaches to your craft's root part and the rest attach to it. In an empty
   editor the biggest part becomes the root. **Ctrl+Z** takes an import back out, unless the editor was empty.

* Every object in an OBJ is its own part. Without objects, it goes by group. An STL is one part per solid.
* Nothing is simplified. A mesh over the vertex limit is split into several parts. The plate has an edge along each cut,
  so a thick, sharply curved one can show a fine seam there.
* **Hitboxes** sets what shots hit: **Exact**, **Simple** or **Flat**. The model looks the same with all of them, and
  models over 5,000 faces start on Simple. The armour mod's README explains each one. You can change it later in a
  panel's right-click menu.

## Build
```
MANAGED=<KSP>/KSP_x64_Data/Managed BDA=<KSP>/GameData/BDArmory/Plugins/BDArmory.dll \
PANELS=<KSP>/GameData/BDArmoryProcPanels/Plugins/BDArmoryProcPanels.dll ./build.sh
```
or `dotnet build Source -c Release -p:KSPDIR="<KSP folder>"`. Tests are in `tests/`; each file is a small console program.
