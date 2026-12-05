from src.config import DB
from src.database import Database

if __name__ == "__main__":
    db = Database()
    db.initialize()
    print(f"Database ready at {DB}.")
