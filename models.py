from extensions import db


# ---------------------------------------------------------------------------
# Vozni park (depo / garaža kojoj vozila pripadaju)
# ---------------------------------------------------------------------------
class VozniPark(db.Model):
    __tablename__ = "vozni_parkovi"

    id = db.Column(db.Integer, primary_key=True)
    naziv = db.Column(db.String(80), nullable=False)
    adresa = db.Column(db.String(120), nullable=True)
    grad = db.Column(db.String(60), nullable=True)

    # 1 vozni park -> N vozila
    vozila = db.relationship("Vozilo", backref="vozni_park", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "naziv": self.naziv,
            "adresa": self.adresa,
            "grad": self.grad,
            "broj_vozila": len(self.vozila),
        }


# ---------------------------------------------------------------------------
# Vozilo
# ---------------------------------------------------------------------------
class Vozilo(db.Model):
    __tablename__ = "vozila"

    id = db.Column(db.Integer, primary_key=True)
    registracija = db.Column(db.String(20), nullable=False)
    marka = db.Column(db.String(40), nullable=False)
    model = db.Column(db.String(40), nullable=True)
    godina = db.Column(db.Integer, nullable=True)
    vrsta_goriva = db.Column(db.String(20), nullable=True)  # dizel, benzin, struja...
    status = db.Column(db.String(20), nullable=False, default="aktivno")  # aktivno, servis, neaktivno

    vozni_park_id = db.Column(db.Integer, db.ForeignKey("vozni_parkovi.id"), nullable=True)

    # 1 vozilo -> 1 GPS uređaj
    gps_uredaj = db.relationship("GpsUredaj", backref="vozilo", lazy=True, uselist=False)
    # 1 vozilo -> N vožnji / tankiranja / servisa / događaja
    voznje = db.relationship("Voznja", backref="vozilo", lazy=True)
    tankiranja = db.relationship("Tankiranje", backref="vozilo", lazy=True)
    servisi = db.relationship("Servis", backref="vozilo", lazy=True)
    dogadjaji = db.relationship("Dogadjaj", backref="vozilo", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "registracija": self.registracija,
            "marka": self.marka,
            "model": self.model,
            "godina": self.godina,
            "vrsta_goriva": self.vrsta_goriva,
            "status": self.status,
            "vozni_park_id": self.vozni_park_id,
            "vozni_park_naziv": self.vozni_park.naziv if self.vozni_park else "",
        }


# ---------------------------------------------------------------------------
# GPS uređaj (1:1 s vozilom)
# ---------------------------------------------------------------------------
class GpsUredaj(db.Model):
    __tablename__ = "gps_uredaji"

    id = db.Column(db.Integer, primary_key=True)
    imei = db.Column(db.String(20), nullable=False)
    model = db.Column(db.String(40), nullable=True)
    datum_montaze = db.Column(db.Date, nullable=True)
    aktivan = db.Column(db.Boolean, nullable=False, default=True)

    vozilo_id = db.Column(db.Integer, db.ForeignKey("vozila.id"), nullable=True, unique=True)

    def to_dict(self):
        return {
            "id": self.id,
            "imei": self.imei,
            "model": self.model,
            "datum_montaze": self.datum_montaze.isoformat() if self.datum_montaze else None,
            "aktivan": self.aktivan,
            "vozilo_id": self.vozilo_id,
            "vozilo_registracija": self.vozilo.registracija if self.vozilo else "",
        }


# ---------------------------------------------------------------------------
# Vozač
# ---------------------------------------------------------------------------
class Vozac(db.Model):
    __tablename__ = "vozaci"

    id = db.Column(db.Integer, primary_key=True)
    ime = db.Column(db.String(40), nullable=False)
    prezime = db.Column(db.String(40), nullable=False)
    broj_dozvole = db.Column(db.String(30), nullable=True)
    kategorija = db.Column(db.String(20), nullable=True)  # B, C, D...
    telefon = db.Column(db.String(30), nullable=True)

    voznje = db.relationship("Voznja", backref="vozac", lazy=True)
    tankiranja = db.relationship("Tankiranje", backref="vozac", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "ime": self.ime,
            "prezime": self.prezime,
            "broj_dozvole": self.broj_dozvole,
            "kategorija": self.kategorija,
            "telefon": self.telefon,
        }


# ---------------------------------------------------------------------------
# Vožnja (putovanje) -> ima 2 strana ključa (vozilo + vozač)
# ---------------------------------------------------------------------------
class Voznja(db.Model):
    __tablename__ = "voznje"

    id = db.Column(db.Integer, primary_key=True)
    vrijeme_pocetka = db.Column(db.DateTime, nullable=False)
    vrijeme_kraja = db.Column(db.DateTime, nullable=True)
    udaljenost_km = db.Column(db.Float, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="u_tijeku")  # u_tijeku, zavrsena

    vozilo_id = db.Column(db.Integer, db.ForeignKey("vozila.id"), nullable=True)
    vozac_id = db.Column(db.Integer, db.ForeignKey("vozaci.id"), nullable=True)

    # 1 vožnja -> N GPS točaka / događaja
    tocke = db.relationship("GpsTocka", backref="voznja", lazy=True)
    dogadjaji = db.relationship("Dogadjaj", backref="voznja", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "vrijeme_pocetka": self.vrijeme_pocetka.isoformat() if self.vrijeme_pocetka else None,
            "vrijeme_kraja": self.vrijeme_kraja.isoformat() if self.vrijeme_kraja else None,
            "udaljenost_km": self.udaljenost_km,
            "status": self.status,
            "vozilo_id": self.vozilo_id,
            "vozilo_registracija": self.vozilo.registracija if self.vozilo else "",
            "vozac_id": self.vozac_id,
            "vozac_ime_prezime": f"{self.vozac.ime} {self.vozac.prezime}" if self.vozac else "",
        }


# ---------------------------------------------------------------------------
# GPS točka (pozicija unutar vožnje) -> velika tablica, idealna za paginaciju
# ---------------------------------------------------------------------------
class GpsTocka(db.Model):
    __tablename__ = "gps_tocke"

    id = db.Column(db.Integer, primary_key=True)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    brzina = db.Column(db.Float, nullable=True)  # km/h
    vrijeme = db.Column(db.DateTime, nullable=False)

    voznja_id = db.Column(db.Integer, db.ForeignKey("voznje.id"), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "brzina": self.brzina,
            "vrijeme": self.vrijeme.isoformat() if self.vrijeme else None,
            "voznja_id": self.voznja_id,
        }


# ---------------------------------------------------------------------------
# Zona (geofence)
# ---------------------------------------------------------------------------
class Zona(db.Model):
    __tablename__ = "zone"

    id = db.Column(db.Integer, primary_key=True)
    naziv = db.Column(db.String(80), nullable=False)
    opis = db.Column(db.String(200), nullable=True)
    tip = db.Column(db.String(20), nullable=False, default="dozvoljena")  # dozvoljena, zabranjena

    dogadjaji = db.relationship("Dogadjaj", backref="zona", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "naziv": self.naziv,
            "opis": self.opis,
            "tip": self.tip,
        }


# ---------------------------------------------------------------------------
# Događaj / alarm -> 3 strana ključa (vozilo, vožnja, zona); zona je opcionalna
# ---------------------------------------------------------------------------
class Dogadjaj(db.Model):
    __tablename__ = "dogadjaji"

    id = db.Column(db.Integer, primary_key=True)
    tip = db.Column(db.String(40), nullable=False)  # prekoracenje_brzine, ulaz_u_zonu, izlaz_iz_zone
    vrijeme = db.Column(db.DateTime, nullable=False)
    opis = db.Column(db.String(200), nullable=True)
    rijesen = db.Column(db.Boolean, nullable=False, default=False)

    vozilo_id = db.Column(db.Integer, db.ForeignKey("vozila.id"), nullable=True)
    voznja_id = db.Column(db.Integer, db.ForeignKey("voznje.id"), nullable=True)
    zona_id = db.Column(db.Integer, db.ForeignKey("zone.id"), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "tip": self.tip,
            "vrijeme": self.vrijeme.isoformat() if self.vrijeme else None,
            "opis": self.opis,
            "rijesen": self.rijesen,
            "vozilo_id": self.vozilo_id,
            "vozilo_registracija": self.vozilo.registracija if self.vozilo else "",
            "voznja_id": self.voznja_id,
            "zona_id": self.zona_id,
            "zona_naziv": self.zona.naziv if self.zona else "",
        }


# ---------------------------------------------------------------------------
# Tankiranje (zapis o gorivu) -> 2 strana ključa (vozilo + vozač)
# ---------------------------------------------------------------------------
class Tankiranje(db.Model):
    __tablename__ = "tankiranja"

    id = db.Column(db.Integer, primary_key=True)
    datum = db.Column(db.Date, nullable=False)
    litara = db.Column(db.Float, nullable=False)
    cijena = db.Column(db.Float, nullable=True)  # ukupna cijena u EUR
    kilometraza = db.Column(db.Integer, nullable=True)

    vozilo_id = db.Column(db.Integer, db.ForeignKey("vozila.id"), nullable=True)
    vozac_id = db.Column(db.Integer, db.ForeignKey("vozaci.id"), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "datum": self.datum.isoformat() if self.datum else None,
            "litara": self.litara,
            "cijena": self.cijena,
            "kilometraza": self.kilometraza,
            "vozilo_id": self.vozilo_id,
            "vozilo_registracija": self.vozilo.registracija if self.vozilo else "",
            "vozac_id": self.vozac_id,
            "vozac_ime_prezime": f"{self.vozac.ime} {self.vozac.prezime}" if self.vozac else "",
        }


# ---------------------------------------------------------------------------
# Servis / održavanje
# ---------------------------------------------------------------------------
class Servis(db.Model):
    __tablename__ = "servisi"

    id = db.Column(db.Integer, primary_key=True)
    datum = db.Column(db.Date, nullable=False)
    vrsta = db.Column(db.String(40), nullable=False)  # redovni, popravak, registracija
    trosak = db.Column(db.Float, nullable=True)
    opis = db.Column(db.String(200), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="planiran")  # planiran, u_tijeku, zavrsen

    vozilo_id = db.Column(db.Integer, db.ForeignKey("vozila.id"), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "datum": self.datum.isoformat() if self.datum else None,
            "vrsta": self.vrsta,
            "trosak": self.trosak,
            "opis": self.opis,
            "status": self.status,
            "vozilo_id": self.vozilo_id,
            "vozilo_registracija": self.vozilo.registracija if self.vozilo else "",
        }
