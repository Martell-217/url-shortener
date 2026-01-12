"""Разбор строки User-Agent в устройство / браузер / ОС."""

from user_agents import parse


def parse_user_agent(ua_string: str | None) -> dict[str, str]:
    """Вернуть {'device', 'browser', 'os'} из строки User-Agent."""
    if not ua_string:
        return {"device": "unknown", "browser": "unknown", "os": "unknown"}

    ua = parse(ua_string)
    if ua.is_mobile:
        device = "mobile"
    elif ua.is_tablet:
        device = "tablet"
    elif ua.is_pc:
        device = "desktop"
    elif ua.is_bot:
        device = "bot"
    else:
        device = "unknown"

    return {
        "device": device,
        "browser": ua.browser.family or "unknown",
        "os": ua.os.family or "unknown",
    }
