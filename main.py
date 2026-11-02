from kernkompetenz import Kernkompetenz

from database import (
    datenbank_initialisieren,
    videos_aus_datenbank_lesen,
    einzelnes_video_aus_datenbank_lesen,
    instrumente_eines_videos_lesen,
    instrument_zu_video_hinzufuegen,
    instrument_aus_video_entfernen,
    musikrichtungen_eines_videos_lesen,
    musikrichtung_zu_video_hinzufuegen,
    musikrichtung_aus_video_entfernen,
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

        instrumente = instrumente_eines_videos_lesen(video_id)
        musikrichtungen = musikrichtungen_eines_videos_lesen(video_id)

        print(f"\nDatenbank-ID: {video_id}")
        print(f"Titel: {titel or 'Unbekannt'}")
        print(f"Kanal: {kanal or 'Unbekannt'}")
        print(f"YouTube-ID: {youtube_id}")
        print(
            f"Unterrichtsinstrumente: "
            f"{', '.join(instrumente) if instrumente else 'Noch nicht zugeordnet'}"
        )
        print(
            f"Musikrichtungen: "
            f"{', '.join(musikrichtungen) if musikrichtungen else 'Noch nicht zugeordnet'}"
        )
        print(f"Status: {status}")
        print(f"Hinzugefügt am: {hinzugefuegt_am or 'Unbekannt'}")

def einzelnes_video_anzeigen():
    videos = videos_aus_datenbank_lesen()

    if not videos:
        print("\nEs sind noch keine Videos gespeichert.")
        return

    print("\n--- Gespeicherte Videos ---")

    for video in videos:
        video_id, titel, kanal, youtube_id, status, hinzugefuegt_am = video

        instrumente = instrumente_eines_videos_lesen(video_id)
        musikrichtungen = musikrichtungen_eines_videos_lesen(video_id)

        print(f"\n[{video_id}] {titel or 'Unbekannter Titel'}")
        print(f"     Kanal: {kanal or 'Unbekannt'}")
        print(
            f"     Unterrichtsinstrumente: "
            f"{', '.join(instrumente) if instrumente else 'Noch nicht zugeordnet'}"
        )
        print(
            f"     Musikrichtungen: "
            f"{', '.join(musikrichtungen) if musikrichtungen else 'Noch nicht zugeordnet'}"
        )
        print(f"     Status: {status}")

    eingabe = input(
        "\nWelche Datenbank-ID möchtest du anzeigen? "
    ).strip()

    if not eingabe.isdigit():
        print("Bitte gib eine gültige Datenbank-ID ein.")
        return

    video_id = int(eingabe)

    video, beobachtungen = einzelnes_video_aus_datenbank_lesen(
        video_id
    )

    if video is None:
        print(f"Es wurde kein Video mit der ID {video_id} gefunden.")
        return

    (
        video_id,
        uuid,
        url,
        youtube_id,
        titel,
        kanal,
        instrument,
        status,
        hinzugefuegt_am,
        zuletzt_analysiert_am,
    ) = video

    instrumente = instrumente_eines_videos_lesen(video_id)
    musikrichtungen = musikrichtungen_eines_videos_lesen(video_id)

    print("\n" + "=" * 50)
    print("DETAILS ZUM VIDEO")
    print("=" * 50)

    print(f"Datenbank-ID: {video_id}")
    print(f"UUID: {uuid}")
    print(f"Titel: {titel or 'Unbekannt'}")
    print(f"Kanal: {kanal or 'Unbekannt'}")
    print(
        f"Unterrichtsinstrumente: "
        f"{', '.join(instrumente) if instrumente else 'Noch nicht zugeordnet'}"
    )
    print(
        f"Musikrichtungen: "
        f"{', '.join(musikrichtungen) if musikrichtungen else 'Noch nicht zugeordnet'}"
    )
    print(f"YouTube-ID: {youtube_id}")
    print(f"URL: {url}")
    print(f"Status: {status}")
    print(f"Hinzugefügt am: {hinzugefuegt_am or 'Unbekannt'}")
    print(
        "Zuletzt analysiert am: "
        f"{zuletzt_analysiert_am or 'Noch nicht analysiert'}"
    )

    print(f"\nAnzahl der Beobachtungen: {len(beobachtungen)}")

    for beobachtung in beobachtungen:
        print("\nBeobachtung:", beobachtung[0])
        print("Kompetenz:", beobachtung[1])
        print("Ergebnis:", beobachtung[2])
        print("Beleg:", beobachtung[3])
        print("Zeitbereich:", beobachtung[4], "-", beobachtung[5])
        print("Prüfstatus:", beobachtung[8])

def video_kategorien_verwalten():
    instrumente = [
        "Geige",
        "Banjo",
        "Klavier / Keyboard",
        "Gitarre",
        "Ukulele",
    ]

    musikrichtungen = [
        "Bluegrass",
        "Country",
        "Folk / Traditional",
        "Klassik",
        "Jazz",
        "Blues",
        "Pop / Rock",
        "Sonstige",
    ]

    videos = videos_aus_datenbank_lesen()

    if not videos:
        print("\nEs sind noch keine Videos gespeichert.")
        return

    print("\n--- Gespeicherte Videos ---")

    for video in videos:
        video_id, titel, kanal, youtube_id, status, hinzugefuegt_am = video

        print(f"\n[{video_id}] {titel or 'Unbekannter Titel'}")
        print(f"     Kanal: {kanal or 'Unbekannt'}")

    eingabe = input("\nDatenbank-ID des Videos: ").strip()

    if not eingabe.isdigit():
        print("Bitte gib eine gültige Datenbank-ID ein.")
        return

    video_id = int(eingabe)

    video, _ = einzelnes_video_aus_datenbank_lesen(video_id)

    if video is None:
        print(f"Kein Video mit der ID {video_id} gefunden.")
        return

    print(f"\nAusgewähltes Video: {video[4] or 'Unbekannter Titel'}")

    while True:
        print("\n--- Video-Kategorien verwalten ---")
        print("1 – Unterrichtsinstrumente")
        print("2 – Musikrichtungen")
        print("0 – Zurück zum Hauptmenü")

        kategorie = input("\nAuswahl: ").strip()

        if kategorie == "0":
            print("Zurück zum Hauptmenü.")
            return

        if kategorie == "1":
            kategorien = instrumente
            lesen = instrumente_eines_videos_lesen
            hinzufuegen = instrument_zu_video_hinzufuegen
            entfernen = instrument_aus_video_entfernen
            bezeichnung = "Unterrichtsinstrumente"

        elif kategorie == "2":
            kategorien = musikrichtungen
            lesen = musikrichtungen_eines_videos_lesen
            hinzufuegen = musikrichtung_zu_video_hinzufuegen
            entfernen = musikrichtung_aus_video_entfernen
            bezeichnung = "Musikrichtungen"

        else:
            print("Bitte wähle eine gültige Nummer.")
            continue

        while True:
            zugeordnete_kategorien = lesen(video_id)

            print(f"\n--- Zugeordnete {bezeichnung} ---")

            if zugeordnete_kategorien:
                for eintrag in zugeordnete_kategorien:
                    print(f"- {eintrag}")
            else:
                print("Noch keine Zuordnungen vorhanden.")

            print(f"\n--- {bezeichnung} verwalten ---")

            for nummer, eintrag in enumerate(kategorien, start=1):
                status = (
                    "zugeordnet"
                    if eintrag in zugeordnete_kategorien
                    else "nicht zugeordnet"
                )

                print(f"{nummer} – {eintrag} ({status})")

            print("0 – Zurück zur Kategorieauswahl")

            auswahl = input("\nAuswahl: ").strip()

            if auswahl == "0":
                break

            if not auswahl.isdigit() or not 1 <= int(auswahl) <= len(kategorien):
                print("Bitte wähle eine gültige Nummer.")
                continue

            eintrag = kategorien[int(auswahl) - 1]

            if eintrag in zugeordnete_kategorien:
                bestaetigung = input(
                    f"Zuordnung '{eintrag}' entfernen? (ja/nein): "
                ).strip().casefold()

                if bestaetigung == "ja":
                    erfolg = entfernen(video_id, eintrag)

                    if erfolg:
                        print(f"'{eintrag}' wurde entfernt.")
                    else:
                        print("Die Zuordnung konnte nicht entfernt werden.")
                else:
                    print("Keine Änderung vorgenommen.")

            else:
                bestaetigung = input(
                    f"'{eintrag}' diesem Video zuordnen? (ja/nein): "
                ).strip().casefold()

                if bestaetigung == "ja":
                    erfolg = hinzufuegen(video_id, eintrag)

                    if erfolg:
                        print(f"'{eintrag}' wurde hinzugefügt.")
                    else:
                        print("Die Zuordnung besteht bereits.")
                else:
                    print("Keine Änderung vorgenommen.")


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
        print("6 – Einzelnes Video anzeigen")
        print("7 – Video-Kategorien verwalten")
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
        elif befehl == "6":
            einzelnes_video_anzeigen()
        elif befehl == "7":
            video_kategorien_verwalten()
        elif befehl == "q":
            print("Programm beendet.")
            break

        else:
            print(
                "Unbekannte Eingabe. Bitte wähle eine der "
                "angezeigten Möglichkeiten."
            )


if __name__ == "__main__":
    datenbank_initialisieren()
    hauptmenue()
