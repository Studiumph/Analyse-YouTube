
import sqlite3

import database

from database import ki_antwort_validieren

import pytest

def gueltige_test_bewertungen():
    nummern = [
        "1.1", "1.2", "2.1", "2.2",
        "3.1", "3.2", "3.3",
        "4.1", "4.2", "4.3", "4.4",
        "5.1", "5.2", "5.3", "5.4", "5.5"
    ]

    return [
        {
            "detailmerkmal": nummer + " Test",
            "ergebnis": "Ja",
            "begruendung": "Testbegründung",
            "fundstellen": [
                {
                    "startzeit": 1.0,
                    "endzeit": 2.0,
                    "originaltext": "Testbeleg"
                }
            ]
        }
        for nummer in nummern
    ]

def test_transkript_fehler_speichern(tmp_path, monkeypatch):
    """Prüft, ob ein Transkriptfehler korrekt gespeichert wird."""

    datenbank_pfad = tmp_path / "test_datenbank.db"

    def test_verbindung_herstellen():
        verbindung = sqlite3.connect(datenbank_pfad)
        verbindung.execute("PRAGMA foreign_keys = ON")
        return verbindung

    monkeypatch.setattr(
        database,
        "datenbank_verbindung_herstellen",
        test_verbindung_herstellen
    )

    verbindung = test_verbindung_herstellen()

    verbindung.execute("""
        CREATE TABLE videos (
            video_id INTEGER PRIMARY KEY
        )
    """)
    verbindung.execute(
        "INSERT INTO videos (video_id) VALUES (?)",
        (1,)
    )
    verbindung.execute("""
        CREATE TABLE transkript_fehler (
            fehler_id INTEGER PRIMARY KEY AUTOINCREMENT,
            video_id INTEGER NOT NULL,
            fehlerart TEXT NOT NULL,
            fehlermeldung TEXT NOT NULL,
            aufgetreten_am TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'offen',
            FOREIGN KEY (video_id)
                REFERENCES videos(video_id)
                ON DELETE CASCADE
        )
    """)
    verbindung.commit()
    verbindung.close()

    fehler_id = database.transkript_fehler_speichern(
        1,
        "Transkript nicht verfügbar",
        "Für dieses Video wurde kein Transkript gefunden."
    )

    verbindung = test_verbindung_herstellen()

    eintrag = verbindung.execute("""
        SELECT video_id, fehlerart, fehlermeldung, status
        FROM transkript_fehler
        WHERE fehler_id = ?
    """, (fehler_id,)).fetchone()

    verbindung.close()

    assert eintrag == (
        1,
        "Transkript nicht verfügbar",
        "Für dieses Video wurde kein Transkript gefunden.",
        "offen"
    )


def test_analyse_fehler_speichern(tmp_path, monkeypatch):
    """Prüft, ob ein KI-Analysefehler samt KI-Antwort gespeichert wird."""

    datenbank_pfad = tmp_path / "test_datenbank.db"

    def test_verbindung_herstellen():
        verbindung = sqlite3.connect(datenbank_pfad)
        verbindung.execute("PRAGMA foreign_keys = ON")
        return verbindung

    monkeypatch.setattr(
        database,
        "datenbank_verbindung_herstellen",
        test_verbindung_herstellen
    )

    verbindung = test_verbindung_herstellen()

    verbindung.execute("""
        CREATE TABLE videos (
            video_id INTEGER PRIMARY KEY
        )
    """)
    verbindung.execute(
        "INSERT INTO videos (video_id) VALUES (?)",
        (1,)
    )
    verbindung.execute("""
        CREATE TABLE analyse_fehler (
            fehler_id INTEGER PRIMARY KEY AUTOINCREMENT,
            video_id INTEGER NOT NULL,
            fehlerart TEXT NOT NULL,
            fehlermeldung TEXT NOT NULL,
            ki_antwort TEXT,
            aufgetreten_am TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'offen',
            FOREIGN KEY (video_id)
                REFERENCES videos(video_id)
                ON DELETE CASCADE
        )
    """)
    verbindung.commit()
    verbindung.close()

    ki_antwort = '{"ergebnis": "unvollständig"}'

    fehler_id = database.analyse_fehler_speichern(
        1,
        "Ungültige KI-Antwort",
        "Die KI-Antwort entspricht nicht dem erwarteten JSON-Format.",
        ki_antwort
    )

    verbindung = test_verbindung_herstellen()

    eintrag = verbindung.execute("""
        SELECT video_id, fehlerart, fehlermeldung, ki_antwort, status
        FROM analyse_fehler
        WHERE fehler_id = ?
    """, (fehler_id,)).fetchone()

    verbindung.close()

    assert eintrag == (
        1,
        "Ungültige KI-Antwort",
        "Die KI-Antwort entspricht nicht dem erwarteten JSON-Format.",
        ki_antwort,
        "offen"
    )


def test_ki_antwort_validieren():
    detailmerkmale = [
        "1.1", "1.2",
        "2.1", "2.2",
        "3.1", "3.2", "3.3",
        "4.1", "4.2", "4.3", "4.4",
        "5.1", "5.2", "5.3", "5.4", "5.5",
    ]

    ki_antwort = [
        {
            "detailmerkmal": f"{nummer} Testmerkmal",
            "ergebnis": "Nein",
            "begruendung": "Das Merkmal ist nicht erkennbar.",
            "fundstellen": [],
        }
        for nummer in detailmerkmale
    ]

    bewertungen, fehler = ki_antwort_validieren(ki_antwort)

    assert fehler is None
    assert len(bewertungen) == 16

 
def test_ki_antwort_validieren_erkennt_doppelte_merkmale():
    detailmerkmale = [
        "1.1", "1.2",
        "2.1", "2.2",
        "3.1", "3.2", "3.3",
        "4.1", "4.2", "4.3", "4.4",
        "5.1", "5.2", "5.3", "5.4", "5.5",
    ]

    ki_antwort = [
        {
            "detailmerkmal": f"{nummer} Testmerkmal",
            "ergebnis": "Nein",
            "begruendung": "Das Merkmal ist nicht erkennbar.",
            "fundstellen": [],
        }
        for nummer in detailmerkmale
    ]

    # Das erste Merkmal wird absichtlich doppelt eingefügt.
    ki_antwort.append(ki_antwort[0].copy())

    bewertungen, fehler = ki_antwort_validieren(ki_antwort)

    assert bewertungen is None
    assert "mehrfach bewertet" in fehler
   

def test_ki_antwort_validieren_erkennt_fehlende_merkmale():
    detailmerkmale = [
        "1.1", "1.2",
        "2.1", "2.2",
        "3.1", "3.2", "3.3",
        "4.1", "4.2", "4.3", "4.4",
        "5.1", "5.2", "5.3", "5.4", "5.5",
    ]

    ki_antwort = [
        {
            "detailmerkmal": f"{nummer} Testmerkmal",
            "ergebnis": "Nein",
            "begruendung": "Das Merkmal ist nicht erkennbar.",
            "fundstellen": [],
        }
        for nummer in detailmerkmale
        if nummer != "3.2"
    ]

    bewertungen, fehler = ki_antwort_validieren(ki_antwort)

    assert bewertungen is None
    assert "3.2" in fehler
    assert "fehlen" in fehler


def test_ki_antwort_validieren_erkennt_fehlende_begruendung():
    detailmerkmale = [
        "1.1", "1.2",
        "2.1", "2.2",
        "3.1", "3.2", "3.3",
        "4.1", "4.2", "4.3", "4.4",
        "5.1", "5.2", "5.3", "5.4", "5.5",
    ]

    ki_antwort = [
        {
            "detailmerkmal": f"{nummer} Testmerkmal",
            "ergebnis": "Nein",
            "begruendung": (
                "" if nummer == "2.1"
                else "Das Merkmal ist nicht erkennbar."
            ),
            "fundstellen": [],
        }
        for nummer in detailmerkmale
    ]

    bewertungen, fehler = ki_antwort_validieren(ki_antwort)

    assert bewertungen is None
    assert "Begründung fehlt" in fehler
    assert "2.1" in fehler

def test_ki_antwort_validieren_erkennt_ja_ohne_fundstelle():
    detailmerkmale = [
        "1.1", "1.2",
        "2.1", "2.2",
        "3.1", "3.2", "3.3",
        "4.1", "4.2", "4.3", "4.4",
        "5.1", "5.2", "5.3", "5.4", "5.5",
    ]

    ki_antwort = [
        {
            "detailmerkmal": f"{nummer} Testmerkmal",
            "ergebnis": "Ja" if nummer == "2.1" else "Nein",
            "begruendung": "Das Merkmal ist erkennbar.",
            "fundstellen": [],
        }
        for nummer in detailmerkmale
    ]

    bewertungen, fehler = ki_antwort_validieren(ki_antwort)

    assert bewertungen is None
    assert "Fundstelle" in fehler
    assert "2.1" in fehler


def test_ki_antwort_validieren_erkennt_ungueltiges_ergebnis():
    detailmerkmale = [
        "1.1", "1.2",
        "2.1", "2.2",
        "3.1", "3.2", "3.3",
        "4.1", "4.2", "4.3", "4.4",
        "5.1", "5.2", "5.3", "5.4", "5.5",
    ]

    ki_antwort = [
        {
            "detailmerkmal": f"{nummer} Testmerkmal",
            "ergebnis": "Vielleicht" if nummer == "2.1" else "Nein",
            "begruendung": "Das Merkmal ist nicht erkennbar.",
            "fundstellen": [],
        }
        for nummer in detailmerkmale
    ]

    bewertungen, fehler = ki_antwort_validieren(ki_antwort)

    assert bewertungen is None
    assert "Ungültiges Ergebnis" in fehler
    assert "2.1" in fehler


def test_ki_antwort_validieren_erkennt_fehlenden_originaltext():
    detailmerkmale = [
        "1.1", "1.2",
        "2.1", "2.2",
        "3.1", "3.2", "3.3",
        "4.1", "4.2", "4.3", "4.4",
        "5.1", "5.2", "5.3", "5.4", "5.5",
    ]

    ki_antwort = [
        {
            "detailmerkmal": f"{nummer} Testmerkmal",
            "ergebnis": "Ja" if nummer == "2.1" else "Nein",
            "begruendung": "Das Merkmal ist erkennbar.",
            "fundstellen": (
                [{
                    "startzeit": 10.0,
                    "endzeit": 15.0,
                    "originaltext": ""
                }]
                if nummer == "2.1"
                else []
            ),
        }
        for nummer in detailmerkmale
    ]

    bewertungen, fehler = ki_antwort_validieren(ki_antwort)

    assert bewertungen is None
    assert "Originaltext fehlt" in fehler
    assert "2.1" in fehler


def test_ki_antwort_validieren_erkennt_ungueltige_startzeit():
    detailmerkmale = [
        "1.1", "1.2",
        "2.1", "2.2",
        "3.1", "3.2", "3.3",
        "4.1", "4.2", "4.3", "4.4",
        "5.1", "5.2", "5.3", "5.4", "5.5",
    ]

    ki_antwort = [
        {
            "detailmerkmal": f"{nummer} Testmerkmal",
            "ergebnis": "Ja" if nummer == "2.1" else "Nein",
            "begruendung": "Das Merkmal ist erkennbar.",
            "fundstellen": (
                [{
                    "startzeit": -5.0,
                    "endzeit": 15.0,
                    "originaltext": "Testtext"
                }]
                if nummer == "2.1"
                else []
            ),
        }
        for nummer in detailmerkmale
    ]

    bewertungen, fehler = ki_antwort_validieren(ki_antwort)

    assert bewertungen is None
    assert "Startzeit" in fehler
    assert "2.1" in fehler


def test_ki_antwort_validieren_erkennt_ungueltige_endzeit():
    detailmerkmale = [
        "1.1", "1.2",
        "2.1", "2.2",
        "3.1", "3.2", "3.3",
        "4.1", "4.2", "4.3", "4.4",
        "5.1", "5.2", "5.3", "5.4", "5.5",
    ]

    ki_antwort = [
        {
            "detailmerkmal": f"{nummer} Testmerkmal",
            "ergebnis": "Ja" if nummer == "2.1" else "Nein",
            "begruendung": "Das Merkmal ist erkennbar.",
            "fundstellen": (
                [{
                    "startzeit": 15.0,
                    "endzeit": 10.0,
                    "originaltext": "Testtext"
                }]
                if nummer == "2.1"
                else []
            ),
        }
        for nummer in detailmerkmale
    ]

    bewertungen, fehler = ki_antwort_validieren(ki_antwort)

    assert bewertungen is None
    assert "Endzeit" in fehler
    assert "2.1" in fehler


def test_ki_antwort_validieren_erlaubt_nicht_beurteilbar_ohne_fundstelle():
    detailmerkmale = [
        "1.1", "1.2",
        "2.1", "2.2",
        "3.1", "3.2", "3.3",
        "4.1", "4.2", "4.3", "4.4",
        "5.1", "5.2", "5.3", "5.4", "5.5",
    ]

    ki_antwort = [
        {
            "detailmerkmal": f"{nummer} Testmerkmal",
            "ergebnis": (
                "Nicht beurteilbar" if nummer == "2.1" else "Nein"
            ),
            "begruendung": "Das Merkmal ist nicht ausreichend beurteilbar.",
            "fundstellen": [],
        }
        for nummer in detailmerkmale
    ]

    bewertungen, fehler = ki_antwort_validieren(ki_antwort)

    assert fehler is None
    assert len(bewertungen) == 16


def test_ki_antwort_validieren_erlaubt_nein_ohne_fundstelle():
    detailmerkmale = [
        "1.1", "1.2",
        "2.1", "2.2",
        "3.1", "3.2", "3.3",
        "4.1", "4.2", "4.3", "4.4",
        "5.1", "5.2", "5.3", "5.4", "5.5",
    ]

    ki_antwort = [
        {
            "detailmerkmal": f"{nummer} Testmerkmal",
            "ergebnis": "Nein",
            "begruendung": "Das Merkmal ist nicht erkennbar.",
            "fundstellen": [],
        }
        for nummer in detailmerkmale
    ]

    bewertungen, fehler = ki_antwort_validieren(ki_antwort)

    assert fehler is None
    assert len(bewertungen) == 16


def test_ki_antwort_validieren_erkennt_leere_begruendung():
    detailmerkmale = [
        "1.1", "1.2",
        "2.1", "2.2",
        "3.1", "3.2", "3.3",
        "4.1", "4.2", "4.3", "4.4",
        "5.1", "5.2", "5.3", "5.4", "5.5",
    ]

    ki_antwort = [
        {
            "detailmerkmal": f"{nummer} Testmerkmal",
            "ergebnis": "Nein",
            "begruendung": "   " if nummer == "2.1" else "Das Merkmal ist nicht erkennbar.",
            "fundstellen": [],
        }
        for nummer in detailmerkmale
    ]

    bewertungen, fehler = ki_antwort_validieren(ki_antwort)

    assert bewertungen is None
    assert "Begründung fehlt" in fehler
    assert "2.1" in fehler


def test_analyse_ergebnisse_speichern_lehnt_ungueltige_antwort_ab(
    tmp_path, monkeypatch
):
    """Prüft, ob ungültige KI-Antworten vor dem Speichern abgewiesen werden."""

    datenbank_pfad = tmp_path / "test_datenbank.db"

    def test_verbindung_herstellen():
        verbindung = sqlite3.connect(datenbank_pfad)
        verbindung.execute("PRAGMA foreign_keys = ON")
        return verbindung

    monkeypatch.setattr(
        database,
        "datenbank_verbindung_herstellen",
        test_verbindung_herstellen
    )

    verbindung = test_verbindung_herstellen()

    verbindung.execute("""
        CREATE TABLE analyse_ergebnisse (
            analyse_ergebnis_id INTEGER PRIMARY KEY AUTOINCREMENT,
            analyse_id INTEGER NOT NULL,
            kompetenz TEXT NOT NULL,
            detailmerkmal TEXT NOT NULL,
            ergebnis TEXT NOT NULL,
            begruendung TEXT
        )
    """)

    verbindung.execute("""
        CREATE TABLE analyse_fundstellen (
            fundstelle_id INTEGER PRIMARY KEY AUTOINCREMENT,
            analyse_ergebnis_id INTEGER NOT NULL,
            beleg_text TEXT NOT NULL,
            startzeit REAL,
            endzeit REAL
        )
    """)

    verbindung.commit()
    verbindung.close()

    ki_antwort = [
        {
            "detailmerkmal": "1.1 Testmerkmal",
            "ergebnis": "Vielleicht",
            "begruendung": "Ungültiges Ergebnis.",
            "fundstellen": []
        }
    ]

    with pytest.raises(ValueError, match="KI-Antwort ungültig"):
        database.analyse_ergebnisse_speichern(1, ki_antwort)

    verbindung = test_verbindung_herstellen()

    anzahl = verbindung.execute("""
        SELECT COUNT(*) FROM analyse_ergebnisse
    """).fetchone()[0]

    verbindung.close()

    assert anzahl == 0

def test_analyse_import_transaktion_speichert_alle_ergebnisse(
    tmp_path, monkeypatch
):
    db_pfad = tmp_path / "test.db"
    monkeypatch.setattr(
        database,
        "datenbank_verbindung_herstellen",
        lambda: sqlite3.connect(db_pfad)
    )

    verbindung = database.datenbank_verbindung_herstellen()

    verbindung.executescript("""
        CREATE TABLE videos (
            video_id INTEGER PRIMARY KEY
        );

        CREATE TABLE analysen (
            analyse_id INTEGER PRIMARY KEY AUTOINCREMENT,
            video_id INTEGER NOT NULL,
            regelwerk_version TEXT,
            status TEXT,
            anbieter TEXT,
            modell TEXT,
            gestartet_am TEXT,
            abgeschlossen_am TEXT,
            fehler TEXT
        );

        CREATE TABLE analyse_ergebnisse (
            analyse_ergebnis_id INTEGER PRIMARY KEY AUTOINCREMENT,
            analyse_id INTEGER NOT NULL,
            kompetenz TEXT NOT NULL,
            detailmerkmal TEXT NOT NULL,
            ergebnis TEXT NOT NULL,
            begruendung TEXT,
            UNIQUE (analyse_id, detailmerkmal)
        );

        CREATE TABLE analyse_fundstellen (
            fundstelle_id INTEGER PRIMARY KEY AUTOINCREMENT,
            analyse_ergebnis_id INTEGER NOT NULL,
            beleg_text TEXT NOT NULL,
            startzeit REAL,
            endzeit REAL
        );

        INSERT INTO videos (video_id) VALUES (1);
    """)

    verbindung.commit()
    verbindung.close()

    ergebnis = database.analyse_import_transaktion(
        1,
        gueltige_test_bewertungen()
    )

    verbindung = database.datenbank_verbindung_herstellen()

    analyse = verbindung.execute(
        "SELECT status FROM analysen"
    ).fetchone()

    anzahl_ergebnisse = verbindung.execute(
        "SELECT COUNT(*) FROM analyse_ergebnisse"
    ).fetchone()[0]

    anzahl_fundstellen = verbindung.execute(
        "SELECT COUNT(*) FROM analyse_fundstellen"
    ).fetchone()[0]

    verbindung.close()

    assert ergebnis is True
    assert analyse[0] == "erfolgreich"
    assert anzahl_ergebnisse == 16
    assert anzahl_fundstellen == 16

def test_analyse_import_transaktion_rollt_bei_fehler_zurueck(
    tmp_path, monkeypatch
):
    db_pfad = tmp_path / "test.db"
    monkeypatch.setattr(
        database,
        "datenbank_verbindung_herstellen",
        lambda: sqlite3.connect(db_pfad)
    )

    verbindung = database.datenbank_verbindung_herstellen()

    verbindung.executescript("""
        CREATE TABLE videos (
            video_id INTEGER PRIMARY KEY
        );

        CREATE TABLE analysen (
            analyse_id INTEGER PRIMARY KEY AUTOINCREMENT,
            video_id INTEGER NOT NULL,
            regelwerk_version TEXT,
            status TEXT,
            anbieter TEXT,
            modell TEXT,
            gestartet_am TEXT,
            abgeschlossen_am TEXT,
            fehler TEXT
        );

        CREATE TABLE analyse_ergebnisse (
            analyse_ergebnis_id INTEGER PRIMARY KEY AUTOINCREMENT,
            analyse_id INTEGER NOT NULL,
            kompetenz TEXT NOT NULL,
            detailmerkmal TEXT NOT NULL,
            ergebnis TEXT NOT NULL,
            begruendung TEXT,
            UNIQUE (analyse_id, detailmerkmal)
        );

        CREATE TABLE analyse_fundstellen (
            fundstelle_id INTEGER PRIMARY KEY AUTOINCREMENT,
            analyse_ergebnis_id INTEGER NOT NULL,
            beleg_text TEXT NOT NULL,
            startzeit REAL,
            endzeit REAL
        );

        CREATE TRIGGER fehler_erzwingen
        BEFORE INSERT ON analyse_fundstellen
        BEGIN
            SELECT RAISE(ABORT, 'Testfehler');
        END;

        INSERT INTO videos (video_id) VALUES (1);
    """)

    verbindung.commit()
    verbindung.close()

    with pytest.raises(sqlite3.IntegrityError):
        database.analyse_import_transaktion(
            1,
            gueltige_test_bewertungen()
        )

    verbindung = database.datenbank_verbindung_herstellen()

    anzahl_analysen = verbindung.execute(
        "SELECT COUNT(*) FROM analysen"
    ).fetchone()[0]

    anzahl_ergebnisse = verbindung.execute(
        "SELECT COUNT(*) FROM analyse_ergebnisse"
    ).fetchone()[0]

    anzahl_fundstellen = verbindung.execute(
        "SELECT COUNT(*) FROM analyse_fundstellen"
    ).fetchone()[0]

    verbindung.close()

    assert anzahl_analysen == 0
    assert anzahl_ergebnisse == 0
    assert anzahl_fundstellen == 0    

def test_analyse_import_transaktion_speichert_kategorien(
    tmp_path, monkeypatch
):
    db_pfad = tmp_path / "test.db"

    monkeypatch.setattr(
        database,
        "datenbank_verbindung_herstellen",
        lambda: sqlite3.connect(db_pfad)
    )

    verbindung = database.datenbank_verbindung_herstellen()

    verbindung.executescript("""
        CREATE TABLE videos (
            video_id INTEGER PRIMARY KEY,
            instrument TEXT
        );

        CREATE TABLE video_instrumente (
            video_id INTEGER NOT NULL,
            instrument TEXT NOT NULL,
            UNIQUE (video_id, instrument)
        );

        CREATE TABLE video_musikrichtungen (
            video_id INTEGER NOT NULL,
            musikrichtung TEXT NOT NULL,
            UNIQUE (video_id, musikrichtung)
        );

        CREATE TABLE analysen (
            analyse_id INTEGER PRIMARY KEY AUTOINCREMENT,
            video_id INTEGER NOT NULL,
            regelwerk_version TEXT,
            status TEXT,
            anbieter TEXT,
            modell TEXT,
            gestartet_am TEXT,
            abgeschlossen_am TEXT,
            fehler TEXT
        );

        CREATE TABLE analyse_ergebnisse (
            analyse_ergebnis_id INTEGER PRIMARY KEY AUTOINCREMENT,
            analyse_id INTEGER NOT NULL,
            kompetenz TEXT NOT NULL,
            detailmerkmal TEXT NOT NULL,
            ergebnis TEXT NOT NULL,
            begruendung TEXT,
            UNIQUE (analyse_id, detailmerkmal)
        );

        CREATE TABLE analyse_fundstellen (
            fundstelle_id INTEGER PRIMARY KEY AUTOINCREMENT,
            analyse_ergebnis_id INTEGER NOT NULL,
            beleg_text TEXT NOT NULL,
            startzeit REAL,
            endzeit REAL
        );

        INSERT INTO videos (video_id) VALUES (1);
    """)

    verbindung.commit()
    verbindung.close()

    database.analyse_import_transaktion(
        1,
        gueltige_test_bewertungen(),
        instrument="Klavier / Keyboard",
        musikrichtung="Sonstige",
        instrument_uebernehmen=True,
        musikrichtung_uebernehmen=True
    )

    verbindung = database.datenbank_verbindung_herstellen()

    instrument = verbindung.execute("""
        SELECT instrument
        FROM video_instrumente
        WHERE video_id = 1
    """).fetchone()[0]

    musikrichtung = verbindung.execute("""
        SELECT musikrichtung
        FROM video_musikrichtungen
        WHERE video_id = 1
    """).fetchone()[0]

    verbindung.close()

    assert instrument == "Klavier / Keyboard"
    assert musikrichtung == "Sonstige"
