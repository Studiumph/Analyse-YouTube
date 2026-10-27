
import youtube_import
from youtube_import import youtube_fehlerstatus_bestimmen

testfaelle = [
    (
        "Sign in to confirm you're not a bot",
        "bot_pruefung",
    ),
    (
        "HTTP Error 429: Too Many Requests",
        "rate_limit",
    ),
    (
        "This is a private video",
        "zugriff_beschraenkt",
    ),
    (
        "This video is unavailable",
        "nicht_verfuegbar",
    ),
    (
        "Ein nicht näher beschriebener Fehler",
        "unbekannter_fehler",
    ),
]

for fehlertext, erwartet in testfaelle:
    ergebnis = youtube_fehlerstatus_bestimmen(fehlertext)

    print(f"{fehlertext}")
    print(f"  Erwartet: {erwartet}")
    print(f"  Ergebnis: {ergebnis}")

    assert ergebnis == erwartet, (
        f"Fehler bei {fehlertext!r}: "
        f"{ergebnis!r} statt {erwartet!r}"
    )

print("\nAlle Tests erfolgreich. Es wurden keine Netzwerkzugriffe ausgeführt.")


# Test: Nach einer Bot-Prüfung dürfen keine weiteren
# Einzelabrufe stattfinden.

testvideos = [
    {"youtube_id": "video_a", "titel": "Testvideo A"},
    {"youtube_id": "video_b", "titel": "Testvideo B"},
    {"youtube_id": "video_c", "titel": "Testvideo C"},
]

aufgerufene_ids = []

def metadaten_simulieren(video):
    aufgerufene_ids.append(video["youtube_id"])

    if video["youtube_id"] == "video_a":
        return {
            "verfuegbar": True,
            "status": "abrufbar",
            "titel": "Testvideo A",
            "kanal": "Testkanal",
            "grund": None,
        }

    return {
        "verfuegbar": False,
        "status": "bot_pruefung",
        "grund": "Sign in to confirm you're not a bot",
    }

alte_prueffunktion = youtube_import.video_metadaten_pruefen

try:
    youtube_import.video_metadaten_pruefen = metadaten_simulieren

    ergebnis = youtube_import.ausgewaehlte_videos_metadaten_pruefen(
        testvideos
    )

    assert len(ergebnis) == 3
    assert aufgerufene_ids == ["video_a", "video_b"]
    assert ergebnis[0]["verfuegbar"] is True
    assert ergebnis[1]["status"] == "bot_pruefung"
    assert ergebnis[2]["status"] == "nicht_geprueft"
    assert ergebnis[2]["verfuegbar"] is None

    print("\nAbbruchtest erfolgreich.")
    print("Alle drei Videos blieben in der Ergebnisliste.")
    print("Nach der Bot-Prüfung erfolgte kein weiterer Einzelabruf.")

finally:
    youtube_import.video_metadaten_pruefen = alte_prueffunktion

