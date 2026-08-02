import argparse
import asyncio
import json

from app.core.config import settings
from app.db.init_db import initialize_database


async def _initialize(force_reindex: bool) -> None:
    result = await initialize_database(force_reindex=force_reindex)
    print(json.dumps({
        "database": str(settings.database_path),
        "vector_database": str(settings.vector_db_path),
        **result,
    }, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="AI Real Estate Assistant Windows Demo utilities")
    parser.add_argument("command", choices=["initialize"], help="Initialize SQLite and the FAISS property index")
    parser.add_argument("--force-reindex", action="store_true", help="Rebuild the FAISS index")
    args = parser.parse_args()

    if args.command == "initialize":
        asyncio.run(_initialize(args.force_reindex))


if __name__ == "__main__":
    main()
