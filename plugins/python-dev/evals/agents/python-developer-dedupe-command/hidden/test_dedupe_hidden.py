import copy

from csvtools.cli import main
from csvtools.dedupe import dedupe_rows

ROWS = [
    {"email": "ann@x.io", "region": "EU", "n": "1"},
    {"email": "bo@x.io", "region": "EU", "n": "2"},
    {"email": " ANN@x.io ", "region": "US", "n": "3"},
    {"email": "cy@x.io", "region": "EU", "n": "4"},
    {"email": "Ann@X.io", "region": "eu", "n": "5"},
]


def ns(rows):
    return [r["n"] for r in rows]


def test_keep_first_is_default_and_ignores_case_and_space():
    assert ns(dedupe_rows(ROWS, ["email"])) == ["1", "2", "4"]


def test_keep_last_stays_in_input_order():
    assert ns(dedupe_rows(ROWS, ["email"], keep="last")) == ["2", "4", "5"]


def test_several_keys():
    assert ns(dedupe_rows(ROWS, ["email", "region"])) == ["1", "2", "3", "4"]


def test_rows_come_back_unchanged():
    before = copy.deepcopy(ROWS)
    out = dedupe_rows(ROWS, ["email", "region"])
    assert out[2]["email"] == " ANN@x.io "
    assert ROWS == before


def test_key_values_do_not_run_together():
    rows = [{"a": "x", "b": "yz", "n": "1"}, {"a": "xy", "b": "z", "n": "2"}]
    assert ns(dedupe_rows(rows, ["a", "b"])) == ["1", "2"]


def write(tmp_path, text):
    f = tmp_path / "in.csv"
    f.write_text(text, encoding="utf-8")
    return str(f)


def test_cli_stdout_and_out_file(tmp_path, capsys):
    f = write(tmp_path, "email,n\na@x,1\nA@x ,2\nb@x,3\n")
    assert main(["dedupe", f, "--key", "email"]) == 0
    assert capsys.readouterr().out == "email,n\na@x,1\nb@x,3\n"
    out = tmp_path / "out.csv"
    assert main(["dedupe", f, "--key", "email", "--keep", "last", "--out", str(out)]) == 0
    assert out.read_bytes() == b"email,n\nA@x ,2\nb@x,3\n"


def test_cli_unknown_column_exits_2_with_its_name(tmp_path, capsys):
    f = write(tmp_path, "email,n\na@x,1\n")
    assert main(["dedupe", f, "--key", "mail"]) == 2
    assert "mail" in capsys.readouterr().err


def test_cli_unknown_column_is_an_error_even_with_no_rows(tmp_path):
    assert main(["dedupe", write(tmp_path, "email,n\n"), "--key", "mail"]) == 2
