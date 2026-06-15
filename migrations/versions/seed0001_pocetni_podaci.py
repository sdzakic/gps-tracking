"""pocetni (boilerplate) podaci za GPS pracenje vozila

Revision ID: seed0001
Revises: 4ebef6ead5c5
Create Date: 2026-06-15

Ova migracija NE mijenja shemu - samo ubacuje primjerne (boilerplate) podatke
u sve tablice, tako da aplikacija ima s čime raditi odmah nakon `flask db upgrade`.
"""
from datetime import date, datetime

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "seed0001"
down_revision = "4ebef6ead5c5"
branch_labels = None
depends_on = None


# ---------------------------------------------------------------------------
# Lagane definicije tablica (samo stupci koje punimo) za op.bulk_insert
# ---------------------------------------------------------------------------
vozni_parkovi = sa.table(
    "vozni_parkovi",
    sa.column("id", sa.Integer),
    sa.column("naziv", sa.String),
    sa.column("adresa", sa.String),
    sa.column("grad", sa.String),
)

vozaci = sa.table(
    "vozaci",
    sa.column("id", sa.Integer),
    sa.column("ime", sa.String),
    sa.column("prezime", sa.String),
    sa.column("broj_dozvole", sa.String),
    sa.column("kategorija", sa.String),
    sa.column("telefon", sa.String),
)

vozila = sa.table(
    "vozila",
    sa.column("id", sa.Integer),
    sa.column("registracija", sa.String),
    sa.column("marka", sa.String),
    sa.column("model", sa.String),
    sa.column("godina", sa.Integer),
    sa.column("vrsta_goriva", sa.String),
    sa.column("status", sa.String),
    sa.column("vozni_park_id", sa.Integer),
)

gps_uredaji = sa.table(
    "gps_uredaji",
    sa.column("id", sa.Integer),
    sa.column("imei", sa.String),
    sa.column("model", sa.String),
    sa.column("datum_montaze", sa.Date),
    sa.column("aktivan", sa.Boolean),
    sa.column("vozilo_id", sa.Integer),
)

zone = sa.table(
    "zone",
    sa.column("id", sa.Integer),
    sa.column("naziv", sa.String),
    sa.column("opis", sa.String),
    sa.column("tip", sa.String),
)

voznje = sa.table(
    "voznje",
    sa.column("id", sa.Integer),
    sa.column("vrijeme_pocetka", sa.DateTime),
    sa.column("vrijeme_kraja", sa.DateTime),
    sa.column("udaljenost_km", sa.Float),
    sa.column("status", sa.String),
    sa.column("vozilo_id", sa.Integer),
    sa.column("vozac_id", sa.Integer),
)

gps_tocke = sa.table(
    "gps_tocke",
    sa.column("id", sa.Integer),
    sa.column("latitude", sa.Float),
    sa.column("longitude", sa.Float),
    sa.column("brzina", sa.Float),
    sa.column("vrijeme", sa.DateTime),
    sa.column("voznja_id", sa.Integer),
)

dogadjaji = sa.table(
    "dogadjaji",
    sa.column("id", sa.Integer),
    sa.column("tip", sa.String),
    sa.column("vrijeme", sa.DateTime),
    sa.column("opis", sa.String),
    sa.column("rijesen", sa.Boolean),
    sa.column("vozilo_id", sa.Integer),
    sa.column("voznja_id", sa.Integer),
    sa.column("zona_id", sa.Integer),
)

tankiranja = sa.table(
    "tankiranja",
    sa.column("id", sa.Integer),
    sa.column("datum", sa.Date),
    sa.column("litara", sa.Float),
    sa.column("cijena", sa.Float),
    sa.column("kilometraza", sa.Integer),
    sa.column("vozilo_id", sa.Integer),
    sa.column("vozac_id", sa.Integer),
)

servisi = sa.table(
    "servisi",
    sa.column("id", sa.Integer),
    sa.column("datum", sa.Date),
    sa.column("vrsta", sa.String),
    sa.column("trosak", sa.Float),
    sa.column("opis", sa.String),
    sa.column("status", sa.String),
    sa.column("vozilo_id", sa.Integer),
)


def upgrade():
    op.bulk_insert(vozni_parkovi, [
        {"id": 1, "naziv": "Glavni depo", "adresa": "Slavonska avenija 1", "grad": "Zagreb"},
        {"id": 2, "naziv": "Depo Split", "adresa": "Domovinskog rata 22", "grad": "Split"},
    ])

    op.bulk_insert(vozaci, [
        {"id": 1, "ime": "Ivan", "prezime": "Horvat", "broj_dozvole": "HR-1001", "kategorija": "B", "telefon": "091-111-1111"},
        {"id": 2, "ime": "Marko", "prezime": "Marić", "broj_dozvole": "HR-1002", "kategorija": "C", "telefon": "091-222-2222"},
        {"id": 3, "ime": "Ana", "prezime": "Kovač", "broj_dozvole": "HR-1003", "kategorija": "B", "telefon": "091-333-3333"},
        {"id": 4, "ime": "Petra", "prezime": "Novak", "broj_dozvole": "HR-1004", "kategorija": "D", "telefon": "091-444-4444"},
    ])

    op.bulk_insert(vozila, [
        {"id": 1, "registracija": "ZG-1234-AB", "marka": "Volkswagen", "model": "Caddy", "godina": 2021, "vrsta_goriva": "dizel", "status": "aktivno", "vozni_park_id": 1},
        {"id": 2, "registracija": "ZG-5678-CD", "marka": "Renault", "model": "Master", "godina": 2019, "vrsta_goriva": "dizel", "status": "servis", "vozni_park_id": 1},
        {"id": 3, "registracija": "ST-1111-AA", "marka": "Tesla", "model": "Model 3", "godina": 2023, "vrsta_goriva": "struja", "status": "aktivno", "vozni_park_id": 2},
        {"id": 4, "registracija": "ZG-9012-EF", "marka": "Opel", "model": "Combo", "godina": 2020, "vrsta_goriva": "benzin", "status": "aktivno", "vozni_park_id": 1},
        {"id": 5, "registracija": "ST-2222-BB", "marka": "Iveco", "model": "Daily", "godina": 2018, "vrsta_goriva": "dizel", "status": "neaktivno", "vozni_park_id": 2},
    ])

    op.bulk_insert(gps_uredaji, [
        {"id": 1, "imei": "350612071111111", "model": "Teltonika FMB920", "datum_montaze": date(2021, 3, 15), "aktivan": True, "vozilo_id": 1},
        {"id": 2, "imei": "350612072222222", "model": "Teltonika FMB920", "datum_montaze": date(2019, 7, 1), "aktivan": True, "vozilo_id": 2},
        {"id": 3, "imei": "350612073333333", "model": "Queclink GV300", "datum_montaze": date(2023, 2, 10), "aktivan": True, "vozilo_id": 3},
    ])

    op.bulk_insert(zone, [
        {"id": 1, "naziv": "Skladište Zagreb", "opis": "Glavno skladište i utovar", "tip": "dozvoljena"},
        {"id": 2, "naziv": "Centar - zabrana teretnih", "opis": "Zona zabrane za teretna vozila", "tip": "zabranjena"},
        {"id": 3, "naziv": "Servisna zona", "opis": "Ovlašteni servis", "tip": "dozvoljena"},
    ])

    op.bulk_insert(voznje, [
        {"id": 1, "vrijeme_pocetka": datetime(2025, 6, 1, 8, 0), "vrijeme_kraja": datetime(2025, 6, 1, 9, 15), "udaljenost_km": 42.5, "status": "zavrsena", "vozilo_id": 1, "vozac_id": 1},
        {"id": 2, "vrijeme_pocetka": datetime(2025, 6, 2, 7, 30), "vrijeme_kraja": datetime(2025, 6, 2, 8, 10), "udaljenost_km": 18.2, "status": "zavrsena", "vozilo_id": 3, "vozac_id": 3},
        {"id": 3, "vrijeme_pocetka": datetime(2025, 6, 3, 10, 0), "vrijeme_kraja": None, "udaljenost_km": None, "status": "u_tijeku", "vozilo_id": 1, "vozac_id": 2},
        {"id": 4, "vrijeme_pocetka": datetime(2025, 6, 3, 9, 0), "vrijeme_kraja": datetime(2025, 6, 3, 11, 30), "udaljenost_km": 87.0, "status": "zavrsena", "vozilo_id": 4, "vozac_id": 4},
    ])

    op.bulk_insert(gps_tocke, [
        {"id": 1, "latitude": 45.8150, "longitude": 15.9819, "brzina": 0.0, "vrijeme": datetime(2025, 6, 1, 8, 0), "voznja_id": 1},
        {"id": 2, "latitude": 45.8201, "longitude": 15.9750, "brzina": 48.0, "vrijeme": datetime(2025, 6, 1, 8, 20), "voznja_id": 1},
        {"id": 3, "latitude": 45.8300, "longitude": 15.9600, "brzina": 62.0, "vrijeme": datetime(2025, 6, 1, 8, 45), "voznja_id": 1},
        {"id": 4, "latitude": 45.8350, "longitude": 15.9550, "brzina": 0.0, "vrijeme": datetime(2025, 6, 1, 9, 15), "voznja_id": 1},
        {"id": 5, "latitude": 43.5081, "longitude": 16.4402, "brzina": 0.0, "vrijeme": datetime(2025, 6, 2, 7, 30), "voznja_id": 2},
        {"id": 6, "latitude": 43.5150, "longitude": 16.4500, "brzina": 35.0, "vrijeme": datetime(2025, 6, 2, 7, 50), "voznja_id": 2},
        {"id": 7, "latitude": 43.5200, "longitude": 16.4600, "brzina": 0.0, "vrijeme": datetime(2025, 6, 2, 8, 10), "voznja_id": 2},
        {"id": 8, "latitude": 45.8000, "longitude": 16.0000, "brzina": 90.0, "vrijeme": datetime(2025, 6, 3, 9, 30), "voznja_id": 4},
    ])

    op.bulk_insert(dogadjaji, [
        {"id": 1, "tip": "prekoracenje_brzine", "vrijeme": datetime(2025, 6, 3, 9, 30), "opis": "Brzina 90 km/h u zoni 50", "rijesen": False, "vozilo_id": 4, "voznja_id": 4, "zona_id": None},
        {"id": 2, "tip": "ulaz_u_zonu", "vrijeme": datetime(2025, 6, 2, 7, 50), "opis": "Ulazak u zabranjenu zonu", "rijesen": False, "vozilo_id": 3, "voznja_id": 2, "zona_id": 2},
        {"id": 3, "tip": "izlaz_iz_zone", "vrijeme": datetime(2025, 6, 1, 9, 0), "opis": "Izlazak iz dozvoljene zone", "rijesen": True, "vozilo_id": 1, "voznja_id": 1, "zona_id": 1},
    ])

    op.bulk_insert(tankiranja, [
        {"id": 1, "datum": date(2025, 6, 1), "litara": 45.0, "cijena": 70.20, "kilometraza": 120300, "vozilo_id": 1, "vozac_id": 1},
        {"id": 2, "datum": date(2025, 6, 2), "litara": 38.5, "cijena": 60.00, "kilometraza": 98500, "vozilo_id": 4, "vozac_id": 4},
        {"id": 3, "datum": date(2025, 5, 30), "litara": 60.0, "cijena": 92.00, "kilometraza": 210000, "vozilo_id": 2, "vozac_id": 2},
    ])

    op.bulk_insert(servisi, [
        {"id": 1, "datum": date(2025, 5, 20), "vrsta": "redovni", "trosak": 150.0, "opis": "Zamjena ulja i filtera", "status": "zavrsen", "vozilo_id": 1},
        {"id": 2, "datum": date(2025, 6, 4), "vrsta": "popravak", "trosak": 0.0, "opis": "Kvar na kočnicama", "status": "u_tijeku", "vozilo_id": 2},
        {"id": 3, "datum": date(2025, 7, 1), "vrsta": "registracija", "trosak": 120.0, "opis": "Tehnički pregled i registracija", "status": "planiran", "vozilo_id": 5},
    ])


def downgrade():
    # Brišemo obrnutim redoslijedom zbog stranih ključeva.
    for tablica in [
        "servisi", "tankiranja", "dogadjaji", "gps_tocke", "voznje",
        "zone", "gps_uredaji", "vozila", "vozaci", "vozni_parkovi",
    ]:
        op.execute(f"DELETE FROM {tablica}")
