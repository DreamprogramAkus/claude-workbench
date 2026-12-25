# Media, documents and exports

## Footage and captions

Make a small input map by speaker, duration, language and destination. Keep originals untouched. Inspect timestamps, frame rate, rotation, sample rate and channel layout. Match each source recording to its speaker before cutting. Align a clear consonant or transient near the beginning and compare a second anchor near the end. Correct constant offset separately from accumulating drift. Check intermediate sync on long takes.

For translations, preserve speaker changes, names, numbers, pauses and tone. Check subtitle boundaries, reading time, two-line wraps, accents and CJK font coverage. Review first, middle and last frames, plus each cut. Inspect actual streams and duration after muxing. Provide switchable versus burned-in captions according to the request. Before planning to burn captions or draw text with ffmpeg, run `ffmpeg -hide_banner -filters` and look for `subtitles` and `drawtext`. Many builds omit both. If they are missing, render the text in Remotion or the editor, or mux a switchable track. Use approved source assets and keep publishing separate from export.

For Remotion work, test the composition at the target frame rate and inspect transition frames, safe areas and deterministic input props before a full render.

## Reports, spreadsheets and decks

Choose one available format specialist. Preserve source values and distinguish measured results from projections. Recalculate formulas and reconcile a sample from source to total. Check locale-specific dates, decimal separators, currency labels and exported pagination. Render pages or slides and inspect truncation, missing characters and unreadable chart labels. For bilingual material compare headings and numerical claims across languages. Deliver only the requested outputs.
