# Dalamud Plugin Collective

DPC is a shared custom Dalamud plugin repository for Final Fantasy XIV.

## Install in Dalamud

1. In game, enter `/xlsettings` and open **Experimental → Custom Plugin Repositories**.
2. Paste the feed URL below, click **+**, and save your settings.
3. Enter `/xlplugins` and search for the plugin you want to install.

```text
https://forge.xel-serv.com/dpc/pluginmaster.json
```

If you already use the original feed URL, it still works. Use one URL in Dalamud.

## Plugins

| Plugin | What it does | Command |
| --- | --- | --- |
| DoH SkillMaster | Plans crafting, gathering, and sales using recent market data, material costs, and your inventory. | `/dohsm` |
| Twist of Fayte | Automates cooperative FATE farming and includes gemstone shopping. Requires Lifestream for teleports and vnavmesh for navigation. | `/tof` |
| xBMR | A BossMod Reborn fork with boss radar, mechanic hints, replay tools, cooldown planning, and optional combat assistance. Install one BossMod variant at a time. | `/bmr` |
| Tweaks | Opt-in interface and utility tweaks, including Wayfarer travel menus, Armoury Cleanup, and cutscene controls. | `/xt` |

Each plugin appears in the installer once a compatible build is available. If you have standalone XCAI installed, xBMR removes it once you are out of combat and preserves your settings and recordings. Open combat assistance settings with `/bmrai`.

## Releases and testing

Dalamud installs stable builds by default. To try a newer testing build when one is available, enable **Get plugin testing builds** in **Experimental**, then right-click the plugin under **Installed Plugins** and select **Receive plugin testing versions**.

Find new release notes and downloads in [GitHub Releases](https://github.com/aetherworkbench/DalamudRepo/releases). Earlier releases are available in the [Forgejo release archive](https://forge.xel-serv.com/dpc/XelsDalamudRepo/releases).

Report installer and catalog issues in the [DPC issue tracker](https://github.com/aetherworkbench/DalamudRepo/issues).
