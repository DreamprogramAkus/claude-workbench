# Claude Workbench

One Claude Code skill for picking up work, verifying it and shipping the right revision. Start with `/workbench` and an ordinary request. The entry point selects from eleven short guides. Three offline Python tools handle the repetitive checks.

```text
/workbench Continue the next incomplete milestone. Stop at the playtest gate.
/workbench Fix the French copy and check the English and Chinese routes.
/workbench Compare this experiment to the locked baseline. Keep the paper ledger untouched.
/workbench Fix CI for this branch, push the fix and verify the new run.
/workbench Audit my installed skills. Skip session history.
```

## Start in one project

Clone or download this repository. Open Claude Code inside the checkout to use the project skill. To use it in an existing project for a single session, run this from that project with the actual path to your clone.

```sh
claude --add-dir "/path/to/claude-workbench"
```

This adds the checkout to that session's accessible directories. To copy the skill for all projects instead, run these commands from the clone.

```sh
python3 install.py --dry-run
python3 install.py
```

Start a fresh Claude Code session and type `/workbench`. The installer needs Python 3.10+ and copies only the skill, references and helpers into `~/.claude/skills/workbench`. It refuses to overwrite an existing installation. For a project copy pass `--skills-dir "/path/to/project/.claude/skills"`. Choose one installation method. Copies are independent of future pulls. To update or remove a copy, move that skill folder outside the skills directory, preserving any edits, then install the revision you want.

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

## Add your own project map

Create `references/projects.local.md` in the skill folder to map your folders to specialist skills and standing stops. Git ignores it. The skill reads it when present and works without it.

## Inspect without a model call

Set the path to the skill in the copy you chose. Run the commands in the target workspace.

```sh
WB="$HOME/.claude/skills/workbench"
python3 "$WB/scripts/wb.py" resume
python3 "$WB/scripts/audit.py" --project "$PWD"
python3 "$WB/scripts/check.py" --help
```

`resume` summarizes one checkout, its branch, sample changes, sibling branches, guide files, package scripts and the last local checkpoint. It looks one directory deep and never runs a package script. Follow the [checkpoint example](.claude/skills/workbench/references/continuity.md#local-checkpoint) to save a note. Content hashes detect changes even before commit. A version check prevents two sessions from silently overwriting each other's notes.

`check.py` supports JSON translation parity, chronological split manifests, Godot log screening and STL dimensions. Each check exits nonzero on a finding. They supplement project tests and human review.

`audit.py` reads definition metadata and selected configuration locally. Passing `--usage-since YYYY-MM-DD` explicitly opts into local transcript analysis from that UTC date. Keep detailed output private. The scripts make no network requests. No background service, settings rewrite, hooks, provider credentials or extra Python packages are required. Existing specialist integrations remain independent.

## Validate a checkout

Run `python3 -m unittest discover -s tests -v` with Git available. The tests create disposable repositories, linked worktrees, synthetic logs and miniature artifacts. They do not call a model or use a live service.

[Claude Code skill documentation](https://code.claude.com/docs/en/skills)
