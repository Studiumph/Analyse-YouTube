from database import (
    einzelnes_video_aus_datenbank_lesen,
    instrument_aus_titel_erkennen,
    instrument_zu_video_hinzufuegen,
)


def video_analysieren(video_id):
    """
    Analysiert ein gespeichertes YouTube-Video.
    """

    video, beobachtungen = einzelnes_video_aus_datenbank_lesen(video_id)

    if video is None:
        print(f"Kein Video mit der Datenbank-ID {video_id} gefunden.")
        return

    titel = video[4]

    print("\nVideoanalyse")
    print("=" * 50)
    print("Titel:", titel)

    instrument = instrument_aus_titel_erkennen(titel)

    if instrument:
        instrument_zu_video_hinzufuegen(video_id, instrument)
        print("Erkanntes Instrument:", instrument)
    else:
        print("Kein eindeutiges Instrument im Titel erkannt.")

if __name__ == "__main__":
    video_id = int(input("Bitte Datenbank-ID des Videos eingeben: "))
    video_analysieren(video_id)