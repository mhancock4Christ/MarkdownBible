# Strong’s Lexicon and KJV Integration

## Purpose and status

This document records the comparison between the app’s KJV database and the alternate [app/data/KJV_Strongs.db](../app/data/KJV_Strongs.db), and specifies the copy built as [app/data/kjv_with_strongs.sqlite](../app/data/kjv_with_strongs.sqlite). It starts as a copy of the app’s [app/data/kjv.sqlite](../app/data/kjv.sqlite) and adds only Strong’s-number markers such as `{H430}` to the copied `verses.text` values. Strong’s definitions are not copied; they remain in [app/data/strongs.sqlite](../app/data/strongs.sqlite) for a runtime join. The builder is [tools/build_kjv_with_strongs.py](../tools/build_kjv_with_strongs.py). Runtime path selection and parts of lookup/rendering are now being added, but the end-to-end UI integration has not yet been validated.

The generated lexicon follows the `strongs` table shape from Nathan Smith’s [strongs-sqlite converter](https://github.com/nathans/biblical-studies/tree/master/strongs-sqlite):

| Column | Meaning |
| --- | --- |
| `number` | Strong’s identifier, such as `H1` or `G3056` |
| `lemma` | Hebrew or Greek headword in Unicode |
| `xlit` | Transliteration |
| `pronounce` | Pronunciation guide |
| `description` | Definition and derivation text |

The local lexicon has 8,674 Hebrew and 5,624 Greek rows. Its identifiers are stored without zero padding. The source data also has one repeated identifier (`G29`), and the table does not enforce uniqueness on `number`; validate duplicates before relying on a one-to-one lexicon join.

## Current KJV database constraints

The current [app/data/KJV_Strongs.db](../app/data/KJV_Strongs.db) contains `translations`, `KJV_books`, and `KJV_verses`. A verse row has `id`, `book_id`, `chapter`, `verse`, and plain `text`. Although `KJV_books` contains 462 rows (seven repeated lists of 66 names), `KJV_verses` references only book IDs 1–66; the other 396 book rows are unused. Each `(book_id, chapter, verse)` in `KJV_verses` has exactly seven rows. For 29,684 references those rows contain one distinct text, and for 1,418 references they contain two text variants. No column identifies which copy or variant is authoritative. The `translations` metadata says “KJV” and describes Strong’s numbers and morphology, but the database has no word/token table and the stored verse text has no Strong’s identifiers. Do not interpret the repeated rows as seven translations or pick one by row order without source provenance.

Consequently, there is no correct direct join from the current `KJV_verses.text` to `strongs.number`. Matching words in the English verse text against `lemma` or `xlit` is not a substitute: Strong’s numbers attach to individual source tokens and many words or lemmas are ambiguous. The provided MySQL dump, `kjv_strongs.sql`, does carry token annotations as markers such as `God{H430}` and morphology as `{(H8804)}`; the new builder parses these markers and links them to the existing app verse rows.

The runtime path in [app/runtime_paths.py](../app/runtime_paths.py) now prefers [app/data/kjv_with_strongs.sqlite](../app/data/kjv_with_strongs.sqlite) when that file exists, with an environment override and fallback to `kjv.sqlite`. Do not point the app directly at `KJV_Strongs.db` or overwrite the existing text database. The tagged database is not ready for normal use until the response parser and browser rendering consistently hide/interactively display its curly-brace markers.

## Compatibility with the current app’s formatting

The two KJV databases are **not formatting- or schema-compatible as-is**. The app’s [app/data/kjv.sqlite](../app/data/kjv.sqlite) has 31,102 rows in `verses` with numeric `book`, `chapter`, `verse`, and `text` fields. The alternate database has 217,714 rows in `KJV_verses`, uses `book_id`, and repeats each of the same 31,102 reference keys seven times. The app queries a fixed `verses` table and numeric `book` field; it cannot use `KJV_verses` by swapping the path. The current book labels also differ (for example, `I Samuel` and `Revelation of John` versus the app’s `1 Samuel` and `Revelation`), so import must use an explicit canonical book mapping.

A comparison of the seven alternate rows per reference against the app’s verse text found that 28,571 references had at least one text matching after a basic normalization (removing paragraph, red-letter, and bracket delimiters; normalizing Unicode and whitespace; ignoring case). The remaining references still differed. This is a useful alignment check, not proof that the files are the same edition or that a particular duplicate row is correct. Because the goal is to preserve the app’s existing formatting, use `kjv.sqlite` as the published verse-text source; treat `KJV_Strongs.db` as a comparison input only unless its original tagged source and row provenance can be recovered. If the alternate text is ever chosen instead, first resolve the 1,418 multi-text references and identify one authoritative row per reference.

| Formatting/data feature | Current app behavior and data | Alternate database as stored | Work needed for parity |
| --- | --- | --- | --- |
| Verse coordinates | `verses` has one row per reference and a canonical numeric `book`. | Has `chapter` and `verse`, but stores `book_id`; each reference has seven rows and the book table has 396 unused rows. | Resolve the intended row/variant per reference; map book names/IDs to the app’s 1–66 numbering; expose the app’s expected `verses` columns or add a deliberate adapter. Rebuild FTS for the normalized selection, or leave it absent so the app’s SQL fallback is used. |
| Red letters | `text` includes `‹…›` delimiters in 2,036 verse rows; the backend turns these into red segments for the UI toggle. | No `‹`/`›` markers, red-letter column, or word-style table. | Obtain a source with red-letter spans and preserve them as style segments (or convert to the app’s delimiter contract). The toggle cannot restore missing data and red letters must not be inferred just from speaker identity. |
| Italic/supplied words | Square-bracketed text is styled italic in the UI and in Markdown, DOCX, and XLSX exports. | Only seven rows (the seven copies of 1 John 2:23) contain brackets around `[but]`; the other supplied-word markers present in the app database are absent. | Preserve source italic/supplied-word spans and convert them to the app’s bracket convention or, preferably, explicit style segments. Existing bracket parsing will style `[but]`, but it does not make the remaining italic formatting available. Plain-text/CSV exports do not retain italics. |
| Paragraphs | `¶` occurs in 4,257 verse rows; the app can split or suppress paragraphs using that marker. | No `¶` markers or paragraph metadata. | Import paragraph boundaries from an annotated source. Without them, the paragraph-suppression toggle has no effect and passage/reading views cannot reproduce source paragraphing. |
| Headings/catchwords | The app KJV metadata describes a red-letter edition with chapter headings and translator’s notes; the active verse schema itself is still verse-text based. | No heading, catchword, note, or style table; none is represented by the verse text markers inspected. | If these are required, obtain and import structured heading/note records separately. The alternate database title alone does not supply these records. |
| Strong’s IDs and morphology | The app has no Strong’s token rendering or Strong’s lookup route today. | Despite its title, the database contains no Strong’s codes in verse text and no token/morphology table. The separate `kjv_strongs.sql` dump has curly-brace Strong’s markers and parenthesized morphology markers. | `kjv_with_strongs.sqlite` retains only recognized Strong’s codes as curly-brace markers in copied verse text; morphology markers and definitions are not imported. Implement runtime marker parsing and definition lookup against the separate lexicon. |

The current renderer’s supported text conventions are implementation-specific: red letter parsing looks for `‹…›`, italic parsing treats `[ … ]` as an italic span, and the new database stores Strong’s identifiers as `{H…}` / `{G…}` markers. The application must strip/interpret Strong’s markers before ordinary rendering and export while leaving the existing markers intact. Red-letter styling is UI-only in the current export paths, while bracket italics are retained by Markdown, DOCX, and XLSX formatting.

## Recommended merged database model

The new database’s content comes from two sources: `kjv.sqlite` as its base and `kjv_strongs.sql` as the source of Strong’s-number tags. The builder also reads `strongs.sqlite` only to validate codes; it copies no lexicon definitions. The alternate `KJV_Strongs.db` remains comparison-only because its current verse table contains no tags. The builder copies `kjv.sqlite`, maps each source tag to the corresponding existing verse word, and inserts the code in curly braces immediately after that word. It keeps the original schema and does not add a Strong’s lexicon or token tables.

For example, copied text can contain `In the beginning{H7225} God{H430} created{H1254}{H853}...`. A source tag with no English surface word is retained at the start of the verse as `{G1161}` rather than falsely attaching it to the next English word. Parenthesized morphology tags such as `{(H8804)}` are intentionally ignored; this database contains Strong’s numbers only.

The builder validates codes against `strongs.sqlite` while importing, but does not copy definitions. At runtime, parse the `{H…}` / `{G…}` markers, display the underlying KJV text without the markers, and look up the identifiers in the separate lexicon database. Use parameterized queries against the attached lexicon; never interpolate a marker into SQL. Keep the existing `¶`, `‹…›`, and `[ … ]` markers untouched so paragraph, red-letter, and italic formatting remains available.

## Built database and import results

The builder copies the original schema and data, changes only `verses.text` by inserting Strong’s codes in curly braces, and rebuilds `verses_fts`. The visible KJV wording and all existing paragraph, red-letter, and italic markers remain unchanged. No definitions, morphology, or extra application tables are added.

For the supplied dump, the generated database contains 31,102 verses and 351,672 imported Strong’s markers. It retains 133 untranslated verse-initial source tokens at offset zero. Fourteen source verses have appended epistle colophons absent from the app’s KJV; 132 Strong’s tags on words found only in those colophons are skipped rather than changing the app text. The 100,273 morphology markers are ignored. Removing the inserted Strong’s markers from every output verse produces the exact original verse text. Metadata, verse IDs, red-letter markers, paragraph markers, and FTS row counts also match the base; `PRAGMA integrity_check` returns `ok`.

Build or rebuild from the repository root with the configured project Python environment:

```powershell
.venv\Scripts\python.exe tools\build_kjv_with_strongs.py C:\path\to\kjv_strongs.sql
```

The default output is `app/data/kjv_with_strongs.sqlite`; `--output`, `--base-db`, and `--lexicon-db` can override the paths. The lexicon path is used only to validate imported Strong’s IDs. The script writes a temporary database and replaces only the output file after validation; it never modifies the source databases.

The new KJV copy does not alter `strongs.sqlite`. The runtime lookup must handle its duplicate `G29` rows by preferring the populated entry; review duplicate identifiers again if the lexicon source changes.

At runtime, extract the codes from a verse and query the separate lexicon database. With the lexicon attached as `lexicon`, a parameterized lookup can select one populated row per code:

```sql
WITH ranked_lexicon AS (
	SELECT number, lemma, xlit, pronounce, description,
		   ROW_NUMBER() OVER (
			   PARTITION BY number
			   ORDER BY CASE WHEN COALESCE(lemma, '') <> '' THEN 1 ELSE 0 END DESC
		   ) AS row_rank
	FROM lexicon.strongs
	WHERE number IN (?, ?, ?)
)
SELECT number, lemma, xlit, pronounce, description
FROM ranked_lexicon
WHERE row_rank = 1;
```

The caller supplies one placeholder per parsed Strong’s identifier; attach `strongs.sqlite` as a read-only database when possible. Keep the original databases as immutable build inputs. The builder rebuilds `verses_fts` after text updates so its external-content index remains valid.

## Stepped implementation plan

### Step 1 — Confirm and lock input sources (complete)

- Use `kjv.sqlite` as the authoritative display text because its markup drives existing red-letter, italic, paragraph, and verse-rendering behavior.
- Use `strongs.sqlite` only to validate Strong’s IDs during the build; the app joins definitions from that separate database at runtime.
- Use the supplied `kjv_strongs.sql` as the tagged-word source; the current `KJV_Strongs.db` remains untagged and is not imported as verse text.
- Preserve the SQL dump’s source/license notice and record its filename, source details, and checksum when its upstream provenance is known.

**Gate:** Confirm the tagged source includes book/chapter/verse boundaries and a Strong’s code attached to each annotated token, and that its KJV text can be aligned to the app’s edition.

### Step 2 — Freeze the compatibility contract (complete)

- Keep every `verses` row and its visible wording exactly unchanged from the current KJV database; append lexical codes in `{H…}` / `{G…}` markers.
- Preserve existing `¶`, `‹…›`, and `[ … ]` markers and the canonical 1–66 book numbering.
- Normalize and validate codes (`H0430` → `H430`, `G03056` → `G3056`); keep source morphology markers out of this Strong’s-only database.
- Decide whether red-letter and italic appearance is required in exports as well as in the browser. Current red-letter color is UI-only in exports; bracket italics are formatted in Markdown/DOCX/XLSX.

**Gate:** Removing the new `{H…}` / `{G…}` markers from copied verse text must reproduce the original `kjv.sqlite` text exactly.

### Step 3 — Build the merged database reproducibly (complete)

- The builder writes to a temporary SQLite file, copies the existing database, appends validated Strong’s markers in `verses.text`, rebuilds FTS, validates, then atomically publishes the new file.
- Keep the source database files untouched. Keep build provenance in the build output/log and documentation; do not add lexicon or other tables to the copied database.
- Do not add a lexicon table or definitions; those remain in `strongs.sqlite`.

**Gate:** The new file has the same 31,102 canonical verse IDs and visible text as the current app DB after removing inserted Strong’s markers, and `PRAGMA integrity_check` returns `ok`.

### Step 4 — Parse and align tagged words (complete for the supplied dump)

- Parse each tagged SQL verse and retain the source order of its Strong’s codes; do not infer codes from the English lemma or word spelling.
- Map source book names to the app’s canonical book numbers, then resolve each source verse to the existing `verses.id`.
- Align tagged source words to the current app text. The builder skips tags on source-only colophon words instead of changing current KJV wording and retains untranslated verse-initial codes at the start of the verse.
- Insert each Strong’s identifier after the mapped surface word in `{CODE}` form. Validate code membership against the separate lexicon; never copy lexicon definitions into the new database.

**Gate:** Sample OT and NT passages, including repeated words and punctuation, align exactly to the current displayed text; all codes normalize and resolve to one lexicon entry.

### Step 5 — Integrate loading and UI rendering (in progress; paused)

- Add a runtime setting/path for the new KJV copy and switch only after regression tests pass. Do not point the app at `KJV_Strongs.db` or combine its verse text.
- Parse `{H…}` / `{G…}` markers into display segments; remove markers from rendered, copied, and exported verse wording unless the user explicitly requests annotations.
- Join extracted identifiers to `strongs.sqlite` at runtime to display lemma/transliteration/pronunciation/definition, then add accessible Strong’s links and a Strong’s detail page/verse list.
- Compose Strong’s segments with existing red-letter and bracket-italic rendering. Keep `¶` paragraph splitting, FTS, and verse-reference behavior intact.

**Gate:** Toggling Strong’s annotations on/off does not alter visible words, punctuation, paragraph boundaries, red-letter spans, or italics; keyboard and screen-reader access work for every superscript/detail link.

### Step 6 — Update export behavior and tests (not yet implemented)

- Leave TXT/CSV and default copy output clean by stripping Strong’s markers unless the user explicitly selects an annotated export. Offer an explicit format such as `God [H430]` or rich-text superscripts.
- add an option in the display options for showing or hiding strongs ("strongs" - shows "On" and "off" states like definitions). Hover over strong number shows strong definition from strongs.sqlite. Click opens a strongs page listing the strongs definition info + every usage of that word + a count of words translated with from that strongs number.
- The websters dictionary page should add a new section listing the strongs numbers which have been translated to that word - clickable to open their pages.
- If red-letter export parity is required, add it deliberately; the existing export path does not currently preserve red-letter color.
- Add tests for source-row counts, one verse per canonical reference, duplicate/missing Strong’s keys, text restoration after removing markers, formatting-marker preservation, verse references, FTS results, Strong’s detail pages, and annotated/unannotated exports.
- Compare the new DB’s no-annotation results against existing `kjv.sqlite` for reference search, text search, reading mode, copy, and each export format.

**Gate:** The full existing test suite passes, plus the new database/parser/rendering/export tests; packaged server and Windows builds include the new DB and open it successfully.

## Pause checkpoint — 2026-12-29

The requested Step 5 work was started but is **not complete**. Current working-tree changes include:

- [app/runtime_paths.py](../app/runtime_paths.py): selects the tagged KJV database by default when present and defines a separate Strong’s lexicon path.
- [app/strongs_store.py](../app/strongs_store.py): new marker parsing, duplicate-aware lexicon lookup, usage aggregation, and English-word association helpers; not yet covered by tests.
- [app/main.py](../app/main.py) and [app/main_Local.py](../app/main_Local.py): initial lexicon attachment, Strong’s lookup/usage/detail routes, marker-aware response parsing, and fallback-search stripping. These paths have no end-to-end verification yet.
- [app/templates/index.html](../app/templates/index.html), [app/static/app.js](../app/static/app.js), and [app/static/styles.css](../app/static/styles.css): Strong’s toggle and popover scaffolding plus partial renderer hooks. Cookie/URL initialization and complete search, preserved-note, and reading-view rendering still need to be finished and exercised.
- [app/templates/strongs.html](../app/templates/strongs.html): initial detail-page template; visual behavior and links are unverified.
- [tools/build_kjv_with_strongs.py](../tools/build_kjv_with_strongs.py): the latest source change rebuilds FTS from the original untagged KJV text so phrase searching should ignore inserted Strong’s codes. Rebuild [app/data/kjv_with_strongs.sqlite](../app/data/kjv_with_strongs.sqlite) after resuming; the current output file was generated before that FTS change.

### Resume checklist

1. Rebuild the tagged database and verify the clean FTS index, marker removal, preserved formatting counts, and Strong’s joins.
2. Finish the `showStrongs` URL/cookie/default state and attach Strong’s markers to words in verse, passage, preserved-note, and reading renderers. Ensure markers stay outside red-letter and supplied-word italics.
3. Finish the hover/focus definition popover and test links to `/strongs/{number}`. Detail pages should show the selected lexicon record, all matching KJV references, word-occurrence counts, and English translation counts; keep `G29` duplicate handling.
4. Implement the Webster page’s Strong’s-number section using exact tagged English surface forms and clickable detail links (the corresponding API helper exists but is not yet wired to the page).
5. Update [tools/compile_to_exe.bat](../tools/compile_to_exe.bat) and any other packaging path to include both `kjv_with_strongs.sqlite` and `strongs.sqlite`; portable and server ZIP packaging also need verification.
6. Add backend and browser regression tests. Verify clean copy/export behavior and run the existing tests. The last recorded `node --test tests/test_reading_focus_logic.test.js` command exited with code 1; its failure details were not captured in this checkpoint and must be inspected on resume.

Python static diagnostics reported no errors in the modified Python modules before pausing. No frontend/runtime integration or packaging tests have passed yet.

## Parsing requirements

1. **Identify the exact source format and edition.** Preserve its source URL/version, license notice, and checksum. The supplied SQL dump carries token annotations; the current `KJV_Strongs.db` plain verse text does not.
2. **Parse the source structure, not the rendered English alone.** Parse the dump’s MySQL string literals and `{H…}`/`{G…}` markers without executing the SQL file. Parenthesized morphology markers such as `{(H8804)}` are recognized as morphology and ignored in this Strong’s-only import.
3. **Track verse and token boundaries.** Resolve each source book through an explicit canonical 66-book mapping, then use token order and visible surface words to align Strong’s tags to the app’s current verse. Preserve source tag order; do not alphabetize or rebuild verse text from lemmas. The current build intentionally omits morphology.
4. **Normalize identifiers at ingestion.** Store identifiers as uppercase prefix plus unpadded positive integer: `H0430` becomes `H430`, and `G03056` becomes `G3056`. Accept only `H` or `G` identifiers, reject malformed values, and retain the original value in parser logs/raw source where useful. Do not normalize based on the English word.
5. **Validate each parsed row.** Check that the selected `verse_id` maps to the intended source/variant, the token sequence aligns with the exact verse text, and each Strong’s identifier exists in the lexicon. Log unresolved codes, repeated codes, malformed markup, and verse alignment differences instead of silently dropping them.
6. **Make import repeatable and safe.** Import transactionally into a temporary copy, record source provenance, validate tags/FTS, then publish only after validation. Do not embed lexicon definitions or morphology in the copied verse text.

The lexicon description can itself contain punctuation, Unicode, and cross-reference text. Preserve it as text in storage; escape it at the HTML boundary. Hebrew lemma rendering should retain Unicode and use right-to-left directionality for the lemma element rather than reversing its stored characters.

## Suggested display and export formatting

### Reading/search view

Keep the verse readable as normal KJV text. When the Strong’s display option is enabled from the display menu, add a small, unobtrusive identifier immediately after the associated surface word—for example, `God` followed by a superscript `H430`. Make the identifier keyboard-accessible and provide a tooltip/popover or click target containing:

- Strong’s number;
- lemma in its original Hebrew/Greek script;
- transliteration and pronunciation;
- a concise gloss, with the full description available on demand;
- morphology only if a future data source/import explicitly retains it (the current new KJV copy omits morphology markers).

If a token maps to multiple identifiers, display each in a predictable order and expose each separately. Do not replace the visible KJV word with the lemma. The verse’s punctuation and spacing must remain unchanged when annotations are hidden or shown.

Clicking the superscript Strong’s number should open a Strong’s detail page (optionally in a new tab) with the lexicon definition and a standard verse list containing every occurrence of that identifier. This behavior is not implemented in the current app: it needs a validated Strong’s lookup route/page and a search over exact `{CODE}` markers in `verses.text`, plus a runtime lookup in the separate lexicon. The existing Webster’s dictionary lookup cannot supply Strong’s entries or verse occurrences.


The strongs page should have the "english tranlations" section filterable and with a bar view like the books of the Bible in word search. The "display" menu should be available at the bottom turning on and off formatting, reference type, etc.. Copy all should get all the information in markdown

### Interlinear/detail view

For study-focused views, use a compact table with columns in this order:

| Position | Surface | Strong’s | Lemma | Transliteration | Morphology | Gloss |
| --- | --- | --- | --- | --- | --- | --- |
| source token order | KJV form | `H430` / `G3056` | native-script lemma | `xlit` | unavailable from current build | short description |

Keep the long `description` out of the default inline verse display; it is reference material and can make verses unreadable. Preserve token order, show morphology as unavailable/“—” for this build, and let the user expand the full description. For copy/export, default to the clean verse text; provide an explicit annotated format such as `God [H430]` rather than silently adding codes to every export.

All displayed values derived from the database must be treated as untrusted text: HTML-escape them and use text nodes/`textContent` in client-side rendering. Do not insert `description` or source markup as raw HTML.

## Release checks

Before enabling the integration, verify:

- exactly one intended source edition/set is selected for each canonical verse;
- token order and visible verse text align for sampled OT and NT references;
- each Strong’s code is normalized and resolves to at most one chosen lexicon row;
- duplicate lexicon identifiers, missing lexicon rows, and multiple-code tokens have explicit handling;
- disabling annotations returns the original verse text, copy output, and exports unchanged;
- Unicode Hebrew/Greek, RTL lemma direction, punctuation, keyboard access, and long glosses render correctly.

## Provenance

The lexicon was generated following [Nathan Smith’s converter and README](https://github.com/nathans/biblical-studies/tree/master/strongs-sqlite), using the Open Scriptures Hebrew XML and the Greek dictionary XML archive in the Open Scriptures Strong’s repository. The converter’s legacy Greek 1.5 download URL is no longer available, so the repository’s 1.4 archive was used. This document does not change or relicense the upstream lexical data; preserve and follow the source datasets’ own notices when redistributing them.
