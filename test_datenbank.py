from database import (
    datenbank_verbindung_herstellen,
    uuid_spalte_ergaenzen,
)

uuid_spalte_ergaenzen()

verbindung = datenbank_verbindung_herstellen()
cursor = verbindung.cursor()

cursor.execute("""
    SELECT video_id, titel, uuid
    FROM videos
    ORDER BY video_id
""")

print("UUID-Prüfung aller Videos:")

for video_id, titel, video_uuid in cursor.fetchall():
    print(video_id, titel, video_uuid)

cursor.execute("""
    SELECT COUNT(*)
    FROM videos
    WHERE uuid IS NULL OR uuid = ''
""")

print("\nVideos ohne UUID:", cursor.fetchone()[0])

verbindung.close()
