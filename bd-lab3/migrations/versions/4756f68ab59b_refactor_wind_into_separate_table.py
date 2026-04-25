from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = "stage3_refactor_wind"
down_revision = None
branch_labels = None
depends_on = None


wind_direction_enum = postgresql.ENUM(
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
    name="wind_direction_enum",
    create_type=False
)


def upgrade():
    op.create_table(
        "wind",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "weather_record_id",
            sa.Integer(),
            sa.ForeignKey("weather_records.id", ondelete="CASCADE"),
            nullable=False,
            unique=True
        ),
        sa.Column("wind_degree", sa.Integer(), nullable=False),
        sa.Column("wind_kph", sa.Float(), nullable=False),
        sa.Column("wind_direction", wind_direction_enum, nullable=False),
        sa.Column("gust_kph", sa.Float(), nullable=True),
        sa.Column(
            "is_worth_going_outside",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true()
        ),
    )

    op.execute("""
        INSERT INTO wind (
            weather_record_id,
            wind_degree,
            wind_kph,
            wind_direction,
            gust_kph,
            is_worth_going_outside
        )
        SELECT
            id,
            wind_degree,
            wind_kph,
            wind_direction,
            gust_kph,
            CASE
                WHEN wind_kph > 20 OR gust_kph > 30 THEN false
                ELSE true
            END
        FROM weather_records
    """)

    op.drop_column("weather_records", "wind_degree")
    op.drop_column("weather_records", "wind_kph")
    op.drop_column("weather_records", "wind_direction")
    op.drop_column("weather_records", "gust_kph")


def downgrade():
    op.add_column("weather_records", sa.Column("gust_kph", sa.Float(), nullable=True))
    op.add_column("weather_records", sa.Column("wind_direction", wind_direction_enum, nullable=False))
    op.add_column("weather_records", sa.Column("wind_kph", sa.Float(), nullable=False))
    op.add_column("weather_records", sa.Column("wind_degree", sa.Integer(), nullable=False))

    op.execute("""
        UPDATE weather_records wr
        SET
            wind_degree = w.wind_degree,
            wind_kph = w.wind_kph,
            wind_direction = w.wind_direction,
            gust_kph = w.gust_kph
        FROM wind w
        WHERE wr.id = w.weather_record_id
    """)

    op.drop_table("wind")