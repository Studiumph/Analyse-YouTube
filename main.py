
from kernkompetenz import Kernkompetenz
from youtube_import import warteschlange_erneut_pruefen


def kernkompetenzen_abfragen():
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


def hauptmenue():
    while True:
        print("\n" + "=" * 45)
        print("YOUTUBE-ANALYSE")
        print("=" * 45)
        print("1 – Kernkompetenzen abfragen")
        print("4 – Videos erneut prüfen")
        print("Q – Beenden")

        befehl = input("\nWas möchtest du tun? ").strip().casefold()

        if befehl == "1":
            kernkompetenzen_abfragen()

        elif befehl == "4":
            warteschlange_erneut_pruefen()

        elif befehl == "q":
            print("Programm beendet.")
            break

        else:
            print(
                "Unbekannte Eingabe. Bitte wähle eine der "
                "angezeigten Möglichkeiten."
            )


if __name__ == "__main__":
    hauptmenue()
