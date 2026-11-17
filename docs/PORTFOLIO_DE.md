# ProcureAI – KI-gestützte Analyse und Optimierung von Beschaffungsprozessen

## Mein Projekt

Für meine Bewerbung um eine Ausbildung zum Fachinformatiker für Daten- und Prozessanalyse habe ich einen simulierten Beschaffungsprozess untersucht. Mich hat interessiert, wie lange eine Freigabe dauert und wie man bei einer auffälligen Bestellung die einzelnen Schritte prüfen kann.

Ich habe die Daten aus SQLite in DuckDB aufbereitet, die Beziehungen geprüft und eine Oberfläche mit Streamlit aufgebaut. Python und pandas helfen mir bei der Berechnung der Kennzahlen. Mit PM4Py untersuche ich die Reihenfolge der Aktivitäten. In der Oberfläche kann ich von einer Kennzahl bis zu einer einzelnen Bestellung gehen.

## Ergebnisse und Schwierigkeiten

Für 1.598 Bestellungen konnte ich die Zeit zwischen Anlage und Freigabe messen. Der Median lag bei 68,02 Stunden. 752 Bestellungen lagen über der untersuchten Grenze von 72 Stunden. Eine solche Prozessabweichung ist ein Hinweis für eine Prüfung. Für die Bewertung brauche ich die Regeln des Betriebs.

Bei der Datenqualität gab es zwei Schwierigkeiten. Manche Rechnungen fehlen, obwohl andere Objekte auf sie verweisen. Außerdem kann eine Zahlung mit mehreren Bestellungen verbunden sein. Deshalb zähle ich Zahlungsvorgänge und Verknüpfungen getrennt. Ein langer Abstand zwischen zwei Ereignissen kann auf einen Engpass hinweisen. Seine Ursache ist in diesen Daten oft offen.

## Fragen im Vorstellungsgespräch

**Warum haben Sie dieses Projekt gewählt?** Eine Bestellung hat einen gut verständlichen Ablauf. An ihrem Beispiel lässt sich zeigen, wie aus einzelnen Zeitstempeln eine konkrete Frage zum Einkauf wird.

**Welche Technologien haben Sie verwendet?** Die Quelldaten liegen in SQLite. DuckDB speichert die geprüften Daten, Python und pandas berechnen die Kennzahlen. PM4Py hilft bei der Prozessanalyse und Streamlit zeigt die Ergebnisse im Browser.

**Was ist Process Mining?** Man untersucht anhand aufgezeichneter Ereignisse, wie ein Prozess tatsächlich abgelaufen ist. In diesem Projekt kann ich zum Beispiel sehen, welche Aktivität direkt auf eine Freigabe folgt.

**Was war die größte technische Herausforderung?** Eine Zahlung kann zu mehreren Bestellungen gehören. In jeder Bestellung soll sie sichtbar bleiben. Für die Zahl der Zahlungsvorgänge darf ihre Ereignis-ID aber nur einmal zählen.

**Wie haben Sie die Datenqualität überprüft?** Die Prüfung vergleicht die gespeicherten Tabellen mit der Quelle und kontrolliert die Verweise auf Ereignisse und Objekte. So fielen die fehlenden Rechnungs-IDs auf.

**Was haben Sie bei der Simulation gelernt?** Eine kürzere Freigabe verkürzt den gesamten Ablauf nur, wenn sich auch spätere Schritte verschieben. Das Modell zeigt, welche Zeitpunkte gleich bleiben.

**Was würden Sie als Nächstes verbessern?** Für eine Auswertung in einem Betrieb würde ich zuerst klären, welche Freigabefristen gelten und wie Teilzahlungen gekennzeichnet werden. Dann ließen sich die Auffälligkeiten besser beurteilen.

## Mündliche Vorstellung (etwa eine Minute)

„In meinem Projekt ProcureAI geht es um die Prozessanalyse im Einkauf. Ich wollte wissen, wo zwischen der Bestellung, der Freigabe und der Zahlung lange Wartezeiten auftreten. Dafür habe ich einen öffentlichen Datensatz aus einer SAP-Simulation verwendet.

Zuerst habe ich die Datenqualität geprüft. Dabei habe ich gesehen, dass einige Rechnungen fehlen und dass eine Zahlung zu mehreren Bestellungen gehören kann. Das ist wichtig, weil man sonst dieselbe Zahlung mehrfach zählt. Danach habe ich die Durchlaufzeit für verschiedene Schritte berechnet und die Ergebnisse in einem Dashboard dargestellt. Wenn ich eine Bestellung auswähle, sehe ich die Zeitpunkte und die Ereignisse, die zur Kennzahl gehören.

Zum Schluss habe ich den Ist-Prozess mit einem möglichen Soll-Prozess verglichen. In einer Simulation habe ich die Freigabe auf höchstens 48 Stunden begrenzt. Die Freigabe wurde im Modell kürzer, die späteren Schritte blieben aber am gleichen Zeitpunkt. Daraus habe ich gelernt, dass eine schnellere Freigabe allein noch keinen kürzeren Gesamtprozess garantiert.“
