from database import videos_aus_datenbank_lesen
from kernkompetenz import Kernkompetenz
from youtube_import import (
    warteschlange_erneut_pruefen,
    playlist_import_starten,
)
from youtube_import import (
    warteschlange_erneut_pruefen,
    playlist_import_starten,
    einzelnes_video_importieren,
)


def kernkompetenzen_abfragen():
    kernkompetenzen = [
        Kernkompetenz(
            "Blattspielen",
            "Werden Noten oder Tabulaturen während der Übung eingeblendet?",
            "ja_nein"
        ),
        Kernkompetenz(
            "Rhythmus",
            "Werden rhythmische Besonderheiten erklärt?",
            "ja_nein"
        )
    ]

    ergebnisse = {}

    for kompetenz in kernkompetenzen:
        antwort = input(
            f"{kompetenz.name}: {kompetenz.beschreibung} (ja/nein): "
        )
        ergebnisse[kompetenz.name] = antwort

    print("\n--- Analyseergebnisse ---")

    for name, antwort in ergebnisse.items():
        print(f"{name}: {antwort}")

def videos_anzeigen():
    videos = videos_aus_datenbank_lesen()

    if not videos:
        print("\nEs sind noch keine Videos gespeichert.")
        return

    print("\n--- Gespeicherte Videos ---")

    for video in videos:
        video_id, titel, kanal, youtube_id, status, hinzugefuegt_am = video

        print(f"\nDatenbank-ID: {video_id}")
        print(f"Titel: {titel or 'Unbekannt'}")
        print(f"Kanal: {kanal or 'Unbekannt'}")
        print(f"YouTube-ID: {youtube_id}")
        print(f"Status: {status}")
        print(f"Hinzugefügt am: {hinzugefuegt_am or 'Unbekannt'}")

def hauptmenue():
    while True:
        print("\n" + "=" * 45)
        print("YOUTUBE-ANALYSE")
        print("=" * 45)
        print("1 – Kernkompetenzen abfragen")
        print("2 – YouTube-Playlist importieren")
        print("3 – Einzelnes Video importieren")
        print("4 – Videos anzeigen")
        print("5 – Videos erneut prüfen")
        print("Q – Beenden")

        befehl = input("\nWas möchtest du tun? ").strip().casefold()

        if befehl == "1":
            kernkompetenzen_abfragen()

        elif befehl == "2":
            url = input("YouTube-Playlist-URL: ").strip()

            if url:
                playlist_import_starten(url)
            else:
                print("Keine URL eingegeben.")

        elif befehl == "3":
            url = input("YouTube-Video-URL: ").strip()

            if url:
                einzelnes_video_importieren(url)
            else:
                print("Keine URL eingegeben.")

        elif befehl == "4":
            videos_anzeigen()

        elif befehl == "5":
            warteschlange_erneut_pruefen()

        elif befehl == "q":
            print("Programm beendet.")
            break

        else:
            print(
                "Unbekannte Eingabe. Bitte wähle eine der "
                "angezeigten Möglichkeiten."
            )


if __name__ == "__main__":
    hauptmenue()
