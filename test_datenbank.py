
import sqlite3

import database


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
