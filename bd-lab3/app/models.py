from datetime import datetime, time
import enum

from sqlalchemy import String, Integer, Float, DateTime, Time, Enum, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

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

    wind: Mapped["Wind"] = relationship(
        "Wind",
        back_populates="weather_record",
        uselist=False,
        cascade="all, delete-orphan"
    )


class Wind(Base):
    __tablename__ = "wind"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    weather_record_id: Mapped[int] = mapped_column(
        ForeignKey("weather_records.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )

    wind_degree: Mapped[int] = mapped_column(Integer, nullable=False)
    wind_kph: Mapped[float] = mapped_column(Float, nullable=False)
    wind_direction: Mapped[WindDirection] = mapped_column(
        Enum(WindDirection, name="wind_direction_enum"),
        nullable=False
    )
    gust_kph: Mapped[float | None] = mapped_column(Float, nullable=True)

    is_worth_going_outside: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    weather_record: Mapped["WeatherRecord"] = relationship(
        "WeatherRecord",
        back_populates="wind"
    )