# Issue tracker: GitHub

Issues and specs for this repo live as GitHub issues. Use the `gh` CLI for all operations.

## Conventions

- Create: `gh issue create --title "..." --body "..."`; use a heredoc for multi-line bodies.
- Read: `gh issue view <number> --json number,title,body,labels,comments`.
- List: `gh issue list --state open --json number,title,body,labels,comments` with appropriate `--label` and `--state` filters.
- Sub-issues: use `gh issue create --parent <parent> ...` or `gh issue edit <parent> --add-sub-issue <child>`; if unavailable, put `Part of #<parent>` at the top of the child body.
- Blocking: use native GitHub issue dependencies (`--blocked-by` / `--add-blocked-by`); if unavailable, put `Blocked by: #<n>` at the top of the child body. A ticket is unblocked when every blocker is closed.
- Comment: `gh issue comment <number> --body "..."`.
- Apply/remove labels: `gh issue edit <number> --add-label "..."` / `--remove-label "..."`.
- Close: explain with a comment, then run `gh issue close <number>`.

Infer the repo from `git remote -v`; `gh` does this automatically in a clone. File issues only in the user's own repo, never `mattpocock/skills`. Before the first issue creation, verify the target with `gh repo view --json nameWithOwner` and confirm if it is not the user's repo.

## Pull requests as a triage surface

**PRs as a request surface: no.** Set to `yes` only if this repo treats external PRs as feature requests.

## When a skill says “publish to the issue tracker”

Create a GitHub issue.

## When a skill says “fetch the relevant ticket”

Read it with `gh issue view <number> --json number,title,body,labels,comments`.
