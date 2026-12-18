from agastya.models import ActionType
from agastya.providers import extract_action_batch, extract_json_object


def test_extract_plain_json():
    data = extract_json_object('{"type": "done", "reason": "All set"}')
    assert data["type"] == "done"


def test_extract_fenced_json():
    raw = 'Here is the next step:\n```json\n{"type": "open_app", "text": "Safari"}\n```'
    data = extract_json_object(raw)
    assert data["type"] == "open_app"
    assert data["text"] == "Safari"


def test_extract_action_batch():
    raw = '[{"type":"open_app","text":"Google Chrome"},{"type":"hotkey","keys":["cmd","l"]},{"type":"type","text":"https://linkedin.com","submit":true}]'
    batch = extract_action_batch(raw)
    assert len(batch) == 3
    assert batch[0].type == ActionType.OPEN_APP
    assert batch[1].keys == ["cmd", "l"]
    assert batch[2].submit is True
