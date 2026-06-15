# GPS praćenje vozila — backend (Flask)

Sustav za praćenje voznog parka s **10 tablica**, više relacija, CRUD-om,
pretragom, paginacijom, filterima, dropdownovima za strane ključeve, **mapom
vozila** i dashboard agregacijama.

> Po defaultu koristi **MySQL** (connection string iz `DATABASE_URL`). SQLite je
> opcija za brzo testiranje — vidi [Baza podataka](#baza-podataka).

---

## Model podataka (10 tablica)

```
vozni_park ─1:N─ vozilo ─1:1─ gps_uredaj
                   │
                   ├─1:N─ voznja ─1:N─ gps_tocka
                   │        └─(vozac_id)─► vozac ─1:N─ voznja
                   ├─1:N─ tankiranje ─(vozac_id)─► vozac
                   ├─1:N─ servis
                   └─1:N─ dogadjaj ─(zona_id, nullable)─► zona
```

| Tablica | Uloga | Strani ključevi |
|---|---|---|
| `vozni_parkovi` | depo / garaža | — |
| `vozila` | vozila u parku | `vozni_park_id` |
| `gps_uredaji` | GPS uređaj (1:1 s vozilom) | `vozilo_id` (unique) |
| `vozaci` | vozači | — |
| `voznje` | putovanja | `vozilo_id`, `vozac_id` |
| `gps_tocke` | pozicije unutar vožnje | `voznja_id` |
| `zone` | geofence zone | — |
| `dogadjaji` | alarmi (brzina, zone) | `vozilo_id`, `voznja_id`, `zona_id` *(null)* |
| `tankiranja` | zapisi o gorivu | `vozilo_id`, `vozac_id` |
| `servisi` | održavanje | `vozilo_id` |

---

## Pokretanje (lokalno, bez Dockera)

Treba imati pokrenut MySQL i bazu `gps` (vidi [Baza podataka](#baza-podataka)).

```bash
# 1. virtualno okruženje
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. paketi
pip install -r requirements.txt

# 3. connection string prema bazi (prilagodi korisnika/lozinku/host)
export DATABASE_URL="mysql+pymysql://gps:gps@localhost:3306/gps"
# Windows (PowerShell): $env:DATABASE_URL="mysql+pymysql://gps:gps@localhost:3306/gps"

# 4. migracije (kreiraju tablice + ubacuju početne podatke)
export FLASK_APP=app.py             # Windows (PowerShell): $env:FLASK_APP="app.py"
flask db upgrade

# 5. pokretanje servera
python app.py
```

Backend radi na **http://127.0.0.1:5005**.

> `migrations/` već postoji u repozitoriju, pa **NE** treba `flask db init`.
> Dovoljan je `flask db upgrade`.

### Baza podataka

- **MySQL (default):** napravi praznu bazu `gps` i korisnika `gps`. Connection
  string se čita iz `DATABASE_URL`; ako ga ne postaviš, koristi se
  `mysql+pymysql://gps:gps@localhost:3306/gps`.
  - **Docker:** najlakše — `docker compose up db` digne MySQL s tim podacima.
  - **XAMPP / phpMyAdmin:** napravi bazu `gps`, pa npr.
    `export DATABASE_URL="mysql+pymysql://root:@localhost:3306/gps"`.
- **SQLite (opcija za brzo testiranje):** odkomentiraj SQLite liniju u `app.py`
  (ili `export DATABASE_URL="sqlite:///gps.db"`) — radi bez ikakvog servera.

---

## Migracije

| Revizija | Opis |
|---|---|
| `4ebef6ead5c5` | početna shema — kreira svih 10 tablica |
| `seed0001` | početni (boilerplate) podaci — ubacuje primjere u sve tablice |

Korisne naredbe:

```bash
flask db upgrade        # primijeni sve migracije
flask db downgrade -1   # poništi zadnju (npr. obriši seed podatke)
flask db current        # trenutna revizija
flask db history        # povijest migracija
```

Ako promijeniš modele u `models.py`:

```bash
flask db migrate -m "opis promjene"
flask db upgrade
```

---

## Pregled API ruta

Svaka glavna tablica ima puni CRUD (`GET` liste, `GET /<id>`, `POST`, `PUT`, `DELETE`).

| Ruta | Opis |
|---|---|
| `GET /dashboard` | agregati: broj vozila, aktivnih, na servisu, vozača, vožnji, otvorenih alarma, ukupno/prosjek km |
| `GET /vozila?q=&status=&page=&per_page=` | pretraga + filter + paginacija (join na vozni park) |
| `GET /voznje?q=&status=&page=&per_page=` | pretraga po vozilu/vozaču + paginacija (2 FK) |
| `GET /servisi?q=&status=&page=&per_page=` | pretraga + paginacija |
| `GET /dogadjaji?vozilo_id=&rijesen=` | filteri + paginacija |
| `GET /gps-tocke?voznja_id=&page=&per_page=` | velika tablica → paginacija |
| `GET /tankiranja?vozilo_id=` | filter + paginacija |
| `GET /*-dropdown` | `vozni-parkovi`, `vozila`, `vozaci`, `voznje`, `zone` — `{title, value}` za padajuće izbornike |

Primjeri:

```bash
curl http://127.0.0.1:5005/dashboard
curl "http://127.0.0.1:5005/vozila?q=tesla"
curl "http://127.0.0.1:5005/voznje?page=1&per_page=2"
curl -X POST http://127.0.0.1:5005/vozaci \
  -H "Content-Type: application/json" \
  -d '{"ime":"Ivo","prezime":"Ivić","kategorija":"B"}'
```

---

## Početni podaci (nakon `flask db upgrade`)

| Tablica | Zapisa |
|---|---|
| vozni_parkovi | 2 |
| vozaci | 4 |
| vozila | 5 |
| gps_uredaji | 3 |
| zone | 3 |
| voznje | 4 |
| gps_tocke | 8 |
| dogadjaji | 3 |
| tankiranja | 3 |
| servisi | 3 |

> Napomena: ovo je samo **backend**. Frontend (Vue + Vuetify) je u zasebnom repozitoriju.
