
from youtube_import import (
    playlist_auslesen,
    video_metadaten_pruefen,
)

test_url = (
    "https://www.youtube.com/watch"
    "?v=Tm4ZJWTQXng"
    "&list=PLE248-wQeZu8QaJYOzjxG5VLGN6zlIRGM"
)

print("Lese Playlist aus ...")
videos = playlist_auslesen(test_url)

print(f"Playlist-Videos gefunden: {len(videos)}")

if not videos:
    raise RuntimeError("Die Playlist enthält keine auslesbaren Videos.")

test_video = videos[0]

print("\nPrüfe das erste Video:")
print("Playlist-Titel:", test_video["titel"])
print("YouTube-ID:", test_video["youtube_id"])

ergebnis = video_metadaten_pruefen(test_video)

print("\nErgebnis der Metadatenprüfung:")
for schluessel, wert in ergebnis.items():
    print(f"{schluessel}: {wert}")

assert "verfuegbar" in ergebnis
assert ergebnis.get("grund") is None or not ergebnis["verfuegbar"]

print("\nTest abgeschlossen. Es wurde nichts gespeichert.")
