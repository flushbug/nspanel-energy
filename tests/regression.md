# Regressions-Testsuite (jedes Release)

Grundfunktionen, die in **jeder** Version funktionieren müssen. Ablauf und Meldung der
Ergebnisse: [TESTKONZEPT.md](TESTKONZEPT.md).

**Allgemeine Vorbedingungen:** Panel läuft mit der zu testenden Firmware und dem TFT des Releases,
ist im WLAN, evcc ist erreichbar. Zum Vergleich die evcc-Oberfläche auf Handy oder PC offen halten.
Webseite des Panels: `http://nspanel-garage.local` (oder IP-Adresse aus dem Router).

| ID | Titel | Prio |
|---|---|---|
| [RT-01](#rt-01) | Start nach Stromunterbrechung | P1 |
| [RT-02](#rt-02) | PV-Leistung | P1 |
| [RT-03](#rt-03) | Ladeleistung und Ladebalken | P1 |
| [RT-04](#rt-04) | Phasen-Anzeige | P2 |
| [RT-05](#rt-05) | Hausakku | P2 |
| [RT-06](#rt-06) | Fahrzeug angesteckt | P1 |
| [RT-07](#rt-07) | Fahrzeug abgesteckt | P1 |
| [RT-08](#rt-08) | Taste links: Modus weiterschalten | P1 |
| [RT-09](#rt-09) | Taste rechts: Ladelimit weiterschalten | P1 |
| [RT-10](#rt-10) | Modus in evcc geändert | P2 |
| [RT-11](#rt-11) | evcc nicht erreichbar | P2 |
| [RT-12](#rt-12) | WLAN-Unterbrechung | P2 |
| [RT-13](#rt-13) | Webseite und Status | P1 |
| [RT-14](#rt-14) | Einstellungen bleiben erhalten | P1 |
| [RT-15](#rt-15) | Display-Timeout und Wecken per Taste | P2 |
| [RT-16](#rt-16) | Darstellung vollständig | P2 |
| [RT-17](#rt-17) | Dauerbetrieb 48 Stunden | P1 |

---

### RT-01
**Start nach Stromunterbrechung** · P1

1. Panel stromlos machen (Sicherung oder Stecker), 10 s warten, wieder einschalten.

**Erwartet:** Nach spätestens 30 s zeigt das Display die normale Anzeige mit aktuellen Werten
(kein Einrichtungsbildschirm, kein Hotspot). Der Modus stimmt mit evcc überein.

### RT-02
**PV-Leistung** · P1

1. PV-Leistung oben auf dem Panel mit der Anzeige in evcc vergleichen, zweimal im Abstand von einigen Minuten.

**Erwartet:** Wert in kW mit einer Nachkommastelle (Standard; ab 20 kW ohne), gelb; entspricht evcc (Abweichung nur
durch die Abfrage alle ~2 s). Nachts bzw. ohne Erzeugung 0,0 kW. Mit abgeschalteter Nachkommastelle
ganze kW, unter 1 kW mit einer Nachkommastelle, ohne Erzeugung 0 kW.

### RT-03
**Ladeleistung und Ladebalken** · P1

Vorbedingung: Fahrzeug angesteckt, ein Ladevorgang ist möglich.
1. Während des Ladens Ladeleistung und Ladebalken ansehen.
2. Laden beenden (Modus *Aus* oder Fahrzeug voll) und erneut ansehen.

**Erwartet:** 1. Ladeleistung grün, entspricht evcc; Wallbox-Symbol grün; der grüne Balken ist
ungefähr so lang wie Ladeleistung ÷ Vollausschlag (Standard 22 kW, also halb voll bei 11 kW).
2. Ladeleistung grau mit 0,0 kW (ohne Nachkommastelle: 0 kW), Balken leer, Wallbox-Symbol grau.

### RT-04
**Phasen-Anzeige** · P2

1. Während des Ladens die drei Blitze unter dem Ladebalken mit den aktiven Phasen in evcc vergleichen.

**Erwartet:** Gefüllte Blitze = Anzahl aktiver Phasen (1 oder 3); ohne Laden alle Blitze leer.

### RT-05
**Hausakku** · P2

1. Linke Spalte (Akku, Haus-Symbol, Prozent) mit dem Hausakku in evcc vergleichen.
2. Falls kein Hausakku vorhanden: prüfen, dass die linke Spalte leer ist.

**Erwartet:** Prozentwert wie in evcc; Füllung rot unter 20 %, gelb unter 50 %, sonst grün.
Ohne Hausakku (oder mit Einstellung *Hausakku anzeigen* aus) bleibt die linke Spalte leer.

### RT-06
**Fahrzeug angesteckt** · P1

1. Fahrzeug anstecken, warten bis evcc es erkannt hat.

**Erwartet:** Rechte Spalte erscheint mit Akku, Auto-Symbol und Ladestand in % (wie in evcc, Farben
wie bei RT-05). Unter den Phasen-Blitzen steht der Fahrzeugname aus evcc. Liefert evcc keinen
Ladestand, bleibt die rechte Spalte leer, der Name wird trotzdem angezeigt.

### RT-07
**Fahrzeug abgesteckt** · P1

1. Fahrzeug abstecken.

**Erwartet:** Innerhalb weniger Sekunden verschwinden rechte Spalte und Fahrzeugname
vollständig (keine Reste, kein alter Ladestand).

### RT-08
**Taste links: Modus weiterschalten** · P1 (ab 0.4.0)

Vorbedingung: Modus *Aus*.
1. Linke Taste einmal drücken. 2. Noch einmal drücken. 3. Noch einmal drücken.

**Erwartet:** 1. Sofort *Smart* (blau), 2. *Sofort* (rot), 3. wieder *Aus* (grau). Die Anzeige
springt nach dem Drücken **nicht** kurz auf den alten Modus zurück. evcc zeigt jeweils den
entsprechenden Modus.

### RT-09
**Taste rechts: Ladelimit weiterschalten** · P1 (ab 0.4.0)

Vorbedingung: Fahrzeug angesteckt.
1. Rechte Taste so oft drücken, bis die Stufen einmal durchlaufen sind; nach jedem Druck Panel
   (Feld *Ladelimit*) und evcc (Ladelimit des Ladepunkts) vergleichen.
2. Am Ende das gewünschte Limit wieder einstellen.

**Erwartet:** Jeder Druck schaltet eine Stufe weiter (Standard: 50 … 100 % bzw. 5, 10, 20, 30,
40 kWh, voll), nach der letzten Stufe wieder die erste. evcc folgt jeweils, die Anzeige springt
nicht kurz zurück. Der Modus ändert sich dabei nicht. Die Relais des Panels klicken nicht.

### RT-10
**Modus in evcc geändert** · P2

1. Modus in der evcc-Oberfläche ändern (z. B. auf *Sofort*).

**Erwartet:** Das Panel zeigt den neuen Modus nach spätestens etwa 5 Sekunden.

### RT-11
**evcc nicht erreichbar** · P2

1. evcc kurz stoppen bzw. den evcc-Rechner vom Netz nehmen (nur wenn das gefahrlos möglich ist).
2. evcc wieder starten.

**Erwartet:** 1. Im Modus-Feld erscheint rot `evcc?`, das Panel bleibt bedienbar und hängt nicht.
2. Nach dem Start von evcc kehrt die normale Anzeige ohne Neustart des Panels zurück.

### RT-12
**WLAN-Unterbrechung** · P2

1. Router bzw. Access Point neu starten.

**Erwartet:** Nach Rückkehr des WLANs verbindet sich das Panel innerhalb von etwa 2 Minuten
selbst wieder und zeigt aktuelle Werte. Bleibt das WLAN länger weg, darf der Hotspot
`NSPanelGarage-…` erscheinen; nach Rückkehr des WLANs verbindet sich das Panel wieder.

### RT-13
**Webseite und Status** · P1

1. Webseite des Panels öffnen.

**Erwartet:** Seite lädt (ggf. Anmeldung mit Benutzer `admin`); im Bereich *Status*: evcc
„verbunden“, PV-Leistung, Ladeleistung, Modus, Fahrzeug und Hausakku wie auf dem Display.
Im Bereich *Updates*: *Installiert* = Version des getesteten Releases. Im Bereich *Anzeige* steht
jeder Haken direkt links neben seiner Beschriftung, eine Zeile je Haken (auch im breiten Fenster).

### RT-14
**Einstellungen bleiben erhalten** · P1

1. Auf der Webseite eine harmlose Einstellung ändern (z. B. *Helligkeit (%)* von 80 auf 60), speichern.
2. Panel über *Gerät → Neustart* neu starten.
3. Einstellung prüfen und wieder auf den alten Wert setzen.

**Erwartet:** Die Helligkeit ändert sich sichtbar; nach dem Neustart ist der geänderte Wert noch
gespeichert. WLAN- und evcc-Einstellungen sind unverändert.

### RT-15
**Display-Timeout und Wecken per Taste** · P2

1. *Display aus nach (s)* auf 30 setzen, speichern, 30 s warten.
2. Die linke Taste drücken.
3. Nochmals die linke Taste drücken. 4. Einstellung wieder auf den gewohnten Wert (0 = immer an) setzen.

**Erwartet:** 1. Display geht aus. 2. Display geht an, der Modus ändert sich **nicht**.
3. Jetzt ändert sich der Modus wie in RT-08.

### RT-16
**Darstellung vollständig** · P2

1. Display bei verschiedenen Zuständen ansehen (Laden, kein Laden, mit/ohne Fahrzeug) – Foto im Testlauf anhängen.

**Erwartet:** Alle Texte vollständig lesbar, nichts abgeschnitten (auch nicht am rechten Rand
hinter dem Rahmen), keine Reste alter Werte, Umlaute korrekt.

### RT-17
**Dauerbetrieb 48 Stunden** · P1

1. Panel nach dem Update 48 Stunden normal benutzen.

**Erwartet:** Kein Hängen, kein dunkles Display (außer gewolltem Timeout), keine falschen oder
eingefrorenen Werte, keine ungewollten Neustarts.
