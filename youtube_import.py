import yt_dlp
import csv
import os
from datetime import datetime, timezone
from database import (
    video_hinzufuegen,
    youtube_id_aus_link_lesen,
)
from video_analyse import transkript_abrufen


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


def youtube_fehlerstatus_bestimmen(fehlertext):
    text = fehlertext.lower()

    if (
        "sign in to confirm" in text
        or "confirm you're not a bot" in text
        or "confirm you’re not a bot" in text
    ):
        return "bot_pruefung"

    if (
        "429" in text
        or "too many requests" in text
        or "rate-limit" in text
        or "rate limit" in text
    ):
        return "rate_limit"

    if (
        "private video" in text
        or "video is private" in text
        or "members-only" in text
        or "join this channel" in text
    ):
        return "zugriff_beschraenkt"

    if (
        "video unavailable" in text
        or "this video is unavailable" in text
        or "has been removed" in text
        or "account associated with this video has been terminated" in text
    ):
        return "nicht_verfuegbar"

    return "unbekannter_fehler"


def video_metadaten_pruefen(video):
    url = video["url"]
    youtube_id = video.get("youtube_id") or youtube_id_aus_link_lesen(url)

    optionen = {
        "skip_download": True,
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }

    try:
        with yt_dlp.YoutubeDL(optionen) as ydl:
            info = ydl.extract_info(url, download=False)

        if info is None:
            return {
                "verfuegbar": False,
                "youtube_id": youtube_id,
                "status": "unbekannter_fehler",
                "grund": "Keine Videoinformationen erhalten.",
            }

        return {
            "verfuegbar": True,
            "youtube_id": info.get("id") or youtube_id,
            "titel": info.get("title"),
            "kanal": info.get("channel") or info.get("uploader"),
            "grund": None,
        }

    except Exception as fehler:
        fehlertext = str(fehler)

        return {
            "verfuegbar": False,
            "youtube_id": youtube_id,
            "status": youtube_fehlerstatus_bestimmen(fehlertext),
            "grund": fehlertext,
        }




def ausgewaehlte_videos_metadaten_pruefen(videos):
    print("\n" + "=" * 60)
    print("METADATEN- UND VERFÜGBARKEITSPRÜFUNG")
    print("=" * 60)
    print("Es wird nichts heruntergeladen.")

    gepruefte_videos = []
    abrufe_stoppen = False

    for nummer, video in enumerate(videos, start=1):
        titel = video.get("titel") or video["youtube_id"]

        if abrufe_stoppen:
            geprueftes_video = {
                **video,
                "verfuegbar": None,
                "status": "nicht_geprueft",
                "grund": (
                    "Nicht geprüft, da weitere Einzelabrufe "
                    "wegen einer YouTube-Schutzmeldung gestoppt wurden."
                ),
            }
            gepruefte_videos.append(geprueftes_video)
            print(f"\nVideo {nummer}: {titel}")
            print("Status: nicht geprüft – keine weitere Anfrage")
            continue

        print(f"\nPrüfe Video {nummer} von {len(videos)}: {titel}")

        metadaten = video_metadaten_pruefen(video)
        geprueftes_video = {**video, **metadaten}
        gepruefte_videos.append(geprueftes_video)

        status = metadaten.get("status")

        if metadaten.get("verfuegbar") is True:
            print("Status: abrufbar")
            print(f"Titel: {metadaten.get('titel') or 'Unbekannt'}")
            print(f"Kanal: {metadaten.get('kanal') or 'Unbekannt'}")
        else:
            print(f"Status: {status or 'unbekannter_fehler'}")
            print(f"Grund: {metadaten.get('grund') or 'Unbekannt'}")

        if status in ("bot_pruefung", "rate_limit"):
            abrufe_stoppen = True
            print(
                "Schutzmeldung erkannt. "
                "Weitere Einzelabrufe werden gestoppt."
            )

    anzahl_abrufbar = sum(
        video.get("verfuegbar") is True
        for video in gepruefte_videos
    )
    anzahl_nicht_geprueft = sum(
        video.get("status") == "nicht_geprueft"
        for video in gepruefte_videos
    )
    anzahl_nicht_abrufbar = sum(
        video.get("verfuegbar") is False
        for video in gepruefte_videos
    )

    print("\nZusammenfassung:")
    print(f"Abrufbar: {anzahl_abrufbar}")
    print(f"Nicht abrufbar: {anzahl_nicht_abrufbar}")
    print(f"Nicht geprüft: {anzahl_nicht_geprueft}")

    return gepruefte_videos


def warteschlange_aktualisieren(
    videos,
    dateipfad="youtube_warteschlange.csv",
):
    spalten = [
        "youtube_id",
        "url",
        "titel",
        "fehlerstatus",
        "fehlergrund",
        "letzter_pruefversuch",
        "erneut_pruefen",
    ]

    vorhandene_eintraege = {}

    if os.path.exists(dateipfad):
        with open(dateipfad, "r", newline="", encoding="utf-8-sig") as datei:
            leser = csv.DictReader(datei)

            for eintrag in leser:
                youtube_id = eintrag.get("youtube_id")
                if youtube_id:
                    vorhandene_eintraege[youtube_id] = eintrag

    zeitpunkt = datetime.now(timezone.utc).isoformat()

    for video in videos:
        youtube_id = video.get("youtube_id")
        if not youtube_id:
            continue

        if video.get("verfuegbar") is True:
            # Erfolgreich geprüft: aus der Warteschlange entfernen.
            vorhandene_eintraege.pop(youtube_id, None)
            continue

        status = video.get("status") or "unbekannter_fehler"

        # Ein noch nicht geprüfter Eintrag ist kein bestätigter Fehler.
        grund = video.get("grund") or (
            "Verfügbarkeit konnte noch nicht geprüft werden."
        )

        vorhandene_eintraege[youtube_id] = {
            "youtube_id": youtube_id,
            "url": video.get("url", ""),
            "titel": video.get("titel") or "",
            "fehlerstatus": status,
            "fehlergrund": grund,
            "letzter_pruefversuch": zeitpunkt,
            "erneut_pruefen": "ja",
        }

    with open(dateipfad, "w", newline="", encoding="utf-8") as datei:
        schreiber = csv.DictWriter(datei, fieldnames=spalten)
        schreiber.writeheader()

        for eintrag in vorhandene_eintraege.values():
            schreiber.writerow({
                spalte: eintrag.get(spalte, "")
                for spalte in spalten
            })

    print(
        f"Warteschlange aktualisiert: "
        f"{len(vorhandene_eintraege)} Eintrag/Einträge."
    )


def warteschlange_erneut_pruefen(
    dateipfad="youtube_warteschlange.csv",
):
    if not os.path.exists(dateipfad):
        print("Es gibt noch keine Warteschlange.")
        return []

    with open(
        dateipfad, "r", newline="", encoding="utf-8-sig"
    ) as datei:
        leser = csv.DictReader(datei)
        videos = list(leser)

    if not videos:
        print("Die Warteschlange ist leer.")
        return []

    print("\n" + "=" * 60)
    print("WIEDERHOLUNGSPRÜFUNG")
    print("=" * 60)
    print(f"In der Warteschlange: {len(videos)} Video(s)")

    for nummer, video in enumerate(videos, start=1):
        print(f"\n{nummer}. {video.get('titel') or video['youtube_id']}")
        print(f"   Status: {video.get('fehlerstatus') or 'unbekannt'}")
        print(f"   Grund: {video.get('fehlergrund') or 'Kein Grund angegeben'}")

    bestaetigung = input(
        "\nMöchtest du diese Videos erneut prüfen? (ja/nein): "
    ).strip().lower()

    if bestaetigung != "ja":
        print("Prüfung abgebrochen. Die Warteschlange bleibt unverändert.")
        return []

    gepruefte_videos = []

    for nummer, video in enumerate(videos, start=1):
        titel = video.get("titel") or video["youtube_id"]

        print(f"\nPrüfe Video {nummer} von {len(videos)}: {titel}")

        metadaten = video_metadaten_pruefen(video)
        ergebnis = {**video, **metadaten}

        if ergebnis.get("verfuegbar") is True:
            print("Status: abrufbar")
            print(f"Titel: {ergebnis.get('titel') or 'Unbekannt'}")

            try:
                url = ergebnis.get("url") or (
                    f"https://www.youtube.com/watch?v={ergebnis['youtube_id']}"
                )

                video_id = video_hinzufuegen(
                    url,
                    ergebnis.get("titel"),
                    ergebnis.get("kanal"),
                )

                if video_id is None:
                    raise RuntimeError(
                        "Das Video konnte nicht in der Datenbank gespeichert werden."
                    )

                print("\nRufe das Transkript ab ...")
                transkript_abrufen(
                    ergebnis["youtube_id"],
                    video_id,
                )

                print("Videoimport abgeschlossen.")

            except Exception as fehler:
                ergebnis["verfuegbar"] = False
                ergebnis["status"] = "datenbank_fehler"
                ergebnis["grund"] = str(fehler)

                print("Import fehlgeschlagen:")
                print(fehler)

        else:
            print(
                f"Status: {ergebnis.get('status') or 'unbekannter_fehler'}"
            )
            print(f"Grund: {ergebnis.get('grund') or 'Unbekannt'}")

        gepruefte_videos.append(ergebnis)

        # Warteschlange nach jedem Video aktualisieren.
        # So bleiben bereits erfolgreich importierte Videos auch
        # bei einem späteren Abbruch aus der Warteschlange entfernt.
        warteschlange_aktualisieren(
            [ergebnis],
            dateipfad=dateipfad,
        )

        if ergebnis.get("status") in ("bot_pruefung", "rate_limit"):
            print(
                "Schutzmeldung erkannt. "
                "Weitere Einzelabrufe werden gestoppt."
            )
            break

    erfolgreich = sum(
        1 for video in gepruefte_videos
        if video.get("verfuegbar") is True
    )

    fehlgeschlagen = len(gepruefte_videos) - erfolgreich

    print("\nWiederholungsprüfung abgeschlossen.")
    print(f"Erfolgreich importiert: {erfolgreich}")
    print(f"Weiterhin in der Warteschlange: {fehlgeschlagen}")

    return gepruefte_videos


def video_speichern_und_transkript_abrufen(video):
    """Speichert ein Video und sorgt für ein gespeichertes Transkript."""

    video_id = video_hinzufuegen(
        video["url"],
        video.get("titel"),
        video.get("kanal"),
    )

    if video_id is None:
        raise RuntimeError(
            "Das Video konnte nicht in der Datenbank gespeichert werden."
        )

    youtube_id = (
        video.get("youtube_id")
        or youtube_id_aus_link_lesen(video["url"])
    )

    if not youtube_id:
        raise RuntimeError("Die YouTube-ID konnte nicht ermittelt werden.")

    print("\nRufe das Transkript ab ...")
    transkript_abrufen(youtube_id, video_id)

    return video_id

def ausgewaehlte_videos_speichern(videos):
    if not videos:
        print("Keine Videos zum Speichern ausgewählt.")
        return

    print("\n" + "=" * 50)
    print("BESTÄTIGUNG VOR DEM SPEICHERN")
    print("=" * 50)
    print(f"Du hast {len(videos)} Videos ausgewählt.")
    print("Es werden nur erfolgreich geprüfte Videos gespeichert.")
    print("Es findet noch keine Analyse statt.")

    nicht_abrufbar = [
        video for video in videos
        if video.get("verfuegbar") is False
    ]
    nicht_geprueft = [
        video for video in videos
        if video.get("verfuegbar") is None
    ]

    if nicht_abrufbar:
        print(f"Nicht abrufbar: {len(nicht_abrufbar)}")

    if nicht_geprueft:
        print(f"Noch nicht geprüft: {len(nicht_geprueft)}")

    abrufbare_videos = [
        video for video in videos
        if video.get("verfuegbar") is True
    ]

    print(f"Erfolgreich geprüft: {len(abrufbare_videos)}")

    bestaetigung = input(
        "\nMöchtest du diese Videos wirklich verarbeiten? (ja/nein): "
    ).strip().lower()

    if bestaetigung != "ja":
        print("Speichern abgebrochen. Die Datenbank wurde nicht verändert.")
        return

    # Fehlgeschlagene Videos aufnehmen und erfolgreiche entfernen.
    warteschlange_aktualisieren(videos)

     # Ausschließlich erfolgreich geprüfte Videos speichern
    # und ihre Transkripte abrufen.
    for video in abrufbare_videos:
        try:
            video_speichern_und_transkript_abrufen(video)
        except Exception as fehler:
            print("\nFehler beim Videoimport:")
            print(fehler)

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


def einzelnes_video_importieren(url):
    if not url:
        print("Keine URL eingegeben.")
        return

    video = {
        "url": url,
        "titel": None,
        "kanal": None,
    }

    print("\nVideo wird geprüft ...")

    pruefergebnis = video_metadaten_pruefen(video)

    video.update(pruefergebnis)

    if video.get("verfuegbar"):
        print("\nVideo erfolgreich geprüft.")
        print("Titel:", video.get("titel") or "Unbekannt")
        print("Kanal:", video.get("kanal") or "Unbekannt")
    else:
        print("\nDas Video konnte nicht erfolgreich geprüft werden.")
        print("Status:", video.get("status", "unbekannt"))
        print("Grund:", video.get("grund", "Keine nähere Angabe"))

    ausgewaehlte_videos_speichern([video])

def einzulesen_links_lesen(dateipfad="einzulesen.md"):
    if not os.path.exists(dateipfad):
        print(f"Die Datei {dateipfad} wurde nicht gefunden.")
        return []

    with open(dateipfad, "r", encoding="utf-8") as datei:
        zeilen = datei.readlines()

    abschnitt = None
    links = []

    for zeile in zeilen:
        text = zeile.strip()

        if text.startswith("#"):
            ueberschrift = text.lstrip("#").strip().casefold()

            if "playlist" in ueberschrift:
                abschnitt = "playlist"
            elif "einzelne videos" in ueberschrift:
                abschnitt = "video"
            else:
                abschnitt = None

            continue

        if abschnitt and text.startswith("http"):
            links.append({
                "url": text,
                "typ": abschnitt,
            })

    return links


def link_aus_einzulesen_datei_entfernen(
    url,
    dateipfad="einzulesen.md",
):
    with open(dateipfad, "r", encoding="utf-8") as datei:
        zeilen = datei.readlines()

    entfernt = False
    neue_zeilen = []

    for zeile in zeilen:
        if not entfernt and zeile.strip() == url:
            entfernt = True
            continue

        neue_zeilen.append(zeile)

    if entfernt:
        temporaerer_pfad = dateipfad + ".tmp"

        with open(
            temporaerer_pfad, "w", encoding="utf-8"
        ) as datei:
            datei.writelines(neue_zeilen)

        os.replace(temporaerer_pfad, dateipfad)

    return entfernt


def einzeln_video_verarbeiten(url):
    video = {
        "url": url,
        "titel": None,
        "kanal": None,
    }

    print("\nEinzelnes Video wird verarbeitet ...")

    ergebnis = video_metadaten_pruefen(video)
    video.update(ergebnis)

    # Fehlgeschlagene Videos in die Warteschlange aufnehmen.
    if video.get("verfuegbar") is not True:
        warteschlange_aktualisieren([video])
        raise RuntimeError(
            "Video nicht erfolgreich geprüft. "
            "Eintrag wurde in die Warteschlange aufgenommen."
        )

    # Nur erfolgreich geprüfte Videos speichern.
    video_hinzufuegen(
        video["url"],
        video.get("titel"),
        video.get("kanal"),
    )


def playlist_verarbeiten(url):
    print("\nPlaylist wird ausgelesen ...")

    videos = playlist_auslesen(url)

    if not videos:
        raise ValueError("Die Playlist enthält keine auslesbaren Videos.")

    print(f"Gefunden: {len(videos)} Videos")

    gepruefte_videos = ausgewaehlte_videos_metadaten_pruefen(
        videos
    )

    warteschlange_aktualisieren(gepruefte_videos)

    for video in gepruefte_videos:
        if video.get("verfuegbar") is not True:
            continue

        video_hinzufuegen(
            video["url"],
            video.get("titel"),
            video.get("kanal"),
        )


def einzulesen_datei_abarbeiten(
    dateipfad="einzulesen.md",
):
    links = einzulesen_links_lesen(dateipfad)

    if not links:
        print("\nKeine Links zum Einlesen gefunden.")
        return

    print("\n" + "=" * 60)
    print("EINGABE-WARTESCHLANGE")
    print("=" * 60)
    print(f"Zu verarbeitende Links: {len(links)}")
    print("Abbrechen jederzeit mit Strg + C.")
    print("Der aktuelle Link bleibt bei einem Abbruch erhalten.")

    for nummer, eintrag in enumerate(links, start=1):
        url = eintrag["url"]
        typ = eintrag["typ"]

        print(f"\n{'=' * 60}")
        print(f"Link {nummer} von {len(links)}")
        print(f"Typ: {typ}")
        print(url)
        print("=" * 60)

        try:
            if typ == "playlist":
                playlist_verarbeiten(url)

            elif typ == "video":
                einzeln_video_verarbeiten(url)

            # Erst nach vollständiger Verarbeitung entfernen.
            link_aus_einzulesen_datei_entfernen(
                url,
                dateipfad,
            )

            print("\nLink erfolgreich abgearbeitet und entfernt.")

        except KeyboardInterrupt:
            print("\n\nVerarbeitung durch dich abgebrochen.")
            print("Der aktuelle Link bleibt in einzulesen.md.")
            print("Bereits abgeschlossene Links bleiben entfernt.")
            return

        except Exception as fehler:
            print("\nFehler bei der Verarbeitung:")
            print(fehler)
            print("Der Link bleibt für einen späteren Versuch erhalten.")

    print("\n" + "=" * 60)
    print("EINGABE-WARTESCHLANGE ABGEARBEITET")
    print("=" * 60)


