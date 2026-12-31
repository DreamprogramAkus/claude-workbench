# Recovery and debugging

## After a reset

1. Start with `resume --brief` if pickup needs evidence. If the earlier note is already in context, pass `--known VERSION` to omit it on a matching checkpoint, revision and watch list. A different version or changed inputs bring back the note. Always review conflicts and the relevant diff. Escalate to `resume` only for the full watch list, sibling branches, package scripts or stack signals. A short sample can omit dirty files. Prefer a named task and its acceptance criteria over a generic backlog. Read the latest relevant heading and inspect the affected diff. Check linked worktrees with `git worktree list --porcelain` only when needed. Never switch, stash, reset, or merge merely to make pickup easier.
2. Build a four-line working set in context. Capture the requested outcome, the source of truth, the last observed result and the next discriminating check. A plan without implementation evidence is open work. A stale roadmap can lag a commit.
3. Map a symbol with an available index when appropriate. Check its root and freshness. If no usable index exists, follow the project's search rules. Prefer bounded symbol searches over rereading entire histories. Avoid indexing generated assets or unrelated parent directories.
4. When two sessions target the same checkout, check status and the narrow diff again before each overlapping write. Never infer authorship from timestamps. Isolate independent work only within existing permissions.

## Short feedback loop

Capture the failing input and exact environment. Separate missing binary, wrong checkout, stale generated output, test fixture, and product failure. Record a hypothesis and the cheapest observation that would disprove it. Change one cause, run the focused test, then exercise the boundary or a negative case. Keep the exit code even when truncating logs. Read the first relevant failure with context, then the summary. After two identical failures, change the diagnostic before retrying.

Batch independent reads. Reuse prior evidence when files and assumptions still match. For visual work compare the same state, camera, locale and window. For long builds watch a progress signal and inspect the existing process before starting another. Never claim a model switch or background task that did not happen.

## Noisy checks

For a trusted, noninteractive check, use `python3 "$WB/scripts/short.py" -- python3 -m unittest discover -s tests -v`. This runs the command once without a shell, merges stdout and stderr and preserves the exit status. Clean successes keep the last 256 bytes. Failures and suspected errors keep the last 1,024 bytes and up to 768 bytes around the first likely failure. A match may be incidental. Omitted output can contain other failures. Use a full local log when warnings, required markers, structured output or every finding matters. Never use this as a redactor.

To investigate without repeating an expensive check, add `--log FILE` before `--`. Pick a fresh path in a private directory outside source control. The helper refuses existing files and symlinks before starting. The log contains the original combined bytes, potentially including secrets. Read only the relevant section, keep it local and remove it when no longer needed. No log is written by default.

## Local checkpoint

Use for substantive unfinished work when a local note is appropriate. Stay read-only for review-only requests. Run the helper from the target checkout. Locate scripts relative to the skill folder shown in the entry instructions. Example with a fictional path:

```sh
python3 "$WB/scripts/wb.py" resume --brief
python3 "$WB/scripts/wb.py" save --expect new \
  --goal 'Preserve a collected reward on reload' --done 'Fixed state transition' \
  --proof 'Focused test passed. Full run pending.' --next 'Test reload after leaving room' \
  --watch src/reward.gd --watch tests/reload.gd
```

Here and in other guides, set `WB` to the actual absolute skill directory before using examples. For updates replace `new` with the version returned by resume. Assistants in the same worktree and branch share this note. Pass only the four fields and relevant paths across isolated sessions. A clean watch list cannot prove that the environment or all dependencies are unchanged. Never paste raw user text or logs into a shell. Use short, safely quoted, non-sensitive notes. A conflict means another session saved first. Resume, reconcile and preserve their progress. A leftover lock may indicate a live writer. Do not remove it automatically.

The helper stores one private JSON file per branch inside the worktree's Git directory. Detached heads use the commit. It checks content only for explicitly watched regular files up to 16 MiB. A missing file can be watched for creation. Use 1–12 paths relative to the Git root. The checkpoint is local, untracked and lost with a removed worktree. For non-Git or shared work use the project's authorized handoff location or give the four lines in chat.
