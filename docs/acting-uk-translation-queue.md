# Incremental translation queue (preview only)

Run from the checkout root:

    python3 scripts/i18n/translation_queue.py . --manifest scripts/i18n/pilot-manifest.json --summary

Omit `--summary` to get the pending page/locale pairs. Use the same input
representation for editorial review and subsequent detection: the canonical
HTML in this branch. Do not mix raw-source fingerprints with deployed HTML
transformed by a different build pipeline.

Changes are detected by the HTML content, not just sitemap timestamps.
`missing` has no review record. `stale` has a record for other source bytes.
`needs_review` is a translation draft for the current revision.
`current` means the manifest records that revision as reviewed, **not** that
the translation is automatically deployable. The current pilot is not live.
Keep the workspace and publication gates separate. Fingerprinting the entire
page favours safety: a template edit can legitimately force re-review of
several pages. A future renderer can separate prose fingerprints from
layout fingerprints only after testing that no visitor-facing text is missed.

This produces a report, not new translations. The isolated preview CI exports it
separately from the preview. English publishing does not consume it. Automation
must not count work as done until it has real target text and a reviewed source
version. Proper nouns, credit, historical dates, price and deadline semantics,
casting eligibility, accessible venue claims and official links need review.
Do not expose draft or stale translations in sitemaps or language selectors.

## Candidate offline models

Google MADLAD-400 3B covers all targets and publishes Apache 2.0 weights, but
its full-precision Safetensors alone is 11.8 GB; do not assume a small hosted
runner can benchmark it unchanged.
https://huggingface.co/google/madlad400-3b-mt
https://huggingface.co/google/madlad400-3b-mt/blob/main/model.safetensors

Meta M2M100 418M is smaller and lists the seven target languages (use model
code zh for the zh-cn candidate and explicitly review Simplified characters).
It merits an offline quality and throughput test, not automatic selection.
https://huggingface.co/facebook/m2m100_418M

Benchmark each option with the two already-reviewed calendar items and a
representative newsroom/casting sample per language. Compare output with
the hand-reviewed references, score factual preservation before fluency,
time end-to-end CPU throughput against 70 article translations a day, and
record model/version/licence. No such inference benchmark has run yet.
