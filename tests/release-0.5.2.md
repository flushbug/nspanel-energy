# Release-Tests v0.5.2

Neu in 0.5.2:

- **Geladene Energie bei Ladelimit „voll“ (#11):** Fahrzeug ohne Ladestand, Ladelimit „voll“: die
  rechte Spalte zeigt nur die geladene Energie der Sitzung (evcc `chargedEnergy`), ohne Akku und
  ohne Balken, an derselben Stelle wie beim kWh-Limit. Nur solange ein Fahrzeug angesteckt ist.
- **Geladene Energie mit einer Nachkommastelle:** „3,2 kWh“, abgerundet (bisher „3 kWh“), beim
  kWh-Limit und bei „voll“, auf Display und Webseite. Ab 100 kWh ganze kWh.
- Webseite *Status*: *Ladelimit* bei „voll“ jetzt „keins (voll), geladen 3,2 kWh“.
- **Fehlerbehebung (#10):** Webseite → *Anzeige*: jeder Haken steht wieder neben seiner Beschriftung.
- Der Fahrzeugname unter den Phasen-Blitzen ist 12 px schmaler (Platz für „44,4 kWh“).
  Das **TFT bleibt unverändert**.

Ablauf und Meldung der Ergebnisse: [TESTKONZEPT.md](TESTKONZEPT.md).

| ID | Titel | Prio |
|---|---|---|
| [T052-01](#t052-01) | Webseite: Haken neben ihrer Beschriftung | P1 |
| [T052-02](#t052-02) | Haken speichern das Richtige | P1 |
| [T052-03](#t052-03) | Geladene Energie bei „voll“ | P1 |
| [T052-04](#t052-04) | Wechsel zwischen kWh-Limit und „voll“ | P2 |
| [T052-05](#t052-05) | Abstecken bei „voll“ | P2 |
| [T052-06](#t052-06) | Webseite: Ladelimit mit geladener Energie | P3 |

---

### T052-01
**Webseite: Haken neben ihrer Beschriftung** · P1

1. Webseite → *Anzeige* im breiten Desktop-Fenster ansehen. 2. Fenster schmal ziehen bzw. am Handy öffnen.

**Erwartet:** Vier Zeilen, je ein Haken direkt links neben seinem Text: Hausakku anzeigen,
Leistung mit Nachkommastelle, Tasten tauschen, Neue Firmware … automatisch installieren. Lange
Texte brechen rechts vom Haken um, kein Haken steht allein oder mittig.

### T052-02
**Haken speichern das Richtige** · P1

1. Nur „Tasten tauschen“ umschalten, speichern, Seite neu laden. 2. Zurückschalten, speichern.

**Erwartet:** 1. Nur „Tasten tauschen“ ist geändert (Tasten auf dem Display getauscht), „automatisch
installieren“ und die anderen Haken unverändert. 2. Wieder wie vorher.

### T052-03
**Geladene Energie bei „voll“** · P1

Vorbedingung: Fahrzeug ohne Ladestand angesteckt (Corsa oder Q4), Laden möglich.
1. Rechte Taste bis „voll“, Modus Sofort, laden lassen.
2. Mehrmals ansehen und mit evcc vergleichen (geladene Energie der Sitzung).

**Erwartet:** Rechte Spalte ohne Akku und ohne Balken, nur der Text „x,y kWh“ an der Stelle, an der
beim kWh-Limit die geladene Energie steht; grau, vollständig lesbar. Wert = evcc, abgerundet auf eine
Nachkommastelle (evcc 3,27 kWh → „3,2 kWh“); am Anfang „0,0 kWh“.

### T052-04
**Wechsel zwischen kWh-Limit und „voll“** · P2

1. Während T052-03 rechte Taste auf 5 kWh (bzw. nächste Stufe). 2. Weiter bis „voll“.

**Erwartet:** 1. Akku mit grünem Balken erscheint, Text mit Nachkommastelle (z. B. „3,2 kWh“).
2. Akku verschwindet vollständig, die Zahl bleibt stehen. Keine Reste.

### T052-05
**Abstecken bei „voll“** · P2

1. Bei „voll“ mit angezeigter Energie das Fahrzeug abstecken.

**Erwartet:** Spalte, Zahl und Fahrzeugname verschwinden vollständig, keine Reste links neben der
Spalte.

### T052-06
**Webseite: Ladelimit mit geladener Energie** · P3

1. Fahrzeug ohne Ladestand, Webseite → *Status* bei 5 kWh und bei „voll“.

**Erwartet:** Bei 5 kWh: *Ladelimit* „5 kWh, geladen 3,2 kWh“. Bei voll: „keins (voll), geladen
3,2 kWh“. Wert wie auf dem Display.
