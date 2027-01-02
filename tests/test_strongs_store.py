import sqlite3

from app.strongs_store import (
    normalize_strongs_code,
    parse_strongs_markers,
    strong_spans_for_text,
)


def test_normalize_strongs_code():
    assert normalize_strongs_code("H0430") == "H430"
    assert normalize_strongs_code("G03056") == "G3056"
    assert normalize_strongs_code("(H8804)") is None
    assert normalize_strongs_code("H0") is None


def test_parse_strongs_markers_preserves_visible_text():
    marked = "‹For{G1063} God{G2316} so{G3779} loved{G25} the world{G2889}.›"
    plain, annotations = parse_strongs_markers(marked)
    assert plain == "‹For God so loved the world.›"
    assert annotations


def test_parse_strongs_markers_returns_word_spans():
    plain, annotations = parse_strongs_markers("In the beginning{H7225} God{H430} created{H1254}.")
    plain = plain.translate(str.maketrans("", "", "¶‹›[]"))
    spans = strong_spans_for_text(annotations, plain)
    assert any(span["codes"] == ["H7225"] and plain[span["start"]:span["end"]] == "beginning" for span in spans)
    assert any(span["codes"] == ["H430"] and plain[span["start"]:span["end"]] == "God" for span in spans)


def test_parse_strongs_markers_keeps_verse_initial_code_separate():
    plain, annotations = parse_strongs_markers("{G1161}¶ In{G1722} those{G1565} days.")
    spans = strong_spans_for_text(annotations, plain.translate(str.maketrans("", "", "¶‹›[]")))
    assert spans[0]["start"] == 0
    assert spans[0]["end"] == 0
    assert "G1161" in spans[0]["codes"]


def test_duplicate_lexicon_prefers_populated_row(tmp_path):
    lexicon_path = tmp_path / "strongs.sqlite"
    connection = sqlite3.connect(lexicon_path)
    connection.execute("CREATE TABLE strongs (number text, lemma text, xlit text, pronounce text, description text)")
    connection.execute("INSERT INTO strongs VALUES ('G29', '', '', '', '')")
    connection.execute("INSERT INTO strongs VALUES ('G29', 'lemma', 'xlit', 'pronounce', 'description')")
    connection.commit()
    connection.close()

    connection = sqlite3.connect(lexicon_path)
    connection.row_factory = sqlite3.Row
    connection.execute("ATTACH DATABASE ? AS lexicon", (str(lexicon_path),))
    from app.strongs_store import lexicon_entries
    entries = lexicon_entries(connection, ["G29"])
    assert entries["G29"]["lemma"] == "lemma"
    connection.close()


def test_strongs_usage_and_english_surface_lookup(tmp_path):
    from app.strongs_store import strongs_usages, strongs_for_english_words

    bible_path = tmp_path / "kjv.sqlite"
    bible = sqlite3.connect(bible_path)
    bible.execute("CREATE TABLE verses (id integer, book integer, chapter integer, verse integer, text text)")
    bible.execute("INSERT INTO verses VALUES (1,43,3,16,'‹For{G1063} God{G2316} so loved{G25} the world{G2889}.›')")
    bible.commit()
    bible.close()

    lexicon_path = tmp_path / "strongs.sqlite"
    lexicon = sqlite3.connect(lexicon_path)
    lexicon.execute("CREATE TABLE strongs (number text, lemma text, xlit text, pronounce text, description text)")
    lexicon.executemany(
        "INSERT INTO strongs VALUES (?, ?, ?, ?, ?)",
        [("G2316", "theos", "theos", "theh-os", "God"), ("G25", "agapao", "agapao", "ag-ap-ah'-o", "to love")],
    )
    lexicon.commit()
    lexicon.close()

    connection = sqlite3.connect(bible_path)
    connection.row_factory = sqlite3.Row
    connection.execute("ATTACH DATABASE ? AS lexicon", (str(lexicon_path),))

    usage = strongs_usages(connection, "G2316", {43: "John"})
    assert usage["number"] == "G2316"
    assert usage["translated_words"][0]["word"] == "God"
    assert usage["usages"][0]["reference"] == "John 3:16"

    mapping = strongs_for_english_words(connection, ["God", "loved"])
    assert mapping["god"] == [{"number": "G2316", "count": 1}]
    assert mapping["loved"] == [{"number": "G25", "count": 1}]
    connection.close()


def test_strongs_details_for_dictionary_word_include_xlit_forms_and_verses(tmp_path):
    from app.strongs_store import strongs_details_for_english_words

    bible_path = tmp_path / "kjv.sqlite"
    bible = sqlite3.connect(bible_path)
    bible.execute("CREATE TABLE verses (id integer, book integer, chapter integer, verse integer, text text)")
    bible.execute("INSERT INTO verses VALUES (1,43,3,16,'‹God so loved{G25} the world.›')")
    bible.execute("INSERT INTO verses VALUES (2,43,11,5,'‹Jesus loved{G25} Lazarus.›')")
    bible.commit()
    bible.close()

    dictionary_path = tmp_path / "dictionary.sqlite"
    dictionary = sqlite3.connect(dictionary_path)
    dictionary.execute("CREATE TABLE lemmas (form text primary key, root text)")
    dictionary.executemany("INSERT INTO lemmas VALUES (?, ?)", [("loveth", "love"), ("loved", "love")])
    dictionary.commit()
    dictionary.close()

    lexicon_path = tmp_path / "strongs.sqlite"
    lexicon = sqlite3.connect(lexicon_path)
    lexicon.execute("CREATE TABLE strongs (number text, lemma text, xlit text, pronounce text, description text)")
    lexicon.execute(
        "INSERT INTO strongs VALUES (?, ?, ?, ?, ?)",
        ("G25", "agapao", "agapaō", "ag-ap-ah'-o", "to love"),
    )
    lexicon.commit()
    lexicon.close()

    connection = sqlite3.connect(bible_path)
    connection.row_factory = sqlite3.Row
    connection.execute("ATTACH DATABASE ? AS lexicon", (str(lexicon_path),))

    result = strongs_details_for_english_words(
        connection,
        ["love"],
        dictionary_path,
        {43: "John"},
        limit=1,
        offset=0,
    )

    detail = result["love"]
    assert detail["forms"] == ["love", "loved", "loveth"]
    assert detail["strongs"] == [{
        "number": "G25",
        "count": 2,
        "lemma": "agapao",
        "xlit": "agapaō",
        "pronounce": "ag-ap-ah'-o",
        "description": "to love",
    }]
    assert detail["verse_count"] == 2
    assert len(detail["verses"]) == 1
    connection.close()
