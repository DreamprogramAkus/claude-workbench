# Web, localization and interactive 3D

Determine whether the target is the main site, an embedded demo or a separate package. Use lockfiles and the nearest package scripts. Inspect lifecycle scripts before running. An asset preparation step can overwrite hand edits. Reuse the existing dev server after confirming its root and port.

## Design iteration

Capture the relevant existing viewport and state. Identify the highest-impact issue in hierarchy, alignment, contrast, typography, image crop, interaction or content. Use existing design rules or one available specialist such as impeccable. Make one coherent pass and compare evidence. Check narrow and wide widths, keyboard navigation, focus, reduced motion and a loading or error state when applicable. Avoid redoing unaffected pages.

## EN, FR and ZH

Trace one content key through locale data, route builder, rendered component and metadata. Check headings, navigation, labels, alternate text, language attributes, dates, links, contact targets, social metadata and embedded demos wherever affected. Preserve product names. Inspect French wrapping, Chinese line breaks and missing glyphs at phone width. Switch locale on a deep link and reload it. A removed URL can survive in a sitemap or a static fallback.

For matching JSON dictionaries run `python3 "$WB/scripts/check.py" locales en.json fr.json zh.json`. It checks nested keys, list positions, duplicate keys, blank strings, value types and common placeholders. It cannot judge translation or full ICU plural rules. For typed dictionaries or HTML, use native checks and compare rendered paths instead of creating a second translation system.

## WebGL

Distinguish vanilla Three.js from React Three Fiber. Reuse the active renderer. Inspect model size, draw calls, texture dimensions, loading behavior, camera framing and mobile GPU cost. Use a fixed route and device class to measure before and after. Verify resizing, route teardown and canvas fallback. Check compressed asset decoders on the deployed base path. A successful TypeScript build leaves those questions open.
