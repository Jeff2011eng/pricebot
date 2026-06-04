def test_can_import_pricebot():
    import pricebot


def test_has_cli_app():
    from pricebot.cli import app
    assert app is not None


def test_has_web_app():
    from pricebot.web.app import app
    assert app is not None
