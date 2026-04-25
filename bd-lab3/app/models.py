from datetime import datetime, time
import enum

from sqlalchemy import String, Integer, Float, DateTime, Time, Enum
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class WindDirection(enum.Enum):
    N = "N"
    NNE = "NNE"
    NE = "NE"
    ENE = "ENE"
    E = "E"
    ESE = "ESE"
    SE = "SE"
    SSE = "SSE"
    S = "S"
    SSW = "SSW"
    SW = "SW"
    WSW = "WSW"
    W = "W"
    WNW = "WNW"
    NW = "NW"
    NNW = "NNW"


class WeatherRecord(Base):
    __tablename__ = "weather_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    country: Mapped[str] = mapped_column(String(100), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)

    last_updated: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    sunrise: Mapped[time] = mapped_column(Time, nullable=False)

    wind_degree: Mapped[int] = mapped_column(Integer, nullable=False)
    wind_kph: Mapped[float] = mapped_column(Float, nullable=False)
    wind_direction: Mapped[WindDirection] = mapped_column(
        Enum(WindDirection, name="wind_direction_enum"),
        nullable=False
    )
    gust_kph: Mapped[float | None] = mapped_column(Float, nullable=True)

    def __repr__(self) -> str:
        return (
            f"WeatherRecord(id={self.id}, country='{self.country}', city='{self.city}', "
            f"last_updated={self.last_updated}, sunrise={self.sunrise}, "
            f"wind_degree={self.wind_degree}, wind_kph={self.wind_kph}, "
            f"wind_direction={self.wind_direction}, gust_kph={self.gust_kph})"
        )