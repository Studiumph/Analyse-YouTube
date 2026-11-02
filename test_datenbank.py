from database import (
    datenbank_verbindung_herstellen,
    uuid_spalte_ergaenzen,
    instrumente_eines_videos_lesen,
    instrument_zu_video_hinzufuegen,
    instrument_aus_video_entfernen,
    musikrichtungen_eines_videos_lesen,
    musikrichtung_zu_video_hinzufuegen,
    musikrichtung_aus_video_entfernen,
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



video_id = 11

print("\nBisherige Instrumente:")
print(instrumente_eines_videos_lesen(video_id))

print("\nGeige hinzufügen:")
print(instrument_zu_video_hinzufuegen(video_id, "Geige"))

print("\nInstrumente nach dem Hinzufügen:")
print(instrumente_eines_videos_lesen(video_id))

print("\nGeige wieder entfernen:")
print(instrument_aus_video_entfernen(video_id, "Geige"))

print("\nAbschließende Instrumentliste:")
print(instrumente_eines_videos_lesen(video_id))


print("\nBisherige Musikrichtungen:")
print(musikrichtungen_eines_videos_lesen(10))

print("\nBluegrass hinzufügen:")
print(musikrichtung_zu_video_hinzufuegen(10, "Bluegrass"))

print("\nMusikrichtungen nach dem Hinzufügen:")
print(musikrichtungen_eines_videos_lesen(10))

print("\nBluegrass wieder entfernen:")
print(musikrichtung_aus_video_entfernen(10, "Bluegrass"))

print("\nAbschließende Musikrichtungen:")
print(musikrichtungen_eines_videos_lesen(10))
