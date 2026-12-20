# Dalamud release runbook

Follow the [shared release rules](../AGENTS.md#dalamud-release-flow) and the
source repository's `AGENTS.md` for its build, tests, versioning, and workflow
inputs. Use `aetherworkbench/DalamudRepo` for GitHub Actions, checkouts, and
catalog writes. The [installer feed](https://forge.xel-serv.com/dpc/pluginmaster.json)
serves `pluginmaster.json` from GitHub `main`. Existing DPC installer URLs
serve the same catalog. Publish new packages to
[GitHub Releases](https://github.com/aetherworkbench/DalamudRepo/releases).
Earlier downloads remain in the
[Forgejo release archive](https://forge.xel-serv.com/dpc/XelsDalamudRepo/releases).
Register new plugin publishers in [repos.txt](../repos.txt).

## Stage and validate

- Start from the approved release ref and check the existing feed entry and
  release tags. Bind the release to the full source SHA. If the plugin uses a
  source tag, verify that it resolves to that same commit.
- Run the source repo's build and tests. Inspect the ZIP, its embedded manifest,
  and the release manifest for the expected internal name, version and Dalamud
  API level. Check the required runtime files and license notices. Include the
  exact corresponding source when required and link it from the public notes.
  Keep private source locations and individual handles out of new public notes
  and package metadata except where attribution requires them.
- Review the staged package, release notes, and proposed feed diff in the dry
  run when the source workflow supports one. The shared workflows use
  `ubuntu-22.04` runners and isolate build and staging from the publish job.
  Download preview artifacts from the source workflow run. The publish job
  consumes the staged artifacts and gets a short-lived token from the scoped
  GitHub App. Give publishing credentials only to that job.
  See [validation](../.github/workflows/plugin-validate.yml) and
  [testing and stable publication](../.github/workflows/plugin-release.yml).

## Publish testing and stable builds

Use the source repository's workflow dispatch page and its documented ref.
Check the selected ref and the commit shown in the run even when the workflow
accepts an explicit SHA.

| Input | Value |
| --- | --- |
| `source_sha` | Full approved commit SHA when the workflow exposes this input. For workflows that use the selected ref instead, check the resolved commit before publishing. |
| `source_ref` | Documented ref or commit to stage for testing when the workflow exposes it. Verify the SHA resolved by the run. |
| `release_type` | Use `auto` for the Conventional Commits version calculation. Select `patch`, `minor`, or `major` only when the release plan calls for it. |
| `dry_run` | Use `true` for the preview. Switch to `false` for the approved release at the same SHA. |

The shared release workflow uploads `release-preview` with the staged assets
and generated feed. Source workflows can use their own
artifact names and inputs. Use the xBMR-specific inputs below for its publisher.

| Channel | Publication and feed changes |
| --- | --- |
| Testing | Dispatch manually. Use a unique `vX.Y.Z-testing.N` source tag. The generated feed may change only `TestingAssemblyVersion`, `TestingDalamudApiLevel`, and `DownloadLinkTesting` on the existing stable entry. |
| Stable | Use the manual stable workflow and its documented source version. Shared workflows use immutable `vX.Y.Z` tags unless the plugin has a documented exception. The generated feed updates `AssemblyVersion`, `DownloadLinkInstall`, `DownloadLinkUpdate`, and matching manifest metadata. The stable workflow may clear testing fields when that candidate has the same version base or is older than or equal to the stable version. |

Publish ZIPs, manifests, icons, and required source archives on namespaced DPC
releases. Put full release notes on the release or prerelease page. Keep them
out of the feed changelog fields. Leave historical tags and assets in place and
keep `pr-*` tags out of feed generation.

## Update and verify the feed

Generate `pluginmaster.json` with [the feed updater](../scripts/update-feed-entry.py).
Make feed corrections in the generator. Preserve unrelated plugin entries and
remove a listing only with explicit authorization. The
[feed publisher](../scripts/github-publish.py) merges changes against the
original staged baseline and protects concurrent updates. Keep the result valid
JSON with one entry per internal name.

Use metadata mode for a catalog-only display update. Set `DPC_REPO_URL` only
when overriding the public catalog link, and leave the version and download
fields intact.

```bash
python3 scripts/update-feed-entry.py --feed-repo-dir . --mode metadata
```

Verify assets without authentication before writing the feed. Compare public
package contents and the manifest and icon with the staged files, including
any corresponding source. After publication, read the public feed and check
the expected identity, version, API level and relevant download links. Verify
that install and update point to the approved stable ZIP. For testing, verify
the testing fields and preserve the stable entry. Use
[the feed validator](../scripts/validate-feed.py) to check a local projection
and add `--check-urls` when validating assets that are already public.

When a stable release adds a plugin or changes its installer name or command,
update the player-facing list in [README.md](../README.md) after verifying the
public feed.

## Recover a partial release

- If a run stopped after creating a tag or release, retry with the exact source
  SHA and version. Keep the original tag and fill only missing release assets.
  If an existing asset differs from the approved candidate, leave it in place
  and obtain approval for a new version.
- If the feed changed during publication, inspect the live entry and regenerate
  against a fresh snapshot. Preserve other plugin entries and avoid replaying a
  stale feed file. Recheck the public release and feed after recovery.

## Tinkerbox identity change

Tinkerbox is the new name for the Tweaks project. Keep the existing `XelsTweaks`
entry displayed as **Tweaks** until the approved stable assets for the renamed
build are public and verified. That publication adds `Tinkerbox` and removes
`XelsTweaks` in the same generated feed update. Update the existing plugin row
in [README.md](../README.md) to show **Tinkerbox** as the installer name and
`/tinkerbox` as the command. Testing publication starts after the stable listing
exists. Preserve historical Tweaks attachments and download URLs.

## xBMR publication and the XCAI retirement

Follow the xBMR source repository's instructions for its private GitHub
publisher. It takes `source_tag` and the full `source_sha` and publishes
`BossModReborn-vX.Y.Z.U.F` assets. Use the tagged `fork-version.json` to validate
its base and derive the install version with the source repository's
`scripts/release-version.py`.

- The source version is `X.Y.Z.U.F` and the immutable source tag is
  `vX.Y.Z.U.F`. `U` is the upstream revision. Increment the local revision `F`
  for local releases, and reset it to zero only on a newer upstream base.
  Preserve upstream version fields during local changes.
- Dalamud installs `X.Y.Z.(U * 100 + F)`, with `F` limited to 0–99. Use the value
  from the source validation script. The shared version calculator and the
  superseded `v7.5.7` bootstrap are excluded from xBMR version selection.
- Retain the legacy public-source workflow and historical releases through
  migration. Retire that fallback after the first approved GitHub private-source
  release is verified. Preserve release scopes, old tags and assets, and
  unrelated feed entries.
- Standalone `XelsCombatAI` is retired. Restoring its feed entry, publisher
  workflows or Actions access requires explicit maintainer authorization.
  When publishing the integrated xBMR replacement, remove standalone XCAI in the
  same generated feed update. Preserve package and version validation,
  standalone publication guards, and unrelated entries. xBMR automatically
  removes existing installations when safe and out of combat, then shows a
  persistent completion prompt. **Got it** acknowledges completed removal.
  Preserve saved settings and recordings.
