from backend.app.database import Base, engine
from backend.app import db_models

def initialize_database():
    print("Initializing TransitIQ database...")

    Base.metadata.create_all(bind=engine)

    print("Database initialized successfully!")
    print("\nCreated tables:")

    for table_name in Base.metadata.tables.keys():
        print(f"- {table_name}")

if __name__ == "__main__":
    initialize_database()
