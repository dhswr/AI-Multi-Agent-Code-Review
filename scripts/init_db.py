"""Initialize the database (create all tables)."""
import asyncio
import sys
sys.path.insert(0, "backend")

from app.db.init_db import init_db


async def main():
    print("Creating database tables...")
    await init_db()
    print("Done.")


if __name__ == "__main__":
    asyncio.run(main())
