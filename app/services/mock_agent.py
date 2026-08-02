import re
from app.models import Property


def _money(value: int) -> str:
    return f"${value:,.0f}"


def _public_id(item: Property) -> str:
    return str(getattr(item, "property_id", getattr(item, "id", "")))


def build_demo_response(message: str, matches: list[Property]) -> str:
    lower = message.lower()
    if not matches:
        return (
            "I couldn’t find an exact match in the verified property database, so I won’t invent one. "
            "Which requirement is most flexible: budget, neighborhood, bedrooms, or property type? "
            "I can also save your criteria for a Miami Prime Realty advisor to review."
        )

    first = matches[0]
    second = matches[1] if len(matches) > 1 else None
    lead = (
        f"I found {len(matches)} verified {'option' if len(matches) == 1 else 'options'}. "
        f"The strongest match is {first.title} ({_public_id(first)}) in {first.neighborhood} at {_money(first.price)}. "
        f"It offers {first.bedrooms} bedrooms, {first.bathrooms:g} bathrooms, and {', '.join(first.amenities[:3])}. "
        f"Its current status is {first.availability.lower()}."
    )
    if second:
        lead += f" Another verified option is {second.title} ({_public_id(second)}) at {_money(second.price)}."

    has_budget = bool(re.search(r"\$|budget|under|below|up to|million|\bk\b", lower))
    has_location = any(item in lower for item in [
        "miami beach", "brickell", "coconut grove", "coral gables", "key biscayne",
        "design district", "edgewater", "wynwood", "downtown", "sunny isles",
    ])
    has_type = any(item in lower for item in ["house", "home", "condo", "villa", "estate", "loft", "townhome", "penthouse"])
    has_timeline = any(item in lower for item in ["month", "week", "year", "soon", "immediately", "timeline", "relocat", "moving"])

    if not has_location:
        question = "Which Miami neighborhood would you prefer?"
    elif not has_budget:
        question = "What budget range should I keep the search within?"
    elif not has_type:
        question = "Do you prefer a condo, villa, townhome, or single-family home?"
    elif not has_timeline:
        question = "What is your ideal purchase or move-in timeline?"
    else:
        question = "Would you like me to save your criteria or arrange a private viewing?"

    return f"{lead} {question}"
