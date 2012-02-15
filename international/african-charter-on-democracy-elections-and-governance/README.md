# Charte africaine de la démocratie, des élections et de la gouvernance

Reference text: an international instrument named by the Constitution (Préambule de la Constitution (constitution/preambule.md) : « CONSIDERANT notre attachement aux valeurs et principes démocratiques tels qu'inscrits notamment dans la Charte africaine de la démocratie, des élections et de la gouvernance du 30 janvier 2007 »). It is not this state's own
legislation; it is held here because the Constitution relies on it.

- Instrument: African Union; adopted at Addis Ababa on 30 January 2007 by the eighth ordinary session of the
  Assembly, in force 15 February 2012 (African Union treaty page).
- Text: the French text published by the African Union (au.int) as a page scan,
  <https://au.int/sites/default/files/treaties/36384-treaty-0034_-_african_charter_on_democracy_elections_and_governance_f.pdf>,
  retrieved 2026-12-10; sha256 of the PDF `ca5da0e59c746b715f1bfa5e2e53b8757d18d6fcb8dbebab5266ecf34f2230b4`.
  The scan has no text layer: it was read by OCR and proof-read against the page images; the proof-read
  transcription is `tools/constitution/acdeg-fr.txt`. Spellings are kept as printed (e.g. « putsh », « CHAPTIRE X »).
- Files: `preamble.md`, `art-001.md` to `art-053.md` (one per article, one paragraph per
  line), `closing.md` (the adoption clause), and `structure.md` (the chapter headings, each with the article it
  precedes). Every article from 1 to 53 occurs once and in order, and every word of the transcription is written.
- Reproduce: `python -X utf8 tools/constitution/intl_texts.py acdeg fr --repo .`
