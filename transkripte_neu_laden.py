import sys

from youtube_transcript_api import YouTubeTranscriptApi

from database import (
    datenbank_verbindung_herstellen,
    einzelnes_video_aus_datenbank_lesen,
    transkript_fehler_speichern,
)


def video_ids_lesen(eingabe):
    """Liest einzelne IDs und ID-Bereiche, z. B. 40-54 oder 40,42,45."""

    video_ids = []

    for teil in eingabe.split(","):
        teil = teil.strip()

        if "-" in teil:
            start, ende = map(int, teil.split("-", 1))

            if start > ende:
                raise ValueError("Ungültiger ID-Bereich.")

            video_ids.extend(range(start, ende + 1))
        else:
            video_ids.append(int(teil))

    if any(video_id <= 0 for video_id in video_ids):
        raise ValueError("Video-IDs müssen positive Zahlen sein.")

    return list(dict.fromkeys(video_ids))


def transkript_spur_auswaehlen(transkriptliste):
    """Wählt passende deutsche oder englische Originaluntertitel aus."""

    passende_spuren = [
        spur for spur in transkriptliste
        if spur.language_code.split("-")[0] in ("de", "en")
    ]

    if not passende_spuren:
        raise ValueError(
            "Kein Originaltranskript auf Deutsch oder Englisch verfügbar."
        )

    manuelle_spuren = [
        spur for spur in passende_spuren
        if not spur.is_generated
    ]

    auswahl = manuelle_spuren or passende_spuren

    deutsche_spuren = [
        spur for spur in auswahl
        if spur.language_code.split("-")[0] == "de"
    ]

    if deutsche_spuren:
        auswahl = deutsche_spuren

    if len(auswahl) == 1:
        return auswahl[0]

    print("\nMehrere passende Untertitelspuren gefunden:")

    for nummer, spur in enumerate(auswahl, start=1):
        art = "automatisch" if spur.is_generated else "manuell"
        print(
            f"{nummer}. {spur.language} "
            f"({spur.language_code}, {art})"
        )

    while True:
        eingabe = input("Bitte Nummer auswählen: ").strip()

        try:
            nummer = int(eingabe)

            if 1 <= nummer <= len(auswahl):
                return auswahl[nummer - 1]

        except ValueError:
            pass

        print("Bitte eine gültige Nummer eingeben.")


def neues_transkript_speichern(video_id, sprache, untertitelart, transkript):
    """Ersetzt das alte Transkript vollständig und sicher."""

    if not transkript:
        raise ValueError("Das neue Transkript ist leer.")

    verbindung = datenbank_verbindung_herstellen()

    try:
        cursor = verbindung.cursor()

        cursor.execute("""
            DELETE FROM transkripte
            WHERE video_id = ?
        """, (video_id,))

        for eintrag in transkript:
            cursor.execute("""
                INSERT INTO transkripte (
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
        return len(transkript)

    except Exception:
        verbindung.rollback()
        raise

    finally:
        verbindung.close()


def video_transkript_neu_laden(video_id):
    """Ruft das Transkript eines gespeicherten Videos erneut ab."""

    video, _ = einzelnes_video_aus_datenbank_lesen(video_id)

    if video is None:
        print(f"Video {video_id}: Nicht in der Datenbank gefunden.")
        return False

    youtube_id = video[3]
    titel = video[4]

    if not youtube_id:
        print(f"Video {video_id}: Keine YouTube-ID gespeichert.")
        return False

    print(f"\nVideo {video_id}: {titel or youtube_id}")
    print("Rufe neues Transkript ab ...")

    try:
        api = YouTubeTranscriptApi()
        transkriptliste = api.list(youtube_id)

        spur = transkript_spur_auswaehlen(transkriptliste)

        transkript = spur.fetch()

        untertitelart = (
            "automatisch" if spur.is_generated else "manuell"
        )

        anzahl = neues_transkript_speichern(
            video_id,
            spur.language,
            untertitelart,
            transkript,
        )

        print(f"Erfolgreich ersetzt: {anzahl} Abschnitte.")
        return True

    except Exception as fehler:
        transkript_fehler_speichern(
            video_id,
            type(fehler).__name__,
            str(fehler)
        )

        print(f"Fehlgeschlagen: {type(fehler).__name__}")
        return False


def main():
    if len(sys.argv) != 2:
        print(
            "Verwendung: python transkripte_neu_laden.py 40-54"
        )
        return

    try:
        video_ids = video_ids_lesen(sys.argv[1])
    except ValueError:
        print("Ungültige Eingabe. Beispiel: 40-54 oder 40,42,45")
        return

    print(f"\nEs werden {len(video_ids)} Videos bearbeitet.")

    bestaetigung = input(
        "Vorhandene Transkripte dieser Videos ersetzen? (ja/nein): "
    ).strip().lower()

    if bestaetigung != "ja":
        print("Abgebrochen.")
        return

    erfolgreich = 0

    for video_id in video_ids:
        if video_transkript_neu_laden(video_id):
            erfolgreich += 1

    print("\nFertig.")
    print(f"Erfolgreich aktualisiert: {erfolgreich} von {len(video_ids)}")


if __name__ == "__main__":
    main()
