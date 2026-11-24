import sqlite3
from pathlib import Path
from matplotlib.ticker import MaxNLocator

import matplotlib.pyplot as plt


# Projektpfade
PROJEKT_ORDNER = Path(__file__).resolve().parent
DATENBANK = PROJEKT_ORDNER / "youtube_analyse.db"
AUSGABE_ORDNER = PROJEKT_ORDNER / "ergebnisse"


# Die fünf Kernkompetenzen und ihre Detailmerkmale
KERNKOMPETENZEN = {
    "Nach Gehör arbeiten": [
        "1.1",
        "1.2",
    ],
    "Rhythmus": [
        "2.1",
        "2.2",
    ],
    "Üben / Übestrategien": [
        "3.1",
        "3.2",
        "3.3",
    ],
    "Technische Anforderungen des Instruments": [
        "4.1",
        "4.2",
        "4.3",
        "4.4",
    ],
    "Künstlerisches Ausdrucksvermögen": [
        "5.1",
        "5.2",
        "5.3",
        "5.4",
        "5.5",
    ],
}


def kernkompetenzen_auswerten():
    """Fasst die manuellen Detailbewertungen je Video und Kompetenz zusammen."""

    verbindung = sqlite3.connect(DATENBANK)

    try:
        daten = verbindung.execute("""
            SELECT
                video_id,
                kompetenz,
                detailmerkmal,
                ergebnis
            FROM beobachtungen
            WHERE kompetenz != 'Blattspielen'
        """).fetchall()
    finally:
        verbindung.close()

    # Detailbewertungen nach Video und Kompetenz gruppieren
    gruppiert = {}

    for video_id, kompetenz, detailmerkmal, ergebnis in daten:
        schluessel = (video_id, kompetenz)
        gruppiert.setdefault(schluessel, []).append(ergebnis)

    # Kernkompetenzen je Video zusammenfassen
    auswertung = {
        kompetenz: {
            "Ja": 0,
            "Nein": 0,
            "Nicht beurteilbar": 0,
        }
        for kompetenz in KERNKOMPETENZEN
    }

    for (video_id, kompetenz), ergebnisse in gruppiert.items():

        if kompetenz not in KERNKOMPETENZEN:
            continue

        if "Ja" in ergebnisse:
            gesamt = "Ja"
        elif "Nicht beurteilbar" in ergebnisse:
            gesamt = "Nicht beurteilbar"
        else:
            gesamt = "Nein"

        auswertung[kompetenz][gesamt] += 1

    return auswertung


def diagramm_kernkompetenzen_erstellen():
    """Erstellt das horizontale Balkendiagramm der fünf Kernkompetenzen."""

    auswertung = kernkompetenzen_auswerten()

    kompetenzen = list(KERNKOMPETENZEN.keys())

    ja_werte = [
        auswertung[k]["Ja"]
        for k in kompetenzen
    ]

    nicht_beurteilbar_werte = [
        auswertung[k]["Nicht beurteilbar"]
        for k in kompetenzen
    ]

    gesamtwerte = [
        sum(auswertung[k].values())
        for k in kompetenzen
    ]

    fig, ax = plt.subplots(figsize=(11, 6))

    # Ja: dunkles Grau
    ax.barh(
        kompetenzen,
        ja_werte,
        color="#555555",
        label="Ja",
    )

    # Nicht beurteilbar: helles Grau mit Schraffur
    ax.barh(
        kompetenzen,
        nicht_beurteilbar_werte,
        left=ja_werte,
        color="#dddddd",
        edgecolor="#555555",
        hatch="///",
        label="Nicht beurteilbar",
    )

    # Prozentwerte und absolute Zahlen ergänzen
    for i, kompetenz in enumerate(kompetenzen):

        gesamt = gesamtwerte[i]

        if gesamt == 0:
            continue

        ja_prozent = ja_werte[i] / gesamt * 100
        nicht_prozent = nicht_beurteilbar_werte[i] / gesamt * 100

        if ja_werte[i] > 0:
            ax.text(
                ja_werte[i] / 2,
                i,
                f"{ja_werte[i]} ({ja_prozent:.1f} %)",
                ha="center",
                va="center",
                color="white",
                fontsize=9,
            )

        if nicht_beurteilbar_werte[i] > 0:
            ax.text(
                ja_werte[i] + nicht_beurteilbar_werte[i] / 2,
                i,
                f"{nicht_beurteilbar_werte[i]} ({nicht_prozent:.1f} %)",
                ha="center",
                va="center",
                color="black",
                fontsize=9,
            )

    ax.set_title(
        "Verteilung der Kernkompetenzen",
        fontsize=14,
        pad=15,
    )

    ax.set_xlabel("Anzahl der Videos")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_ylabel("Kernkompetenz")

    ax.set_xlim(left=0)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)

    ax.legend(
        title="Bewertung",
        loc="lower right",
    )

    fig.tight_layout()

    AUSGABE_ORDNER.mkdir(exist_ok=True)

    fig.savefig(
        AUSGABE_ORDNER / "01_kernkompetenzen.png",
        dpi=300,
        bbox_inches="tight",
    )

    plt.close(fig)

    print("Diagramm 1 wurde erfolgreich erstellt.")
    print(AUSGABE_ORDNER / "01_kernkompetenzen.png")


def diagramm_detailmerkmale_erstellen():
    """Erstellt ein gestapeltes Balkendiagramm für die 16 Detailmerkmale."""

    verbindung = sqlite3.connect(DATENBANK)
    cursor = verbindung.cursor()

    cursor.execute("""
        SELECT video_id, kompetenz, detailmerkmal, ergebnis
        FROM beobachtungen
        WHERE kompetenz != 'Blattspielen'
          AND detailmerkmal IS NOT NULL
    """)

    daten = cursor.fetchall()
    verbindung.close()

    reihenfolge = [
        "Nach Gehör arbeiten",
        "Rhythmus",
        "Üben / Übestrategien",
        "Technische Anforderungen des Instruments",
        "Künstlerisches Ausdrucksvermögen"
    ]

    auswertung = {}

    for video_id, kompetenz, detailmerkmal, ergebnis in daten:
        schluessel = (kompetenz, detailmerkmal)

        if schluessel not in auswertung:
            auswertung[schluessel] = {}

        auswertung[schluessel][video_id] = ergebnis

    beschriftungen = []
    ja_werte = []
    nb_werte = []
    ja_prozente = []
    nb_prozente = []
    positionen = []
    gruppenpositionen = []

    position = 0

    for kompetenz in reihenfolge:
        merkmale = sorted(
            detailmerkmal
            for k, detailmerkmal in auswertung
            if k == kompetenz
        )

        if not merkmale:
            continue

        gruppenpositionen.append((position, kompetenz))
        position += 1

        for detailmerkmal in merkmale:
            ergebnisse = auswertung[(kompetenz, detailmerkmal)]

            ja = sum(1 for e in ergebnisse.values() if e == "Ja")
            nein = sum(1 for e in ergebnisse.values() if e == "Nein")
            nb = sum(
                1 for e in ergebnisse.values()
                if e == "Nicht beurteilbar"
            )

            gesamt = ja + nein + nb

            if gesamt == 0:
                continue

            beschriftungen.append(detailmerkmal)
            ja_werte.append(ja)
            nb_werte.append(nb)

            ja_prozente.append(ja / gesamt * 100)
            nb_prozente.append(nb / gesamt * 100)

            positionen.append(position)
            position += 1

        position += 0.7

    fig, ax = plt.subplots(figsize=(16, 11))

    balken_ja = ax.barh(
        positionen,
        ja_werte,
        color="#555555",
        label="Ja"
    )

    balken_nb = ax.barh(
        positionen,
        nb_werte,
        left=ja_werte,
        color="#dddddd",
        edgecolor="#777777",
        hatch="///",
        label="Nicht beurteilbar"
    )

    # Beschriftungen innerhalb der Balkenabschnitte
    for i, y in enumerate(positionen):

        if ja_werte[i] > 0:
            ax.text(
                ja_werte[i] / 2,
                y,
                f"{ja_werte[i]} ({ja_prozente[i]:.1f} %)",
                ha="center",
                va="center",
                fontsize=8,
                color="white"
            )

        if nb_werte[i] > 0:
            ax.text(
                ja_werte[i] + nb_werte[i] / 2,
                y,
                f"{nb_werte[i]} ({nb_prozente[i]:.1f} %)",
                ha="center",
                va="center",
                fontsize=8,
                color="black"
            )

    # Kompetenzgruppen als Zwischenüberschriften
    for y, kompetenz in gruppenpositionen:
        ax.text(
            -0.02,
            y,
            kompetenz,
            transform=ax.get_yaxis_transform(),
            ha="right",
            va="center",
            fontweight="bold",
            fontsize=10
        )

    ax.set_yticks(positionen)
    ax.set_yticklabels(beschriftungen, fontsize=9)

    ax.set_xlabel("Anzahl der Videos")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))

    # X-Achse an der höchsten Gesamtzahl ausrichten
    max_wert = max(
        (ja + nb for ja, nb in zip(ja_werte, nb_werte)),
        default=1
    )

    ax.set_xlim(0, max_wert)

    ax.set_title(
        "Bewertung der einzelnen Detailmerkmale",
        fontsize=14,
        pad=15
    )

    ax.invert_yaxis()
    ax.legend(loc="lower right")

    ax.grid(axis="x", linestyle="--", alpha=0.3)
    ax.set_axisbelow(True)

    plt.tight_layout()

    AUSGABE_ORDNER.mkdir(exist_ok=True)

    plt.savefig(
        AUSGABE_ORDNER / "02_detailmerkmale.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()

    print("Diagramm 2 wurde erfolgreich erstellt.")

def diagramm_instrumente_erstellen():
    """Erstellt ein Ringdiagramm zur Verteilung der Instrumente."""

    verbindung = sqlite3.connect(DATENBANK)
    cursor = verbindung.cursor()

    cursor.execute("""
        SELECT instrument, COUNT(DISTINCT video_id)
        FROM video_instrumente
        GROUP BY instrument
    """)

    daten = dict(cursor.fetchall())
    verbindung.close()

    instrumente = [
        "Geige",
        "Banjo",
        "Klavier / Keyboard",
        "Gitarre",
        "Ukulele"
    ]

    werte = [daten.get(instrument, 0) for instrument in instrumente]

    # Instrumente ohne Zuordnungen ausblenden
    instrumente_mit_videos = [
        (instrument, wert)
        for instrument, wert in zip(instrumente, werte)
        if wert > 0
    ]

    if not instrumente_mit_videos:
        print("Keine Instrumentenzuordnungen vorhanden.")
        return

    instrumente = [eintrag[0] for eintrag in instrumente_mit_videos]
    werte = [eintrag[1] for eintrag in instrumente_mit_videos]

    gesamt = sum(werte)

    graustufen = ["#444444", "#666666", "#888888", "#aaaaaa", "#cccccc"]

    fig, ax = plt.subplots(figsize=(9, 7))

    ax.pie(
        werte,
        labels=None,
        colors=graustufen[:len(werte)],
        startangle=90,
        wedgeprops={"width": 0.4, "edgecolor": "white"},
        autopct=lambda prozent: (
            f"{int(round(prozent * gesamt / 100))}\n({prozent:.1f} %)"
        ),
        pctdistance=0.8,
        textprops={"fontsize": 10, "color": "white"}
    )

    # Gesamtzahl in der Mitte
    ax.text(
        0,
        0,
        f"{gesamt}\nVideos",
        ha="center",
        va="center",
        fontsize=16,
        fontweight="bold"
    )

    ax.legend(
        instrumente,
        title="Instrumente",
        loc="center left",
        bbox_to_anchor=(1, 0.5)
    )

    ax.set_title(
        "Verteilung der Instrumente",
        fontsize=14,
        pad=15
    )

    plt.tight_layout()

    AUSGABE_ORDNER.mkdir(exist_ok=True)

    plt.savefig(
        AUSGABE_ORDNER / "03_instrumente.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()

    print("Diagramm 3 wurde erfolgreich erstellt.")

def diagramm_musikrichtungen_erstellen():
    """Erstellt ein Ringdiagramm zur Verteilung der Musikrichtungen."""

    verbindung = sqlite3.connect(DATENBANK)
    cursor = verbindung.cursor()

    cursor.execute("""
        SELECT musikrichtung, COUNT(DISTINCT video_id)
        FROM video_musikrichtungen
        GROUP BY musikrichtung
    """)

    daten = dict(cursor.fetchall())
    verbindung.close()

    musikrichtungen = [
        "Bluegrass",
        "Country",
        "Folk / Traditional",
        "Klassik",
        "Jazz",
        "Blues",
        "Pop / Rock",
        "Sonstige"
    ]

    werte = [daten.get(musikrichtung, 0) for musikrichtung in musikrichtungen]

    # Musikrichtungen ohne Zuordnungen ausblenden
    musikrichtungen_mit_videos = [
        (musikrichtung, wert)
        for musikrichtung, wert in zip(musikrichtungen, werte)
        if wert > 0
    ]

    if not musikrichtungen_mit_videos:
        print("Keine Musikrichtungszuordnungen vorhanden.")
        return

    musikrichtungen = [eintrag[0] for eintrag in musikrichtungen_mit_videos]
    werte = [eintrag[1] for eintrag in musikrichtungen_mit_videos]

    gesamt = sum(werte)

    graustufen = [
        "#333333", "#505050", "#696969", "#828282",
        "#999999", "#adadad", "#c2c2c2", "#d6d6d6"
    ]

    fig, ax = plt.subplots(figsize=(9, 7))

    ax.pie(
        werte,
        labels=None,
        colors=graustufen[:len(werte)],
        startangle=90,
        wedgeprops={"width": 0.4, "edgecolor": "white"},
        autopct=lambda prozent: (
            f"{int(round(prozent * gesamt / 100))}\n({prozent:.1f} %)"
        ),
        pctdistance=0.8,
        textprops={"fontsize": 10, "color": "white"}
    )

    # Gesamtzahl in der Mitte
    ax.text(
        0,
        0,
        f"{gesamt}\nZuordnungen",
        ha="center",
        va="center",
        fontsize=16,
        fontweight="bold"
    )

    ax.legend(
        musikrichtungen,
        title="Musikrichtungen",
        loc="center left",
        bbox_to_anchor=(1, 0.5)
    )

    ax.set_title(
        "Verteilung der Musikrichtungen",
        fontsize=14,
        pad=15
    )

    plt.tight_layout()

    AUSGABE_ORDNER.mkdir(exist_ok=True)

    plt.savefig(
        AUSGABE_ORDNER / "04_musikrichtungen.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()

    print("Diagramm 4 wurde erfolgreich erstellt.")

if __name__ == "__main__":
    diagramm_kernkompetenzen_erstellen()
    diagramm_detailmerkmale_erstellen()
    diagramm_instrumente_erstellen()
    diagramm_musikrichtungen_erstellen()
