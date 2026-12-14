# ProcureAI – Projektübersicht auf Deutsch

**KI-gestützte Analyse und Optimierung von Beschaffungsprozessen**

ProcureAI untersucht einen simulierten SAP-Beschaffungsprozess (*Procure-to-Pay*) im Format OCEL 2.0. Die Anwendung begleitet Bestellungen von der Anlage über die Freigabe und den Wareneingang bis zur Zahlung, verknüpft aggregierte Kennzahlen mit einzelnen Ereignisnachweisen und vergleicht beobachtete Durchlaufzeiten (*Ist-Prozess*) mit hypothetischen Szenarien (*Soll-Prozess*).

## Funktionsumfang und Architektur

1. **Datenaufnahme und Validierung**: Überträgt die schreibgeschützte OCEL-2.0-SQLite-Quelldatei unverändert in DuckDB, prüft Zeileninhalte über SHA-256-Prüfsummen und gleicht den PM4Py-Import mit der Quelle ab ([Data Ingestion](DATA_INGESTION.md), [PM4Py Compatibility](PM4PY_COMPATIBILITY.md)).
2. **Prozessanalyse und Engpässe**: Projiziert direkt verknüpfte Bestellereignisse (`purchase_order`), ermittelt Prozessvarianten, Directly-Follows-Graphen (mit PM4Py abgeglichen), Durchlaufzeiten und Übergangsengpässe ([Process Analysis](PROCESS_ANALYSIS.md), [Process Findings](PROCESS_FINDINGS.md)).
3. **Compliance- und Anomalieprüfung**: Bewertet acht deterministische, konfigurierbare Regeln getrennt nach Bestell- und Beziehungsebene und dokumentiert jede Auffälligkeit mit eindeutigen Ereignis- und Quellzeilenverweisen ([Compliance](COMPLIANCE.md), [Compliance Rules](COMPLIANCE_RULES.md)).
4. **Evidenzbasierter Prozess-Analyst**: Beantwortet strukturierte Fachfragen (auf Englisch sowie ausgewählte deutsche Einstiegsfragen) lokal und deterministisch direkt aus dem validierten DuckDB-Snapshot. Ein optionaler OpenAI-Adapter kann ergänzend zwischen vorformulierten Interpretationen wählen, ohne Kennzahlen oder Nachweise zu verändern ([AI Analyst](AI_ANALYST.md), [AI Architecture](AI_ARCHITECTURE.md)).
5. **What-If-Simulation**: Berechnet hypothetische Zeitbegrenzungen für Freigaben und Zahlungen auf Kopien im Arbeitsspeicher unter Beibehaltung geteilter Zahlungsereignisse ([Simulation](SIMULATION.md)).
6. **Interaktives Dashboard**: Sechs Streamlit-Ansichten verbinden Kennzahlen, Prozessgraphen, Compliance-Filter, Prozess-Analyst, Simulation und Datenqualität ([Dashboard](DASHBOARD.md), [Demo Guide](DEMO_GUIDE.md)).

**Verwendete Technologien:** Python 3.14, DuckDB, pandas, PM4Py, Streamlit, Plotly, Pytest, Docker und GitHub Actions.

## Zentrale Ergebnisse im Referenzdatensatz

Die folgenden Werte trennen beobachtete Log-Messungen, konfigurierte Prüfannahmen und simulierte Modellergebnisse klar voneinander:

- **Beobachteter Prozess (`Ist-Prozess`)**: Alle **1.598** direkt repräsentierten Bestellungen weisen genau eine Anlage und eine zeitlich nachfolgende Freigabe auf (`8.404` eindeutige Quellereignisse, `9.230` Ereignis-Bestell-Zuordnungen, `40` Prozessvarianten). Der Median der Freigabedauer liegt bei **68,02 Kalenderstunden** (`P90 = 187,53 h`). Der längste typische Übergang liegt zwischen Wareneingang und Zahlung (Median **99,42 h** über `1.634` aufeinanderfolgende Paare).
- **Regelbasierte Prüfung (Prüfannahmen)**: Mit der konfigurierbaren Vergleichsgrenze von `72` Stunden überschreiten **752** Bestellungen (`47,06 %`) diesen Schwellenwert. Über alle sieben bestellbezogenen Regeln entstehen **1.381** Markierungen auf **1.022** unterschiedlichen Bestellungen, darunter `234` Bestellungen mit einem Wareneingang nach einer Zahlung und `315` Bestellungen mit mehrfacher Zahlungsaktivität (`427` eindeutige Zahlungsereignisse). Solche Markierungen sind Prüfanlässe und belegen ohne betriebliche Richtlinien keinen Regelverstoß.
- **Simulierte Szenarien (`Soll-Prozess`, hypothetisch)**:
  - Eine Kappung der Freigabe auf maximal `48` Stunden verschiebt `1.031` Freigabeereignisse und senkt den Freigabe-Median auf `48,00 h`, während die Gesamtdurchlaufzeit im Median bei `364,12 h` bleibt, da nachgelagerte Zeitpunkte fixiert bleiben.
  - Ein Zahlungsziel von `24` Stunden nach Wareneingang verschiebt `935` eindeutige Zahlungsereignisse (`1.584` Bestellungen) und senkt den Median des Wareneingang-zu-Zahlung-Abstands auf `24,00 h` sowie den Median der Gesamtdurchlaufzeit von `364,12 h` auf `296,28 h`. Durch geteilte Zahlungsereignisse bleiben `494` Paare über dem Zielwert.

## Datenqualität und methodische Grenzen

- **Unvollständige Rechnungsverweise**: Im Quellgraphen verweisen `2.028` Objektbeziehungen auf `1.014` nicht registrierte Rechnungs-IDs. Status, Fälligkeit und Zahlungsabgleich dieser Rechnungen bleiben unbekannt.
- **Geteilte Zahlungsereignisse**: Eine einzelne Zahlungsausführung (`Execute Payment`) kann mehreren Bestellungen zugeordnet sein (`1.166` eindeutige Zahlungsereignisse erzeugen `1.992` Bestellverknüpfungen). Deshalb werden eindeutige Ereignis-IDs und Bestellzuordnungen strikt getrennt gezählt.
- **PM4Py-Importabgleich**: Der PM4Py-Importer lässt `489` indirekt verknüpfte Materialobjekte sowie `3.645` Objektbeziehungen (davon `1.617` mit registrierten Endpunkten) aus. DuckDB bleibt daher die maßgebliche Datengrundlage.
- **Kalenderzeit statt Arbeitsaufwand**: Alle Zeitspannen sind Kalenderstunden inklusive Wochenenden und Wartezeiten. Ursachen, verbindliche SLAs, Zahlungsverzug, Betrug oder finanzielle Einsparungen lassen sich aus den simulierten Zeitstempeln allein nicht ableiten ([AI Limitations](AI_LIMITATIONS.md)).

## Datensatz und Lizenz

Referenzdatensatz: Simulierter SAP-Purchase-to-Pay-OCEL-2.0-Datensatz von Gyunam Park und Leah Tacke, genannt Unterberg (RWTH Aachen University), veröffentlicht unter **CC BY 4.0** ([Zenodo-Eintrag](https://zenodo.org/records/8412920) · [Lizenz](https://creativecommons.org/licenses/by/4.0/)).
