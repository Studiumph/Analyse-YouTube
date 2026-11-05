from database import (
    einzelnes_video_aus_datenbank_lesen,
    instrument_aus_titel_erkennen,
    instrument_zu_video_hinzufuegen,
)

from youtube_transcript_api import YouTubeTranscriptApi

def transkript_abrufen(youtube_id):
    """
    Sucht verfügbare Original-Untertitel auf Deutsch oder Englisch
    und gibt das Transkript mit Zeitstempeln aus.
    """

    api = YouTubeTranscriptApi()

    try:
        transkriptliste = api.list(youtube_id)

        passende_spuren = [
            spur for spur in transkriptliste
            if spur.language_code.split("-")[0] in ("de", "en")
        ]

        if not passende_spuren:
            print("\nKein Originaltranskript auf Deutsch oder Englisch verfügbar.")
            return

        if len(passende_spuren) > 1:
            print("\nEs wurden mehrere Original-Untertitelspuren gefunden:")
            for nummer, spur in enumerate(passende_spuren, start=1):
                art = "automatisch erstellt" if spur.is_generated else "manuell erstellt"
                print(f"{nummer}. {spur.language} ({spur.language_code}, {art})")

            print("Die passende Originalsprache muss noch ausgewählt werden.")
            return

        spur = passende_spuren[0]

        print("\nOriginalsprache:", spur.language)
        print("Untertitelart:", "automatisch erstellt" if spur.is_generated else "manuell erstellt")

        transkript = spur.fetch()

        print("\nTranskript")
        print("=" * 50)

        for eintrag in transkript:
            print(f"[{eintrag.start:.1f}s] {eintrag.text}")

    except Exception as fehler:
        print("\nTranskript konnte nicht abgerufen werden:")
        print(fehler)

def video_analysieren(video_id):
    """
    Analysiert ein gespeichertes YouTube-Video.
    """

    video, beobachtungen = einzelnes_video_aus_datenbank_lesen(video_id)

    if video is None:
        print(f"Kein Video mit der Datenbank-ID {video_id} gefunden.")
        return

    titel = video[4]
    youtube_id = video[3]

    print("\nVideoanalyse")
    print("=" * 50)
    print("Titel:", titel)

    instrument = instrument_aus_titel_erkennen(titel)

    if instrument:
        instrument_zu_video_hinzufuegen(video_id, instrument)
        print("Erkanntes Instrument:", instrument)
    else:
        print("Kein eindeutiges Instrument im Titel erkannt.")

    transkript_abrufen(youtube_id)


if __name__ == "__main__":
    video_id = int(input("Bitte Datenbank-ID des Videos eingeben: "))
    video_analysieren(video_id)