# Dalamud Plugin Collective

DPC is a shared custom Dalamud plugin repository for Final Fantasy XIV.

## Install in Dalamud

1. In game, enter `/xlsettings` and open **Experimental → Custom Plugin Repositories**.
2. Paste the feed URL below, click **+**, and save your settings.
3. Enter `/xlplugins` and search for the plugin you want to install.

```text
https://forge.xel-serv.com/dpc/pluginmaster.json
```

The installer URL serves the catalog from GitHub. You can keep an existing DPC repository URL in Dalamud. Add only one DPC entry.

## Plugins

Search by the name in the **Dalamud listing** column. See current versions in the [installer feed](pluginmaster.json).

| Plugin | Dalamud listing | Command | What it does |
| --- | --- | --- | --- |
| Twist of Fayte | Twist of Fayte | `/tof` | Automates cooperative FATE farming and includes gemstone shopping. Requires Lifestream for teleports and vnavmesh for navigation. Uses TextAdvance for FATE NPC dialogue. |
| xBMR | xBMR | `/bmr` | A BossMod Reborn fork with boss radar, mechanic hints, replay tools, cooldown planning, and optional combat assistance. Install one BossMod variant at a time. |
| Tinkerbox | Tweaks | `/xt` | Opt-in interface and utility tweaks, including Wayfarer travel menus, Armoury Cleanup, and cutscene controls. |

Tinkerbox is the new name for Tweaks. When **Tinkerbox** appears in `/xlplugins`, disable **Tweaks** before installing Tinkerbox. Open `/tinkerbox` and choose **Import previous settings** to carry over your settings, enabled tweaks, and saved HUD layout profiles.

XCAI combat assistance is now part of xBMR. Open its **Automovement** settings with `/bmrai`. If you have standalone XCAI installed, xBMR removes it when safe and out of combat and preserves your settings and recordings.

## DoH SkillMaster

DoH SkillMaster (`/dohsm`) plans crafting, gathering, and sales using recent market data, material costs, and your inventory. It will appear after its first stable DPC release.

## Releases and testing

Dalamud installs stable builds by default. To try a newer testing build when one is available, enable **Get plugin testing builds** in **Experimental**, then right-click the plugin under **Installed Plugins** and select **Receive plugin testing versions**.

New builds and release notes go to [GitHub Releases](https://github.com/aetherworkbench/DalamudRepo/releases). Builds published before the move to GitHub are in the [Forgejo release archive](https://forge.xel-serv.com/dpc/XelsDalamudRepo/releases).

Report installer and catalog issues in the [DPC issue tracker](https://github.com/aetherworkbench/DalamudRepo/issues).
