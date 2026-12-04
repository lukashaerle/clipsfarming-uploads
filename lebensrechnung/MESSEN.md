# Messen und Lernen (Lebensrechnung, seit 05.12.2026)

Gilt für die tägliche Tagesreview, die `lebensrechnung/tipps.json` schreibt. Gemessen wird mit den Zahlen in
`lebensrechnung/stats/`; beworbene Aufrufe (`hooks.json` → `beworben`) zählen nie mit.

1. **Vergleichen nach Serie und Hook-Punkten.** Videos mit `"regeln": 2` in der Spec gehören zu einer Serie (`serie.name`) und
   haben Hook-Punkte (`python3 -I remotion/scripts/lr/hookcheck.py "<erster Satz>"`). Die Tagesreview vergleicht den Schnitt
   je Serie und je Hook-Punktband (70–84, 85–100) über Videos, die mindestens 48 h online sind; Videos vor den Regeln v2 bilden
   die Gruppe „alt“. Unter 3 Videos je Gruppe: „noch zu wenig Daten“.
2. **Treffer = mindestens 3× Median.** Liegt ein Video (≥ 48 h online, Summe TikTok + Instagram + YouTube) bei mindestens dem
   Dreifachen des Medians der letzten 10 Videos, ist es ein Treffer. Der Tipp des Abends ist dann: eine **Folge mit derselben
   Formel** (gleiche Serie, gleicher Hook-Aufbau, gleiches Objekt im Cover, neues Thema aus dem Wochenplan). Dieser Tipp geht vor.
3. **Drei Flops in Folge = Formel pausieren.** Liegen die letzten drei Videos einer Serie jeweils unter der Hälfte des Medians,
   ist der Tipp: diese Serie eine Woche pausieren (die Skripte-Routine nimmt dann die anderen Serien).
4. **Nur eine Änderung pro Woche.** Höchstens ein Tipp pro Kalenderwoche darf den Aufbau ändern (Hook-Form, Länge, Bitte, Bild,
   Serie). An den übrigen Abenden ist der Tipp ein Treffer-Nachfolger (Punkt 2) oder `"status": "beobachten"` mit kurzer
   Begründung, damit sich Wirkungen nicht überlagern. In `tipps.json` bekommt ein Aufbau-Tipp `"art": "aenderung"`.
5. **Themen-Punkte prüfen.** Wer einen neuen Wochenplan schreibt, gibt jedem Thema die Themen-Punkte aus `SKRIPTE.md`
   (mindestens 8/10) und nimmt Treffer-Themen als Vorbild.
