from backend.app.database import init_db
from backend.app.main import seed_demo_user


if __name__ == "__main__":
    init_db()
    seed_demo_user()
    print("Database initialized and demo administrator synchronization complete.")
