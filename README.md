# Claude Workbench

[![Workbench tests](https://github.com/DreamprogramAkus/claude-workbench/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/DreamprogramAkus/claude-workbench/actions/workflows/tests.yml)

Resume a project or hand a task to another assistant without replaying an entire conversation. One portable skill works with Claude Code, Claude Duet, Codex and Antigravity.

- Answer a simple question from existing evidence. Go directly to the relevant code for a small fix.
- For a continuation, check the last verified result, changed files and review stops. Load a specialist or one relevant guide only when needed.
- Reuse active runs, limit noisy logs and pass concise evidence between assistants. Required checks and publishing permissions still apply.

## Install

Clone the repository and choose an install command below. Use Python 3.10+ with Git.

```sh
git clone https://github.com/DreamprogramAkus/claude-workbench.git
cd claude-workbench
```

No extra packages, hooks, background processes, credentials or model changes are needed. Choose the destinations you use.

| Destination | Command | How to start |
| --- | --- | --- |
| Claude Code | `python3 install.py` | Use `/workbench` in any project |
| Claude Duet | `python3 install.py --duet-zip workbench.zip` | In Settings → Skills, upload the ZIP and enable Workbench |
| Codex and Antigravity | `python3 install.py --target agents` | Use `$workbench` in Codex or `/workbench` in Antigravity |

Claude Code can also use the project skill directly inside this checkout. The installer puts personal copies under `~/.claude/skills/workbench` and `~/.agents/skills/workbench` respectively. The latter is shared by both local tools. Install it once. For one project use `--skills-dir "/path/to/project/.agents/skills"` or the equivalent `.claude/skills` path.

Add `--dry-run` to preview an install. Existing folders and archives are protected. To update a local copy, move the old folder outside the skill search path, install again and restore any private map. Copies and uploaded versions do not auto-update. The installer packages only the entry file, eleven guides and four scripts. It excludes personal maps, transcripts and caches. Duet archives use fixed timestamps and file modes so repeat builds on the same toolchain produce identical bytes.

### Example requests

- “Continue the next unfinished milestone. Stop at the playtest gate.”
- “Check what changed since the last pass. Reuse the existing run if it still applies.”
- “Hand this off with the goal, completed work, evidence and next check.”

For a chat or remote task without checkout access, use the latest verified handoff and available attachments. Uploading a skill does not give it access to another machine’s files or sessions.

## Keep context small

Set `WB` to the installed skill directory and run these examples inside a project.

```sh
WB="$HOME/.claude/skills/workbench"
python3 "$WB/scripts/wb.py" resume --brief
python3 "$WB/scripts/short.py" -- python3 -m unittest discover -s tests -v
```

Start with `--brief` when the checkout is unclear. It skips package discovery, shows up to three non-sensitive change samples, and keeps the branch, revision, counts, guide names and checkpoint drift. Use full `resume` for sibling branches, scripts, signals and the watch list. Neither runs package scripts.

[Save a checkpoint](.claude/skills/workbench/references/continuity.md#local-checkpoint) to share a short, versioned note across local assistants in the same Git worktree and branch. Changed watched files are detected even before commit. Check other inputs separately.

Already have the previous note in context? Use `resume --brief --known VERSION` with the version returned by the last save or resume. The report omits a repeated note only when its version, Git revision and watched files still match. It always shows change and conflict counts in Git projects. A changed input brings the note back for review.

### Check once, inspect later

`short.py` runs one noninteractive command directly and returns its exit status. A clean success shows the last 256 bytes. Failures and suspected errors keep up to 768 bytes around the first likely diagnostic and 1,024 trailing bytes. Zero counts such as “0 failed” are skipped when locating a diagnostic.

For an expensive run, keep the full combined stdout and stderr in a private log. On macOS or Linux, run this example from the checkout.

```sh
logs="$(mktemp -d)" && python3 "$WB/scripts/short.py" --log "$logs/tests.log" -- python3 -m unittest discover -s tests -v
```

The log path must be new. Keep it outside source control. No log is written by default. Excerpts can contain sensitive data and omit warnings. Use the full log for completion markers or an exhaustive review.

### What is measured

The test suite limits a Git pickup to four Git calls, down from seven. It also checks that matching notes stay out of repeated reports and that a failed command keeps its exit status. These checks measure local work and context size. Actual usage depends on the client, model and task.

## Private project map

Optionally add `references/projects.local.md` in a local skill copy. Git ignores it. Use a four-column Markdown table with backtick-quoted absolute or home-relative folders in the second column.

| Project | Folder | Specialist | Standing stops |
| --- | --- | --- | --- |
| Demo | `~/projects/demo` | web | Wait for owner review before deployment |

Brief pickup returns only matching rows, including parent folders and the main checkout of a linked worktree. Keep secrets out of notes and rows. Follow the current project’s instructions. Keep any local map separate from the Duet package.

## What it covers

| Guide | Decision it helps with |
| --- | --- |
| [Continuity](.claude/skills/workbench/references/continuity.md) | Which checkpoint is current, which evidence changed and what to do next |
| [Games](.claude/skills/workbench/references/games.md) | Which gameplay invariant, generated asset or rendered frame needs verification |
| [Web](.claude/skills/workbench/references/web.md) | Which locale, viewport or WebGL path might regress |
| [Mobile](.claude/skills/workbench/references/mobile.md) | Which scheme, simulator or hybrid build represents the actual app |
| [Research](.claude/skills/workbench/references/research.md) | Whether an experiment is comparable to its baseline |
| [Math](.claude/skills/workbench/references/math.md) | Whether a claim is proved, cited, computed or conjectured |
| [Fabrication](.claude/skills/workbench/references/fabrication.md) | Which measurements establish fit and which need a separate validator |
| [Services](.claude/skills/workbench/references/services.md) | How to test data access and event handling with isolated fixtures |
| [Media](.claude/skills/workbench/references/media.md) | How to check synchronization, translated captions and document exports |
| [Release](.claude/skills/workbench/references/release.md) | Which revision reached the remote, CI or deployment |
| [Audit](.claude/skills/workbench/references/audit.md) | How to distinguish installed files, active providers and observed usage |

## Offline checks

```sh
python3 "$WB/scripts/check.py" --help
python3 "$WB/scripts/audit.py" --project "$PWD"
```

`check.py` supports JSON translation parity, chronological split manifests, Godot log screening and STL dimensions. Each exits nonzero on a finding.

`audit.py` inventories local Claude definitions and selected configuration. Only `--usage-since YYYY-MM-DD` opts into aggregate analysis of local Claude transcripts from that UTC date. Keep reports private. The audit cannot measure Duet, Codex or Antigravity billing.

## Validate a checkout

Run `python3 -m unittest discover -s tests -v` with Git available. The suite uses disposable repositories, linked worktrees, simulated logs and miniature artifacts. It checks cross-install handoffs, output bounds, exit codes and package contents without calling models or live services.

[Claude Code](https://code.claude.com/docs/en/skills) · [Codex](https://developers.openai.com/codex/skills/) · [Antigravity](https://antigravity.google/docs/skills/)
