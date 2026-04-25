from datetime import datetime
from sqlalchemy.orm import joinedload

from app.db import SessionLocal
from app.models import WeatherRecord


MIN_DATE = datetime(2023, 8, 29).date()


def search_weather_by_country_and_date(country: str, date_str: str) -> None:
    session = SessionLocal()

    try:
        target_date = datetime.strptime(date_str, "%Y-%m-%d").date()

        if target_date < MIN_DATE:
            print("Please enter a date starting from 2023-08-29.")
            return

        records = (
            session.query(WeatherRecord)
            .options(joinedload(WeatherRecord.wind))
            .filter(WeatherRecord.country.ilike(country))
            .all()
        )

        filtered_records = [
            record for record in records
            if record.last_updated.date() == target_date
        ]

        if not filtered_records:
            print("No weather data found for this country and date.")
            return

        for record in filtered_records:
            print("=" * 50)
            print(f"Country: {record.country}")
            print(f"City: {record.city}")
            print(f"Last updated: {record.last_updated}")
            print(f"Sunrise: {record.sunrise}")

            if record.wind:
                print("--- Wind data ---")
                print(f"Wind degree: {record.wind.wind_degree}")
                print(f"Wind speed (kph): {record.wind.wind_kph}")
                print(f"Wind direction: {record.wind.wind_direction.value}")
                print(f"Gust kph: {record.wind.gust_kph}")
                print(f"Is worth going outside: {record.wind.is_worth_going_outside}")
            else:
                print("No wind data available.")

    except ValueError:
        print("Invalid date format. Use YYYY-MM-DD.")
    finally:
        session.close()


def run_console() -> None:
    print("Weather data is available only starting from 2023-08-29.")
    country = input("Enter country: ").strip()
    date_str = input("Enter date (YYYY-MM-DD): ").strip()

    search_weather_by_country_and_date(country, date_str)


if __name__ == "__main__":
    run_console()