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

def nummern_aus_eingabe_lesen(eingabe, erlaubte_nummern):
    nummern = set()

    for teil in eingabe.split(","):
        teil = teil.strip()

        if not teil:
            raise ValueError("Leerer Abschnitt in der Eingabe.")

        if "-" in teil:
            start, ende = map(int, teil.split("-", 1))

            if start > ende:
                raise ValueError("Der Nummernbereich ist ungültig.")

            nummern.update(range(start, ende + 1))
        else:
            nummern.add(int(teil))

    if not nummern.issubset(erlaubte_nummern):
        raise ValueError("Mindestens eine Nummer existiert nicht.")

    return nummern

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

    try:
        if eingabe == "alle":
            ausgewaehlte_nummern = alle_nummern.copy()

        elif eingabe.startswith("ohne "):
            auszuschliessende_nummern = nummern_aus_eingabe_lesen(
                eingabe[5:].strip(),
                alle_nummern,
            )
            ausgewaehlte_nummern = (
                alle_nummern - auszuschliessende_nummern
            )

        else:
            ausgewaehlte_nummern = nummern_aus_eingabe_lesen(
                eingabe,
                alle_nummern,
            )

    except ValueError as fehler:
        print(f"Ungültige Auswahl: {fehler}")
        print("Bitte halte dich an die Beispiele oben.")
        return []

    ausgewaehlte_videos = [
        videos[nummer - 1]
        for nummer in sorted(ausgewaehlte_nummern)
    ]

    print(
        f"\nAusgewählt: {len(ausgewaehlte_videos)} "
        f"von {len(videos)} Videos."
    )

    return ausgewaehlte_videos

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


def ausgewaehlte_videos_metadaten_pruefen(videos):
    print("\n" + "=" * 60)
    print("METADATEN- UND VERFÜGBARKEITSPRÜFUNG")
    print("=" * 60)
    print("Die Videos werden einzeln geprüft. Es wird nichts heruntergeladen.")

    gepruefte_videos = []

    for nummer, video in enumerate(videos, start=1):
        print(
            f"\nPrüfe Video {nummer} von {len(videos)}: "
            f"{video.get('titel') or video['youtube_id']}"
        )

        metadaten = video_metadaten_pruefen(video)
        geprueftes_video = {**video, **metadaten}
        gepruefte_videos.append(geprueftes_video)

        if metadaten.get("verfuegbar"):
            print("Status: abrufbar")
            print(f"Titel: {metadaten.get('titel') or 'Unbekannt'}")
            print(f"Kanal: {metadaten.get('kanal') or 'Unbekannt'}")
        else:
            print("Status: derzeit nicht abrufbar")
            print(f"Grund: {metadaten.get('grund') or 'Unbekannt'}")
            print("Das Video bleibt in der Auswahl erhalten.")

    anzahl_abrufbar = sum(
        video.get("verfuegbar") is True
        for video in gepruefte_videos
    )
    anzahl_nicht_abrufbar = len(gepruefte_videos) - anzahl_abrufbar

    print("\nZusammenfassung:")
    print(f"Abrufbar: {anzahl_abrufbar}")
    print(f"Nicht abrufbar: {anzahl_nicht_abrufbar}")

    return gepruefte_videos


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

    nicht_abrufbar = [
            video for video in videos
            if video.get("verfuegbar") is False
        ]
    
    if nicht_abrufbar:
            print(
                f"Achtung: {len(nicht_abrufbar)} Video(s) "
                "waren bei der Prüfung nicht abrufbar."
            )
            print("Diese Videos werden nicht automatisch ausgeschlossen.")
    
    bestaetigung = input(
        "\nMöchtest du diese Videos wirklich speichern? (ja/nein): "
    ).strip().lower()

    if bestaetigung != "ja":
        print("Speichern abgebrochen. Die Datenbank wurde nicht verändert.")
        return

    for video in videos:
            titel = video.get("titel")
    
            if video.get("verfuegbar") and video.get("titel"):
                titel = video["titel"]
    
            video_hinzufuegen(video["url"], titel)
    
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

    gepruefte_videos = ausgewaehlte_videos_metadaten_pruefen(
        ausgewaehlte_videos
    )

    ausgewaehlte_videos_speichern(gepruefte_videos)



