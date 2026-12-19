from wc import count_lines, count_words


def test_count_words():
    assert count_words("a b  c\n") == 3


def test_count_lines():
    assert count_lines("a\nb\n") == 2
