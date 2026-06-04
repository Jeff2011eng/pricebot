from pricebot.core.normalize import normalize_title, tokenize


def test_normalize_title_basic():
    assert normalize_title("  iPhone 15【官方】 ") == "iphone 15 官方"


def test_normalize_title_brackets_and_punct():
    assert normalize_title("（Pro） iPhone，15！官方版... ") == "pro iphone 15 官方版"


def test_normalize_title_whitespace_collapse():
    assert normalize_title("a\t b\n  c") == "a b c"


def test_tokenize_basic():
    assert tokenize("iphone 15 官方") == {"iphone", "15", "官方"}


def test_tokenize_ignores_empty():
    assert tokenize("  a   b  ") == {"a", "b"}
