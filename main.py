from kernkompetenz import Kernkompetenz

kernkompetenzen = [
    Kernkompetenz(
        "Blattspielen",
        "Werden Noten oder Tabulaturen während der Übung eingeblendet?",
        "ja_nein"
    ),
    Kernkompetenz(
        "Rhythmus",
        "Werden rhythmische Besonderheiten erklärt?",
        "ja_nein"
    )
]

ergebnisse = {}

for kompetenz in kernkompetenzen:
    antwort = input(
        f"{kompetenz.name}: {kompetenz.beschreibung} (ja/nein): "
    )
    ergebnisse[kompetenz.name] = antwort

print("\n--- Analyseergebnisse ---")

for name, antwort in ergebnisse.items():
    print(f"{name}: {antwort}")