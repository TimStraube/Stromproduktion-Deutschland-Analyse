# Stromproduktion Deutschland: Analyse

Was bringen 60 Mrd. €, wenn Deutschland ab 2026 neue Kernkraftwerke baut? Und was bringt dasselbe Geld in intelligenten Stromnetzen (Smart Meter, digitale Verteilnetze, bessere Auslastung der Übertragungsleitungen, Netzbatterien)?

![Ergebnis](ergebnis.png)

Oben steht die kumulierte Stromerzeugung bzw. der zusätzlich nutzbare Ökostrom. Unten steht der abgezinste Saldo aus Nutzen minus Kosten über die Zeit. Die Linie ist das zentrale Szenario, die Fläche reicht von optimistisch bis pessimistisch.

## Ergebnis im zentralen Szenario

- Kernkraft: 4,6 GW, erster Strom 2043, rund 34 TWh pro Jahr, am Ende 22 Mrd. € Verlust.
- Intelligente Netze: ausgerollt bis 2036, rund 24 TWh pro Jahr zusätzlich nutzbarer Ökostrom, am Ende 7 Mrd. € Verlust.
- Bis 2045 liefern die Netze 336 TWh, die Kernkraft 70 TWh. Kumuliert holt die Kernkraft erst 2071 auf.

## Ausführen

```
python3 modell.py
```

Das Skript druckt die Kennzahlen aller drei Szenarien und schreibt `ergebnis.png` neu. Benötigt wird nur `matplotlib`.

## Annahmen

Alle Annahmen stehen oben in `modell.py` (`SZENARIEN` und `ANNAHMEN`) und lassen sich dort ändern. Die Baukosten der Kernkraft orientieren sich an Olkiluoto 3, Flamanville 3 und Hinkley Point C. Die Netzkosten orientieren sich an den Engpasskosten der Bundesnetzagentur (rund 3 Mrd. € pro Jahr). Es handelt sich um eine Überschlagsrechnung, keine vollständige Modellierung des Stromsystems.
