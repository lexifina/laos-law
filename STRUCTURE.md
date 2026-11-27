# Structure

Every act has one folder; every article of the act is one file in it. Folders are grouped by the kind of act and then by year, so no folder holds more than a few hundred entries.

| Folder | What it holds | Path pattern | Example |
| --- | --- | --- | --- |
| `constitution/` | The Constitution (ລັດຖະທຳມະນູນ), one folder per revision | `constitution/<year>/` | `constitution/2003/`, `constitution/2015/` |
| `codes/` | The codes (ປະມວນກົດໝາຍ) | `codes/<code>/` | `codes/civil-code/`, `codes/penal-code/` |
| `laws/` | Laws of the National Assembly (ກົດໝາຍ) | `laws/<year>/<number>-<slug>/` | `laws/2016/13-product-quality/` |
| `presidential-edicts/` | Presidential edicts (ລັດຖະບັນຍັດ) | `presidential-edicts/<year>/<number>-<slug>/` | |
| `decrees/` | Decrees of the Government or the Prime Minister (ດຳລັດ) | `decrees/<year>/<number>-<slug>/` | `decrees/2019/21-environmental-impact-assessment/` |
| `decisions/` | Decisions (ຂໍ້ຕົກລົງ) of the Prime Minister, ministers and the Bank of the Lao PDR | `decisions/<year>/<number>-<slug>/` | |
| `instructions/` | Instructions (ຄຳແນະນຳ) | `instructions/<year>/<number>-<slug>/` | |
| `orders/` | Orders (ຄຳສັ່ງ) | `orders/<year>/<number>-<slug>/` | |
| `regulations/` | Regulations and rules (ຂໍ້ກຳນົດ, ຂໍ້ບັງຄັບ, ລະບຽບ) | `regulations/<year>/<number>-<slug>/` | |
| `resolutions/` | Resolutions (ມະຕິ) | `resolutions/<year>/<number>-<slug>/` | |
| `ordinances/` | Royal ordinances of the Kingdom of Laos (before 1975), in French | `ordinances/<year>/<number>-<slug>/` | `ordinances/1949/34-n-regime-peche/` |
| `gazette-index/` | Catalogue of the acts published in the Lao Official Gazette: one file per act with its Lao title, kind, responsible body, dates and the links to the Gazette's record and PDFs (no law text: most of the PDFs are scans) | `gazette-index/<kind>/<year>/gazette-<id>.md` | `gazette-index/decisions/2026/gazette-2661.md` |
| `catalogue-gazette/`, `catalogue/`, `treaties/`, `wipo-treaties/`, `legal-system/` | Catalogue and treaty facts (no law text), unchanged from the first build | | |
| `data/` | Tables: every act and its sources, and what was held back | | |
| `tools/` | The scripts | | |

`<year>` is the year of the act's date; `<number>` is the act's number as its title gives it (`13`, `01-98`); when the source gives no number, the month and day of the act stand in (`11-15`). `<slug>` is a few words of the English title; for an act listed only with a Lao title, the English for its kind and for the title's words found in a fixed glossary (`tools/acquire/lao_slug.py`).

Inside an act folder:

- `preamble.md`: everything before Article 1 (the promulgating decree, the heading, the recitals).
- `article-001.md`, `article-002.md`, ...: one file per article (ມາດຕາ), with any part or chapter heading that opens it.
- `text.md`: the whole text, when the source has no article headings that can be found.
- `en/`: the English translation published beside the Lao text, split the same way. An act that has only an English translation on record has only `en/`.
- `fr/`: the French text, for acts of the colonial and royal periods (from FAOLEX).

Lao text is in the act folder itself; English is always under `en/`, French under `fr/`.

## Commits

One commit per act version, dated noon Asia/Vientiane on the act's date (the date the source lists; the sources record no separate commencement day, except where FAOLEX's note on entry into force gives a calendar day), with `In-force:` and `In-force-basis:` trailers. Acts dated before 1970 are stamped 1970-01-01 (git cannot store earlier dates), with the real day in the subject and in `In-force:`. The commit's author is the act itself (its Lao title, with an address that cannot exist); the committer is Lexifina. `gazette-index/` has one commit per day of acts, credited to a record named for that day. A path filed by mistake is fixed by an appended commit with the trailer `Kind: correction`; history is never rewritten.

## Text

Only text layers published by the sources are taken. Scanned PDFs without a text layer are not OCR'd; they are listed in `data/held.csv`. Lao PDFs whose text layer is broken (legacy non-Unicode fonts, or Unicode fonts whose glyph map drops or shifts vowel marks) are held the same way, because their text is not a faithful copy, unless the fonts embedded in the PDF account for every Lao glyph: then each glyph is read through the embedded font's own cmap (`tools/acquire/lao_font_fix.py`, a fixed glyph-to-Unicode mapping, not OCR), and the commit carries `Text-source: legacy-font conversion`.

Where no official publisher gives a text layer, a secondary copy may be used (English translations from WIPO Lex; the 2015 Constitution from the Constitute Project via WIPO Lex; Lao transcriptions from Lao Wikisource, among them the 2003 Constitution; English, Lao and French texts from FAOLEX, FAO's legislative database); its commit carries `Source-status: secondary copy (<source>, <URL>)`. An official copy of the same version always wins. Many FAOLEX PDFs are scans that carry FAOLEX's own OCR text layer: that text is taken as published, tagged `Text-source: publisher OCR`, and may hold OCR errors; a layer too garbled to stand for the act (more than 30% of its lines fragments of three characters or fewer) is held.
