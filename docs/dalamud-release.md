# Dalamud release runbook

Follow the [shared release rules](../AGENTS.md#dalamud-release-flow) and the
source repository's `AGENTS.md` for its build, tests, versioning, and workflow
inputs. Use `aetherworkbench/DalamudRepo` for GitHub Actions, checkouts, and
catalog writes. The [installer feed](https://raw.githubusercontent.com/aetherworkbench/DalamudRepo/main/pluginmaster.json)
is served directly from GitHub `main`. The previous DPC installer URL serves
the same catalog. Publish new packages to
[GitHub Releases](https://github.com/aetherworkbench/DalamudRepo/releases).
Earlier downloads remain in the
[Forgejo release archive](https://forge.xel-serv.com/dpc/XelsDalamudRepo/releases).
Register new plugin publishers in [repos.txt](../repos.txt).

## Protected main and review

Push changes to a topic branch and keep unfinished work in a draft. Mark a PR
ready for maintainer review when the change is ready to land. Use the
[commit policy](../.github/workflows/commit-policy.yml) on PR commits alongside
the repository's build checks. Use merge commits to preserve commit subjects
for the release calculator.

GitHub requires a PR, passing required checks, and resolved review
conversations before merging to `main`. Address review feedback, including
ChatGPT Code Review feedback where enabled, and record fixes on the PR.
List same-repository prerequisite issues on separate `Blocked by #123` lines
in the PR description. Issues the PR fixes can use `Fixes #123`. The maintainer
verifies those prerequisites are resolved, reviews the current head, checks
its required CI, and merges manually. Recheck the head and CI after each push.
Generated catalog PRs follow the [catalog merge rules](#update-and-verify-the-feed).

## Set up a source repository

Use the [shared build and release workflow](../.github/workflows/plugin-release.yml)
for plugins with calculated versions, including AetherWire, Tinkerbox, and
Twist of Fayte. Add source-specific checks as a prerequisite job in the
caller workflow. Pin `uses` to the reviewed workflow commit. Pin
`automation_ref` to the reviewed tools commit. For a tools-only update, keep
the workflow pin that matches the publisher's federation policy.
The caller grants `contents: write` for the source tag and `id-token: write`
for catalog publication. The build job receives `contents: read`.

Subscribe to closed PRs targeting `main` for automatic stable releases. The
caller uses the merged SHA after a merge and the supplied SHA for manual
publication. Keep the manual dry run enabled by default for previews and
recovery checks.

```yaml
on:
  pull_request:
    branches: [main]
    types: [closed]
  workflow_dispatch:
    inputs:
      source_sha:
        description: Full approved source SHA (required to publish)
        type: string
      dry_run:
        type: boolean
        default: true

permissions: {}

concurrency:
  group: stable-release
  queue: max

jobs:
  release:
    if: >-
      github.event_name == 'workflow_dispatch' ||
      (github.event.pull_request.merged && vars.DPC_AUTOMATIC_STABLE == 'true')
    permissions:
      contents: write
      id-token: write
    uses: aetherworkbench/DalamudRepo/.github/workflows/plugin-release.yml@<DPC_COMMIT_SHA>
    with:
      plugin_project_path: MyPlugin/MyPlugin.csproj
      internal_name: MyPlugin
      channel: stable
      source_sha: ${{ github.event.pull_request.merge_commit_sha || inputs.source_sha }}
      dry_run: ${{ github.event_name == 'workflow_dispatch' && inputs.dry_run }}
      automation_ref: <DPC_COMMIT_SHA>
```

For a source repository with its own build, versioning, or package checks,
keep those in its prepare job and call the [shared publishing action](../action.yml)
from a separate job on a GitHub-hosted Ubuntu runner. The prepare job must
verify the checked-out commit against the approved `source_sha` before building.
Record `git rev-parse HEAD` from the DPC feed checkout before staging the feed
update. Upload the prepared directory with `actions/upload-artifact` and pass
its `artifact-id` output from the prepare job. The action reads that artifact
from the same workflow run.

Include these files at the artifact root.

- `<InternalName>.zip` with the installable plugin and its embedded manifest.
- `<InternalName>.json` with the public manifest. Use `DPC` as `Author` and
  `https://github.com/aetherworkbench/DalamudRepo` as `RepoUrl` in both manifests.
- `release-notes.md` with the public release notes.
- `pluginmaster.json` generated against the recorded feed SHA with download
  URLs under `https://github.com/aetherworkbench/DalamudRepo/releases/download/<release_tag>/`.
- Any icons, license attachments, or corresponding source archives listed in
  `additional_assets`, one filename per line. Include their public links in
  the applicable manifest, feed entry, or release notes.

The examples use `<DPC_COMMIT_SHA>` for the full, reviewed commit in this repository.
In this example, `prepare` exposes `artifact_id`, `feed_sha`, `release_tag`,
and `assembly_version` as job outputs. With `id: upload` on the artifact
upload step, set `artifact_id: ${{ steps.upload.outputs.artifact-id }}` in
`jobs.prepare.outputs`. Subscribe to `pull_request` with `types: [closed]`
and `branches: [main]` for automatic publication. Define a required
`source_sha` and a boolean `dry_run` with a default of `true` in the workflow's
`workflow_dispatch` inputs. Use `merge_commit_sha` in `prepare` for a merged PR
and `inputs.source_sha` for a manual dispatch. The prepare job should emit
a release tag for a merged PR only when the repository's version rules call
for a release. Use `contents: read` in the custom publish job and add
`id-token: write` for the catalog token. Keep source checkout, build, and
tests in `prepare`.

```yaml
  publish:
    needs: prepare
    if: >-
      needs.prepare.outputs.release_tag != '' &&
      (github.event_name == 'workflow_dispatch' ||
      (github.event_name == 'pull_request' && github.event.action == 'closed' &&
      github.event.pull_request.merged == true &&
      github.event.pull_request.base.repo.full_name == github.repository &&
      github.event.pull_request.base.ref == 'main' &&
      vars.DPC_AUTOMATIC_STABLE == 'true'))
    runs-on: ubuntu-22.04
    permissions:
      contents: read
      id-token: write
    steps:
      - id: dpc
        uses: aetherworkbench/DalamudRepo@<DPC_COMMIT_SHA>
        with:
          artifact_id: ${{ needs.prepare.outputs.artifact_id }}
          feed_sha: ${{ needs.prepare.outputs.feed_sha }}
          internal_name: MyPlugin
          channel: stable
          source_sha: ${{ github.event.pull_request.merge_commit_sha || inputs.source_sha }}
          release_tag: ${{ needs.prepare.outputs.release_tag }}
          assembly_version: ${{ needs.prepare.outputs.assembly_version }}
          app_client_id: ${{ vars.DPC_APP_CLIENT_ID }}
          automatic_stable: ${{ vars.DPC_AUTOMATIC_STABLE || 'false' }}
          dry_run: ${{ github.event_name == 'workflow_dispatch' && inputs.dry_run }}
```

The action defaults to verification only. It returns `release_url` for the
verified public package and `feed_pr_url` when the catalog update is awaiting
merge. An enrolled stable workflow publishes from the exact `merge_commit_sha`
of a closed, merged PR to `main`. Manual previews, testing, first publication,
and tagged recovery use the repository's dispatch inputs. The action derives
the source tag by removing `<InternalName>-` from the catalog release tag. The
calling workflow owns source tag creation.

DoH SkillMaster can use its existing `doh-skillmaster-release` artifact with
`icon.png` and `DoHSkillMaster-source.zip` as additional assets. xBMR can use
`xbmr-release` with `BossModReborn` as the internal name,
`BossModReborn-${{ inputs.source_tag }}` as the catalog tag, and the assembly
version emitted by its prepare job. Keep their source-specific checks and
version rules in their source workflows.

Set `DPC_APP_CLIENT_ID` in the approved source repository. The DPC App owner
registers a workload federation policy for the source repository and caller
workflow on `main`. Allow `pull_request` for stable merges and
`workflow_dispatch` for the documented manual paths. If the policy restricts
`job_workflow_ref`, use the workflow that owns the publish job. This is the
source workflow for a direct action call and `plugin-release.yml` for a caller
using the shared release workflow. Match the complete ref in the claim,
including the workflow SHA or branch suffix. Check that claim when moving a
caller from `@main` to a SHA pin. The App installation is scoped to
`aetherworkbench/DalamudRepo` with `Contents: write` and `Pull requests: write`.
Enable `DPC_AUTOMATIC_STABLE=true` only after protecting `main`, verifying the
workflow and publisher scopes, and confirming a stable feed entry. Follow
[GitHub's workload federation setup](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/creating-a-workload-federation-policy-for-a-github-app).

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
| `release_type` | Use `auto` for the default version calculation. Select `patch`, `minor`, or `major` only when the release plan calls for it. |
| `dry_run` | Use `true` for the preview. Switch to `false` for the approved release at the same SHA. |

Recognized Conventional Commit types retain their existing version effects.
When the unreleased range has no explicit bump, a non-merge commit without a
recognized type requests one patch if it changes source or package inputs.
The fallback excludes Markdown and reStructuredText files and the top-level
`docs`, `scripts`, `tests`, `.github`, and `.forgejo` directories. Public
notes use the existing maintenance summary when there are no eligible
Conventional Commit entries.

The shared release workflow uploads `release-preview` with the staged assets
and generated feed. Download it with `gh run download RUN_ID -n release-preview`.
For a custom prepare job, use its artifact name and the source repository's
documented dispatch inputs. Use the xBMR-specific inputs below for its publisher.
Check the tag and install version in the publication run. Testing build numbers
can advance between preview and publication.

| Channel | Publication and feed changes |
| --- | --- |
| Testing | Dispatch manually. Use a unique `vX.Y.Z-testing.N` source tag. The generated feed may change only `TestingAssemblyVersion`, `TestingDalamudApiLevel`, and `DownloadLinkTesting` on the existing stable entry. |
| Stable | An approved source merge evaluates the existing version rules. Eligible commits publish automatically for enrolled plugins. Shared workflows use immutable `vX.Y.Z` tags unless the plugin has a documented exception. The generated catalog PR updates `AssemblyVersion`, `DownloadLinkInstall`, `DownloadLinkUpdate`, and matching manifest metadata. It may clear testing fields for the same version base or an older candidate. |

Publish ZIPs, manifests, icons, and required source archives on namespaced DPC
releases. Put full release notes on the release or prerelease page. Keep them
out of the feed changelog fields. Leave historical tags and assets in place and
keep `pr-*` tags out of feed generation.

For a plugin's first stable listing, set `first_release_notes_path` to append
maintainer-written notes. Set `first_release_notes_only` as well when the first
public release needs a description of its current capabilities and setup.
Later releases generate notes from commits since the previous release.

## Update and verify the feed

Generate `pluginmaster.json` with [the feed updater](../scripts/update-feed-entry.py).
Make feed corrections in the generator. Preserve unrelated plugin entries and
remove a listing only with explicit authorization. The
[feed publisher](../scripts/github-publish.py) reconciles changes against the
original staged baseline and opens a catalog PR. Keep the result valid JSON
with one entry per internal name.

The [stable catalog workflow](../.github/workflows/merge-stable-catalog.yml)
merges stable release PRs from the DPC publisher after feed validation passes
on their current head. It checks that the released plugin is the only feed
entry that changes and that its install and update URLs match the stable
release. GitHub enforces the required checks and resolved conversations on the
merge. The maintainer reviews and merges other catalog PRs after their checks
pass and conversations are resolved.

Use metadata mode for a catalog-only display update. Set `DPC_REPO_URL` only
when overriding the public catalog link, and leave the version and download
fields intact.

```bash
python3 scripts/update-feed-entry.py --feed-repo-dir . --mode metadata
```

Verify assets without authentication before the catalog PR merges. Compare public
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

- If a run stopped after creating a tag or release, rerun it with the exact
  source SHA and version. A retry can finish an existing draft or catalog PR.
  If a public release is missing an asset or an existing asset differs from
  the approved candidate, obtain approval for a new version.
- If a generated catalog PR falls behind `main` and its staged artifact is
  still available, rerun the `publish` job from the original source workflow
  run. The publisher verifies the same immutable assets and refreshes the
  existing PR against the current catalog. Check the refreshed head and follow
  the [catalog merge rules](#update-and-verify-the-feed). If the same plugin's
  live entry changed, inspect it and restage the approved source SHA and version
  against a fresh snapshot.
  Recheck the public release and feed after recovery.

## Tinkerbox identity change

Tinkerbox is the new name for the Tweaks project. The first stable GitHub
publication replaced `XelsTweaks` with `Tinkerbox` in the same generated feed
update. Publish stable and testing builds under the `Tinkerbox` identity and
preserve historical Tweaks attachments and download URLs.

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
- The legacy public-source workflow is part of the Forgejo archive. Publish
  through the private GitHub workflow. Preserve release scopes, old tags and
  assets, and unrelated feed entries.
- Standalone `XelsCombatAI` is retired. Restoring its feed entry, publisher
  workflows or Actions access requires explicit maintainer authorization.
  When publishing the integrated xBMR replacement, remove standalone XCAI in the
  same generated feed update. Preserve package and version validation,
  standalone publication guards, and unrelated entries. xBMR automatically
  removes existing installations when safe and out of combat, then shows a
  persistent completion prompt. **Got it** acknowledges completed removal.
  Preserve saved settings and recordings.
