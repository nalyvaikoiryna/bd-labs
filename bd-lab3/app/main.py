from app.db import Base, engine
from app.models import WeatherRecord


def create_tables() -> None:
    Base.metadata.create_all(bind=engine)
    print("Table weather_records created successfully")


if __name__ == "__main__":
    create_tables()