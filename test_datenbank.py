
import sqlite3

import database

from video_analyse import ki_antwort_validieren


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
