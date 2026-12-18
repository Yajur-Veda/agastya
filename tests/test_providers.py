from agastya.providers import extract_json_object


def test_extract_plain_json():
    data = extract_json_object('{"type": "done", "reason": "All set"}')
    assert data["type"] == "done"


def test_extract_fenced_json():
    raw = 'Here is the next step:\n```json\n{"type": "open_app", "text": "Safari"}\n```'
    data = extract_json_object(raw)
    assert data["type"] == "open_app"
    assert data["text"] == "Safari"
