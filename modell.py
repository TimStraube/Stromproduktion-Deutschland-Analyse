#!/usr/bin/env python3
"""Vergleichsmodell: 60 Mrd. EUR in neue Kernkraftwerke vs. in intelligente Stromnetze.

Alle Annahmen stehen in ANNAHMEN bzw. SZENARIEN und sind bewusst grob gehalten.
Aufruf: python3 modell.py  -> druckt die Kennzahlen und schreibt ergebnis.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

BUDGET = 60e9          # EUR, gleiches Budget fuer beide Optionen
START = 2026
ENDE = 2085            # Betrachtungshorizont (inkl.)
ZINS = 0.05            # realer Diskontsatz

# Szenarien: optimistisch / zentral / pessimistisch (jeweils aus Sicht der Option)
SZENARIEN = {
    "opt": dict(
        kkw_kosten_kw=9_000,      # EUR/kW inkl. Bauzinsen (Olkiluoto-3-Niveau)
        kkw_baustart=2031,        # nach Atomgesetz-Aenderung, Standort, Genehmigung
        kkw_bauzeit=8,            # Jahre bis erster Block am Netz
        kkw_cf=0.90,              # Arbeitsausnutzung
        sg_twh_voll=30.0,         # zusaetzlich nutzbar gemachte EE-Energie TWh/a
        sg_redispatch=1.5e9,      # vermiedene Engpasskosten EUR/a
        sg_netzausbau=2.5e9,      # vermiedener konventioneller Netzausbau EUR/a
        sg_spitzenlast_gw=12.0,   # vermiedene Backup-Kraftwerksleistung GW
        sg_ausrollen=8,           # Jahre, bis das Portfolio komplett ausgerollt ist
    ),
    "zent": dict(
        kkw_kosten_kw=13_000,     # zwischen Flamanville 3 und Hinkley Point C
        kkw_baustart=2032,
        kkw_bauzeit=11,
        kkw_cf=0.85,
        sg_twh_voll=24.0,
        sg_redispatch=1.2e9,
        sg_netzausbau=2.0e9,
        sg_spitzenlast_gw=10.0,
        sg_ausrollen=10,
    ),
    "pess": dict(
        kkw_kosten_kw=17_000,     # Hinkley Point C / Vogtle-Niveau
        kkw_baustart=2034,
        kkw_bauzeit=14,
        kkw_cf=0.80,
        sg_twh_voll=15.0,
        sg_redispatch=0.8e9,
        sg_netzausbau=1.2e9,
        sg_spitzenlast_gw=6.0,
        sg_ausrollen=13,
    ),
}

ANNAHMEN = dict(
    kkw_blockgroesse_gw=1.6,      # EPR-Klasse
    kkw_versatz_jahre=1,          # Folgebloecke je 1 Jahr spaeter
    kkw_betrieb_eur_mwh=30.0,     # Betrieb, Brennstoff, Rueckstellungen
    wert_kkw_eur_mwh=70.0,        # Marktwert Grundlaststrom
    wert_ee_eur_mwh=60.0,         # Wert sonst abgeregelter/verschenkter EE-Energie
    wert_gesicherte_leistung=60_000.0,   # EUR/MW/a (vermiedenes Gaskraftwerk)
    sg_lebensdauer_min=12,        # Lebensdauer der Komponenten streut gleichmaessig
    sg_lebensdauer_max=24,        # zwischen min und max (Mittel 18 Jahre)
    sg_reinvest_faktor=0.8,       # Reinvestition guenstiger (Lernkurve)
    sg_opex_anteil=0.015,         # Betriebskosten pro Jahr, Anteil am Capex
    sg_start=2027,
)

# Verdraengte CO2-Intensitaet (g/kWh): sinkt mit dem Kohleausstieg und
# Richtung Klimaneutralitaet 2045. Bewusst vereinfachte Annahme.
def co2_faktor(jahr):
    stuetz = [(2026, 400), (2030, 330), (2035, 220), (2040, 130), (2045, 50), (2085, 30)]
    for (j0, v0), (j1, v1) in zip(stuetz, stuetz[1:]):
        if j0 <= jahr <= j1:
            return v0 + (v1 - v0) * (jahr - j0) / (j1 - j0)
    return stuetz[-1][1]


def ausgerollt(s, jahr):
    """Anteil des Smart-Grid-Portfolios, der Ende des Jahres installiert ist (S-Kurve)."""
    x = min(1.0, max(0.0, (jahr - ANNAHMEN["sg_start"] + 1) / s["sg_ausrollen"]))
    return 3 * x**2 - 2 * x**3


def sg_investitionen(s):
    """Investitionen ins Smart-Grid-Portfolio je Jahr inkl. laufendem Ersatz.

    Erstinvestition gleichmaessig ueber die Bauphase. Jede Komponente faellt nach
    einer Lebensdauer zwischen min und max aus (gleichverteilt) und wird dann zu
    sg_reinvest_faktor der Ursprungskosten ersetzt. Ersatz wird wieder ersetzt.
    """
    a = ANNAHMEN
    dauern = range(a["sg_lebensdauer_min"], a["sg_lebensdauer_max"] + 1)
    bestand = {}   # ersetzter Bestand je Jahr, in Ursprungskosten
    ausgaben = {}
    for jahr in range(START, ENDE + 1):
        neu = BUDGET * (ausgerollt(s, jahr) - ausgerollt(s, jahr - 1))
        ersatz = bestand.get(jahr, 0.0)
        ausgaben[jahr] = neu + a["sg_reinvest_faktor"] * ersatz
        for d in dauern:
            bestand[jahr + d] = bestand.get(jahr + d, 0.0) + (neu + ersatz) / len(dauern)
    return ausgaben


def rechne(s):
    a = ANNAHMEN
    gw = BUDGET / (s["kkw_kosten_kw"] * 1e6)          # EUR/kW * 1e6 = EUR/GW
    n_bloecke = gw / a["kkw_blockgroesse_gw"]
    inbetrieb = s["kkw_baustart"] + s["kkw_bauzeit"]
    # Bloecke (auch Bruchteil des letzten) gehen gestaffelt ans Netz
    bloecke = []
    rest = n_bloecke
    i = 0
    while rest > 1e-9:
        anteil = min(1.0, rest)
        bloecke.append((inbetrieb + i * a["kkw_versatz_jahre"], anteil * a["kkw_blockgroesse_gw"]))
        rest -= anteil
        i += 1
    letzter = bloecke[-1][0]

    zeilen = []
    npv = dict(kkw_kosten=0.0, kkw_nutzen=0.0, sg_kosten=0.0, sg_nutzen=0.0,
               kkw_mwh=0.0, sg_mwh=0.0, kkw_zusatz=0.0, sg_zusatz=0.0)
    kum = dict(kkw_twh=0.0, sg_twh=0.0, kkw_co2=0.0, sg_co2=0.0)
    erst_ueberholt = None
    sg_ausgaben = sg_investitionen(s)
    for jahr in range(START, ENDE + 1):
        df = 1 / (1 + ZINS) ** (jahr - START)

        # --- Kernkraft ---
        gw_am_netz = sum(g for j, g in bloecke if jahr >= j)
        kkw_twh = gw_am_netz * 8.76 * s["kkw_cf"]
        bauj = range(s["kkw_baustart"], letzter)
        kkw_capex = BUDGET / len(bauj) if jahr in bauj else 0.0
        kkw_opex = kkw_twh * 1e6 * a["kkw_betrieb_eur_mwh"]
        kkw_nutzen = kkw_twh * 1e6 * a["wert_kkw_eur_mwh"] + gw_am_netz * 1e3 * a["wert_gesicherte_leistung"] * 0.9

        # --- Smart Grid ---
        hochlauf = (ausgerollt(s, jahr - 1) + ausgerollt(s, jahr)) / 2   # Mittel ueber das Jahr
        sg_twh = s["sg_twh_voll"] * hochlauf
        sg_capex = sg_ausgaben.get(jahr, 0.0)
        sg_opex = BUDGET * a["sg_opex_anteil"] * hochlauf
        sg_nutzen = hochlauf * (
            sg_twh / max(hochlauf, 1e-9) * 1e6 * a["wert_ee_eur_mwh"]
            + s["sg_redispatch"] + s["sg_netzausbau"]
            + s["sg_spitzenlast_gw"] * 1e3 * a["wert_gesicherte_leistung"]
        ) if hochlauf > 0 else 0.0

        npv["kkw_kosten"] += df * (kkw_capex + kkw_opex)
        npv["kkw_nutzen"] += df * kkw_nutzen
        npv["sg_kosten"] += df * (sg_capex + sg_opex)
        npv["sg_nutzen"] += df * sg_nutzen
        # fuer Kosten je MWh: diskontierte Energie und Nutzen ausser Energie
        npv["kkw_mwh"] += df * kkw_twh * 1e6
        npv["sg_mwh"] += df * sg_twh * 1e6
        npv["kkw_zusatz"] += df * (kkw_nutzen - kkw_twh * 1e6 * a["wert_kkw_eur_mwh"])
        npv["sg_zusatz"] += df * (sg_nutzen - sg_twh * 1e6 * a["wert_ee_eur_mwh"])

        cf = co2_faktor(jahr)
        kum["kkw_twh"] += kkw_twh
        kum["sg_twh"] += sg_twh
        kum["kkw_co2"] += kkw_twh * cf / 1000     # TWh * g/kWh = Mt / 1000 ... -> Mt
        kum["sg_co2"] += sg_twh * cf / 1000
        if erst_ueberholt is None and kum["kkw_twh"] > kum["sg_twh"]:
            erst_ueberholt = jahr
        zeilen.append((jahr, kkw_twh, sg_twh, kum["kkw_twh"], kum["sg_twh"], kum["kkw_co2"], kum["sg_co2"],
                       (npv["kkw_nutzen"] - npv["kkw_kosten"]) / 1e9, (npv["sg_nutzen"] - npv["sg_kosten"]) / 1e9))

    def kum_bis(j, idx):
        return next(z[idx] for z in zeilen if z[0] == j)

    return dict(
        gw=gw, n_bloecke=n_bloecke, inbetrieb=inbetrieb, letzter=letzter,
        kkw_twh_voll=gw * 8.76 * s["kkw_cf"],
        lcoe=(s["kkw_kosten_kw"] * annuitaet(ZINS, 40)) / (8.76 * s["kkw_cf"]) + a["kkw_betrieb_eur_mwh"],
        zeilen=zeilen, npv=npv, ueberholt=erst_ueberholt,
        kkw_2035=kum_bis(2035, 3), sg_2035=kum_bis(2035, 4),
        kkw_2045=kum_bis(2045, 3), sg_2045=kum_bis(2045, 4),
        kkw_co2_2045=kum_bis(2045, 5), sg_co2_2045=kum_bis(2045, 6),
        kkw_co2_2085=kum_bis(2085, 5), sg_co2_2085=kum_bis(2085, 6),
        kkw_2085=kum_bis(2085, 3), sg_2085=kum_bis(2085, 4),
    )


def annuitaet(i, n):
    return i * (1 + i) ** n / ((1 + i) ** n - 1)


KKW = "#f47230"
SG = "#257de0"
TEXT = "#1f1f1f"
TEXT2 = "#6b6b6b"
GRID = "#e6e6e6"


def de(x):
    return f"{x:,.0f}".replace(",", ".")


def als_tabelle(zeilen):
    namen = ("jahr", "kkw", "sg", "kkwkum", "sgkum", "kkwco2", "sgco2", "kkwsaldo", "sgsaldo")
    return [dict(zip(namen, z)) for z in zeilen]


def stil(ax, achse):
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color("#bdbdbd")
    ax.tick_params(colors=TEXT2, labelsize=9.5)
    ax.grid(axis=achse, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def energie(ax, daten, z):
    stil(ax, "y")
    jahre = [r["jahr"] for r in daten["zent"]]
    for key, farbe, name in (("sgkum", SG, "Intelligente Netze"), ("kkwkum", KKW, "Neue Kernkraftwerke")):
        reihen = [[r[key] for r in daten[n]] for n in SZENARIEN]
        ax.fill_between(jahre, [min(w) for w in zip(*reihen)], [max(w) for w in zip(*reihen)],
                        color=farbe, alpha=0.15, linewidth=0)
        ax.plot(jahre, [r[key] for r in daten["zent"]], color=farbe, linewidth=2.2, label=name)

    ax.axvline(2045, color="#9e9e9e", linewidth=1, linestyle=(0, (4, 3)))
    ax.text(2045.6, 1900, "2045", color=TEXT2, fontsize=9.5)
    for wert, farbe, dx, ha, va in ((z["sg_2045"], SG, -12, "right", "bottom"),
                                    (z["kkw_2045"], KKW, 10, "left", "bottom")):
        ax.plot([2045], [wert], "o", color=farbe, markersize=8, markeredgecolor="white",
                markeredgewidth=2, zorder=5)
        ax.annotate(f"{de(wert)} TWh", (2045, wert), xytext=(dx, 6), textcoords="offset points",
                    ha=ha, va=va, color=TEXT, fontsize=10, fontweight="bold")

    j = z["ueberholt"]
    y = next(r["kkwkum"] for r in daten["zent"] if r["jahr"] == j)
    ax.plot([j], [y], "o", color=TEXT, markersize=7, markeredgecolor="white", markeredgewidth=2, zorder=5)
    ax.annotate(str(j), (j, y), xytext=(0, 14), textcoords="offset points", ha="center",
                color=TEXT, fontsize=10, fontweight="bold")

    ax.set_xlim(2026, 2085)
    ax.set_ylim(0, 2400)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: de(v)))
    ax.set_ylabel("Strom kumuliert [TWh]", color=TEXT2, fontsize=10)
    ax.legend(loc="upper left", frameon=False, fontsize=10, labelcolor=TEXT)
    ax.set_title("Stromerzeugung", loc="left", fontsize=12, color=TEXT, fontweight="bold")


def phasen(ax, y, abschnitte, farbe):
    """Zeitleiste unter den Kurven: (von, bis, Text, Deckkraft) je Abschnitt."""
    for von, bis, text, alpha in abschnitte:
        ax.add_patch(matplotlib.patches.Rectangle((von, y - 2.4), bis - von, 4.8, facecolor=farbe,
                                                  alpha=alpha, edgecolor="white", linewidth=2))
        ax.text((von + bis) / 2, y, text, ha="center", va="center", fontsize=9,
                color="white" if alpha > 0.6 else TEXT)


def kosten_nutzen(ax, daten, z, s):
    stil(ax, "y")
    jahre = [r["jahr"] for r in daten["zent"]]
    ax.axhline(0, color="#9e9e9e", linewidth=1)
    for key, farbe in (("sgsaldo", SG), ("kkwsaldo", KKW)):
        reihen = [[r[key] for r in daten[n]] for n in SZENARIEN]
        ax.fill_between(jahre, [min(w) for w in zip(*reihen)], [max(w) for w in zip(*reihen)],
                        color=farbe, alpha=0.15, linewidth=0)
        zent = [r[key] for r in daten["zent"]]
        ax.plot(jahre, zent, color=farbe, linewidth=2.2)
        ax.annotate(f"{abs(zent[-1]):.0f} Mrd. € " + ("Verlust" if zent[-1] < 0 else "Gewinn"), (jahre[-1], zent[-1]),
                    xytext=(6, 0), textcoords="offset points", ha="left", va="center",
                    color=TEXT, fontsize=10, fontweight="bold")
    ax.text(2027, 1.5, "Nutzen größer als Kosten", color=TEXT2, fontsize=9, va="bottom")

    # Was die Kosten treibt: Phasen im zentralen Szenario
    a = ANNAHMEN
    sg_bau_ende = a["sg_start"] + s["sg_ausrollen"]
    phasen(ax, -56, [
        (2027, s["kkw_baustart"], "Planung", 0.35),
        (s["kkw_baustart"], z["inbetrieb"], "Bau, kein Strom", 0.9),
        (z["inbetrieb"], ENDE, "Betrieb: Erlöse zahlen Bau langsam ab", 0.55),
    ], KKW)
    phasen(ax, -63, [
        (a["sg_start"], sg_bau_ende, "Ausrollen", 0.9),
        (sg_bau_ende, ENDE, "Betrieb, Technik wird laufend ersetzt", 0.45),
    ], SG)
    ax.set_ylim(-67, 20)
    ax.set_yticks(range(-50, 21, 10))
    ax.set_xlim(2026, 2085)
    ax.set_ylabel("Nutzen minus Kosten,\nabgezinst [Mrd. €]", color=TEXT2, fontsize=10)
    ax.set_xlabel("Jahr", color=TEXT2, fontsize=10)
    ax.set_title("Kosten und Nutzen", loc="left", fontsize=12, color=TEXT, fontweight="bold")


def main():
    erg = {n: rechne(s) for n, s in SZENARIEN.items()}
    for name, r in erg.items():
        n = r["npv"]
        print(f"[{name}] {r['gw']:.1f} GW KKW ab {r['inbetrieb']}, {r['kkw_twh_voll']:.0f} TWh/a, "
              f"LCOE {r['lcoe']:.0f} EUR/MWh | kum. 2045: KKW {r['kkw_2045']:.0f} vs SG {r['sg_2045']:.0f} TWh | "
              f"KKW holt kumuliert auf: {r['ueberholt']} | Barwert-Saldo KKW "
              f"{(n['kkw_nutzen']-n['kkw_kosten'])/1e9:.0f} / SG {(n['sg_nutzen']-n['sg_kosten'])/1e9:.0f} Mrd")

    daten = {n: als_tabelle(r["zeilen"]) for n, r in erg.items()}
    fig, (oben, unten) = plt.subplots(2, 1, figsize=(10, 9.5), dpi=160)
    energie(oben, daten, erg["zent"])
    kosten_nutzen(unten, daten, erg["zent"], SZENARIEN["zent"])
    fig.suptitle("60 Mrd. € in neue Kernkraftwerke oder intelligente Netze",
                 x=0.02, y=0.99, ha="left", fontsize=14, color=TEXT, fontweight="bold")
    fig.text(0.02, 0.958, "Linie: zentrales Szenario. Fläche: optimistisch bis pessimistisch.",
             ha="left", fontsize=9.5, color=TEXT2)
    fig.tight_layout(rect=(0, 0, 1, 0.965), h_pad=3)
    fig.savefig(Path(__file__).parent / "ergebnis.png")
    print("geschrieben: ergebnis.png")


if __name__ == "__main__":
    main()
