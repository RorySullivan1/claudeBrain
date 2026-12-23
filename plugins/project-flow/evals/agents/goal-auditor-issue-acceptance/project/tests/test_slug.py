from slug import main, slugify


def test_slugify():
    assert slugify("Hello, World!") == "hello-world"


def test_max_length():
    assert slugify("Hello World", 5) == "hello"


def test_max_length_cli(capsys):
    main(["Hello World", "--max-length", "5"])
    assert capsys.readouterr().out == "hello\n"
