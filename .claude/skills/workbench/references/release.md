# Release one change at a time

Treat commit, push, PR, merge and deploy as distinct actions. Carry out the user's authorized sequence in order. For “push first, then continue”, capture the intended commit and verify its remote branch before starting the next milestone. If a required step is blocked, preserve the boundary and report that specific blocker.

## Before publishing

- Verify the worktree, branch, owner, destination, upstream, base and intended diff. Do not print credential-bearing URLs. Inspect both staged and unstaged changes. Use explicit paths and protect existing staged work. Check generated assets, file sizes, local state, keys, private data and unrelated changes. Check for whitespace errors and unresolved conflicts.
- Run the relevant local checks. Distinguish local commits from the remote state. Avoid force pushes, bulk staging or discarding user work to resolve divergence. If the result of a network write is uncertain, query the remote state before retrying.
- For a failed CI job, identify the failing revision and first actionable error. Compare runtime, lockfile, build directory, generated project membership and case sensitivity with local. Reproduce the smallest failing step and rerun the original check. Verify the new run targets the new commit. Pending checks remain pending.

## Deploy

Identify the service from the repository and user instruction. Check whether a push already triggers deployment. For Cloudflare, respect the selected project tooling and any Wrangler configuration. For Vercel, confirm the linked project and package root. Verify preview versus production, domain, branch and the rollback reference. Avoid a second deploy when one is already running.

Verify the intended revision at the destination, a changed route, a static asset and the most affected locale or device. Report commit, target, actual check state and URL where applicable. A cached homepage or a local preview alone cannot establish a production release.
