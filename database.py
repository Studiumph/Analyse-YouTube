import sqlite3
import uuid
import re
import math
from datetime import datetime, timezone
import json
from pathlib import Path


def datenbank_verbindung_herstellen():
    verbindung = sqlite3.connect("youtube_analyse.db")
    verbindung.execute("PRAGMA foreign_keys = ON")
    return verbindung


def videos_aus_datenbank_lesen():
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    try:
        cursor.execute("""
            SELECT
                video_id,
                titel,
                kanal,
                youtube_id,
                status,
                hinzugefuegt_am
            FROM videos
            ORDER BY video_id
        """)

        videos = cursor.fetchall()
        return videos

    finally:
        verbindung.close()


def einzelnes_video_aus_datenbank_lesen(video_id):
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    try:
        cursor.execute("""
            SELECT
                video_id,
                uuid,
                url,
                youtube_id,
                titel,
                kanal,
                instrument,
                status,
                hinzugefuegt_am,
                zuletzt_analysiert_am
            FROM videos
            WHERE video_id = ?
        """, (video_id,))

        video = cursor.fetchone()

        if video is None:
            return None, []

        cursor.execute("""
            SELECT
                ae.analyse_ergebnis_id AS beobachtung_id,
                ae.kompetenz,
                ae.detailmerkmal,
                ae.ergebnis,
                af.beleg_text AS beleg,
                af.startzeit,
                af.endzeit,
                'abschnitt' AS bezug,
                NULL AS sicherheit,
                a.anbieter AS pruefstatus,
                ae.begruendung AS pruefgrund
            FROM analyse_ergebnisse ae
            JOIN analysen a
                ON ae.analyse_id = a.analyse_id
            LEFT JOIN analyse_fundstellen af
                ON ae.analyse_ergebnis_id = af.analyse_ergebnis_id
            WHERE a.video_id = ?
              AND a.status = 'erfolgreich'
            ORDER BY ae.analyse_ergebnis_id, af.fundstelle_id
        """, (video_id,))

        beobachtungen = cursor.fetchall()

        return video, beobachtungen

    finally:
        verbindung.close()

def instrument_zuordnen(video_id, instrument):
    instrument = instrument.strip()

    if not instrument:
        print("Es wurde kein Instrument eingegeben.")
        return False

    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    try:
        cursor.execute("""
            UPDATE videos
            SET instrument = ?
            WHERE video_id = ?
        """, (instrument, video_id))

        if cursor.rowcount == 0:
            print(f"Kein Video mit der Datenbank-ID {video_id} gefunden.")
            return False

        verbindung.commit()

        print(
            f"Instrument '{instrument}' wurde dem Video "
            f"mit der ID {video_id} zugeordnet."
        )
        return True

    finally:
        verbindung.close()

# Tabelle zu den Metadaten eines Videos
def videos_tabelle_erstellen():
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS videos (
            video_id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL UNIQUE,
            titel TEXT,
            kanal TEXT,
            instrument TEXT,
            status TEXT NOT NULL DEFAULT 'neu'
        )
    """)

    verbindung.commit()
    verbindung.close()

# Tabelle zu Beobachtunegn
def beobachtungen_tabelle_erstellen():
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS beobachtungen (
            beobachtung_id INTEGER PRIMARY KEY AUTOINCREMENT,
            video_id INTEGER NOT NULL,
            kompetenz TEXT NOT NULL,
            ergebnis TEXT,
            beleg TEXT,
            startzeit TEXT,
            endzeit TEXT,
            bezug TEXT NOT NULL DEFAULT 'abschnitt',
            sicherheit REAL,
            pruefstatus TEXT NOT NULL DEFAULT 'automatisch',
            pruefgrund TEXT,
            FOREIGN KEY (video_id) REFERENCES videos(video_id)
        )
    """)

    verbindung.commit()
    verbindung.close()

def youtube_id_spalte_ergaenzen():
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    # Prüfen, welche Spalten bereits existieren
    cursor.execute("PRAGMA table_info(videos)")
    vorhandene_spalten = [spalte[1] for spalte in cursor.fetchall()]

    if "youtube_id" not in vorhandene_spalten:
        cursor.execute("""
            ALTER TABLE videos
            ADD COLUMN youtube_id TEXT
        """)

    verbindung.commit()
    verbindung.close()

    print("Die Datenbankstruktur wurde überprüft.")


from urllib.parse import urlparse, parse_qs
import re


def youtube_id_aus_link_lesen(url):
    url = url.strip()

    # Falls kein Schema angegeben wurde, ergänzen wir https://
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    parsed_url = urlparse(url)
    host = parsed_url.netloc.lower().split(":")[0]

    video_id = None

    if host in ("youtube.com", "www.youtube.com", "m.youtube.com"):
        if parsed_url.path == "/watch":
            parameter = parse_qs(parsed_url.query)
            video_id = parameter.get("v", [None])[0]

        elif parsed_url.path.startswith("/shorts/"):
            video_id = parsed_url.path.split("/")[2]

        elif parsed_url.path.startswith("/live/"):
            video_id = parsed_url.path.split("/")[2]

    elif host in ("youtu.be", "www.youtu.be"):
        video_id = parsed_url.path.strip("/").split("/")[0]

    # YouTube-Video-IDs bestehen normalerweise aus 11 Zeichen.
    if video_id and re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        return video_id

    return None


def youtube_id_eindeutig_machen():
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    # Prüfen, ob bereits doppelte YouTube-IDs gespeichert sind
    cursor.execute("""
        SELECT youtube_id, COUNT(*)
        FROM videos
        WHERE youtube_id IS NOT NULL
        GROUP BY youtube_id
        HAVING COUNT(*) > 1
    """)

    doppelte_ids = cursor.fetchall()

    if doppelte_ids:
        print("Achtung: Es gibt bereits doppelte YouTube-IDs:")
        for youtube_id, anzahl in doppelte_ids:
            print(youtube_id, "-", anzahl, "Einträge")
        verbindung.close()
        return

    # Jede nicht-leere YouTube-ID darf nur einmal vorkommen
    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_videos_youtube_id
        ON videos (youtube_id)
        WHERE youtube_id IS NOT NULL
    """)

    verbindung.commit()
    verbindung.close()

    print("Duplikatschutz für YouTube-IDs ist eingerichtet.")



def video_hinzufuegen(url, titel=None, kanal=None):
    youtube_id = youtube_id_aus_link_lesen(url)

    if youtube_id is None:
        print("Kein gültiger einzelner YouTube-Videolink.")
        return None

    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    try:
        cursor.execute(
            "SELECT video_id FROM videos WHERE youtube_id = ?",
            (youtube_id,)
        )

        vorhandenes_video = cursor.fetchone()

        if vorhandenes_video:
            video_id = vorhandenes_video[0]

            print(
                "Dieses Video ist bereits gespeichert. "
                "Datenbank-ID:",
                video_id
            )

            return video_id

        hinzugefuegt_am = aktuellen_utc_zeitstempel_lesen()
        neue_uuid = str(uuid.uuid4())

        cursor.execute("""
            INSERT INTO videos (
                url,
                youtube_id,
                titel,
                kanal,
                hinzugefuegt_am,
                uuid
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            url,
            youtube_id,
            titel,
            kanal,
            hinzugefuegt_am,
            neue_uuid,
        ))

        verbindung.commit()

        video_id = cursor.lastrowid

        print(
            "Video wurde gespeichert. Datenbank-ID:",
            video_id
        )

        return video_id

    except sqlite3.IntegrityError as fehler:
        print("Das Video konnte nicht gespeichert werden:", fehler)
        return None

    finally:
        verbindung.close()


def kanalname_ergaenzen(video_id, kanal):
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    try:
        cursor.execute(
            """
            UPDATE videos
            SET kanal = ?
            WHERE video_id = ?
              AND (kanal IS NULL OR kanal = '')
            """,
            (kanal, video_id),
        )

        verbindung.commit()

        if cursor.rowcount == 1:
            print(f"Kanalname für Video {video_id} ergänzt.")
        else:
            print(
                f"Video {video_id} wurde nicht geändert. "
                "Es existiert nicht oder hat bereits einen Kanalnamen."
            )

    finally:
        verbindung.close()



def zeitstempel_spalten_ergaenzen():
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    try:
        cursor.execute("PRAGMA table_info(videos)")
        vorhandene_spalten = {
            spalte[1] for spalte in cursor.fetchall()
        }

        if "hinzugefuegt_am" not in vorhandene_spalten:
            cursor.execute("""
                ALTER TABLE videos
                ADD COLUMN hinzugefuegt_am TEXT
            """)

        if "zuletzt_analysiert_am" not in vorhandene_spalten:
            cursor.execute("""
                ALTER TABLE videos
                ADD COLUMN zuletzt_analysiert_am TEXT
            """)

        verbindung.commit()

    finally:
        verbindung.close()


def aktuellen_utc_zeitstempel_lesen():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def analysezeitpunkt_speichern(video_id):
    verbindung = datenbank_verbindung_herstellen()

    try:
        verbindung.execute("""
            UPDATE videos
            SET zuletzt_analysiert_am = ?
            WHERE video_id = ?
        """, (
            aktuellen_utc_zeitstempel_lesen(),
            video_id,
        ))

        verbindung.commit()

    finally:
        verbindung.close()



def uuid_spalte_ergaenzen():
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    try:
        cursor.execute("PRAGMA table_info(videos)")
        vorhandene_spalten = {
            spalte[1] for spalte in cursor.fetchall()
        }

        if "uuid" not in vorhandene_spalten:
            cursor.execute("""
                ALTER TABLE videos
                ADD COLUMN uuid TEXT
            """)

        cursor.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_videos_uuid
            ON videos(uuid)
            WHERE uuid IS NOT NULL
        """)

        cursor.execute("""
            SELECT video_id
            FROM videos
            WHERE uuid IS NULL
        """)

        videos_ohne_uuid = cursor.fetchall()

        for (video_id,) in videos_ohne_uuid:
            cursor.execute("""
                UPDATE videos
                SET uuid = ?
                WHERE video_id = ?
            """, (str(uuid.uuid4()), video_id))

        verbindung.commit()

    finally:
        verbindung.close()


def video_instrumente_tabelle_erstellen():
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS video_instrumente (
                video_instrument_id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id INTEGER NOT NULL,
                instrument TEXT NOT NULL CHECK (
                    instrument IN (
                        'Geige',
                        'Banjo',
                        'Klavier / Keyboard',
                        'Gitarre',
                        'Ukulele'
                    )
                ),
                FOREIGN KEY (video_id) REFERENCES videos(video_id),
                UNIQUE (video_id, instrument)
            )
        """)

        verbindung.commit()

    finally:
        verbindung.close()


def video_musikrichtungen_tabelle_erstellen():
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS video_musikrichtungen (
                video_musikrichtung_id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id INTEGER NOT NULL,
                musikrichtung TEXT NOT NULL CHECK (
                    musikrichtung IN (
                        'Bluegrass',
                        'Country',
                        'Folk / Traditional',
                        'Klassik',
                        'Jazz',
                        'Blues',
                        'Pop / Rock',
                        'Sonstige'
                    )
                ),
                FOREIGN KEY (video_id) REFERENCES videos(video_id),
                UNIQUE (video_id, musikrichtung)
            )
        """)

        verbindung.commit()

    finally:
        verbindung.close()

def musikrichtungen_eines_videos_lesen(video_id):
    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.cursor()

        cursor.execute("""
            SELECT musikrichtung
            FROM video_musikrichtungen
            WHERE video_id = ?
            ORDER BY musikrichtung
        """, (video_id,))

        return [zeile[0] for zeile in cursor.fetchall()]

    finally:
        verbindung.close()


def musikrichtung_zu_video_hinzufuegen(video_id, musikrichtung):
    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.cursor()

        cursor.execute("""
            INSERT OR IGNORE INTO video_musikrichtungen (
                video_id,
                musikrichtung
            )
            VALUES (?, ?)
        """, (video_id, musikrichtung))

        verbindung.commit()
        return cursor.rowcount > 0

    finally:
        verbindung.close()


def musikrichtung_aus_video_entfernen(video_id, musikrichtung):
    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.cursor()

        cursor.execute("""
            DELETE FROM video_musikrichtungen
            WHERE video_id = ?
            AND musikrichtung = ?
        """, (video_id, musikrichtung))

        verbindung.commit()
        return cursor.rowcount > 0

    finally:
        verbindung.close()

def bestehende_instrumente_uebernehmen():
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    try:
        cursor.execute("""
            INSERT OR IGNORE INTO video_instrumente (
                video_id,
                instrument
            )
            SELECT
                video_id,
                instrument
            FROM videos
            WHERE instrument IN (
                'Geige',
                'Banjo',
                'Klavier / Keyboard',
                'Gitarre',
                'Ukulele'
            )
        """)

        uebernommene_zuordnungen = cursor.rowcount

        verbindung.commit()

        print(
            f"{uebernommene_zuordnungen} bestehende "
            "Instrumentzuordnung(en) übernommen."
        )

    finally:
        verbindung.close()

def instrumente_eines_videos_lesen(video_id):
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    try:
        cursor.execute("""
            SELECT instrument
            FROM video_instrumente
            WHERE video_id = ?
            ORDER BY instrument
        """, (video_id,))

        return [zeile[0] for zeile in cursor.fetchall()]

    finally:
        verbindung.close()

def instrument_aus_titel_erkennen(titel):
    if not titel:
        return None

    titel = titel.casefold()

    instrument_suchbegriffe = {
        "Geige": [
            r"\bgeige\b",
            r"\bvioline\b",
            r"\bviolin\b",
            r"\bfiddle\b",
        ],
        "Banjo": [
            r"\bbanjo\b",
        ],
        "Klavier / Keyboard": [
            r"\bklavier\b",
            r"\bpiano\b",
            r"\bkeyboard\b",
            r"\bkeyboards\b",
        ],
        "Gitarre": [
            r"\bgitarre\b",
            r"\bguitar\b",
        ],
        "Ukulele": [
            r"\bukulele\b",
            r"\buke\b",
        ],
    }

    gefundene_instrumente = []

    for instrument, suchbegriffe in instrument_suchbegriffe.items():
        for suchbegriff in suchbegriffe:
            if re.search(suchbegriff, titel):
                gefundene_instrumente.append(instrument)
                break

    if len(gefundene_instrumente) == 1:
        return gefundene_instrumente[0]

    return None

def instrument_zu_video_hinzufuegen(video_id, instrument):
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    try:
        cursor.execute("""
            INSERT OR IGNORE INTO video_instrumente (
                video_id,
                instrument
            )
            VALUES (?, ?)
        """, (video_id, instrument))

        verbindung.commit()
        return cursor.rowcount > 0

    finally:
        verbindung.close()

def instrument_aus_video_entfernen(video_id, instrument):
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    try:
        cursor.execute("""
            DELETE FROM video_instrumente
            WHERE video_id = ?
            AND instrument = ?
        """, (video_id, instrument))

        verbindung.commit()
        return cursor.rowcount > 0

    finally:
        verbindung.close()

def detailmerkmal_spalte_ergaenzen():
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    try:
        cursor.execute("PRAGMA table_info(beobachtungen)")
        vorhandene_spalten = {
            spalte[1] for spalte in cursor.fetchall()
        }

        if "detailmerkmal" not in vorhandene_spalten:
            cursor.execute("""
                ALTER TABLE beobachtungen
                ADD COLUMN detailmerkmal TEXT
            """)

        verbindung.commit()

    finally:
        verbindung.close()

def beobachtung_hinzufuegen(
    video_id,
    kompetenz,
    detailmerkmal,
    ergebnis,
    beleg=None,
    startzeit=None,
    endzeit=None
):
    """Speichert eine manuelle Bewertung mit Konfliktprüfung."""

    if ergebnis not in ("Ja", "Nein", "Nicht beurteilbar"):
        raise ValueError("Ungültiges Bewertungsergebnis.")

    nummer = detailmerkmal.split()[0]

    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.cursor()

        # Prüfen, ob für dieses Video und Detailmerkmal
        # bereits eine Bewertung vorhanden ist.
        cursor.execute("""
            SELECT
                ae.analyse_ergebnis_id,
                ae.ergebnis,
                ae.begruendung,
                a.anbieter,
                a.modell
            FROM analyse_ergebnisse ae
            JOIN analysen a
                ON ae.analyse_id = a.analyse_id
            WHERE a.video_id = ?
              AND ae.detailmerkmal LIKE ?
        """, (video_id, nummer + "%"))

        vorhandene_bewertungen = cursor.fetchall()

        if vorhandene_bewertungen:
            print("\n--- Bewertungskonflikt ---")

            for vorhandene in vorhandene_bewertungen:
                print(
                    f"Bisherige Herkunft: "
                    f"{vorhandene[3]} ({vorhandene[4]})"
                )
                print(f"Bisheriges Ergebnis: {vorhandene[1]}")
                print(f"Bisherige Begründung: {vorhandene[2]}")

            print(f"Neue Herkunft: Manuell")
            print(f"Neues Ergebnis: {ergebnis}")
            print(f"Neuer Beleg: {beleg or 'Kein Beleg angegeben'}")

            entscheidung = input(
                "\nNeue manuelle Bewertung behalten? (ja/nein): "
            ).strip().casefold()

            while entscheidung not in ("ja", "nein"):
                entscheidung = input(
                    "Bitte ja oder nein eingeben: "
                ).strip().casefold()

            if entscheidung == "nein":
                verbindung.rollback()
                return None

            # Alte Bewertungen und ihre Fundstellen entfernen.
            for vorhandene in vorhandene_bewertungen:
                cursor.execute("""
                    DELETE FROM analyse_ergebnisse
                    WHERE analyse_ergebnis_id = ?
                """, (vorhandene[0],))

        # Neue manuelle Bewertung als eigenen Analyselauf anlegen.
        cursor.execute("""
            INSERT INTO analysen (
                video_id,
                regelwerk_version,
                status,
                anbieter,
                modell,
                gestartet_am,
                abgeschlossen_am
            )
            VALUES (?, '1.1', 'erfolgreich',
                    'Manuell', 'manuelle Eingabe', ?, ?)
        """, (
            video_id,
            aktuellen_utc_zeitstempel_lesen(),
            aktuellen_utc_zeitstempel_lesen()
        ))

        analyse_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO analyse_ergebnisse (
                analyse_id,
                kompetenz,
                detailmerkmal,
                ergebnis,
                begruendung
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            analyse_id,
            kompetenz,
            detailmerkmal,
            ergebnis,
            "Manuelle Bewertung"
        ))

        analyse_ergebnis_id = cursor.lastrowid

        # Einen vorhandenen Beleg als Fundstelle speichern.
        if beleg:
            cursor.execute("""
                INSERT INTO analyse_fundstellen (
                    analyse_ergebnis_id,
                    beleg_text,
                    startzeit,
                    endzeit
                )
                VALUES (?, ?, ?, ?)
            """, (
                analyse_ergebnis_id,
                beleg,
                startzeit,
                endzeit
            ))

        verbindung.commit()
        return analyse_ergebnis_id

    except Exception:
        verbindung.rollback()
        raise

    finally:
        verbindung.close()

def transkripte_tabelle_erstellen():
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transkripte (
                transkript_id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id INTEGER NOT NULL,
                sprache TEXT NOT NULL,
                untertitelart TEXT NOT NULL,
                text TEXT NOT NULL,
                startzeit REAL NOT NULL,
                endzeit REAL NOT NULL,
                FOREIGN KEY (video_id) REFERENCES videos(video_id),
                UNIQUE (video_id, sprache, startzeit, endzeit)
            )
        """)

        verbindung.commit()
        print("Transkripttabelle wurde überprüft.")

    finally:
        verbindung.close()

def transkript_speichern(
    video_id,
    sprache,
    untertitelart,
    transkript
):
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    try:
        for eintrag in transkript:
            cursor.execute("""
                INSERT OR IGNORE INTO transkripte (
                    video_id,
                    sprache,
                    untertitelart,
                    text,
                    startzeit,
                    endzeit
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                video_id,
                sprache,
                untertitelart,
                eintrag.text,
                eintrag.start,
                eintrag.start + eintrag.duration
            ))

        verbindung.commit()
        print("Transkript wurde in der Datenbank gespeichert.")

    finally:
        verbindung.close()

def transkript_aus_datenbank_lesen(video_id):
    """Liest alle gespeicherten Transkriptabschnitte eines Videos."""
    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.cursor()

        cursor.execute("""
            SELECT
                sprache,
                untertitelart,
                text,
                startzeit,
                endzeit
            FROM transkripte
            WHERE video_id = ?
            ORDER BY startzeit
        """, (video_id,))

        return cursor.fetchall()

    finally:
        verbindung.close()
        
def analysen_tabelle_erstellen():
    """Speichert den automatisierten Analyselauf eines Videos."""
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analysen (
            analyse_id INTEGER PRIMARY KEY AUTOINCREMENT,
            video_id INTEGER NOT NULL,
            regelwerk_version TEXT NOT NULL DEFAULT '1.1',
            status TEXT NOT NULL DEFAULT 'offen'
                CHECK (status IN (
                    'offen',
                    'laeuft',
                    'erfolgreich',
                    'fehlgeschlagen'
                )),
            anbieter TEXT,
            modell TEXT,
            gestartet_am TEXT,
            abgeschlossen_am TEXT,
            fehler TEXT,
            FOREIGN KEY (video_id)
                REFERENCES videos(video_id)
                ON DELETE CASCADE
        )
    """)

    verbindung.commit()
    verbindung.close()

def analysen_historie_ergaenzen():
    """Ermöglicht mehrere Analyseläufe pro Video."""

    verbindung = datenbank_verbindung_herstellen()

    try:
        verbindung.execute("PRAGMA foreign_keys = OFF")

        cursor = verbindung.cursor()

        cursor.execute("""
            SELECT sql
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'analysen'
        """)

        tabellen_definition = cursor.fetchone()

        if not tabellen_definition:
            return

        sql = tabellen_definition[0]

        if "video_id INTEGER NOT NULL UNIQUE" not in sql:
            return

        cursor.execute("BEGIN")

        cursor.execute("""
            CREATE TABLE analysen_neu (
                analyse_id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id INTEGER NOT NULL,
                regelwerk_version TEXT NOT NULL DEFAULT '1.1',
                status TEXT NOT NULL DEFAULT 'offen'
                    CHECK (status IN (
                        'offen',
                        'laeuft',
                        'erfolgreich',
                        'fehlgeschlagen'
                    )),
                anbieter TEXT,
                modell TEXT,
                gestartet_am TEXT,
                abgeschlossen_am TEXT,
                fehler TEXT,
                FOREIGN KEY (video_id)
                    REFERENCES videos(video_id)
                    ON DELETE CASCADE
            )
        """)

        cursor.execute("""
            INSERT INTO analysen_neu (
                analyse_id,
                video_id,
                regelwerk_version,
                status,
                anbieter,
                modell,
                gestartet_am,
                abgeschlossen_am,
                fehler
            )
            SELECT
                analyse_id,
                video_id,
                regelwerk_version,
                status,
                anbieter,
                modell,
                gestartet_am,
                abgeschlossen_am,
                fehler
            FROM analysen
        """)

        cursor.execute("DROP TABLE analysen")

        cursor.execute("""
            ALTER TABLE analysen_neu
            RENAME TO analysen
        """)

        verbindung.commit()

        print("Analysehistorie wurde aktiviert.")

    except Exception:
        verbindung.rollback()
        raise

    finally:
        verbindung.execute("PRAGMA foreign_keys = ON")
        verbindung.close()

def analyse_lauf_starten(video_id, anbieter=None, modell=None):
    """Legt einen neuen Analyselauf für ein Video an."""

    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.execute("""
            INSERT INTO analysen (
                video_id,
                regelwerk_version,
                status,
                anbieter,
                modell,
                gestartet_am
            )
            VALUES (?, '1.1', 'laeuft', ?, ?, ?)
        """, (
            video_id,
            anbieter,
            modell,
            aktuellen_utc_zeitstempel_lesen()
        ))

        verbindung.commit()
        return cursor.lastrowid

    finally:
        verbindung.close()

def ki_antwort_validieren(ki_antwort):
    """Prüft Vollständigkeit und formale Richtigkeit der KI-Antwort."""

    import math

    detailmerkmale = {
        "1.1", "1.2",
        "2.1", "2.2",
        "3.1", "3.2", "3.3",
        "4.1", "4.2", "4.3", "4.4",
        "5.1", "5.2", "5.3", "5.4", "5.5",
    }

    erlaubte_ergebnisse = {
        "Ja",
        "Nein",
        "Nicht beurteilbar",
    }

    if not isinstance(ki_antwort, list):
        return None, "Die KI-Antwort muss eine Liste von Bewertungen sein."

    gefundene_merkmale = set()
    bewertungen = []

    for bewertung in ki_antwort:

        if not isinstance(bewertung, dict):
            return None, "Eine Bewertung hat kein gültiges Datenformat."

        detailmerkmal = bewertung.get("detailmerkmal")

        if not isinstance(detailmerkmal, str) or not detailmerkmal.strip():
            return None, "Ein Detailmerkmal fehlt oder ist ungültig."

        nummer = detailmerkmal.split()[0]

        if nummer not in detailmerkmale:
            return None, f"Unbekanntes Detailmerkmal: {detailmerkmal}"

        if nummer in gefundene_merkmale:
            return None, f"Detailmerkmal {nummer} wurde mehrfach bewertet."

        gefundene_merkmale.add(nummer)

        ergebnis = bewertung.get("ergebnis")

        if not isinstance(ergebnis, str) or ergebnis not in erlaubte_ergebnisse:
            return None, f"Ungültiges Ergebnis bei Detailmerkmal {nummer}."

        begruendung = bewertung.get("begruendung")

        if not isinstance(begruendung, str) or not begruendung.strip():
            return None, f"Begründung fehlt bei Detailmerkmal {nummer}."

        fundstellen = bewertung.get("fundstellen")

        if not isinstance(fundstellen, list):
            return None, f"Fundstellen bei Detailmerkmal {nummer} sind ungültig."

        if ergebnis == "Ja" and not fundstellen:
            return None, f"Bei Ja fehlt eine Fundstelle für Detailmerkmal {nummer}."

        for fundstelle in fundstellen:

            if not isinstance(fundstelle, dict):
                return None, f"Ungültige Fundstelle bei Detailmerkmal {nummer}."

            startzeit = fundstelle.get("startzeit")
            endzeit = fundstelle.get("endzeit")
            originaltext = fundstelle.get("originaltext")

            if (
                not isinstance(startzeit, (int, float))
                or isinstance(startzeit, bool)
                or not math.isfinite(startzeit)
                or startzeit < 0
            ):
                return None, f"Ungültige Startzeit bei Detailmerkmal {nummer}."

            if (
                not isinstance(endzeit, (int, float))
                or isinstance(endzeit, bool)
                or not math.isfinite(endzeit)
                or endzeit < startzeit
            ):
                return None, f"Ungültige Endzeit bei Detailmerkmal {nummer}."

            if not isinstance(originaltext, str) or not originaltext.strip():
                return None, f"Originaltext fehlt bei Detailmerkmal {nummer}."

        bewertungen.append(bewertung)

    fehlende_merkmale = detailmerkmale - gefundene_merkmale

    if fehlende_merkmale:
        return None, (
            "Folgende Detailmerkmale fehlen: "
            + ", ".join(sorted(fehlende_merkmale))
        )

    return bewertungen, None

def analyse_ergebnisse_speichern(analyse_id, bewertungen):
    """Speichert die 16 Einzelbewertungen und ihre Fundstellen."""
    bewertungen, fehler = ki_antwort_validieren(bewertungen)

    if fehler:
        raise ValueError(f"KI-Antwort ungültig: {fehler}")
    
    kompetenzen = {
        "1.1": "Nach Gehör arbeiten",
        "1.2": "Nach Gehör arbeiten",
        "2.1": "Rhythmus",
        "2.2": "Rhythmus",
        "3.1": "Üben / Übestrategien",
        "3.2": "Üben / Übestrategien",
        "3.3": "Üben / Übestrategien",
        "4.1": "Technische Instrumentenanforderungen",
        "4.2": "Technische Instrumentenanforderungen",
        "4.3": "Technische Instrumentenanforderungen",
        "4.4": "Technische Instrumentenanforderungen",
        "5.1": "Künstlerischer Ausdruck",
        "5.2": "Künstlerischer Ausdruck",
        "5.3": "Künstlerischer Ausdruck",
        "5.4": "Künstlerischer Ausdruck",
        "5.5": "Künstlerischer Ausdruck"
    }

    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.cursor()

        for bewertung in bewertungen:
            detailmerkmal = bewertung["detailmerkmal"]
            nummer = detailmerkmal.split()[0]
            kompetenz = kompetenzen[nummer]

            cursor.execute("""
                INSERT INTO analyse_ergebnisse (
                    analyse_id,
                    kompetenz,
                    detailmerkmal,
                    ergebnis,
                    begruendung
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                analyse_id,
                kompetenz,
                detailmerkmal,
                bewertung["ergebnis"],
                bewertung["begruendung"]
            ))

            analyse_ergebnis_id = cursor.lastrowid

            for fundstelle in bewertung["fundstellen"]:
                cursor.execute("""
                    INSERT INTO analyse_fundstellen (
                        analyse_ergebnis_id,
                        beleg_text,
                        startzeit,
                        endzeit
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    analyse_ergebnis_id,
                    fundstelle["originaltext"],
                    fundstelle["startzeit"],
                    fundstelle["endzeit"]
                ))

        verbindung.commit()
        return True

    except Exception:
        verbindung.rollback()
        raise

    finally:
        verbindung.close()


def analyse_import_transaktion(
    video_id,
    bewertungen,
    instrument=None,
    musikrichtung=None,
    instrument_uebernehmen=False,
    musikrichtung_uebernehmen=False
):
    """Importiert KI-Bewertungen und Kategorien in einer Transaktion."""

    gueltige_bewertungen, fehler = ki_antwort_validieren(
        bewertungen
    )

    if fehler:
        raise ValueError(f"KI-Antwort ungültig: {fehler}")

    erlaubte_instrumente = [
        "Geige",
        "Banjo",
        "Klavier / Keyboard",
        "Gitarre",
        "Ukulele"
    ]

    erlaubte_musikrichtungen = [
        "Bluegrass",
        "Country",
        "Folk / Traditional",
        "Klassik",
        "Jazz",
        "Blues",
        "Pop / Rock",
        "Sonstige"
    ]

    if instrument_uebernehmen and instrument is not None:
        if instrument not in erlaubte_instrumente:
            raise ValueError(f"Ungültiges Instrument: {instrument}")

    if musikrichtung_uebernehmen:
        if musikrichtung not in erlaubte_musikrichtungen:
            raise ValueError(
                f"Ungültige Musikrichtung: {musikrichtung}"
            )

    kompetenzen = {
        "1.1": "Nach Gehör arbeiten",
        "1.2": "Nach Gehör arbeiten",
        "2.1": "Rhythmus",
        "2.2": "Rhythmus",
        "3.1": "Üben / Übestrategien",
        "3.2": "Üben / Übestrategien",
        "3.3": "Üben / Übestrategien",
        "4.1": "Technische Anforderungen des Instruments",
        "4.2": "Technische Anforderungen des Instruments",
        "4.3": "Technische Anforderungen des Instruments",
        "4.4": "Technische Anforderungen des Instruments",
        "5.1": "Künstlerisches Ausdrucksvermögen",
        "5.2": "Künstlerisches Ausdrucksvermögen",
        "5.3": "Künstlerisches Ausdrucksvermögen",
        "5.4": "Künstlerisches Ausdrucksvermögen",
        "5.5": "Künstlerisches Ausdrucksvermögen"
    }

    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.cursor()

        cursor.execute("""
            INSERT INTO analysen (
                video_id,
                regelwerk_version,
                status,
                anbieter,
                modell,
                gestartet_am
            )
            VALUES (?, '1.1', 'laeuft', 'ChatGPT', 'manueller Import', ?)
        """, (
            video_id,
            aktuellen_utc_zeitstempel_lesen()
        ))

        analyse_id = cursor.lastrowid

        for bewertung in gueltige_bewertungen:
            detailmerkmal = bewertung["detailmerkmal"]
            nummer = detailmerkmal.split()[0]

            cursor.execute("""
                SELECT
                    ae.analyse_ergebnis_id,
                    ae.ergebnis,
                    ae.begruendung,
                    a.anbieter,
                    a.modell
                FROM analyse_ergebnisse ae
                JOIN analysen a
                    ON ae.analyse_id = a.analyse_id
                WHERE a.video_id = ?
                  AND ae.detailmerkmal LIKE ?
            """, (
                video_id,
                nummer + "%"
            ))

            vorhandene_bewertungen = cursor.fetchall()
            neue_bewertung_behalten = True

            for vorhandene in vorhandene_bewertungen:
                print("\n--- Bewertungskonflikt ---")
                print(f"Detailmerkmal: {detailmerkmal}")
                print(
                    f"Bisherige Herkunft: "
                    f"{vorhandene[3]} ({vorhandene[4]})"
                )
                print(f"Bisheriges Ergebnis: {vorhandene[1]}")
                print(f"Bisherige Begründung: {vorhandene[2]}")
                print(f"Neues Ergebnis: {bewertung['ergebnis']}")
                print(f"Neue Begründung: {bewertung['begruendung']}")

                entscheidung = input(
                    "\nNeue Bewertung behalten? (ja/nein): "
                ).strip().casefold()

                while entscheidung not in ("ja", "nein"):
                    entscheidung = input(
                        "Bitte ja oder nein eingeben: "
                    ).strip().casefold()

                if entscheidung == "nein":
                    neue_bewertung_behalten = False
                    break

                cursor.execute("""
                    DELETE FROM analyse_ergebnisse
                    WHERE analyse_ergebnis_id = ?
                """, (vorhandene[0],))

            if not neue_bewertung_behalten:
                continue

            cursor.execute("""
                INSERT INTO analyse_ergebnisse (
                    analyse_id,
                    kompetenz,
                    detailmerkmal,
                    ergebnis,
                    begruendung
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                analyse_id,
                kompetenzen[nummer],
                detailmerkmal,
                bewertung["ergebnis"],
                bewertung["begruendung"]
            ))

            analyse_ergebnis_id = cursor.lastrowid

            for fundstelle in bewertung["fundstellen"]:
                cursor.execute("""
                    INSERT INTO analyse_fundstellen (
                        analyse_ergebnis_id,
                        beleg_text,
                        startzeit,
                        endzeit
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    analyse_ergebnis_id,
                    fundstelle["originaltext"],
                    fundstelle["startzeit"],
                    fundstelle["endzeit"]
                ))

        # Instrument nur ändern, wenn das Feld in der JSON-Datei vorhanden ist.
        if instrument_uebernehmen:
            cursor.execute("""
                DELETE FROM video_instrumente
                WHERE video_id = ?
            """, (video_id,))

            cursor.execute("""
                UPDATE videos
                SET instrument = ?
                WHERE video_id = ?
            """, (instrument, video_id))

            if instrument is not None:
                cursor.execute("""
                    INSERT INTO video_instrumente (
                        video_id,
                        instrument
                    )
                    VALUES (?, ?)
                """, (video_id, instrument))

        # Musikrichtung nur ändern, wenn das Feld vorhanden ist.
        if musikrichtung_uebernehmen:
            cursor.execute("""
                DELETE FROM video_musikrichtungen
                WHERE video_id = ?
            """, (video_id,))

            cursor.execute("""
                INSERT INTO video_musikrichtungen (
                    video_id,
                    musikrichtung
                )
                VALUES (?, ?)
            """, (video_id, musikrichtung))

        cursor.execute("""
            UPDATE analysen
            SET status = 'erfolgreich',
                abgeschlossen_am = ?
            WHERE analyse_id = ?
        """, (
            aktuellen_utc_zeitstempel_lesen(),
            analyse_id
        ))

        verbindung.commit()
        return True

    except Exception:
        verbindung.rollback()
        raise

    finally:
        verbindung.close()

def analyse_lauf_abschliessen(analyse_id, status, fehler=None):
    """Markiert einen Analyselauf als erfolgreich oder fehlgeschlagen."""

    if status not in ("erfolgreich", "fehlgeschlagen"):
        raise ValueError("Ungültiger Abschlussstatus.")

    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.execute("""
            UPDATE analysen
            SET
                status = ?,
                abgeschlossen_am = ?,
                fehler = ?
            WHERE analyse_id = ?
        """, (
            status,
            aktuellen_utc_zeitstempel_lesen(),
            fehler,
            analyse_id
        ))

        verbindung.commit()

        return cursor.rowcount == 1

    finally:
        verbindung.close()

def video_bereits_erfolgreich_analysiert(video_id):
    """Prüft, ob ein Video bereits erfolgreich analysiert wurde."""

    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.execute("""
            SELECT EXISTS (
                SELECT 1
                FROM analysen
                WHERE video_id = ?
                AND status = 'erfolgreich'
            )
        """, (video_id,))

        return bool(cursor.fetchone()[0])

    finally:
        verbindung.close()

def video_zuletzt_fehlgeschlagen(video_id):
    """Prüft, ob der letzte Analyselauf fehlgeschlagen ist."""

    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.execute("""
            SELECT status
            FROM analysen
            WHERE video_id = ?
            ORDER BY analyse_id DESC
            LIMIT 1
        """, (video_id,))

        ergebnis = cursor.fetchone()

        return ergebnis is not None and ergebnis["status"] == "fehlgeschlagen"

    finally:
        verbindung.close()
                      
def analyse_ergebnisse_tabelle_erstellen():
    """Speichert die 16 Einzelbewertungen einer Analyse."""
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analyse_ergebnisse (
            analyse_ergebnis_id INTEGER PRIMARY KEY AUTOINCREMENT,
            analyse_id INTEGER NOT NULL,
            kompetenz TEXT NOT NULL,
            detailmerkmal TEXT NOT NULL,
            ergebnis TEXT NOT NULL
                CHECK (ergebnis IN (
                    'Ja',
                    'Nein',
                    'Nicht beurteilbar'
                )),
            begruendung TEXT,
            FOREIGN KEY (analyse_id)
                REFERENCES analysen(analyse_id)
                ON DELETE CASCADE,
            UNIQUE (analyse_id, detailmerkmal)
        )
    """)

    verbindung.commit()
    verbindung.close()


def analyse_fundstellen_tabelle_erstellen():
    """Speichert Textbelege und Zeitangaben zu Einzelbewertungen."""
    verbindung = datenbank_verbindung_herstellen()
    cursor = verbindung.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analyse_fundstellen (
            fundstelle_id INTEGER PRIMARY KEY AUTOINCREMENT,
            analyse_ergebnis_id INTEGER NOT NULL,
            beleg_text TEXT NOT NULL,
            startzeit REAL,
            endzeit REAL,
            FOREIGN KEY (analyse_ergebnis_id)
                REFERENCES analyse_ergebnisse(analyse_ergebnis_id)
                ON DELETE CASCADE
        )
    """)

    verbindung.commit()
    verbindung.close()

def transkript_fehler_tabelle_erstellen():
    """Protokolliert Fehler beim Abrufen von Transkripten."""
    verbindung = datenbank_verbindung_herstellen()

    try:
        verbindung.execute("""
            CREATE TABLE IF NOT EXISTS transkript_fehler (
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

    finally:
        verbindung.close()


def analyse_fehler_tabelle_erstellen():
    """Protokolliert fehlerhafte KI-Analysen."""
    verbindung = datenbank_verbindung_herstellen()

    try:
        verbindung.execute("""
            CREATE TABLE IF NOT EXISTS analyse_fehler (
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

    finally:
        verbindung.close()

def transkript_fehler_speichern(video_id, fehlerart, fehlermeldung):
    """Speichert einen Fehler beim Transkriptabruf."""
    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.execute("""
            INSERT INTO transkript_fehler (
                video_id,
                fehlerart,
                fehlermeldung,
                aufgetreten_am
            )
            VALUES (?, ?, ?, ?)
        """, (
            video_id,
            fehlerart,
            fehlermeldung,
            aktuellen_utc_zeitstempel_lesen()
        ))

        verbindung.commit()
        return cursor.lastrowid

    finally:
        verbindung.close()


def analyse_fehler_speichern(
    video_id,
    fehlerart,
    fehlermeldung,
    ki_antwort=None
):
    """Speichert einen Fehler bei der KI-Analyse."""
    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.execute("""
            INSERT INTO analyse_fehler (
                video_id,
                fehlerart,
                fehlermeldung,
                ki_antwort,
                aufgetreten_am
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            video_id,
            fehlerart,
            fehlermeldung,
            ki_antwort,
            aktuellen_utc_zeitstempel_lesen()
        ))

        verbindung.commit()
        return cursor.lastrowid

    finally:
        verbindung.close()

def datenbank_initialisieren():
    videos_tabelle_erstellen()
    beobachtungen_tabelle_erstellen()
    detailmerkmal_spalte_ergaenzen()
    youtube_id_spalte_ergaenzen()
    zeitstempel_spalten_ergaenzen()
    uuid_spalte_ergaenzen()
    youtube_id_eindeutig_machen()
    video_instrumente_tabelle_erstellen()
    bestehende_instrumente_uebernehmen()
    video_musikrichtungen_tabelle_erstellen()
    transkripte_tabelle_erstellen()
    analysen_tabelle_erstellen()
    analysen_historie_ergaenzen()
    analyse_ergebnisse_tabelle_erstellen()
    analyse_fundstellen_tabelle_erstellen()
    transkript_fehler_tabelle_erstellen()
    analyse_fehler_tabelle_erstellen()



def transkripte_als_json_exportieren(video_ids, dateipfad="videos_fuer_ki.json"):
    """Exportiert ausgewählte Videos mit Transkripten und Kategorien als JSON."""

    if not video_ids:
        print("Keine Videos ausgewählt.")
        return 0

    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.cursor()

        platzhalter = ",".join("?" for _ in video_ids)

        cursor.execute(f"""
            SELECT
                v.video_id,
                v.youtube_id,
                v.titel,
                v.instrument,
                t.startzeit,
                t.endzeit,
                t.text
            FROM videos v
            JOIN transkripte t ON v.video_id = t.video_id
            WHERE v.video_id IN ({platzhalter})
            ORDER BY v.video_id, t.startzeit
        """, video_ids)

        zeilen = cursor.fetchall()
        videos = {}

        for zeile in zeilen:
            (
                video_id,
                youtube_id,
                titel,
                instrument,
                startzeit,
                endzeit,
                text
            ) = zeile

            if video_id not in videos:
                videos[video_id] = {
                    "video_id": video_id,
                    "youtube_id": youtube_id,
                    "titel": titel,
                    "instrument": None,
                    "musikrichtung": None,
                    "transkript": []
                }

                # Instrument aus der Zuordnungstabelle lesen
                cursor.execute("""
                    SELECT instrument
                    FROM video_instrumente
                    WHERE video_id = ?
                    ORDER BY instrument
                """, (video_id,))

                instrumente = [
                    eintrag[0] for eintrag in cursor.fetchall()
                ]

                if instrumente:
                    videos[video_id]["instrument"] = instrumente[0]

                # Musikrichtung aus der Zuordnungstabelle lesen
                cursor.execute("""
                    SELECT musikrichtung
                    FROM video_musikrichtungen
                    WHERE video_id = ?
                    ORDER BY musikrichtung
                """, (video_id,))

                musikrichtungen = [
                    eintrag[0] for eintrag in cursor.fetchall()
                ]

                if musikrichtungen:
                    videos[video_id]["musikrichtung"] = musikrichtungen[0]

            videos[video_id]["transkript"].append({
                "startzeit": startzeit,
                "endzeit": endzeit,
                "text": text
            })

        export_daten = {"videos": list(videos.values())}

        dateipfad = Path(dateipfad)

        with dateipfad.open("w", encoding="utf-8") as datei:
            json.dump(
                export_daten,
                datei,
                ensure_ascii=False,
                indent=2
            )

        print(f"{len(videos)} Videos wurden exportiert.")

        fehlende_ids = sorted(set(video_ids) - set(videos))

        if fehlende_ids:
            print("Für diese Videos wurde kein Transkript gefunden:")
            print(", ".join(str(video_id) for video_id in fehlende_ids))

        print(f"Datei: {dateipfad.resolve()}")

        return len(videos)

    finally:
        verbindung.close()

 
def ki_ergebnisse_json_einlesen(dateipfad="ki_analyse_ergebnisse.json"):
    """Liest die KI-Ergebnisse aus einer JSON-Datei ein."""

    dateipfad = Path(dateipfad)

    if not dateipfad.exists():
        raise FileNotFoundError(
            f"Die Ergebnisdatei wurde nicht gefunden: {dateipfad}"
        )

    try:
        with dateipfad.open("r", encoding="utf-8") as datei:
            daten = json.load(datei)

    except json.JSONDecodeError as fehler:
        raise ValueError(
            f"Die JSON-Datei ist fehlerhaft: {fehler}"
        ) from fehler

    if not isinstance(daten, dict):
        raise ValueError("Die JSON-Datei muss ein Objekt enthalten.")

    analysen = daten.get("analysen")

    if not isinstance(analysen, list):
        raise ValueError(
            "In der JSON-Datei fehlt die Liste 'analysen'."
        )

    return analysen


def ki_ergebnisse_pruefen(analysen):
    """Prüft Bewertungen und Kategorien aller Videos."""

    erlaubte_instrumente = [
        "Geige",
        "Banjo",
        "Klavier / Keyboard",
        "Gitarre",
        "Ukulele"
    ]

    erlaubte_musikrichtungen = [
        "Bluegrass",
        "Country",
        "Folk / Traditional",
        "Klassik",
        "Jazz",
        "Blues",
        "Pop / Rock",
        "Sonstige"
    ]

    gueltige_analysen = []
    bereits_vorhandene_video_ids = set()

    for analyse in analysen:

        if not isinstance(analyse, dict):
            continue

        video_id = analyse.get("video_id")
        bewertungen = analyse.get("bewertungen")

        if (
            not isinstance(video_id, int)
            or isinstance(video_id, bool)
        ):
            continue

        if video_id in bereits_vorhandene_video_ids:
            continue

        bereits_vorhandene_video_ids.add(video_id)

        if not video_id_existiert(video_id):
            continue

        if not isinstance(bewertungen, list):
            analyse_fehler_speichern(
                video_id,
                "Ungültige KI-Antwort",
                "Die Liste 'bewertungen' fehlt oder ist ungültig."
            )
            continue

        kategorien_fehler = []

        if "instrument" in analyse:
            instrument = analyse["instrument"]

            if (
                instrument is not None
                and instrument not in erlaubte_instrumente
            ):
                kategorien_fehler.append(
                    f"Ungültiges Instrument: {instrument}"
                )

        if "musikrichtung" in analyse:
            musikrichtung = analyse["musikrichtung"]

            if musikrichtung not in erlaubte_musikrichtungen:
                kategorien_fehler.append(
                    f"Ungültige Musikrichtung: {musikrichtung}"
                )

        if kategorien_fehler:
            analyse_fehler_speichern(
                video_id,
                "Ungültige KI-Kategorie",
                "; ".join(kategorien_fehler),
                json.dumps(analyse, ensure_ascii=False)
            )
            continue

        bewertungen, fehler = ki_antwort_validieren(bewertungen)

        if fehler:
            analyse_fehler_speichern(
                video_id,
                "Ungültige KI-Antwort",
                fehler,
                json.dumps(analyse, ensure_ascii=False)
            )
            continue

        analyse["bewertungen"] = bewertungen
        gueltige_analysen.append(analyse)

    return gueltige_analysen

def video_id_existiert(video_id):
    """Prüft, ob ein Video mit dieser ID in der Datenbank vorhanden ist."""

    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.cursor()
        cursor.execute(
            "SELECT 1 FROM videos WHERE video_id = ?",
            (video_id,)
        )
        return cursor.fetchone() is not None

    finally:
        verbindung.close()

def ki_ergebnisse_import_vorbereiten(
    dateipfad="ki_analyse_ergebnisse.json"
):
    """Liest die KI-Ergebnisse ein und prüft sie."""

    try:
        analysen = ki_ergebnisse_json_einlesen(dateipfad)
    except (FileNotFoundError, ValueError) as fehler:
        print(f"Import nicht möglich: {fehler}")
        return []

    gueltige_analysen = ki_ergebnisse_pruefen(analysen)

    print("\n--- Ergebnis der Prüfung ---")
    print(f"Einträge in der Datei: {len(analysen)}")
    print(f"Gültige Analysen: {len(gueltige_analysen)}")
    print(
        f"Nicht übernommene Einträge: "
        f"{len(analysen) - len(gueltige_analysen)}"
    )

    return gueltige_analysen        


def ki_ergebnisse_importieren(
    dateipfad="ki_analyse_ergebnisse.json"
):
    """Importiert geprüfte KI-Ergebnisse nach ausdrücklicher Freigabe."""

    gueltige_analysen = ki_ergebnisse_import_vorbereiten(dateipfad)

    if not gueltige_analysen:
        print("\nKeine gültigen Analysen zum Import vorhanden.")
        return

    print(
        f"\n{len(gueltige_analysen)} gültige Analysen "
        "stehen zur Übernahme bereit."
    )

    bestaetigung = input(
        "Möchtest du diese Ergebnisse übernehmen? (ja/nein): "
    ).strip().casefold()

    if bestaetigung != "ja":
        print("\nImport abgebrochen. Gültige Ergebnisse wurden nicht gespeichert.")
        print("Bereits protokollierte Prüfungsfehler bleiben erhalten.")
        return

    erfolgreich = 0
    fehlgeschlagen = 0

    for analyse in gueltige_analysen:
        video_id = analyse["video_id"]

        try:
            analyse_import_transaktion(
                video_id,
                analyse["bewertungen"],
                instrument=analyse.get("instrument"),
                musikrichtung=analyse.get("musikrichtung"),
                instrument_uebernehmen="instrument" in analyse,
                musikrichtung_uebernehmen="musikrichtung" in analyse
            )
            erfolgreich += 1

        except Exception as fehler:
            fehlgeschlagen += 1

            analyse_fehler_speichern(
                video_id,
                "Importfehler",
                str(fehler),
                json.dumps(analyse, ensure_ascii=False)
            )

    print("\n--- Import abgeschlossen ---")
    print(f"Erfolgreich übernommen: {erfolgreich}")
    print(f"Nicht übernommen: {fehlgeschlagen}")
    print("\nDie Ergebnisdatei bleibt erhalten.")

def import_ergebnis_kontrolle():
    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.cursor()

        cursor.execute("""
            SELECT COUNT(DISTINCT video_id)
            FROM analysen
            WHERE status = 'erfolgreich'
        """)
        anzahl_videos = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*)
            FROM analyse_ergebnisse
        """)
        anzahl_ergebnisse = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*)
            FROM analyse_fundstellen
        """)
        anzahl_fundstellen = cursor.fetchone()[0]

        print("\n--- Kontrolle der KI-Ergebnisse ---")
        print(f"Erfolgreich analysierte Videos: {anzahl_videos}")
        print(f"Gespeicherte Einzelbewertungen: {anzahl_ergebnisse}")
        print(f"Gespeicherte Fundstellen: {anzahl_fundstellen}")

    finally:
        verbindung.close()