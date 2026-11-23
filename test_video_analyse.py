from database import einzelnes_video_aus_datenbank_lesen
from video_analyse import transkript_abrufen
from database import transkript_aus_datenbank_lesen
from video_analyse import analyse_daten_vorbereiten


video_id = 42

video, beobachtungen = einzelnes_video_aus_datenbank_lesen(video_id)

if video is None:
    print("Video nicht gefunden.")
else:
    print("Videotitel:", video[4])
    print("YouTube-ID:", video[3])

    transkript_abrufen(video[3], video_id)


# Test: Gespeichertes Transkript aus der Datenbank auslesen

def test_transkript_aus_datenbank_lesen():
    video_id = 42

    transkript = transkript_aus_datenbank_lesen(video_id)

    assert isinstance(transkript, list)
    assert len(transkript) > 0, "Kein Transkript gefunden."

    erster_abschnitt = transkript[0]

    assert len(erster_abschnitt) == 5
    assert erster_abschnitt[0]  # Sprache
    assert erster_abschnitt[1]  # Untertitelart
    assert erster_abschnitt[2]  # Text
    assert erster_abschnitt[3] >= 0  # Startzeit
    assert erster_abschnitt[4] >= erster_abschnitt[3]  # Endzeit

    startzeiten = [abschnitt[3] for abschnitt in transkript]

    assert startzeiten == sorted(startzeiten)

    print("\nTranskripttest erfolgreich.")
    print("Anzahl der Abschnitte:", len(transkript))
    print("Sprache:", erster_abschnitt[0])
    print("Untertitelart:", erster_abschnitt[1])


test_transkript_aus_datenbank_lesen()


# Test: Analysedaten für die KI vorbereiten

def test_analyse_daten_vorbereiten():
    video_id = 42

    daten = analyse_daten_vorbereiten(video_id)

    assert daten is not None
    assert daten["video_id"] == video_id
    assert daten["youtube_id"] == "VP421aCL-5s"
    assert daten["titel"]
    assert daten["regelwerk"]
    assert daten["transkript"]

    print("\nVorbereitungstest erfolgreich.")


test_analyse_daten_vorbereiten()

