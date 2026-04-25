import pandas as pd
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError

from app.db import SessionLocal
from app.models import WeatherRecord, WindDirection


CSV_FILE_PATH = "data/GlobalWeatherRepository.csv"


def parse_datetime(value: str):
    if pd.isna(value):
        return None
    return pd.to_datetime(value).to_pydatetime()


def parse_time(value: str):
    if pd.isna(value):
        return None
    return pd.to_datetime(value, format="%I:%M %p").time()


def parse_wind_direction(value: str):
    if pd.isna(value):
        return None

    value = str(value).strip().upper()

    try:
        return WindDirection(value)
    except ValueError:
        return None


def import_weather_data():
    session = SessionLocal()

    try:
        df = pd.read_csv(CSV_FILE_PATH)

        for _, row in df.iterrows():
            weather_record = WeatherRecord(
                country=str(row["country"]).strip(),
                city=str(row["location_name"]).strip(),
                last_updated=parse_datetime(row["last_updated"]),
                sunrise=parse_time(row["sunrise"]),
                wind_degree=int(row["wind_degree"]) if not pd.isna(row["wind_degree"]) else 0,
                wind_kph=float(row["wind_kph"]) if not pd.isna(row["wind_kph"]) else 0.0,
                wind_direction=parse_wind_direction(row["wind_direction"]),
                gust_kph=float(row["gust_kph"]) if not pd.isna(row["gust_kph"]) else None,
            )

            if weather_record.wind_direction is None:
                continue

            if weather_record.last_updated is None or weather_record.sunrise is None:
                continue

            session.add(weather_record)

        session.commit()
        print("CSV data imported successfully.")

    except FileNotFoundError:
        print(f"File not found: {CSV_FILE_PATH}")
    except SQLAlchemyError as e:
        session.rollback()
        print(f"Database error: {e}")
    except Exception as e:
        session.rollback()
        print(f"Unexpected error: {e}")
    finally:
        session.close()


if __name__ == "__main__":
    import_weather_data()