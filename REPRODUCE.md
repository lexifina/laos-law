# How this repository was made (Laos)

This file is written by the build on 2026-10-30, the day the source data was retrieved.

## Sources

| Source | Address | Retrieved | Licence |
| --- | --- | --- | --- |
| United Nations Treaty Collection (multilateral treaties deposited with the Secretary-General) | <https://treaties.un.org/> | 2026-10-30 | Facts only (treaty names, kinds of action, dates). |
| Wikidata | <https://www.wikidata.org/> | 2026-10-30 | CC0 1.0 |
| WIPO Lex member profile | <https://www.wipo.int/wipolex/en/members/profile/LA> | 2026-10-30 | WIPO content: CC BY 4.0 (https://www.wipo.int/web/terms-of-use); only facts copied |
| Lao Official Gazette, list of all laws | <https://laoofficialgazette.gov.la/> | 2026-10-30 | Facts only (title, number, dates, responsible body); no law text copied. The sheet is the "all laws" list the Gazette home page links to. |

Every word of law in this repository comes from these sources. Lexifina reads them and records each act's dated versions, and the laws that made each change, in one corpus file. This repository is built from that file.

## What is in it

| Act | Title | Versions | Span |
| --- | --- | ---: | --- |
| `treaties` | Treaty actions of Laos (UN Treaty Collection): signature, ratification, accession | 43 | 1950-05-17 to 2019-09-26 |
| `legal-system` | Legal system of Laos: open facts from Wikidata | 1 | 2026-10-20 to 2026-10-20 |
| `catalogue` | Catalogue of laws of Laos recorded by WIPO Lex (title, date, link only; no law text) | 26 | 1990-03-27 to 2023-11-20 |
| `wipo-treaties` | Treaty actions of Laos recorded by WIPO Lex (facts only; no treaty text) | 42 | 1952-02-28 to 2026-07-14 |
| `catalogue-gazette` | Catalogue of the current laws of Laos listed by the Lao Official Gazette (title, number, date, gazette date; no law text) | 114 | 1998-10-10 to 2025-06-26 |

The build made 235 commits:

| Commits | Kind |
| ---: | --- |
| 5 | first version of an act |
| 230 | one law on its in-force day |
| 0 | changes no amendment note explains, credited to the publisher |

Other counts:
- 0 commits on the branch `future`: laws not yet in force on 2026-10-30.
- 14 commits dated 1 January 1970: in force before 1970, with the real day in their `In-force` trailer.
- 234 laws in the record.
- 457 tags.

## Dates

Each commit is dated at noon (Asia/Vientiane) on the day the change took effect. The other dates, enacted and published, are trailers.

When a law gives no date of its own, the default rule applies: No single commencement rule is applied: each version is dated by the event date its source records (treaty action date, last-modified day of a Wikidata item, or the compilation date of the Senate edition). https://treaties.un.org/

## How the history is built

`tools/build.py` turns the corpus into this history in one pass: one commit per law, on the day it took effect. The same corpus always gives the same commit hashes. `tools/check_repo.py` reads every version back from git and compares it with the corpus. `tools/on.py` shows the law as it stood on any date. The corpus format is described in `tools/SCHEMA.md`.

- Corpus: sha256 `3a70a563f1c6dd0bc50f92ce9d7fea00e755fc2623b1bf14be6f60f42e5c6fb6` (374097 bytes).
- Builder blob hashes (`git hash-object`): `build.py` `a4faa25af85facb64b956b372f6b528aafdd7ec1`, `check.py` `3e59cb6f05eccb94a9ec14431a7f6781221e83ef`, `on.py` `644a6c0857fbcc72562032b58d57aa113fee0641`.
- Python 3.12.10; git version 2.46.0.windows.1.

## Checks

Not yet run for this build.

No second build of this corpus has been compared yet.

## Decisions made by hand

- Treaty actions are dated by the action date shown in the UN Treaty Collection; each date is one version credited to a law key untc-<date>.
- Signature, ratification, accession (a), succession (d), acceptance (A), approval (AA) and formal confirmation (c) are copied as the Treaty Collection records them, under the participant name it uses.
- The legal-system act is a single snapshot of Wikidata facts dated by the item own last-modified day, as the oldest version available.
- WIPO Lex: 26 laws from the member profile dated by the date WIPO Lex records (promulgation, entry into force, commencement, adoption, in that order); 8 laws with no recorded date are left out. Treaty actions: 51. Titles, dates and links only; no text. WIPO Lex gives some laws only 'January 1' of a year, a placeholder rather than a known date.
- Lao Official Gazette list of all laws: 182 laws (the 2025 Constitution, laws and amending laws) with number, date of the law and Gazette publication date, dated by the date of the law. 2 rows without a parsable date or number were left out. Lao titles are copied as listed. No law text and no OCR.

## What AI did and did not do

The scripts that read the sources and build this repository were written by Claude Code running Claude Opus 5.5 (`claude-opus-5-5`) under Lexifina's direction.

No model wrote, translated or corrected legal text. No model runs at build time. Every word of law in this repository comes from the official sources above.

The commit messages are written by `build.py` from the source data.

Model use at data-build time:
- none

## Law text (added 2026-11-26)

`tools/acquire/` holds the scripts that added the act texts: `ltp_fetch.py` (Lao Trade Portal list, pages and PDFs, 4 requests in flight), `crawl_index.py` and `gz_fetch.py` (Lao Official Gazette index and PDFs, 3 in flight), `na_media.py` and `na_fetch.py` (National Assembly PDFs), `make_corpus.py` (text layer, quality gate, article split) and `commit_acts.py` (one commit per act with git fast-import). The layout is in [`STRUCTURE.md`](STRUCTURE.md).

- Text: PyMuPDF reads each PDF's text layer. A PDF with less than about 150 characters a page is a scan and is not used. Lao text is used only when no combining mark stands without a base letter, Pali-only letters are under 0.05%, and the vowels ຸ/ູ make up more than 0.6% of Lao letters (a glyph map that drops them fails); otherwise it is held. No OCR, no model.
- Articles: lines beginning `Article N` (English) or `ມາດຕາ N` (Lao); the longest chain of rising numbers from article 1 is taken, so a table of contents is passed over. Text before Article 1 is `preamble.md`; an act with no such chain is kept whole as `text.md`. Page-number lines are dropped; nothing else is changed.
- Dates: each act on the date its source lists, noon Asia/Vientiane, with `In-force-basis:` saying so; the author is the act.
- The Gazette and Trade Portal copies of one act are merged by kind, date and number; a few acts may still appear twice under different numbers.
- Legacy-font conversion (added 26 November 2026): a Lao PDF that fails the text check is read again by `lao_font_fix.py`. Many Lao PDFs set in Saysettha OT or Phetsarath OT carry a ToUnicode map written as if the glyphs were in Unicode order, so the letters come out shifted. For each embedded Type0 font whose own cmap covers Lao, the ToUnicode map is rebuilt from that cmap (alternate and ligature glyphs through the font's GSUB table); a pre-Unicode font is matched only where a glyph outline is identical to a Lao Unicode glyph. The text is accepted only when every Lao glyph of the repaired fonts is accounted for, no pre-Unicode font text is left, and the repaired text passes the same text check; 23 acts passed. Check against an independent Unicode copy: the Law on Multimodal Transport (No. 28/NA, 18 December 2012; Lao Trade Portal PDF, held because its number line is set in the pre-Unicode font) against the Wikisource transcription of the same law: 95.4% of the converted Lao letters align with the transcription, against 7.2% for the PDF's own text layer, and the remaining differences are the transcription's spelling variants and typing slips and its numbers written out in words. The fonts' cmaps are the publisher's own; no model, dictionary or OCR is used.
- WIPO Lex (added 26 November 2026): `wipo_fetch.py` reads the 34 Laos entries of the WIPO Lex member profile and their PDFs (1 request in flight); `wipo_corpus.py` takes the English PDFs with a text layer for 13 acts that no official publisher here gives in English, dated by the date of the act as WIPO Lex records it and the text confirms (the Law on Enterprises 2005 is held: WIPO Lex's date and the text disagree). The Constitution's Constitute Project layout is read from its text column only (margin topic labels, headers and the topic index are left out). All of WIPO Lex's Lao PDFs for Laos are scans.
- Lao Wikisource (added 26 November 2026): `ws_fetch.py` reads the wikitext of the 150 Lao law pages on wikisource.org (1 request in flight); `ws_corpus.py` takes a page only when no official Lao text of the act is held and the law's own text states the date in the page title (the page's heading line, which repeats the title, does not count; dates written in words are read too). Wiki markup and the page's outline lines are removed; the transcription's dropped spaces and numbers written in words are kept. One page passed on that rule (the Law on Drugs and Medical Products, signed 8 April 2000). Dating by the Wikisource page heading when the law's text states no date was approved on 26 November 2026 (`In-force-basis: Lao Wikisource page heading (law text states no date)`): 130 more were taken. A page is skipped when its heading date differs from its title, when its text states another date of the same year, when the Gazette list or a held act gives the same title another date within a year, when it cannot be told apart from a held act of the same date, or when official Lao text of the act is held; 18 pages were skipped. Of the 131, 23 add Lao text to an act held in English; the matching is by date and Lao title (and, for acts held only from WIPO Lex, a short table of Lao title words checked by hand in ws_corpus.py).

## More texts and the Gazette's catalogue (added 2026-11-27)

The scripts are in `tools/acquire/`; every source was read at 1 request in flight, about 1 s apart, and a 403 or 429 would have stopped the run (none came).

- FAOLEX: `faolex_fetch.py` takes the 441 FAOLEX records whose address ends in `-lao` from FAOLEX's public sitemaps (policies, strategies and plans skipped by their address), then their PDFs. `faolex_corpus.py` takes a record when its title names a kind of legal act (the kind named first: a regulation implementing a decree is a regulation; notices, contracts, plans and policies are left out unless the title opens with a kind of act), FAOLEX records a full day for it, and its PDF has a text layer that passes the text check of `make_corpus.py` (English, Lao, or French by a word count). A layer whose lines are more than 30% fragments of three characters or fewer is held as too garbled. It is dated by FAOLEX's date of the text, or by the calendar day of FAOLEX's entry-into-force note when it gives one. A record matching an act on record (same number and date, or same kind, year and number, or same day and similar title words) adds only a language the act lacks; an official copy always wins. 205 acts or languages were taken. Two later checks (`faolex_promul_fix.py`, `faolex_dupscan.py`, `faolex_dupscan2.py`) found acts filed under the number of their promulgating presidential decree and copies of acts already on record; they were fixed by appended `Kind: correction` commits (`correct_paths.py`, plans in `tools/acquire/faolex/corrections*.json`), and `faolex/overrides.json` keeps later runs on the corrected paths.
- Bank of the Lao PDR: `bol_list.py` reads the Bank's lists of laws, decrees, decisions, provisions, rules, prudential regulations, orders, instructions and replaced acts (Lao and English menus, paged); `bol_fetch.py` reads the first 128 KB and last 64 KB of each PDF (HTTP Range) and fetches in full only those with a font object (the others are scans); `bol_corpus.py` takes those whose text passes the same check (with the same legacy-font repair), dated by the date the Bank lists. The host sends an incomplete certificate chain, so the certificate is not verified for it. 7 acts or languages were taken.
- Lao Securities Commission Office, Ministry of Industry and Commerce, Food and Drug Department: `misc_fetch.py`, `fdd_fetch.py` and `simple_corpus.py`; 1 acts, most from the Securities Commission through the legacy-font repair.
- Lao Wikisource: the 2003 Constitution, held before for a check by hand, is taken: the page title's day (6 May 2003) is the day the Lao Official Gazette lists for that revision.
- Gazette catalogue: `gazette_catalogue.py` writes `gazette-index/`, one file per act of the Lao Official Gazette's list of published acts (1,552 acts; orders left out, as many are individual measures), one commit per day of acts (1,054 commits), dated by the date of the act the Gazette lists. Facts only; the Gazette's Lao PDFs are scans (a sample of 25 had no text layer) and are not OCR'd.
- Customs Department: its public list shows only 7 rows; none passed.
