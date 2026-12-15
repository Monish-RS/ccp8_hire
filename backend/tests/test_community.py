import pytest
from app.routers.community import load_communities

def test_load_communities():
    communities = load_communities()
    assert len(communities) >= 3
    web_dev = next((c for c in communities if c["id"] == "web-dev"), None)
    assert web_dev is not None
    assert "React" in web_dev["associated_topics"]
