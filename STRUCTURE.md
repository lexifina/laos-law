# Structure

Every act has one folder; every article of the act is one file in it. Folders are grouped by the kind of act and then by year, so no folder holds more than a few hundred entries.

| Folder | What it holds | Path pattern | Example |
| --- | --- | --- | --- |
| `constitution/` | The Constitution (ລັດຖະທຳມະນູນ), one folder per revision | `constitution/<year>/` | `constitution/2015/` |
| `codes/` | The codes (ປະມວນກົດໝາຍ) | `codes/<code>/` | `codes/civil-code/`, `codes/penal-code/` |
| `laws/` | Laws of the National Assembly (ກົດໝາຍ) | `laws/<year>/<number>-<slug>/` | `laws/2016/13-product-quality/` |
| `presidential-edicts/` | Presidential edicts (ລັດຖະບັນຍັດ) | `presidential-edicts/<year>/<number>-<slug>/` | |
| `decrees/` | Decrees of the Government or the Prime Minister (ດຳລັດ) | `decrees/<year>/<number>-<slug>/` | `decrees/2019/21-environmental-impact-assessment/` |
| `decisions/` | Decisions (ຂໍ້ຕົກລົງ) of the Prime Minister, ministers and the Bank of the Lao PDR | `decisions/<year>/<number>-<slug>/` | |
| `instructions/` | Instructions (ຄຳແນະນຳ) | `instructions/<year>/<number>-<slug>/` | |
| `orders/` | Orders (ຄຳສັ່ງ) | `orders/<year>/<number>-<slug>/` | |
| `regulations/` | Regulations and rules (ຂໍ້ກຳນົດ, ຂໍ້ບັງຄັບ) | `regulations/<year>/<number>-<slug>/` | |
| `catalogue-gazette/`, `catalogue/`, `treaties/`, `wipo-treaties/`, `legal-system/` | Catalogue and treaty facts (no law text), unchanged from the first build | | |
| `data/` | Tables: every act and its sources, and what was held back | | |
| `tools/` | The scripts | | |

`<year>` is the year of the act's date; `<number>` is the act's number as its title gives it (`13`, `01-98`); when the source gives no number, the month and day of the act stand in (`11-15`). `<slug>` is a few words of the English title.

Inside an act folder:

- `preamble.md`: everything before Article 1 (the promulgating decree, the heading, the recitals).
- `article-001.md`, `article-002.md`, ...: one file per article (ມາດຕາ), with any part or chapter heading that opens it.
- `text.md`: the whole text, when the source has no article headings that can be found.
- `en/`: the English translation published beside the Lao text, split the same way. An act that has only an English translation on record has only `en/`.

Lao text is in the act folder itself; English is always under `en/`.

## Commits

One commit per act version, dated noon Asia/Vientiane on the act's date (the date the source lists; neither source records a separate commencement day), with `In-force:` and `In-force-basis:` trailers. The commit's author is the act itself (its Lao title, with an address that cannot exist); the committer is Lexifina.

## Text

Only text layers published by the sources are taken. Scanned PDFs without a text layer are not OCR'd; they are listed in `data/held.csv`. Lao PDFs whose text layer is broken (legacy non-Unicode fonts, or Unicode fonts whose glyph map drops or shifts vowel marks) are held the same way, because their text is not a faithful copy, unless the fonts embedded in the PDF account for every Lao glyph: then each glyph is read through the embedded font's own cmap (`tools/acquire/lao_font_fix.py`, a fixed glyph-to-Unicode mapping, not OCR), and the commit carries `Text-source: legacy-font conversion`.

Where no official publisher gives a text layer, a secondary copy may be used (so far English translations from WIPO Lex, and the 2015 Constitution from the Constitute Project via WIPO Lex); its commit carries `Source-status: secondary copy (<source>, <URL>)`. An official copy of the same version always wins.
