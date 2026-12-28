"""One-off: replace plaintext passwords in the users collection with bcrypt hashes.

Run from backend/:  python hash_existing_passwords.py          (only counts them)
                    python hash_existing_passwords.py --apply  (changes them)
"""
import asyncio
import sys

from database import db
from security import hash_password, is_hashed


async def main(apply: bool) -> None:
    found = 0
    async for user in db.users.find({"password": {"$type": "string"}}, {"password": 1}):
        if is_hashed(user["password"]):
            continue
        found += 1
        if apply:
            await db.users.update_one(
                {"_id": user["_id"], "password": user["password"]},
                {"$set": {"password": hash_password(user["password"])}},
            )
    print(f"{found} plaintext password(s) {'hashed' if apply else 'found. Re-run with --apply to hash them'}.")


if __name__ == "__main__":
    asyncio.run(main("--apply" in sys.argv))
