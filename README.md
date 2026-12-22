# Dalamud Plugin Collective

DPC is a shared custom Dalamud plugin repository for Final Fantasy XIV.

## Install in Dalamud

1. In game, enter `/xlsettings` and open **Experimental → Custom Plugin Repositories**.
2. Paste the feed URL below, click **+**, and save your settings.
3. Enter `/xlplugins` and search for the plugin you want to install.

```text
https://raw.githubusercontent.com/aetherworkbench/DalamudRepo/main/pluginmaster.json
```

The previous DPC feed URL still works. Keep one DPC repository entry in Dalamud.

## Plugins

Search for these names in `/xlplugins`. See current versions in the [installer feed](pluginmaster.json).

| Plugin | Command | What it does |
| --- | --- | --- |
| AetherWire | `/aetherwire setup` | Connects local coding agents to live FFXIV and Dalamud state for plugin development. |
| DoH SkillMaster | `/dohsm` | Plans crafting, gathering, and sales using recent market data, material costs, and your inventory. |
| Tinkerbox | `/tinkerbox` | Opt-in interface and utility tweaks, including Wayfarer travel menus, Armoury Cleanup, and cutscene controls. |
| Twist of Fayte | `/tof` | Automates cooperative FATE farming and includes gemstone shopping. Requires Lifestream for teleports and vnavmesh for navigation. Uses TextAdvance for FATE NPC dialogue. |
| xBMR | `/bmr` | A BossMod Reborn fork with boss radar, mechanic hints, replay tools, cooldown planning, and optional combat assistance. Install one BossMod variant at a time. |

Tinkerbox is the new name for Tweaks. Disable **Tweaks** before installing **Tinkerbox**. Open `/tinkerbox` and choose **Import previous settings** to carry over your settings, enabled tweaks, and saved HUD layout profiles.

XCAI combat assistance is now part of xBMR. Open its **Automovement** settings with `/bmrai`. If you have standalone XCAI installed, xBMR removes it when safe and out of combat and preserves your settings and recordings.

## Releases and testing

Dalamud installs stable builds by default. To try a newer testing build when one is available, enable **Get plugin testing builds** in **Experimental**, then right-click the plugin under **Installed Plugins** and select **Receive plugin testing versions**.

New builds and release notes go to [GitHub Releases](https://github.com/aetherworkbench/DalamudRepo/releases). Builds published before the move to GitHub are in the [Forgejo release archive](https://forge.xel-serv.com/dpc/XelsDalamudRepo/releases).

Report installer and catalog issues in the [DPC issue tracker](https://github.com/aetherworkbench/DalamudRepo/issues).
