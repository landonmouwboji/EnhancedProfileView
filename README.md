# EnhancedProfileView 0.7.4 Private
Minecraft 26.2 / Fabric / Java 25. Personal use only.

## Install
Extract into a fresh directory and open PowerShell there. Build with:

```powershell
npm.cmd --prefix backend install
& "C:\gradle-9.9.4-bin\gradle-9.9.4\bin\gradle.bat" clean build
explorer .\build\libs
```

Replace the old JAR in your Fabric mods folder. Stop any older helper process first. Start the helper with:

```powershell
powershell -ExecutionPolicy Bypass -File .\start-local.ps1
```

Then run `/pview username` in game.

## 0.7.1 patch notes
- Removed the extra white debug/raw attribute text at the bottom of item tooltips.
- Removed Desert Whispers and Forest Whispers from the Foraging side panel.
- Reordered the Gear page so Inventory is top-left, with Armor and Equipment below it.
- Adjusted Dungeons spacing so the stat cards breathe more and Master Mode sits closer to Normal Catacombs.
- Added a compact background-opacity control in the header area next to the search controls.
- Continued item-icon cleanup by relying on the best available head texture / official-item fallback data without appending noisy debug fallback lines.

## Notes
This version is the next cleanup patch after 0.7.0. The paper-icon issue is improved by keeping the tooltip/output cleaner and by continuing the custom icon fallback work, but some items may still need a deeper renderer pass if Hypixel only exposes them through newer custom model data paths.

## 0.7.2: Official resource pack item models
- Removed the opacity buttons; restored the original opaque window and fixed world dimming.
- Preserves exact `minecraft:item_model` and `minecraft:custom_model_data` from inventory data; falls back to the official Hypixel item catalog and uniquely matching item definition filenames in the loaded `hypixel_skyblock` resource namespace.
- Native item rendering uses the resource pack already delivered by Hypixel. No redistribution or separate pack download. Server Resource Packs must be enabled in the multiplayer server settings; join SkyBlock and let the pack load before using /pview.
- Existing head textures and dyes remain fallback paths. Ambiguous pack filenames are not guessed. Some variants may need additional mapping or components; no guarantee of complete coverage.
- Backend tests: 30 passing. Java compilation and actual pack rendering not verified in this environment (Java 21 only, network dependency access unavailable).

## 0.7.3 finishing touches
- Centered, enlarged nine-column storage grids with a larger clickable Back control.
- Wardrobe uses the helmet model when identifiable; otherwise leather chestplate fallback.
- Skill icon cards with XP on hover; progression systems remain on the right.
- Slayer cards with tier kill counts (missing values marked Not reported), plus overview Slayer strip and skill average. Game mode moves below guild.
- Dungeon class cards fill the left column; larger floor icons use the right column.
- Pet tooltips include available NEU reference lore, held-item descriptions and actual profile metadata. Reference lore is labeled because exact live level-scaled stats and conditional abilities are not calculated.
- Preserves 0.7.2 official resource-pack item model renderer. Enable Hypixel server resource packs.
- 33 backend tests passed; Java build and in-game layouts require local verification. Keep 0.7.2 as a backup.

## 0.7.4
- Restore v0.7.2 pet tooltips.
- Hunting lead and Taming ghast spawn egg icons.
- Standard Slayer order, centered smaller Slayer cards, slightly taller overview Slayer panel.
- Center dungeon class text without changing card dimensions.
- Separate wardrobe Armor and Equipment rows, preserving known slot positions; unavailable equipment stays empty.
- Official resource-pack renderer unchanged.

## 0.7.6 — progression and saved sets
- Install exactly as before (`npm.cmd --prefix backend install`, Gradle clean build, replace old JAR, restart the new local helper).
- Active Armor / Active Equipment / Loadouts; separate Saved Armor and Saved Equipment buttons with previews and nested set browsing.
- Backpack icons use the original backpack_icons NBT when present, preserving the 0.7.2 official item-model renderer. Chest fallback when missing.
- Overview: networth below Game Mode; progression and minion cards. Unique crafts are deduplicated across co-op members; slots use crafting thresholds plus Community Shop upgrades. The denominator is derived from generator IDs in the official item catalog; not independently verified against the live crafted-minion menu. Missing inputs are unavailable. Bestiary falls back to last claimed milestone (labeled claimed), not an exact unclaimed level.
- Skills: shorter Forest/Garden panels and fishing totals.
- Search prefilled with the viewed username.
- Two-stage loading: basic profile snapshot first; then a second request computes expensive inventory, garden, networth, identity and other details. Both use the same cached raw profile; slow detail work no longer holds the global fetch lock. No measured live speed guarantee. Full details currently arrive together rather than independently per storage page.
- 38 backend regression tests passed. Java compilation and live UI/API data require local verification.

## 0.7.7 changes
- Filter Dungeoneering from Skills; preserve four active armor/equipment slots including empty cells.
- Saved set hover previews render the actual four-row item matrix.
- Center overview Slayer icons and labels vertically.
- Missing progression counters in available data use zero; missing dungeon PBs display No record. Unavailable data remains unavailable where distinguishable.
