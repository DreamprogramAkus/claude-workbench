# Audit with minimal disclosure

Inventory only on request. From the skill directory use `python3 scripts/audit.py --project "/path/to/project"`. Repeat the project flag for additional known roots. The default reads skill definitions, plugin registry, manifests and enablement flags. It never reads sessions by default. Use `--details` locally for the per-definition list and repeated names. Keep reports separate from source control.

## Interpret the categories

- Personal and project counts refer to immediate skill folders. Synced copies are on disk. Installed plugin flags come from user settings and local overrides. Check `claude plugin list --json` and the current skill picker for effective availability in a specific client and project.
- Plugin counts use standard folders and explicit manifest paths. Extra files include examples or alternative layouts. Inactive historical cache versions and marketplace catalogs are excluded. Built-ins without on-disk definitions, additional directories, enterprise, project overrides and remote-only skills may differ.
- Exact byte matches cover only SKILL.md. Two versions may depend on different helpers. Repeated names can be distinct namespaced skills. Avoid deleting or disabling anything on a count alone.

## Optional usage baseline

With permission to inspect recent Claude work, add `--usage-since YYYY-MM-DD` in UTC. The tool streams top-level local project logs, skips subagent logs, deduplicates event UUIDs and counts same-path/offset/limit reads within each log. It returns aggregate counters and skill names. Details add anonymous numbered project rows. The files themselves contain private work. Never copy transcripts into a repository or a report.

Compare similar tasks per session or completed milestone. Repeated reads can be justified after edits, and error results can be expected negative tests. Count inspected artifacts, completed checks and corrections alongside calls and compactions. Explicit Skill calls miss automatic context and direct file reads. Never convert counts to invented savings.

## High-yield fixes

Check the first shell startup error before blaming missing tools. Compare a clean shell with the login shell, check command locations, and treat unresolved package-manager conflicts as a separate repair. Check index health once per checkout. Prefer a single design or planning workflow where providers overlap. Propose reversible settings changes separately. Never remove a user's existing integrations as a side effect of an audit.
