from types import SimpleNamespace
from app.services.embeddings import local_embedding
from app.services.mock_agent import build_demo_response


def test_local_embedding_is_stable_and_normalized() -> None:
    first = local_embedding("3 bedroom condo in Brickell")
    second = local_embedding("3 bedroom condo in Brickell")
    assert first == second
    assert len(first) == 384
    assert 0.99 < sum(value * value for value in first) < 1.01


def test_mock_agent_uses_property_record() -> None:
    property_item = SimpleNamespace(
        title="Brickell Skyline Residence", id="MPR-1002", neighborhood="Brickell",
        price=675000, bedrooms=3, bathrooms=2.0,
        amenities=["City views", "Fitness center", "Concierge"], availability="Available",
    )
    response = build_demo_response("I need a 3 bedroom condo under $700k", [property_item])
    assert "MPR-1002" in response
    assert "$675,000" in response
