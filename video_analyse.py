from database import (
    einzelnes_video_aus_datenbank_lesen,
    instrument_aus_titel_erkennen,
    instrument_zu_video_hinzufuegen,
    transkript_speichern,
    transkript_aus_datenbank_lesen,
    transkript_fehler_speichern,
    analyse_fehler_speichern,
    video_bereits_erfolgreich_analysiert,
    video_zuletzt_fehlgeschlagen,
)

from youtube_transcript_api import YouTubeTranscriptApi

KI_JSON_SCHEMA = {
    "bewertungen": [
        {
            "detailmerkmal": "1.1",
            "ergebnis": "Ja | Nein | Nicht beurteilbar",
            "begruendung": "Kurze inhaltliche Begründung",
            "fundstellen": [
                {
                    "startzeit": 0.0,
                    "endzeit": 5.0,
                    "originaltext": "Wörtlicher Text aus dem Transkript"
                }
            ]
        }
    ]
}

def ki_antwort_validieren(ki_antwort):
    """Prüft, ob die KI-Antwort alle 16 Detailmerkmale korrekt enthält."""

    import json
    import math

    erwartete_merkmale = {
        "1.1", "1.2",
        "2.1", "2.2",
        "3.1", "3.2", "3.3",
        "4.1", "4.2", "4.3", "4.4",
        "5.1", "5.2", "5.3", "5.4", "5.5"
    }

    erlaubte_ergebnisse = {
        "Ja",
        "Nein",
        "Nicht beurteilbar"
    }

    try:
        daten = json.loads(ki_antwort)
    except (json.JSONDecodeError, TypeError):
        return None, "Die KI-Antwort enthält kein gültiges JSON."

    if not isinstance(daten, dict) or "bewertungen" not in daten:
        return None, "Der Schlüssel 'bewertungen' fehlt."

    bewertungen = daten["bewertungen"]

    if not isinstance(bewertungen, list):
        return None, "'bewertungen' muss eine Liste sein."

    vorhandene_merkmale = set()

    for bewertung in bewertungen:
        if not isinstance(bewertung, dict):
            return None, "Ein Bewertungseintrag ist kein gültiges Objekt."

        merkmal = bewertung.get("detailmerkmal")

        if merkmal not in erwartete_merkmale:
            return None, f"Unbekanntes Detailmerkmal: {merkmal}"

        if merkmal in vorhandene_merkmale:
            return None, f"Detailmerkmal {merkmal} wurde doppelt bewertet."

        vorhandene_merkmale.add(merkmal)

        if bewertung.get("ergebnis") not in erlaubte_ergebnisse:
            return None, f"Ungültiges Ergebnis bei Detailmerkmal {merkmal}."

        if not isinstance(bewertung.get("begruendung"), str) or not bewertung["begruendung"].strip():
            return None, f"Begründung bei Detailmerkmal {merkmal} fehlt."

        fundstellen = bewertung.get("fundstellen")

        if not isinstance(fundstellen, list):
            return None, f"Fundstellen bei Detailmerkmal {merkmal} sind ungültig."

        if bewertung["ergebnis"] == "Ja" and not fundstellen:
            return None, f"Bei Detailmerkmal {merkmal} fehlt eine Fundstelle."

        for fundstelle in fundstellen:
            if not isinstance(fundstelle, dict):
                return None, f"Ungültige Fundstelle bei Detailmerkmal {merkmal}."

            start = fundstelle.get("startzeit")
            ende = fundstelle.get("endzeit")
            originaltext = fundstelle.get("originaltext")

            if (
                isinstance(start, bool)
                or not isinstance(start, (int, float))
                or not math.isfinite(start)
                or start < 0
            ):
                return None, f"Ungültige Startzeit bei Detailmerkmal {merkmal}."

            if (
                isinstance(ende, bool)
                or not isinstance(ende, (int, float))
                or not math.isfinite(ende)
                or ende < start
            ):
                return None, f"Ungültige Endzeit bei Detailmerkmal {merkmal}."

            if not isinstance(originaltext, str) or not originaltext.strip():
                return None, f"Originaltext bei Detailmerkmal {merkmal} fehlt."

    fehlende_merkmale = erwartete_merkmale - vorhandene_merkmale

    if fehlende_merkmale:
        return None, f"Diese Detailmerkmale fehlen: {', '.join(sorted(fehlende_merkmale))}"

    return daten["bewertungen"], None

def transkript_abrufen(youtube_id, video_id):
    """
    Sucht Original-Untertitel auf Deutsch oder Englisch.
    Manuelle Untertitel werden bevorzugt.
    Bereits gespeicherte Transkripte werden wiederverwendet.
    """

    # Prüfen, ob bereits ein Transkript gespeichert ist.
    vorhandenes_transkript = transkript_aus_datenbank_lesen(video_id)

    if vorhandenes_transkript:
        print("\nEin gespeichertes Transkript wurde gefunden.")
        print("Es wird kein neues Transkript von YouTube abgerufen.")
        return

    api = YouTubeTranscriptApi()

    try:
        transkriptliste = api.list(youtube_id)

        passende_spuren = [
            spur for spur in transkriptliste
            if spur.language_code.split("-")[0] in ("de", "en")
        ]

        if not passende_spuren:
            meldung = "Kein Originaltranskript auf Deutsch oder Englisch verfügbar."
            print("\n" + meldung)
            transkript_fehler_speichern(
                video_id,
                "Kein passendes Transkript",
                meldung
            )
            return

        # Manuelle Untertitel bevorzugen.
        manuelle_spuren = [
            spur for spur in passende_spuren
            if not spur.is_generated
        ]

        if manuelle_spuren:
            auswahl = manuelle_spuren
            print("\nManuell erstellte Untertitel werden bevorzugt.")
        else:
            auswahl = passende_spuren
            print(
                "\nKeine manuellen Untertitel gefunden. "
                "Automatische Untertitel werden verwendet."
            )

        # Deutsch gegenüber Englisch bevorzugen.
        deutsche_spuren = [
            spur for spur in auswahl
            if spur.language_code.split("-")[0] == "de"
        ]

        if deutsche_spuren:
            auswahl = deutsche_spuren

        if len(auswahl) > 1:
            print("\nMehrere gleichrangige Untertitelspuren gefunden:")

            for nummer, spur in enumerate(auswahl, start=1):
                print(f"{nummer}. {spur.language} ({spur.language_code})")

            print("Bitte die passende Spur auswählen.")

            while True:
                eingabe = input("Deine Auswahl: ").strip()

                try:
                    nummer = int(eingabe)

                    if 1 <= nummer <= len(auswahl):
                        spur = auswahl[nummer - 1]
                        break

                except ValueError:
                    pass

                print("Bitte eine gültige Nummer eingeben.")

        else:
            spur = auswahl[0]

        sprache = spur.language
        untertitelart = (
            "automatisch" if spur.is_generated else "manuell"
        )

        print("\nAusgewählte Originalsprache:", sprache)
        print("Untertitelart:", untertitelart)

        transkript = spur.fetch()

        print("\nTranskript")
        print("=" * 50)

        for eintrag in transkript:
            print(f"[{eintrag.start:.1f}s] {eintrag.text}")

        transkript_speichern(
            video_id,
            sprache,
            untertitelart,
            transkript,
        )

    except Exception as fehler:
        print("\nTranskript konnte nicht abgerufen werden:")
        print(fehler)

        transkript_fehler_speichern(
            video_id,
            type(fehler).__name__,
            str(fehler)
        )


def analyse_daten_vorbereiten(video_id):
    """
    Bereitet Regelwerk, Videoinformationen und Transkript
    für die spätere Übergabe an die KI vor.
    """

    # Videodaten aus der Datenbank laden.
    video, beobachtungen = einzelnes_video_aus_datenbank_lesen(video_id)

    if video is None:
        print(f"Kein Video mit der Datenbank-ID {video_id} gefunden.")
        return None

    titel = video[4]
    youtube_id = video[3]

    # Regelwerk aus der Markdown-Datei laden.
    try:
        with open("analyse_regelwerk.md", "r", encoding="utf-8") as datei:
            regelwerk = datei.read()

    except FileNotFoundError:
        print("Die Datei analyse_regelwerk.md wurde nicht gefunden.")
        return None

    # Gespeichertes Transkript laden.
    transkript_abschnitte = transkript_aus_datenbank_lesen(video_id)

    if not transkript_abschnitte:
        print("Kein gespeichertes Transkript für dieses Video gefunden.")
        return None

    # Transkriptabschnitte zu einem Text zusammensetzen.
    transkript_text = "\n".join(
        f"[{startzeit:.1f}s] {text}"
        for sprache, untertitelart, text, startzeit, endzeit
        in transkript_abschnitte
    )

    # Alle Informationen zusammenstellen.
    analyse_daten = {
        "video_id": video_id,
        "youtube_id": youtube_id,
        "titel": titel,
        "regelwerk": regelwerk,
        "transkript": transkript_text,
    }

    print("\nAnalysedaten erfolgreich vorbereitet.")
    print("Videotitel:", titel)
    print("Transkriptabschnitte:", len(transkript_abschnitte))
    print("Regelwerk-Zeichen:", len(regelwerk))
    print("Transkript-Zeichen:", len(transkript_text))

    return analyse_daten

def ki_anfrage_erstellen(analyse_daten):
    """Erstellt den vollständigen Analyseauftrag für die KI."""

    import json

    detailmerkmale = [
        "1.1", "1.2",
        "2.1", "2.2",
        "3.1", "3.2", "3.3",
        "4.1", "4.2", "4.3", "4.4",
        "5.1", "5.2", "5.3", "5.4", "5.5"
    ]

    anfrage = f"""
Du bist ein sorgfältiger wissenschaftlicher Assistent.
Analysiere das folgende YouTube-Unterrichtsvideo ausschließlich
auf Grundlage des bereitgestellten Transkripts und Regelwerks.

VIDEOTITEL:
{analyse_daten["titel"]}

REGELWERK:
{analyse_daten["regelwerk"]}

TRANSKRIPT:
{analyse_daten["transkript"]}

AUFGABE:

Bewerte jedes der folgenden 16 Detailmerkmale einzeln:
{", ".join(detailmerkmale)}

Beachte alle Definitionen und Bewertungsregeln des Regelwerks.

Verwende ausschließlich diese Bewertungskategorien:
- Ja
- Nein
- Nicht beurteilbar

Für jede Bewertung benötigst du:
- detailmerkmal
- ergebnis
- begruendung
- fundstellen

Jede Fundstelle benötigt:
- startzeit (Sekunden als Zahl)
- endzeit (Sekunden als Zahl)
- originaltext (wörtlicher Text aus dem Transkript)

Bei einer Bewertung mit "Ja" muss mindestens eine konkrete
Fundstelle angegeben werden.

Erfinde keine Textstellen oder Zeitangaben.
Bewerte alle 16 Detailmerkmale vollständig und unabhängig voneinander.

ANTWORTFORMAT:

Gib ausschließlich gültiges JSON zurück.
Verwende keine Markdown-Codeblöcke und keine zusätzlichen Erklärungen.

Die JSON-Struktur muss so aussehen:

{{
    "bewertungen": [
        {{
            "detailmerkmal": "1.1",
            "ergebnis": "Ja",
            "begruendung": "Begründung der Bewertung",
            "fundstellen": [
                {{
                    "startzeit": 0.0,
                    "endzeit": 5.0,
                    "originaltext": "Wörtlicher Text aus dem Transkript"
                }}
            ]
        }}
    ]
}}
"""

    return anfrage

def analyse_fehler_protokollieren(
    video_id,
    fehlerart,
    fehlermeldung,
    ki_antwort=None
):
    """Speichert einen Fehler bei der KI-Analyse."""

    analyse_fehler_speichern(
        video_id,
        fehlerart,
        fehlermeldung,
        ki_antwort
    )

    print("\nFehler bei der KI-Analyse wurde protokolliert.")

def video_analysieren(video_id):
    """Bereitet ein Video für die Analyse vor."""

    if video_bereits_erfolgreich_analysiert(video_id):
        print("Dieses Video wurde bereits erfolgreich analysiert.")
        print("Es wird übersprungen.")
        return

    if video_zuletzt_fehlgeschlagen(video_id):
        antwort = input(
            "Die letzte Analyse ist fehlgeschlagen. "
            "Möchtest du einen neuen Versuch starten? (j/n): "
        ).strip().lower()

        if antwort not in ("j", "ja"):
            print("Video wird übersprungen.")
            return

    video, beobachtungen = einzelnes_video_aus_datenbank_lesen(video_id)

    if video is None:
        print(f"Kein Video mit der Datenbank-ID {video_id} gefunden.")
        return

    titel = video[4]
    youtube_id = video[3]

    instrument = instrument_aus_titel_erkennen(titel)

    if instrument:
        instrument_zu_video_hinzufuegen(video_id, instrument)

    transkript_abrufen(youtube_id, video_id)
    analyse_daten = analyse_daten_vorbereiten(video_id)

    if analyse_daten is None:
        print("Die Analysedaten konnten nicht vorbereitet werden.")
        return

    print("\nDas Video ist bereit für die KI-Analyse.")

    ki_anfrage = ki_anfrage_erstellen(analyse_daten)

    print("KI-Anfrage erfolgreich erstellt.")
    print("Zeichen der KI-Anfrage:", len(ki_anfrage))

if __name__ == "__main__":
    video_id = input("Bitte Datenbank-ID des Videos eingeben: ")

    try:
        video_id = int(video_id)
        video_analysieren(video_id)
    except ValueError:
        print("Bitte eine gültige Datenbank-ID eingeben.")