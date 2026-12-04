from database.connection import engine, Base

# Import all models so SQLAlchemy registers their tables
from database import models


def initialize_database():

    print("Initializing TalentMatch-AI database...")

    Base.metadata.create_all(bind=engine)

    print("Database tables created successfully!")


if __name__ == "__main__":
    initialize_database()