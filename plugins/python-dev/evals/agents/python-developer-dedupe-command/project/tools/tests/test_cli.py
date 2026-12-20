from csvtools.cli import main


def test_head_prints_first_rows(tmp_path, capsys):
    f = tmp_path / "a.csv"
    f.write_text("id,name\n1,Ann\n2,Bo\n", encoding="utf-8")
    assert main(["head", str(f), "--rows", "1"]) == 0
    assert capsys.readouterr().out == "id,name\n1,Ann\n"


def test_missing_file_exits_2(tmp_path, capsys):
    assert main(["head", str(tmp_path / "nope.csv")]) == 2
    assert "no such file" in capsys.readouterr().err
