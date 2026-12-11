import re

from .const import ALARM_KEY_MAPPING, ALARM_SUFFIXES


def _map_alarm_key(key: str) -> str:
    words = key.upper().split()
    suffixes = ALARM_SUFFIXES.get(words[0], {}) if words else {}
    additions = []
    while words and words[-1] in suffixes:
        additions.append(suffixes[words.pop()])

    base = ALARM_KEY_MAPPING.get(" ".join(words))
    if base is None:
        return key.strip()
    return ". ".join([base, *reversed(additions)])


def _get_formatted_alarm_message(alarm: dict) -> str | None:
    address = _format_address(alarm.get("address"))
    formatted_alarm_keyword = _map_alarm_key(alarm.get("title") or "Unbekannt")

    parts = [formatted_alarm_keyword, address]
    cleaned = (part.strip() for part in parts if isinstance(part, str))

    return ". ".join(part for part in cleaned if part) or None


def _format_address(address: str | None):
    if not isinstance(address, str) or not address.strip():
        return None

    address = address.strip()
    pattern = r"^(?P<street>[^,]+),\s*(?P<plz>\d{5})\s+(?P<ort>.+)$"

    if match := re.fullmatch(pattern, address):
        street, ort = match.group("street", "ort")
        return f"{street.strip()}, {ort.strip()}"
    return address
