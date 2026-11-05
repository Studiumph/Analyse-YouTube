from database import einzelnes_video_aus_datenbank_lesen
from video_analyse import transkript_abrufen


video_id = 42

video, beobachtungen = einzelnes_video_aus_datenbank_lesen(video_id)

if video is None:
    print("Video nicht gefunden.")
else:
    print("Videotitel:", video[4])
    print("YouTube-ID:", video[3])

    transkript_abrufen(video[3])