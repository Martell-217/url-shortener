from app.services.useragent import parse_user_agent

CHROME_DESKTOP = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)
IPHONE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)


def test_parse_empty():
    result = parse_user_agent(None)
    assert result == {"device": "unknown", "browser": "unknown", "os": "unknown"}


def test_parse_desktop():
    result = parse_user_agent(CHROME_DESKTOP)
    assert result["device"] == "desktop"
    assert "Chrome" in result["browser"]


def test_parse_mobile():
    result = parse_user_agent(IPHONE)
    assert result["device"] == "mobile"
    assert result["os"] in {"iOS", "Mac OS X"}
