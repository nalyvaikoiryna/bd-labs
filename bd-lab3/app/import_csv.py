import pandas as pd
from sqlalchemy.exc import SQLAlchemyError

from app.db import SessionLocal
from app.models import WeatherRecord, Wind, WindDirection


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


def should_go_outside(wind_kph: float, gust_kph: float | None) -> bool:
    if wind_kph > 20:
        return False
    if gust_kph is not None and gust_kph > 30:
        return False
    return True


def import_weather_data():
    session = SessionLocal()

    try:
        df = pd.read_csv(CSV_FILE_PATH)

        for _, row in df.iterrows():
            last_updated = parse_datetime(row["last_updated"])
            sunrise = parse_time(row["sunrise"])
            wind_direction = parse_wind_direction(row["wind_direction"])

            if last_updated is None or sunrise is None or wind_direction is None:
                continue

            wind_kph = float(row["wind_kph"]) if not pd.isna(row["wind_kph"]) else 0.0
            gust_kph = float(row["gust_kph"]) if not pd.isna(row["gust_kph"]) else None
            wind_degree = int(row["wind_degree"]) if not pd.isna(row["wind_degree"]) else 0

            weather_record = WeatherRecord(
                country=str(row["country"]).strip(),
                city=str(row["location_name"]).strip(),
                last_updated=last_updated,
                sunrise=sunrise,
            )

            session.add(weather_record)
            session.flush()

            wind = Wind(
                weather_record_id=weather_record.id,
                wind_degree=wind_degree,
                wind_kph=wind_kph,
                wind_direction=wind_direction,
                gust_kph=gust_kph,
                is_worth_going_outside=should_go_outside(wind_kph, gust_kph),
            )

            session.add(wind)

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