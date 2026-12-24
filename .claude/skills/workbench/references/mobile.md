# iOS and hybrid delivery

Identify the live scheme from CI, build scripts and the project guide. Multiple project files can survive a rename. Check workspace versus project and whether source membership is generated. If a generator owns the project, change the source manifest and review the regenerated diff. Preserve unrelated bundle IDs, entitlements, signing and shared schemes.

## Native

- Identify the installed simulator runtimes and choose one available UDID. Reuse a healthy session. Use a separate temporary DerivedData directory only when builds conflict. Check the target configuration before treating a signing failure as a code defect.
- Reproduce on one deterministic fixture. Prefer accessibility identifiers and a short interaction trace over coordinate polling. Capture the starting screen and the first divergent state. After a failed tap, inspect focus, keyboard, sheet, permissions and animation before retry.
- For map or location features cover permission denied, approximate location, empty results and a stale response arriving after navigation. Use synthetic locations. Confirm layout on a compact phone and with larger text for layout changes.
- Check light/dark appearance and safe areas against the app's design system. Compare the native screen and the web simulator only if both are in scope.

## Capacitor or comparable wrappers

Confirm the web build output matches the configured native asset directory. Inspect the existing mobile build, sync and store validation scripts before running. Capture a before/after diff of generated native files. Verify one real native boundary such as permission prompts, back navigation, offline mode or deep links. Report browser, simulator and signed-device evidence separately. A release archive, upload and store submission are separate operations.
