# AGENTS.md

## Scope

This file is the shared engineering and release standard for DPC and its
plugin repositories. Each source repository links here and documents its own
build, tests, version rules, and workflow inputs. Local-only tooling follows its
own documented scope and publication rules.

## Agent Instruction Standards

- Treat this file as the durable repository instruction source for coding agents.
- Keep instructions concrete and verifiable. Prefer exact commands, paths, ownership boundaries, and review expectations over broad preferences.
- Keep player instructions in `README.md`, shared agent rules here, and release procedures in the [Dalamud release runbook](docs/dalamud-release.md).
- Do not add task-specific notes, transient plans, or duplicate large instruction blocks here.
- Do not use alternate instruction filenames unless Codex has been explicitly configured to discover them.

## Agent Delivery

- Maintainers set product goals and release approvals. Agents implement code,
  tests, and documentation. Ground short requests in the owning repo's
  instructions, current behavior, and relevant issues. Define a checkable
  outcome and exercise it through the normal entry point.
- Resolve routine, reversible choices independently. Ask one focused question
  when the answer changes scope, access, a public release, or breaking or
  irreversible behavior. Record consequential assumptions and open checks in
  the relevant issue or approved plan.
- For an authorized push, work in the intended repository and push the verified
  commit directly to the target branch. Do not open pull requests. Preserve
  other work in an isolated checkout when needed, stage only intended paths,
  and fast-forward without rewriting history. If the branch advances, review
  and integrate the new changes, then rerun the affected checks.
- Start with focused checks. Report build, test, package, and in-game evidence
  separately. Use the approved build environment and follow the workstation's
  test limits. Verify the remote commit and its CI after pushing. Fix or revert
  regressions within the approved scope and report anything still blocked.
- Before pushing saved-data, plugin identity, IPC, or release workflow changes
  to the default branch, have a separate agent review the exact diff against
  the expected behavior. Where supported, verify the candidate in CI on a
  temporary branch and fast-forward that same commit. Recheck a changed commit.
- Keep this file and source `AGENTS.md` files short. Link to the owning build,
  test, and behavior docs and update those docs with the change. Capture a
  repeat failure in a focused regression check or durable instructions.
- When seeding a new GitHub repository with historical refs, import with
  Actions disabled, verify the refs, and enable the intended workflows after
  the import. Historical tags can trigger old publishing workflows.

## Issue Follow-up on Pushes

- On every push, check the receiving repository's GitHub issues for reports
  the change addresses. Update each affected issue with what changed, the
  pushed commit link, and the verification or release status.
- Leave partial fixes open and record what remains. Post the explanation in
  the issue before closing it. Apply the same rule to automatic closing
  keywords. If the explanation cannot be posted, leave the issue open and
  report the blocker.

## Dalamud Release Flow

Follow the [Dalamud release runbook](docs/dalamud-release.md) and the source
repository's release instructions. Use the shared [release workflow](.github/workflows/plugin-release.yml)
or the shared [publishing action](action.yml) when a plugin prepares its own
package. Pin the reviewed DPC commit in the source workflow.

1. Identify the source commit, release ref, version, and any required immutable
   tag. Run the required build, tests, package checks, and supported dry run.
2. Get the product owner's explicit approval for that stable release. Dispatch
   the source workflow for the approved commit and verify the run used it.
3. Publish through DPC and verify the public release assets and resulting feed.
   Record the source SHA, run, release URL, and any outstanding in-game checks.

## Commit Message Standards

Use Conventional Commits for all agent-authored commits. The release automation validates non-merge commit subjects on pushes to `main` and before publishing testing or stable builds.

- Use the DPC publisher's neutral Git author for agent commits in this public
  repository. Preserve attribution in existing commit history and notices.
- Use `fix:` or `perf:` for patch-level user-facing changes.
- Use `feat:` for minor user-facing additions.
- Use `type!:` or a `BREAKING CHANGE:` footer for major changes.
- Use `docs:`, `style:`, `refactor:`, `test:`, `build:`, `ci:`, or `chore:` for changes that should not create a user-facing stable bump unless breaking.
- Write concise, imperative subjects that explain the impact. Omit the `[codex]` prefix.
