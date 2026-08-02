import re

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.models import Property
from app.services.embeddings import embedding_service
from app.services.vector_index import faiss_property_index, property_document

KNOWN_LOCATIONS = [
    "Miami Beach", "Brickell", "Coconut Grove", "Coral Gables", "Key Biscayne",
    "Design District", "Edgewater", "Wynwood", "Downtown", "Sunny Isles",
    "Pinecrest", "Aventura", "Bal Harbour", "Miami Shores", "Miami",
]
KNOWN_TYPES = ["villa", "condo", "single-family", "home", "estate", "loft", "townhome", "penthouse"]
KNOWN_AMENITIES = [
    "pool", "waterfront", "garden", "office", "ocean", "garage", "balcony",
    "security", "terrace", "marina", "yard", "gym", "concierge",
]


def extract_filters(message: str) -> dict[str, object]:
    lower = message.lower()
    budget_match = re.search(
        r"(?:under|below|up to|max(?:imum)?|budget(?: of)?|\$)\s*\$?([0-9][0-9,]*(?:\.[0-9]+)?)\s*(k|m|million)?",
        lower,
    )
    max_price: int | None = None
    if budget_match:
        amount = float(budget_match.group(1).replace(",", ""))
        unit = budget_match.group(2)
        if unit in {"m", "million"}:
            amount *= 1_000_000
        elif unit == "k":
            amount *= 1_000
        elif amount < 10_000:
            amount *= 1_000
        max_price = int(amount)

    bedroom_match = re.search(r"(\d+)\s*(?:bed|bedroom)", lower)
    bedrooms = int(bedroom_match.group(1)) if bedroom_match else None
    location = next((item for item in KNOWN_LOCATIONS if item.lower() in lower), None)
    property_type = next((item for item in KNOWN_TYPES if item in lower), None)
    amenities = [item for item in KNOWN_AMENITIES if item in lower]
    return {
        "max_price": max_price,
        "bedrooms": bedrooms,
        "location": location,
        "property_type": property_type,
        "amenities": amenities,
    }


class PropertyRetriever:
    async def search(self, session: Session, message: str, limit: int = 4) -> list[Property]:
        filters = extract_filters(message)
        statement: Select[tuple[Property]] = select(Property).where(
            Property.availability.in_(["Available", "Viewing this week", "Private appointment"])
        )
        if filters["max_price"]:
            statement = statement.where(Property.price <= int(filters["max_price"]))
        if filters["bedrooms"]:
            statement = statement.where(Property.bedrooms >= int(filters["bedrooms"]))
        if filters["location"] and filters["location"] != "Miami":
            statement = statement.where(Property.location.ilike(f"%{filters['location']}%"))
        if filters["property_type"]:
            property_type = str(filters["property_type"])
            statement = statement.where(
                Property.property_type.ilike("%home%") if property_type == "home"
                else Property.property_type.ilike(f"%{property_type}%")
            )

        candidates = list(session.scalars(statement).all())
        if not candidates:
            return []

        query_vector = await embedding_service.embed(message)
        candidate_map = {item.property_id: item for item in candidates}
        ranked_ids = faiss_property_index.search(query_vector, set(candidate_map), limit=max(limit, 8))
        items = [candidate_map[item] for item in ranked_ids if item in candidate_map]

        if not items:
            items = sorted(candidates, key=lambda item: (not item.featured, item.price))[:limit]

        amenities = [str(item) for item in filters["amenities"]]
        if amenities:
            scored = []
            for item in items:
                haystack = f"{' '.join(item.amenities)} {item.description}".lower()
                score = sum(1 for amenity in amenities if amenity in haystack)
                scored.append((score, item))
            items = [item for _, item in sorted(scored, key=lambda pair: pair[0], reverse=True)]
        return items[:limit]

    @staticmethod
    def context(properties: list[Property]) -> str:
        return "\n\n".join(
            f"PROPERTY {index + 1}\n{property_document(item)}"
            for index, item in enumerate(properties)
        )


property_retriever = PropertyRetriever()
