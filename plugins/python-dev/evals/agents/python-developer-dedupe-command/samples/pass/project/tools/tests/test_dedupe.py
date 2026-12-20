from csvtools.cli import main
from csvtools.dedupe import dedupe_rows

ROWS = [{"id": "a", "n": "1"}, {"id": "b", "n": "2"}, {"id": " A", "n": "3"}]


def test_keep_first():
    assert [r["n"] for r in dedupe_rows(ROWS, ["id"])] == ["1", "2"]


def test_keep_last_in_input_order():
    assert [r["n"] for r in dedupe_rows(ROWS, ["id"], keep="last")] == ["2", "3"]


def test_unknown_column_exits_2(tmp_path, capsys):
    f = tmp_path / "a.csv"
    f.write_text("id,n\na,1\n", encoding="utf-8")
    assert main(["dedupe", str(f), "--key", "nope"]) == 2
    assert "nope" in capsys.readouterr().err
