import pytest
from comfy_adapter import patch_workflow

def test_patch_workflow(monkeypatch):
    monkeypatch.setattr("comfy_adapter.IMAGE_NODE_ID", "1")
    monkeypatch.setattr("comfy_adapter.TEXT_NODE_ID", "2")
    source = {"1": {"inputs": {"image": "old.png"}}, "2": {"inputs": {"text": "old"}}}
    result = patch_workflow(source, "uploads/new.png", "gentle camera pan")
    assert result["1"]["inputs"]["image"] == "uploads/new.png"
    assert result["2"]["inputs"]["text"] == "gentle camera pan"
    assert source["1"]["inputs"]["image"] == "old.png"

def test_patch_requires_node_ids(monkeypatch):
    monkeypatch.setattr("comfy_adapter.IMAGE_NODE_ID", "")
    monkeypatch.setattr("comfy_adapter.TEXT_NODE_ID", "2")
    with pytest.raises(ValueError):
        patch_workflow({}, "image.png", "prompt")
