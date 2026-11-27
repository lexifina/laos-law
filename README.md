# Laos: law history in git

<picture>
<source media="(prefers-color-scheme: dark)" srcset="data/effort-dark.svg">
<img alt="Lao law in this repository: what it holds, changes by the year they took effect, completeness against the official sources, and the correctness of what is held" src="data/effort-light.svg" width="880">
</picture>

Laos's law as a git history, on the design every country here shares: one file per entry, one commit per version on the day it took effect, and the record that made each change as the commit's author. It holds the text of 720 acts, one file per article, beside catalogues of the acts of Laos and Laos's actions on treaties. `git blame` names the day's record behind every line; `git log` lists every entry for a law or a treaty; picking a date gives the record as it stood that day.

Part of [lexifina/global-law](https://github.com/lexifina/global-law), one git history for every country's law: this is Laos's national law, which global-law reads at `laos/national/acts/`.

**What is in it now:** the text of 720 acts, 30,127 files, dated 1927 to 2026: the Constitution as revised in 2003 (Lao) and as amended in 2015 (English) in [`constitution/`](constitution/), the Civil Code and the Penal Code in [`codes/`](codes/), 238 laws in [`laws/`](laws/), 82 decrees, 5 presidential edicts, 185 decisions, 131 instructions, 36 orders, 37 regulations and 1 resolutions, and royal ordinances of the Kingdom of Laos, each in its folder by year ([`STRUCTURE.md`](STRUCTURE.md)). 308 acts are in Lao, 492 have an English translation (under `en/`) and 9 a French text (under `fr/`); 345 acts hold a secondary copy (Lao Wikisource, WIPO Lex or FAOLEX, tagged `Source-status: secondary copy`) and 24 were read through a legacy-font conversion of the publisher's PDF (tagged `Text-source: legacy-font conversion`). [`gazette-index/`](gazette-index/) catalogues the 1,552 acts on the Lao Official Gazette's list of published acts (title, kind, dates and links; no text). The other catalogues are unchanged: [`catalogue-gazette/`](catalogue-gazette/README.md) lists the 182 current laws on the Gazette's list of laws, [`catalogue/`](catalogue/README.md) 26 WIPO Lex entries, [`treaties/`](treaties/README.md) and [`wipo-treaties/`](wipo-treaties/README.md) Laos's treaty actions. [`data/acts.csv`](data/acts.csv) lists every act and its sources; [`data/held.csv`](data/held.csv) the 1012 acts held back.

**What is missing, and why.** Only text layers in published PDFs are taken; nothing is OCR'd. The official Lao text of the Constitution (1991, 2003, 2015 and 2025 editions, on the Lao Official Gazette, the National Assembly and WIPO Lex) and most Lao originals are scans with no text layer; the 2003 Constitution is here in Lao from the Lao Wikisource transcription, and the 2015 one in English. FAOLEX's scanned PDFs carry FAOLEX's own OCR text layer, which is taken as published (tagged `Text-source: publisher OCR`; it holds OCR errors) unless it is too garbled to use. Lao PDFs set in Saysettha OT or Phetsarath OT whose text layer maps the letters wrongly are read again through the cmap of the font embedded in the same PDF ([`tools/acquire/lao_font_fix.py`](tools/acquire/lao_font_fix.py)); those set in the pre-Unicode Saysettha Lao font, or with any glyph the font cannot account for, are still held and listed in `data/held.csv`.

Each entry is one file: `catalogue-gazette/law-2013-12-24-43.md` is the Labour Law (amended), No. 43 of 24 December 2013, and `catalogue-gazette/law-2025-03-20-77.md` the Constitution as revised in 2025, No. 77; `catalogue/law-22043.md` is WIPO Lex's entry for the Constitution. Each UN treaty is one file named from its number in the UN Treaty Collection: `treaties/treaty-iv-4.md` is the International Covenant on Civil and Political Rights (IV-4).

The records are in English, except the titles and responsible bodies in `catalogue-gazette/`, which are in Lao as the Gazette lists them.

## Questions as git commands

| Question | Command |
| --- | --- |
| Every action Laos took on the International Covenant on Civil and Political Rights | `git log -p --word-diff -- treaties/treaty-iv-4.md` |
| Which action wrote each line? | `git blame treaties/treaty-iv-4.md` |
| Every version of the Covenant's record, with the day of each | `git log --format="%h %(trailers:key=In-force,valueonly,separator=) %an" -- treaties/treaty-iv-4.md` |
| The record as it stood on 1 January 2005 | `python tools/on.py 2005-01-01 treaties treaty-iv-4` |

**Outside git**, we also host this record publicly, for free:

- **[Ask Claude about Laos](https://global-law.lexifina.com/v1/try_claude?country=laos)**: opens Claude with a first question ready.
- **[Ask ChatGPT](https://global-law.lexifina.com/v1/try_chatgpt?country=laos)**: the same question in ChatGPT.
- **[Search Laos's record on our site](https://lexifina.com/law?country=laos&q=%E0%BB%81%E0%BA%AE%E0%BA%87%E0%BA%87%E0%BA%B2%E0%BA%99)**: a search for "ແຮງງານ" (labour) in its catalogue of titles, no account needed.
- **[Developer REST API](https://global-law.lexifina.com/v1/search_law?query=%E0%BB%81%E0%BA%AE%E0%BA%87%E0%BA%87%E0%BA%B2%E0%BA%99&jurisdiction=laos)**: the same search as JSON, with no key. See the [documentation here](https://lexifina.com/api/global-law).

Both assistants read the record through the free Global law connector (MCP, `https://global-law.lexifina.com/mcp`); the first time, the chat gives you the link that adds it. Ask in Lao or in English.

**Host it yourself easily.** All it takes is git and Python, and the tools run on your machine:

```sh
git clone --depth 1 https://github.com/lexifina/global-law && cd global-law
python3 tools/countries.py add laos/national/acts
python3 tools/law.py show 2026-01-01 laos/national/acts/treaties/treaty-iv-4.md
```

Opened in Claude Code, Cursor, VS Code or Codex, the clone also starts a local MCP server with the same tools ([MCP.md](https://github.com/lexifina/global-law/blob/main/MCP.md)).

## Dates

Each commit is dated at noon, Asia/Vientiane, and carries its day in its `In-force:` trailer:

- for the Gazette's list, the date of the law, not the day it took effect; the Gazette publication day is in each file;
- for WIPO Lex's laws, the date WIPO Lex records (promulgation, entry into force, commencement or adoption, in that order; some are only 1 January of a year); for treaties, the day of Laos's action as the UN Treaty Collection or WIPO Lex records it; for the Wikidata facts, the item's last-modified day (20 October 2026);
- for FAOLEX's texts, FAOLEX's date of the text, or the calendar day its entry-into-force note gives; for the Bank of the Lao PDR, the Securities Commission and the other ministries, the date of the act their lists give; for `gazette-index/`, the date of the act on the Gazette's list (one commit per day);
- git cannot store dates before 1970, so the 19 earlier commits are dated 1970-01-01, with the real day in `In-force:` (and in the subject of the acts' commits). Ask for a date with `tools/on.py`, not `git log --before`.

Each day's entries are credited to a record named for that day (`Catalogue-gazette entries of 2013-12-24`, `UN Treaty Collection: actions of 2009-09-25`), and each WIPO Lex treaty action to its treaty, with an e-mail address that cannot exist. The first version of `treaties/`, `catalogue-gazette/`, `wipo-treaties/` and `legal-system/`, the oldest available, is credited to the build's one publisher name, `United Nations Treaty Collection and Wikidata`, whatever its source.

## How it is checked

- `tools/check_repo.py` reads every version back from git on the day it took effect and on the day before and compares it with the corpus (not in this repository; its hash is in `data/corpus.sha256`); it also checks that every commit's trailers parse, that `main` has no merge commits and that no commit is dated in the future.
- `tools/build.py` writes the history from that one corpus file, and the same corpus gives the same commit hashes. [`REPRODUCE.md`](REPRODUCE.md) records that the checks were not yet run for this build and that no second build has been compared.
- `data/versions.json` gives each version's source and the sha256 of what it was read from. Only facts are taken: numbers, titles, dates and links.
- [vulnerabilities/](vulnerabilities/): possible drafting mistakes in this law, found by global-law's detectors and checked by hand. Not run yet.

## What it does not show

- **The official Lao Constitution, and many Lao originals.** They are published as scans; the Constitution is here in the Lao Wikisource transcription of 2003 and the 2015 English translation, and the codes and many laws in the English translation their publishers give.
- **Many decrees and other subordinate acts.** Those published only as scans (most of the Lao Official Gazette's and the Bank of the Lao PDR's PDFs) are catalogued in `gazette-index/` but their text is not here; 8 WIPO Lex laws with no date and 2 rows of the Gazette's list with no usable date or number are left out. No case law.
- **The day a law took effect.** Laws are dated by the date of the law or WIPO Lex's date, not by commencement.
- **Most treaty actions.** Only treaties deposited with the UN Secretary-General and WIPO Lex's list; no bilateral or regional treaties, and no treaty text, reservations or declarations.

## Sources

| Source | Kind | Past versions | Notes |
| --- | --- | --- | --- |
| [Lao Official Gazette](https://laoofficialgazette.gov.la/) | List of all current laws; list of published acts; PDFs of acts | yes, each act on its date | Catalogue facts read 30 October 2026; English PDFs (Civil Code, Penal Code, laws, decrees) and the list of 1,552 published acts (`gazette-index/`) read 26 November 2026; its Lao PDFs are scans |
| [Lao Trade Portal](https://www.laotradeportal.gov.la/) | Legal documents: Lao and English PDFs | yes, each act on its date | 687 laws, decrees, decisions, instructions, orders and regulations read 26 November 2026 (notices and policies left out) |
| [National Assembly](https://na.gov.la/) | Law PDFs | | 371 PDFs read 26 November 2026, nearly all scans; Lao text taken for the few whose text layer passes the check, dated by the Gazette list |
| [FAOLEX](https://www.fao.org/faolex/) (FAO) | Legislative database: PDFs of Lao acts (English translations, Lao and French texts) | yes, each act on its date | 441 records from FAOLEX's public sitemaps read 27 November 2026; 205 acts or languages taken as secondary copies, many from FAOLEX's own OCR text layer |
| [Bank of the Lao PDR](https://www.bol.gov.la/) | Laws, decrees, decisions, rules and instructions on banking | yes, each act on its date | 464 listed acts read 27 November 2026; 7 with a usable text layer taken, the rest are scans |
| [Lao Securities Commission Office](https://www.lsc.gov.la/), [Ministry of Industry and Commerce](https://www.moic.gov.la/lo/laws), [Food and Drug Department](https://www.fdd.gov.la/) | Legal-text lists and PDFs | yes, each act on its date | Read 27 November 2026; 1 acts taken |
| [Lao Wikisource](https://wikisource.org/) | Lao transcriptions of laws (CC BY-SA 4.0) | yes, each act on its date | 150 pages read 26 November 2026; 132 taken as secondary copies, among them the 2003 Constitution |
| [WIPO Lex](https://www.wipo.int/wipolex/en/members/profile/LA) | Catalogue of laws and treaties (CC BY 4.0); PDFs of laws | yes, each entry on the date it records | 26 laws and 51 treaties: titles, dates and links, read on 30 October 2026; English PDFs of 13 acts not held from an official publisher (among them the 2015 Constitution, from the Constitute Project) taken as secondary copies on 26 November 2026; its Lao PDFs are scans |
| [United Nations Treaty Collection](https://treaties.un.org/) | Status pages of multilateral treaties deposited with the UN Secretary-General | yes, each action on its day | Facts only: treaty names and the dates of Laos's actions; read on 30 October 2026 |
| [Wikidata](https://www.wikidata.org/wiki/Q819) | Open facts (CC0) | one snapshot | The legal-system facts |

## Licence

See [`LICENSE`](LICENSE). Only facts are taken: treaty names, kinds of action and dates, and the Gazette's titles, numbers, dates and responsible bodies, with no law text; WIPO Lex's content is CC BY 4.0 (source: World Intellectual Property Organization, which does not endorse this repository), FAOLEX's copies are reused under FAO's terms (non-commercial, with acknowledgement; FAO does not endorse this repository), Lao Wikisource's under CC BY-SA 4.0, and Wikidata's is CC0. Lexifina's arrangement, tables, commit messages and tools are CC0 1.0.

No AI model wrote, translated or corrected legal text; the scripts were written by an AI model, and no model runs when the history is built (see [`REPRODUCE.md`](REPRODUCE.md)).

## Visualisations

- [visualisations/](visualisations/): charts drawn from this repository. Not drawn yet.

## More

From [lexifina/global-law](https://github.com/lexifina/global-law):

- [FEATURES.md](https://github.com/lexifina/global-law/blob/main/FEATURES.md): every feature, and what every corpus must support (`git blame`, `law.py`, the MCP tools)
- [FAQ.md](https://github.com/lexifina/global-law/blob/main/FAQ.md): questions and answers · [CONTRIBUTING.md](https://github.com/lexifina/global-law/blob/main/CONTRIBUTING.md): proposing changes · [MCP.md](https://github.com/lexifina/global-law/blob/main/MCP.md): the MCP server · [REPRODUCE.md](https://github.com/lexifina/global-law/blob/main/REPRODUCE.md): how it was built · [CHANGELOG.md](https://github.com/lexifina/global-law/blob/main/CHANGELOG.md)
- [FRESHNESS.md](https://github.com/lexifina/global-law/blob/main/FRESHNESS.md): how current each corpus is · [Monitoring](https://github.com/lexifina/global-law/tree/main/monitoring): whether updates are running · [WATCHING.md](https://github.com/lexifina/global-law/blob/main/WATCHING.md): how each official source is watched for changes
- [performance/](https://github.com/lexifina/global-law/tree/main/performance): how fast the tools are, measured
- [visualisations/](https://github.com/lexifina/global-law/tree/main/visualisations): charts and bridges across the world's law
- [Vulnerabilities](https://github.com/lexifina/global-law/tree/main/vulnerabilities): mistakes in legislation as published
