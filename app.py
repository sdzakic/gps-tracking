import os
from datetime import datetime, date

from flask import Flask, jsonify, request
from flask_cors import CORS
from sqlalchemy import or_, func

from extensions import db, migrate
from models import (
    VozniPark, Vozilo, GpsUredaj, Vozac, Voznja,
    GpsTocka, Zona, Dogadjaj, Tankiranje, Servis,
)

app = Flask(__name__)
CORS(app)

# ---------------------------------------------------------------------------
# Konfiguracija baze
#
# Po defaultu koristimo MySQL. Connection string se čita iz environment
# varijable DATABASE_URL (tako ga postavlja i docker-compose), a ako je nema,
# koristi se lokalni MySQL (korisnik "gps", lozinka "gps", baza "gps").
#
# Za brzo testiranje bez MySQL-a možeš odkomentirati SQLite liniju.
# ---------------------------------------------------------------------------
basedir = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL",
    "mysql+pymysql://gps:gps@localhost:3306/gps",
)
# app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(basedir, "gps.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
migrate.init_app(app, db)


# ---------------------------------------------------------------------------
# Pomoćne funkcije
# ---------------------------------------------------------------------------
def parse_date(value):
    """ '2025-01-31' -> date | None """
    if not value:
        return None
    return date.fromisoformat(value)


def parse_datetime(value):
    """ '2025-01-31T08:30:00' -> datetime | None """
    if not value:
        return None
    return datetime.fromisoformat(value)


def paginated_response(upit):
    """Vrati standardni paginirani odgovor za neki SQLAlchemy upit."""
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 5, type=int)

    paginacija = upit.paginate(page=page, per_page=per_page, error_out=False)
    if page > paginacija.pages and paginacija.pages > 0:
        paginacija = upit.paginate(page=paginacija.pages, per_page=per_page, error_out=False)

    return jsonify({
        "items": [r.to_dict() for r in paginacija.items],
        "page": paginacija.page,
        "per_page": paginacija.per_page,
        "total": paginacija.total,
        "pages": paginacija.pages,
    })


@app.route("/")
def index():
    return "GPS praćenje vozila - API"


# ---------------------------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------------------------
@app.route("/dashboard", methods=["GET"])
def dashboard():
    ukupna_km = db.session.query(func.coalesce(func.sum(Voznja.udaljenost_km), 0)).scalar()
    prosjek_km = db.session.query(func.coalesce(func.avg(Voznja.udaljenost_km), 0)).scalar()

    return jsonify({
        "broj_vozila": Vozilo.query.count(),
        "aktivnih_vozila": Vozilo.query.filter_by(status="aktivno").count(),
        "vozila_na_servisu": Vozilo.query.filter_by(status="servis").count(),
        "broj_vozaca": Vozac.query.count(),
        "broj_voznji": Voznja.query.count(),
        "voznje_u_tijeku": Voznja.query.filter_by(status="u_tijeku").count(),
        "otvoreni_alarmi": Dogadjaj.query.filter_by(rijesen=False).count(),
        "ukupno_km": round(float(ukupna_km), 2),
        "prosjecno_km_po_voznji": round(float(prosjek_km), 2),
    })


# ---------------------------------------------------------------------------
# MAPA - zadnja poznata pozicija svakog vozila (za prikaz na karti)
# ---------------------------------------------------------------------------
@app.route("/mapa/vozila", methods=["GET"])
def mapa_vozila():
    rezultat = []
    for v in Vozilo.query.all():
        tocka = (GpsTocka.query
                 .join(Voznja, GpsTocka.voznja_id == Voznja.id)
                 .filter(Voznja.vozilo_id == v.id)
                 .order_by(GpsTocka.vrijeme.desc())
                 .first())
        if tocka is None:
            continue  # nemamo poziciju za ovo vozilo
        rezultat.append({
            "vozilo_id": v.id,
            "registracija": v.registracija,
            "marka": v.marka,
            "model": v.model,
            "status": v.status,
            "latitude": tocka.latitude,
            "longitude": tocka.longitude,
            "brzina": tocka.brzina,
            "vrijeme": tocka.vrijeme.isoformat() if tocka.vrijeme else None,
        })
    return jsonify(rezultat)


# ---------------------------------------------------------------------------
# VOZNI PARKOVI
# ---------------------------------------------------------------------------
@app.route("/vozni-parkovi", methods=["GET"])
def vozni_parkovi():
    return jsonify([p.to_dict() for p in VozniPark.query.order_by(VozniPark.id).all()])


@app.route("/vozni-parkovi-dropdown", methods=["GET"])
def vozni_parkovi_dropdown():
    return jsonify([{"title": p.naziv, "value": p.id} for p in VozniPark.query.all()])


@app.route("/vozni-parkovi/<id>", methods=["GET"])
def vozni_park(id):
    return jsonify(VozniPark.query.get(id).to_dict())


@app.route("/vozni-parkovi", methods=["POST"])
def novi_vozni_park():
    data = request.get_json()
    park = VozniPark(naziv=data.get("naziv"), adresa=data.get("adresa"), grad=data.get("grad"))
    db.session.add(park)
    db.session.commit()
    return jsonify(park.to_dict()), 201


@app.route("/vozni-parkovi/<id>", methods=["PUT"])
def uredi_vozni_park(id):
    park = VozniPark.query.get(id)
    data = request.get_json()
    park.naziv = data.get("naziv")
    park.adresa = data.get("adresa")
    park.grad = data.get("grad")
    db.session.commit()
    return jsonify(park.to_dict())


@app.route("/vozni-parkovi/<id>", methods=["DELETE"])
def izbrisi_vozni_park(id):
    db.session.delete(VozniPark.query.get(id))
    db.session.commit()
    return "Izbrisano"


# ---------------------------------------------------------------------------
# VOZILA  (pretraga + paginacija + join na vozni park)
# ---------------------------------------------------------------------------
@app.route("/vozila", methods=["GET"])
def vozila():
    q = request.args.get("q", "", type=str)
    status = request.args.get("status", "", type=str)

    upit = Vozilo.query.outerjoin(VozniPark, Vozilo.vozni_park_id == VozniPark.id)

    if q:
        pojam = f"%{q}%"
        upit = upit.filter(or_(
            Vozilo.registracija.ilike(pojam),
            Vozilo.marka.ilike(pojam),
            Vozilo.model.ilike(pojam),
            VozniPark.naziv.ilike(pojam),
        ))
    if status:
        upit = upit.filter(Vozilo.status == status)

    return paginated_response(upit.order_by(Vozilo.id))


@app.route("/vozila-dropdown", methods=["GET"])
def vozila_dropdown():
    return jsonify([
        {"title": f"{v.registracija} ({v.marka})", "value": v.id}
        for v in Vozilo.query.all()
    ])


@app.route("/vozila/<id>", methods=["GET"])
def vozilo(id):
    return jsonify(Vozilo.query.get(id).to_dict())


@app.route("/vozila", methods=["POST"])
def novo_vozilo():
    data = request.get_json()
    v = Vozilo(
        registracija=data.get("registracija"),
        marka=data.get("marka"),
        model=data.get("model"),
        godina=data.get("godina"),
        vrsta_goriva=data.get("vrsta_goriva"),
        status=data.get("status", "aktivno"),
        vozni_park_id=data.get("vozni_park_id"),
    )
    db.session.add(v)
    db.session.commit()
    return jsonify(v.to_dict()), 201


@app.route("/vozila/<id>", methods=["PUT"])
def uredi_vozilo(id):
    v = Vozilo.query.get(id)
    data = request.get_json()
    v.registracija = data.get("registracija")
    v.marka = data.get("marka")
    v.model = data.get("model")
    v.godina = data.get("godina")
    v.vrsta_goriva = data.get("vrsta_goriva")
    v.status = data.get("status")
    v.vozni_park_id = data.get("vozni_park_id")
    db.session.commit()
    return jsonify(v.to_dict())


@app.route("/vozila/<id>", methods=["DELETE"])
def izbrisi_vozilo(id):
    db.session.delete(Vozilo.query.get(id))
    db.session.commit()
    return "Izbrisano"


# ---------------------------------------------------------------------------
# GPS UREĐAJI
# ---------------------------------------------------------------------------
@app.route("/gps-uredaji", methods=["GET"])
def gps_uredaji():
    return jsonify([u.to_dict() for u in GpsUredaj.query.order_by(GpsUredaj.id).all()])


@app.route("/gps-uredaji/<id>", methods=["GET"])
def gps_uredaj(id):
    return jsonify(GpsUredaj.query.get(id).to_dict())


@app.route("/gps-uredaji", methods=["POST"])
def novi_gps_uredaj():
    data = request.get_json()
    u = GpsUredaj(
        imei=data.get("imei"),
        model=data.get("model"),
        datum_montaze=parse_date(data.get("datum_montaze")),
        aktivan=data.get("aktivan", True),
        vozilo_id=data.get("vozilo_id"),
    )
    db.session.add(u)
    db.session.commit()
    return jsonify(u.to_dict()), 201


@app.route("/gps-uredaji/<id>", methods=["PUT"])
def uredi_gps_uredaj(id):
    u = GpsUredaj.query.get(id)
    data = request.get_json()
    u.imei = data.get("imei")
    u.model = data.get("model")
    u.datum_montaze = parse_date(data.get("datum_montaze"))
    u.aktivan = data.get("aktivan")
    u.vozilo_id = data.get("vozilo_id")
    db.session.commit()
    return jsonify(u.to_dict())


@app.route("/gps-uredaji/<id>", methods=["DELETE"])
def izbrisi_gps_uredaj(id):
    db.session.delete(GpsUredaj.query.get(id))
    db.session.commit()
    return "Izbrisano"


# ---------------------------------------------------------------------------
# VOZAČI  (pretraga)
# ---------------------------------------------------------------------------
@app.route("/vozaci", methods=["GET"])
def vozaci():
    q = request.args.get("q", "", type=str)
    upit = Vozac.query
    if q:
        pojam = f"%{q}%"
        upit = upit.filter(or_(
            Vozac.ime.ilike(pojam),
            Vozac.prezime.ilike(pojam),
            Vozac.broj_dozvole.ilike(pojam),
        ))
    return jsonify([v.to_dict() for v in upit.order_by(Vozac.id).all()])


@app.route("/vozaci-dropdown", methods=["GET"])
def vozaci_dropdown():
    return jsonify([
        {"title": f"{v.ime} {v.prezime}", "value": v.id} for v in Vozac.query.all()
    ])


@app.route("/vozaci/<id>", methods=["GET"])
def vozac(id):
    return jsonify(Vozac.query.get(id).to_dict())


@app.route("/vozaci", methods=["POST"])
def novi_vozac():
    data = request.get_json()
    v = Vozac(
        ime=data.get("ime"),
        prezime=data.get("prezime"),
        broj_dozvole=data.get("broj_dozvole"),
        kategorija=data.get("kategorija"),
        telefon=data.get("telefon"),
    )
    db.session.add(v)
    db.session.commit()
    return jsonify(v.to_dict()), 201


@app.route("/vozaci/<id>", methods=["PUT"])
def uredi_vozaca(id):
    v = Vozac.query.get(id)
    data = request.get_json()
    v.ime = data.get("ime")
    v.prezime = data.get("prezime")
    v.broj_dozvole = data.get("broj_dozvole")
    v.kategorija = data.get("kategorija")
    v.telefon = data.get("telefon")
    db.session.commit()
    return jsonify(v.to_dict())


@app.route("/vozaci/<id>", methods=["DELETE"])
def izbrisi_vozaca(id):
    db.session.delete(Vozac.query.get(id))
    db.session.commit()
    return "Izbrisano"


# ---------------------------------------------------------------------------
# VOŽNJE  (pretraga + paginacija + 2 strana ključa)
# ---------------------------------------------------------------------------
@app.route("/voznje", methods=["GET"])
def voznje():
    q = request.args.get("q", "", type=str)
    status = request.args.get("status", "", type=str)

    upit = (Voznja.query
            .outerjoin(Vozilo, Voznja.vozilo_id == Vozilo.id)
            .outerjoin(Vozac, Voznja.vozac_id == Vozac.id))

    if q:
        pojam = f"%{q}%"
        upit = upit.filter(or_(
            Vozilo.registracija.ilike(pojam),
            Vozac.ime.ilike(pojam),
            Vozac.prezime.ilike(pojam),
        ))
    if status:
        upit = upit.filter(Voznja.status == status)

    return paginated_response(upit.order_by(Voznja.id.desc()))


@app.route("/voznje-dropdown", methods=["GET"])
def voznje_dropdown():
    return jsonify([
        {"title": f"Vožnja #{vz.id} - {vz.vozilo.registracija if vz.vozilo else '?'}", "value": vz.id}
        for vz in Voznja.query.all()
    ])


@app.route("/voznje/<id>", methods=["GET"])
def voznja(id):
    return jsonify(Voznja.query.get(id).to_dict())


@app.route("/voznje", methods=["POST"])
def nova_voznja():
    data = request.get_json()
    vz = Voznja(
        vrijeme_pocetka=parse_datetime(data.get("vrijeme_pocetka")),
        vrijeme_kraja=parse_datetime(data.get("vrijeme_kraja")),
        udaljenost_km=data.get("udaljenost_km"),
        status=data.get("status", "u_tijeku"),
        vozilo_id=data.get("vozilo_id"),
        vozac_id=data.get("vozac_id"),
    )
    db.session.add(vz)
    db.session.commit()
    return jsonify(vz.to_dict()), 201


@app.route("/voznje/<id>", methods=["PUT"])
def uredi_voznju(id):
    vz = Voznja.query.get(id)
    data = request.get_json()
    vz.vrijeme_pocetka = parse_datetime(data.get("vrijeme_pocetka"))
    vz.vrijeme_kraja = parse_datetime(data.get("vrijeme_kraja"))
    vz.udaljenost_km = data.get("udaljenost_km")
    vz.status = data.get("status")
    vz.vozilo_id = data.get("vozilo_id")
    vz.vozac_id = data.get("vozac_id")
    db.session.commit()
    return jsonify(vz.to_dict())


@app.route("/voznje/<id>", methods=["DELETE"])
def izbrisi_voznju(id):
    db.session.delete(Voznja.query.get(id))
    db.session.commit()
    return "Izbrisano"


# ---------------------------------------------------------------------------
# GPS TOČKE  (velika tablica -> paginacija + filter po vožnji)
# ---------------------------------------------------------------------------
@app.route("/gps-tocke", methods=["GET"])
def gps_tocke():
    voznja_id = request.args.get("voznja_id", type=int)
    upit = GpsTocka.query
    if voznja_id:
        upit = upit.filter_by(voznja_id=voznja_id)
    return paginated_response(upit.order_by(GpsTocka.vrijeme))


# ---------------------------------------------------------------------------
# ZONE (geofence)
# ---------------------------------------------------------------------------
@app.route("/zone", methods=["GET"])
def zone():
    return jsonify([z.to_dict() for z in Zona.query.order_by(Zona.id).all()])


@app.route("/zone-dropdown", methods=["GET"])
def zone_dropdown():
    return jsonify([{"title": z.naziv, "value": z.id} for z in Zona.query.all()])


@app.route("/zone/<id>", methods=["GET"])
def zona(id):
    return jsonify(Zona.query.get(id).to_dict())


@app.route("/zone", methods=["POST"])
def nova_zona():
    data = request.get_json()
    z = Zona(naziv=data.get("naziv"), opis=data.get("opis"), tip=data.get("tip", "dozvoljena"))
    db.session.add(z)
    db.session.commit()
    return jsonify(z.to_dict()), 201


@app.route("/zone/<id>", methods=["PUT"])
def uredi_zonu(id):
    z = Zona.query.get(id)
    data = request.get_json()
    z.naziv = data.get("naziv")
    z.opis = data.get("opis")
    z.tip = data.get("tip")
    db.session.commit()
    return jsonify(z.to_dict())


@app.route("/zone/<id>", methods=["DELETE"])
def izbrisi_zonu(id):
    db.session.delete(Zona.query.get(id))
    db.session.commit()
    return "Izbrisano"


# ---------------------------------------------------------------------------
# DOGAĐAJI / ALARMI  (paginacija + filteri)
# ---------------------------------------------------------------------------
@app.route("/dogadjaji", methods=["GET"])
def dogadjaji():
    vozilo_id = request.args.get("vozilo_id", type=int)
    rijesen = request.args.get("rijesen", type=str)

    upit = Dogadjaj.query
    if vozilo_id:
        upit = upit.filter_by(vozilo_id=vozilo_id)
    if rijesen in ("true", "false"):
        upit = upit.filter_by(rijesen=(rijesen == "true"))

    return paginated_response(upit.order_by(Dogadjaj.vrijeme.desc()))


@app.route("/dogadjaji/<id>", methods=["GET"])
def dogadjaj(id):
    return jsonify(Dogadjaj.query.get(id).to_dict())


@app.route("/dogadjaji", methods=["POST"])
def novi_dogadjaj():
    data = request.get_json()
    d = Dogadjaj(
        tip=data.get("tip"),
        vrijeme=parse_datetime(data.get("vrijeme")),
        opis=data.get("opis"),
        rijesen=data.get("rijesen", False),
        vozilo_id=data.get("vozilo_id"),
        voznja_id=data.get("voznja_id"),
        zona_id=data.get("zona_id"),
    )
    db.session.add(d)
    db.session.commit()
    return jsonify(d.to_dict()), 201


@app.route("/dogadjaji/<id>", methods=["PUT"])
def uredi_dogadjaj(id):
    d = Dogadjaj.query.get(id)
    data = request.get_json()
    d.tip = data.get("tip")
    d.vrijeme = parse_datetime(data.get("vrijeme"))
    d.opis = data.get("opis")
    d.rijesen = data.get("rijesen")
    d.vozilo_id = data.get("vozilo_id")
    d.voznja_id = data.get("voznja_id")
    d.zona_id = data.get("zona_id")
    db.session.commit()
    return jsonify(d.to_dict())


@app.route("/dogadjaji/<id>", methods=["DELETE"])
def izbrisi_dogadjaj(id):
    db.session.delete(Dogadjaj.query.get(id))
    db.session.commit()
    return "Izbrisano"


# ---------------------------------------------------------------------------
# TANKIRANJA
# ---------------------------------------------------------------------------
@app.route("/tankiranja", methods=["GET"])
def tankiranja():
    vozilo_id = request.args.get("vozilo_id", type=int)
    upit = Tankiranje.query
    if vozilo_id:
        upit = upit.filter_by(vozilo_id=vozilo_id)
    return paginated_response(upit.order_by(Tankiranje.datum.desc()))


@app.route("/tankiranja/<id>", methods=["GET"])
def tankiranje(id):
    return jsonify(Tankiranje.query.get(id).to_dict())


@app.route("/tankiranja", methods=["POST"])
def novo_tankiranje():
    data = request.get_json()
    t = Tankiranje(
        datum=parse_date(data.get("datum")),
        litara=data.get("litara"),
        cijena=data.get("cijena"),
        kilometraza=data.get("kilometraza"),
        vozilo_id=data.get("vozilo_id"),
        vozac_id=data.get("vozac_id"),
    )
    db.session.add(t)
    db.session.commit()
    return jsonify(t.to_dict()), 201


@app.route("/tankiranja/<id>", methods=["PUT"])
def uredi_tankiranje(id):
    t = Tankiranje.query.get(id)
    data = request.get_json()
    t.datum = parse_date(data.get("datum"))
    t.litara = data.get("litara")
    t.cijena = data.get("cijena")
    t.kilometraza = data.get("kilometraza")
    t.vozilo_id = data.get("vozilo_id")
    t.vozac_id = data.get("vozac_id")
    db.session.commit()
    return jsonify(t.to_dict())


@app.route("/tankiranja/<id>", methods=["DELETE"])
def izbrisi_tankiranje(id):
    db.session.delete(Tankiranje.query.get(id))
    db.session.commit()
    return "Izbrisano"


# ---------------------------------------------------------------------------
# SERVISI  (pretraga + paginacija)
# ---------------------------------------------------------------------------
@app.route("/servisi", methods=["GET"])
def servisi():
    q = request.args.get("q", "", type=str)
    status = request.args.get("status", "", type=str)

    upit = Servis.query.outerjoin(Vozilo, Servis.vozilo_id == Vozilo.id)
    if q:
        pojam = f"%{q}%"
        upit = upit.filter(or_(
            Servis.vrsta.ilike(pojam),
            Servis.opis.ilike(pojam),
            Vozilo.registracija.ilike(pojam),
        ))
    if status:
        upit = upit.filter(Servis.status == status)

    return paginated_response(upit.order_by(Servis.datum.desc()))


@app.route("/servisi/<id>", methods=["GET"])
def servis(id):
    return jsonify(Servis.query.get(id).to_dict())


@app.route("/servisi", methods=["POST"])
def novi_servis():
    data = request.get_json()
    s = Servis(
        datum=parse_date(data.get("datum")),
        vrsta=data.get("vrsta"),
        trosak=data.get("trosak"),
        opis=data.get("opis"),
        status=data.get("status", "planiran"),
        vozilo_id=data.get("vozilo_id"),
    )
    db.session.add(s)
    db.session.commit()
    return jsonify(s.to_dict()), 201


@app.route("/servisi/<id>", methods=["PUT"])
def uredi_servis(id):
    s = Servis.query.get(id)
    data = request.get_json()
    s.datum = parse_date(data.get("datum"))
    s.vrsta = data.get("vrsta")
    s.trosak = data.get("trosak")
    s.opis = data.get("opis")
    s.status = data.get("status")
    s.vozilo_id = data.get("vozilo_id")
    db.session.commit()
    return jsonify(s.to_dict())


@app.route("/servisi/<id>", methods=["DELETE"])
def izbrisi_servis(id):
    db.session.delete(Servis.query.get(id))
    db.session.commit()
    return "Izbrisano"


if __name__ == "__main__":
    # host 0.0.0.0 da je dostupno i izvan Docker kontejnera
    app.run(host="0.0.0.0", port=5005, debug=True)
