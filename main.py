from kernkompetenz import Kernkompetenz

from database import (
    datenbank_initialisieren,
    transkripte_als_json_exportieren,
    videos_aus_datenbank_lesen,
    einzelnes_video_aus_datenbank_lesen,
    instrumente_eines_videos_lesen,
    instrument_zu_video_hinzufuegen,
    instrument_aus_video_entfernen,
    musikrichtungen_eines_videos_lesen,
    musikrichtung_zu_video_hinzufuegen,
    musikrichtung_aus_video_entfernen,
    beobachtung_hinzufuegen,
    analysezeitpunkt_speichern,
    video_bereits_erfolgreich_analysiert,
    ki_ergebnisse_importieren,
    import_ergebnis_kontrolle,
)

from youtube_import import (
    warteschlange_erneut_pruefen,
    playlist_import_starten,
    einzelnes_video_importieren,
    einzulesen_datei_abarbeiten,
)
import diagramme

def kernkompetenzen_abfragen():
    kompetenzen = {
        "Blattspielen": [
            "Werden Noten oder Tabulaturen eingeblendet?",
            "Wird das Verstehen und die Umsetzung der Noten oder Tabulaturen erklärt?",
            "Gibt es im Zusatzmaterial Noten, auf die verwiesen wird?",
        ],
        "Nach Gehör arbeiten": [
            "Wird vorgespielt und anschließend zum Nachspielen aufgefordert?",
            "Wird der Schüler aufgefordert, ein Intervall zu hören?",
        ],
        "Rhythmus": [
            "Wird erklärt, dass man auf den Rhythmus achten muss?",
            "Wird eine rhythmische Grundübung durchgeführt?",
        ],
        "Üben / Übestrategien": [
            "Wird erklärt, wie man eine bestimmte Passage üben soll?",
            "Werden Hausaufgaben gegeben?",
            "Wird erklärt, wie man das Üben zu Hause aufbauen kann?",
        ],
        "Technische Anforderungen des Instruments": [
            "Wird die Körperhaltung erklärt oder korrigiert?",
            "Wird die Haltung der Hände erklärt oder korrigiert?",
            "Werden Fingersätze oder die Positionierung der Finger erklärt?",
            "Wird eine instrumentenspezifische Spieltechnik erklärt oder vorgeführt?",
        ],
        "Künstlerisches Ausdrucksvermögen": [
            "Werden Dynamik, Lautstärke oder Betonung erklärt?",
            "Wird die musikalische Interpretation eines Stückes erläutert?",
            "Werden unterschiedliche Ausdrucksmöglichkeiten vorgespielt oder verglichen?",
            "Wird zum Experimentieren mit Ausdruck und Gestaltung aufgefordert?",
            "Werden Phrasierung, Artikulation oder musikalischer Charakter thematisiert?",
        ],
    }

    videos = videos_aus_datenbank_lesen()

    if not videos:
        print("\nEs sind noch keine Videos gespeichert.")
        return

    print("\n--- Video für die Analyse auswählen ---")

    for video in videos:
        video_id, titel, kanal, youtube_id, status, hinzugefuegt_am = video
        print(
            f"[{video_id}] {titel or 'Unbekannter Titel'} "
            f"– {kanal or 'Unbekannter Kanal'}"
        )

    eingabe = input(
        "\nDatenbank-ID des Videos (0 = Abbrechen): "
    ).strip()

    if eingabe == "0":
        return

    if not eingabe.isdigit():
        print("Bitte gib eine gültige Datenbank-ID ein.")
        return

    video_id = int(eingabe)
    video, _ = einzelnes_video_aus_datenbank_lesen(video_id)

    if video is None:
        print(f"Kein Video mit der ID {video_id} gefunden.")
        return

    print(f"\nAnalyse für: {video[4] or 'Unbekannter Titel'}")

    for kompetenz, detailmerkmale in kompetenzen.items():
        print(f"\n{'=' * 50}")
        print(kompetenz)
        print("=" * 50)

        for detailmerkmal in detailmerkmale:
            print(f"\n{detailmerkmal}")

            while True:
                ergebnis = input(
                    "Ergebnis (Ja/Nein/Nicht beurteilbar): "
                ).strip().casefold()

                if ergebnis == "ja":
                    ergebnis = "Ja"
                    break
                elif ergebnis == "nein":
                    ergebnis = "Nein"
                    break
                elif ergebnis == "nicht beurteilbar":
                    ergebnis = "Nicht beurteilbar"
                    break
                else:
                    print(
                        "Bitte gib Ja, Nein oder Nicht beurteilbar ein."
                    )

            startzeit = input(
                "Startzeit im Video (optional, z. B. 01:23): "
            ).strip() or None

            endzeit = input(
                "Endzeit im Video (optional, z. B. 02:10): "
            ).strip() or None

            beobachtung_hinzufuegen(
                video_id=video_id,
                kompetenz=kompetenz,
                detailmerkmal=detailmerkmal,
                ergebnis=ergebnis,
                beleg=None,
                startzeit=startzeit,
                endzeit=endzeit,
            )

            print(f"Gespeichert: {ergebnis}")

    analysezeitpunkt_speichern(video_id)

    print("\nDie Analyse wurde vollständig gespeichert.")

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

    aktuelle_kompetenz = None
    kompetenz_ergebnisse = {}

    for beobachtung in beobachtungen:
        (
            beobachtung_id,
            kompetenz,
            detailmerkmal,
            ergebnis,
            beleg,
            startzeit,
            endzeit,
            bezug,
            sicherheit,
            pruefstatus,
            pruefgrund,
        ) = beobachtung

        if kompetenz not in kompetenz_ergebnisse:
            kompetenz_ergebnisse[kompetenz] = []

        kompetenz_ergebnisse[kompetenz].append(ergebnis)

        if kompetenz != aktuelle_kompetenz:
            print(f"\n--- {kompetenz} ---")
            aktuelle_kompetenz = kompetenz

        print(f"\n{detailmerkmal}")
        print(f"Ergebnis: {ergebnis}")

        if startzeit or endzeit:
            print(
                f"Zeitbereich: {startzeit or 'Unbekannt'} "
                f"- {endzeit or 'Unbekannt'}"
            )

    print("\n" + "=" * 50)
    print("ZUSAMMENFASSUNG DER KERNKOMPETENZEN")
    print("=" * 50)

    for kompetenz, ergebnisse in kompetenz_ergebnisse.items():

        if "Ja" in ergebnisse:
            gesamt_ergebnis = "Ja"

        elif "Nicht beurteilbar" in ergebnisse:
            gesamt_ergebnis = "Nicht beurteilbar"

        else:
            gesamt_ergebnis = "Nein"

        print(f"{kompetenz}: {gesamt_ergebnis}")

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


def videos_fuer_ki_exportieren():
    """Zeigt Videos und Analyse-Status und exportiert die Auswahl."""

    videos = videos_aus_datenbank_lesen()

    if not videos:
        print("\nEs sind noch keine Videos gespeichert.")
        return

    print("\n--- Videos für den KI-Export ---")

    for video in videos:
        video_id, titel, kanal, youtube_id, status, hinzugefuegt_am = video

        analyse_status = (
            "Bereits analysiert"
            if video_bereits_erfolgreich_analysiert(video_id)
            else "Noch nicht analysiert"
        )

        print(
            f"\n[{video_id}] {titel or 'Unbekannter Titel'}"
            f"\n    {analyse_status}"
        )

    print("\nDu kannst einzelne IDs oder einen ID-Bereich eingeben.")
    print("Einzelne IDs: 10, 15, 20")
    print("ID-Bereich: 10-44")
    print("0 – Abbrechen")

    eingabe = input("\nWelche Videos möchtest du exportieren? ").strip()

    if eingabe == "0":
        print("Export abgebrochen.")
        return

    try:
        if "-" in eingabe and "," not in eingabe:
            start_id, end_id = map(int, eingabe.split("-", 1))

            if start_id > end_id:
                print("Die erste ID muss kleiner oder gleich der zweiten sein.")
                return

            video_ids = list(range(start_id, end_id + 1))

        else:
            video_ids = [
                int(eintrag.strip())
                for eintrag in eingabe.split(",")
            ]

    except ValueError:
        print("Bitte gib gültige IDs oder einen gültigen Bereich ein.")
        return

    vorhandene_ids = {video[0] for video in videos}

    if not video_ids or any(video_id not in vorhandene_ids for video_id in video_ids):
        print("Mindestens eine Datenbank-ID ist ungültig.")
        return

    video_ids = list(dict.fromkeys(video_ids))

    transkripte_als_json_exportieren(video_ids)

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
        print("8 – Eingabedatei abarbeiten")
        print("9 – Analyse starten")
        print("10 – Diagramme erneut ausgeben")
        print("11 – Videos für KI-Analyse exportieren")
        print("12 – KI-Ergebnisse importieren")
        print("13 – KI-Ergebnisse kontrollieren")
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
        elif befehl == "8":
            einzulesen_datei_abarbeiten()
        elif befehl == "9":
            print("\nDie automatische Videoanalyse ist noch nicht fertig programmiert.")
            print("Diese Funktion wird zu einem späteren Zeitpunkt ergänzt.")    
        elif befehl == "10":
            diagramme.diagramm_kernkompetenzen_erstellen()
            diagramme.diagramm_detailmerkmale_erstellen()
            diagramme.diagramm_instrumente_erstellen()
            diagramme.diagramm_musikrichtungen_erstellen()
            diagramme.diagramm_bewertungsqualitaet_erstellen()
            print("\nAlle fünf Diagramme wurden neu erstellt.")  
        elif befehl == "11":
            videos_fuer_ki_exportieren() 
        elif befehl == "12":
            ki_ergebnisse_importieren()   
        elif befehl == "13":
            import_ergebnis_kontrolle()          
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
