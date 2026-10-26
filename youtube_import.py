import yt_dlp
from database import video_hinzufuegen


def playlist_auslesen(url):
    optionen = {
        "extract_flat": False,
        "skip_download": True,
        "quiet": True,
        "no_warnings": True,
    }

    with yt_dlp.YoutubeDL(optionen) as ydl:
        playlist = ydl.extract_info(url, download=False)

    if playlist is None:
        raise ValueError("Die Playlist konnte nicht ausgelesen werden.")

    eintraege = playlist.get("entries")


    if eintraege is None:
        raise ValueError(
            "Der Link enthält keine auslesbare Playlist."
        )

    videos = []

    for eintrag in eintraege:
        if eintrag is None:
            continue

        video_id = eintrag.get("id")
        titel = eintrag.get("title")

        if not video_id:
            continue

        videos.append({
            "youtube_id": video_id,
            "titel": titel,
            "url": f"https://www.youtube.com/watch?v={video_id}",
        })

    return videos


def videos_zur_pruefung_anzeigen(videos):
    print("\nGefundene Videos zur Prüfung:")
    print("-" * 50)

    for nummer, video in enumerate(videos, start=1):
        print(f"{nummer}. {video['titel']}")
        print(f"   YouTube-ID: {video['youtube_id']}")
        print(f"   Link: {video['url']}")



def videos_zur_auswahl_anbieten(videos):
    print("\n" + "=" * 60)
    print("VIDEO-IMPORT: AUSWAHL")
    print("=" * 60)

    print(f"\nInsgesamt gefunden: {len(videos)} Videos")


    videos_zur_pruefung_anzeigen(videos)

    print("\n" + "-" * 50)
    print("DEINE AUSWAHLMÖGLICHKEITEN")
    print("-" * 50)
    print("alle          -> Alle Videos auswählen")
    print("ohne 31       -> Alle außer Video 31 auswählen")
    print("ohne 5, 31    -> Alle außer Video 5 und 31")
    print("1-8           -> Videos 1 bis 8 auswählen")
    print("1-8, 12-20    -> Zwei Nummernbereiche auswählen")
    print("1, 4, 7       -> Nur diese Videos auswählen")
    print("Enter         -> Nichts auswählen")
    print("\nEs wird noch nichts gespeichert oder analysiert.")

    eingabe = input("\nDeine Auswahl: ").strip().lower()

    if not eingabe:
        print("Keine Videos ausgewählt.")
        return []

    alle_nummern = set(range(1, len(videos) + 1))
    ausgewaehlte_nummern = set()

    if eingabe == "alle":
        ausgewaehlte_nummern = alle_nummern.copy()

    elif eingabe.startswith("ohne "):
        auszuschliessen = eingabe[5:].strip()

        try:
            teile = auszuschliessen.split(",")
            auszuschliessende_nummern = set()

            for teil in teile:
                teil = teil.strip()

                if "-" in teil:
                    start, ende = map(int, teil.split("-", 1))

                    if start > ende:
                        raise ValueError

                    auszuschliessende_nummern.update(
                        range(start, ende + 1)
                    )
                else:
                    auszuschliessende_nummern.add(int(teil))

            if not auszuschliessende_nummern.issubset(alle_nummern):
                raise ValueError

            ausgewaehlte_nummern = (
                alle_nummern - auszuschliessende_nummern
            )

        except ValueError:
            print("Ungültige Eingabe. Bitte Nummern oder Bereiche verwenden.")
            return []

    else:
        try:
            teile = eingabe.split(",")

            for teil in teile:
                teil = teil.strip()

                if "-" in teil:
                    start, ende = map(int, teil.split("-", 1))

                    if start > ende:
                        raise ValueError

                    ausgewaehlte_nummern.update(
                        range(start, ende + 1)
                    )
                else:
                    ausgewaehlte_nummern.add(int(teil))

            if not ausgewaehlte_nummern.issubset(alle_nummern):
                raise ValueError

        except ValueError:
            print("Ungültige Eingabe oder nicht vorhandene Videonummer.")
            print("Bitte halte dich an die Beispiele oben.")
            return []

    ausgewaehlte_videos = [
        videos[nummer - 1]
        for nummer in sorted(ausgewaehlte_nummern)
    ]

    print(f"\nAusgewählt: {len(ausgewaehlte_videos)} von {len(videos)} Videos.")

    if ausgewaehlte_videos:
        print("\nDiese Videos wurden ausgewählt:")
        for nummer in sorted(ausgewaehlte_nummern):
            print(f"  {nummer}. {videos[nummer - 1]['titel']}")

    return ausgewaehlte_videos



def ausgewaehlte_videos_speichern(videos):
    if not videos:
        print("Keine Videos zum Speichern ausgewählt.")
        return

    print("\n" + "=" * 50)
    print("BESTÄTIGUNG VOR DEM SPEICHERN")
    print("=" * 50)
    print(f"Du hast {len(videos)} Videos ausgewählt.")
    print("Es werden nur die ausgewählten Videos gespeichert.")
    print("Es findet noch keine Analyse statt.")

    bestaetigung = input(
        "\nMöchtest du diese Videos wirklich speichern? (ja/nein): "
    ).strip().lower()

    if bestaetigung != "ja":
        print("Speichern abgebrochen. Die Datenbank wurde nicht verändert.")
        return

    for video in videos:
        video_hinzufuegen(
            video["url"],
            video.get("titel")
        )

    print("\nSpeichervorgang abgeschlossen.")


def playlist_import_starten(url):
    try:
        videos = playlist_auslesen(url)
    except Exception as fehler:
        print("Die Playlist konnte nicht ausgelesen werden.")
        print("Grund:", fehler)
        return

    if not videos:
        print("Es wurden keine Videos gefunden.")
        return

    ausgewaehlte_videos = videos_zur_auswahl_anbieten(videos)

    if not ausgewaehlte_videos:
        print("Der Import wurde ohne Auswahl beendet.")
        return

    ausgewaehlte_videos_speichern(ausgewaehlte_videos)


def video_metadaten_pruefen(video):
    optionen = {
        "skip_download": True,
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }

    try:
        with yt_dlp.YoutubeDL(optionen) as ydl:
            info = ydl.extract_info(video["url"], download=False)

        if info is None:
            return {
                "verfuegbar": False,
                "grund": "Keine Videoinformationen erhalten.",
            }

        return {
            "verfuegbar": True,
            "youtube_id": info.get("id"),
            "titel": info.get("title"),
            "kanal": info.get("channel") or info.get("uploader"),
            "grund": None,
        }

    except Exception as fehler:
        return {
            "verfuegbar": False,
            "grund": str(fehler),
        }
