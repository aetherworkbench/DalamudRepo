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
- Push verified commits to a topic branch and preserve other work in an
  isolated checkout. Use a draft PR for work that should stay open. Mark a PR
  ready when the work is authorized to land on `main`. Every change to
  `main`, including catalog automation and recovery, goes through a PR.
- Address review feedback, including ChatGPT Code Review feedback where enabled.
  Record fixes on the PR and resolve review conversations. After each push,
  verify the current PR head and its required CI. The maintainer reviews that
  head and merges manually once the checks pass and conversations and
  designated blocking issues are resolved. Generated catalog PRs follow the
  [catalog merge rules](docs/dalamud-release.md#update-and-verify-the-feed).
- Start with focused checks. Report build, test, package, and in-game evidence
  separately. Use the approved build environment and follow the workstation's
  test limits. Verify the remote commit and its CI after pushing. Fix or revert
  regressions within the approved scope and report anything still blocked.
- Before marking saved-data, plugin identity, IPC, or release workflow changes
  ready, have a separate agent review the exact diff. Verify the candidate
  through CI and recheck a changed commit.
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

1. Prepare the version and release notes using the source repository's rules.
   Run required build, tests, package checks, and any supported preview.
2. The maintainer merges the verified source PR. For an enrolled plugin the
   merge starts stable release evaluation at its exact merged SHA. Get explicit
   authorization for a first public release or a manual testing publication.
3. Follow the generated catalog PR through feed validation and its documented
   merge process. Verify public assets and the feed after it merges. Record
   the source SHA, workflow run, release URL, catalog PR, and any outstanding
   in-game checks.

## Commit Message Standards

Use Conventional Commits for agent-authored commits. The commit policy gives
contributors feedback on ordinary subjects. The shared release calculator
uses the commit types when present and can choose a patch for ordinary source
changes.

- Use the DPC publisher's neutral Git author for agent commits in this public
  repository. Preserve attribution in existing commit history and notices.
- Use `fix:` or `perf:` for patch-level user-facing changes.
- Use `feat:` for minor user-facing additions.
- Use `type!:` or a `BREAKING CHANGE:` footer for major changes.
- Use `docs:`, `style:`, `refactor:`, `test:`, `build:`, `ci:`, or `chore:` for changes that should not create a user-facing stable bump unless breaking.
- Write concise, imperative subjects that explain the impact. Omit the `[codex]` prefix.
