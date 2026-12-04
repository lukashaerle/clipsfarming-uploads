# Skripte schreiben (Lebensrechnung)

Ein Video ist eine Datei `remotion/videos/<id>/spec.json` (Typen: `remotion/src/lr/spec.ts`). `<id>` = dreistellige laufende
Nummer + Kurzname, z. B. `011-buecher`. Beispiele: alle vorhandenen `remotion/videos/*/spec.json`.

## Woher die Inhalte kommen
- Nur aus `lebensrechnung/themen/wochenplan-*.md`: Hook, Kernaussage, Zahlen mit Quellen, Bildideen, Schlusssatz, Hinweise.
  Keine eigenen Zahlen, keine Recherche. Was im Plan als (a) Rechnung steht, als Annahme mit „wenn“ formulieren.
- Welche Themen schon verbraucht sind, steht in `lebensrechnung/themen/verbraucht.json` (Arbeitstitel → id). Nimm die nächsten
  unverbrauchten Themen in der Reihenfolge des Plans; A-Themen auf 12:30, B-Themen auf 19:00, wenn möglich.
- **Tipps aus der Tagesreview:** Vor dem Schreiben `lebensrechnung/tipps.json` lesen. Jeden Tipp mit `"status": "offen"` im nächsten
  neuen Skript umsetzen (Hook-Typ, Aufbau, Länge, Schlusssatz, Posttext …), soweit er zu den Regeln hier passt; Zahlen und Quellen
  kommen trotzdem nur aus dem Wochenplan. Danach beim Tipp `"status": "umgesetzt"` und `"video": "<id>"` setzen. Passt ein Tipp nicht
  zu den Regeln, `"status": "verworfen"` mit kurzem `"grund"`. Schon produzierte Videos nicht ändern. Tipps mit
  `"status": "beobachten"` nicht umsetzen. Wie die Tipps entstehen (Treffer-Regel, Pausen, eine Änderung pro Woche): `MESSEN.md`.
- Gehen die unverbrauchten Themen zur Neige (weniger als 4), schreibe trotzdem, was geht, und melde es (siehe Routine).

## Aufbau (Punch-Stil, seit 21.11.2026 Standard für alle neuen Videos)
Vorbild: `remotion/videos/007-aufschieben/spec.json`. Lies es ganz, bevor du schreibst. Weitere Beispiele im selben Stil:
`008-17-stunden-wach` (Studie mit Einordnung), `013-zeit-schlaegt-betrag` (`rise` mit Grenzlinie, `note`, ausgeschriebene Zahlen). Ältere Specs mit `"style": "action"`
sind kein Vorbild mehr.
- Spec beginnt mit `"style": "punch"`. Kein `accent` setzen (Standard ist Gelb).
- **12–14 Szenen**, jede mit **einem kurzen Satz** (höchstens ~50 Zeichen). Sprechtext gesamt **430–520 Zeichen** (≈ 30–35 s).
- **Keine Überschriften:** in jeder Szene `"head": ""`. Den Satz tragen die Untertitel (Wort für Wort, automatisch aus `vo`),
  die Grafik zeigt nur die Zahl oder das Bild dazu.
- **Szene 1 = Hook.** Ihr erstes Bild ist das Vorschaubild. Wie der Hook entsteht, steht unter „Regeln v2“ (Hook-Check statt
  Hook-Typ-Wechsel; `hooks.json` wird nicht mehr gezählt). Szene 2 löst sofort auf („Am Ende kostet es 15 Stunden.“, „Von wegen. …“).
- **`statement`-Szenen sind Schrift im Takt der Stimme:** die `lines` enthalten **genau die Wörter von `vo`**, in derselben
  Reihenfolge und Schreibweise (jedes Wort erscheint, wenn es gesprochen wird). 2–3 Zeilen, je Zeile 7–18 Zeichen: jede Zeile
  wird auf dieselbe Breite gezogen, kurze Zeilen werden also groß. Die Kernaussage mit `*…*` markieren, das darf mehrere
  Wörter umfassen: `["Aufschieben", "kostet heute", "nur *2 Minuten.*"]`. Höchstens 5 statements pro Video (Hook, Auflösung,
  eine Wende, Schlusssatz, Schleifen-Satz).
- **Ein Bruch:** genau eine `statement`-Szene im letzten Drittel (die Wende oder Kernaussage) bekommt `"invert": true`
  (ganzes Bild in der Signalfarbe).
- **Steigerung zeigen:** Wenn Werte wachsen oder sich vergleichen lassen, nimm ein `rise`-Diagramm über 3–5 Szenen: alle Szenen
  tragen dieselben `bars`, `show` zählt 1, 2, 3 … hoch, der neue Balken wächst, wenn seine Zahl gesprochen wird. Mit `limit`
  eine Grenzlinie, die der letzte Balken durchbricht („Ein Tag hat 24 h“). Diese Szenen dürfen direkt aufeinander folgen.
- **Schlüsselwort:** Das Bild zoomt auf die letzte Zahl des Satzes (bei statements auf das erste markierte Wort). Deshalb:
  **eine wichtige Zahl pro Satz, möglichst am Ende.** Soll es ein anderes Wort sein: `"key": "<Wortanfang>"` in der Szene.
- Ist die wichtige Zahl ausgeschrieben („achtundvierzigtausend“), setze `"key": "achtund"` (Wortanfang), sonst zoomt das Bild
  auf eine frühere Ziffer. Das `cap` dazu hat am besten gleich viele Wörter wie `vo`, dann laufen die Untertitel genau mit.
- Ruht die ganze Rechnung auf einer Annahme (Zins, Preis), setze oben in der Spec `"note": "angenommen: 5 % pro Jahr"`
  (höchstens ~30 Zeichen): die Zeile steht dann dauerhaft klein im Bild.
- `"hold": 0.25` (höchstens 0.5) an einer Szene = Atempause danach. Nur nach dem Hook-Paar (Szene 2) und nach dem Höhepunkt,
  zusammen höchstens 1 Sekunde.
- **Schleife (Pflicht):** Die letzte Szene ist ein kurzer `statement`-Satz, der mit Doppelpunkt endet und in den ersten Satz
  zurückführt („Und denk dran:“, „Und merk dir:“, „Denn eins bleibt:“). Das Video endet ohne Ausblenden und beginnt sofort neu.
  Lies den letzten und den ersten Satz hintereinander: es muss wie ein Satz klingen. Die Szene davor ist der Schlusssatz
  (eine Aufforderung für heute) als `statement` mit `chip` (Frage für die Kommentare, höchstens 28 Zeichen).
- Ziffern dürfen Ziffern bleiben (die Stimme liest „5:42 Uhr“, „3000“, „0,5 Promille“ richtig). **Nie eine Ziffer direkt vor
  dem Punkt am Satzende** („schon 6.“ wird als „sechste“ gelesen): immer mit Einheit, „schon 6 Stunden.“ Zahlen mit
  Tausenderpunkt ab 10.000 ausschreiben („zehntausendachtzig“) und dann `"cap": "<Satz mit Ziffern>"` setzen, damit die
  Untertitel Ziffern zeigen.
- Ruhig im Inhalt (kein Vorwurf, keine Gesundheitsversprechen), aber im Ton direkt und lebendig. Du-Form.
- **Kein Tod, kein Lebensende (seit 21.11.):** TikTok stufte „360 Tage mit deinen Eltern“ als „sensibles Thema“ ein (nicht für den Für dich-Feed). Nie Sterben, Tod, Lebenserwartung als Endpunkt, „bleiben nur noch“, „mehr nicht“, „wenn deine Eltern 85 werden“. Stattdessen nach vorn rechnen: „In 60 Jahren sind das 720.“, „61 Jahre liegen vor dir.“ Auch Alkohol, Drogen, Glücksspiel, Diäten und psychische Erkrankungen nur nach Rücksprache.
- Nie Regie- oder Gliederungswörter sprechen lassen („Einordnung:“, „Hinweis:“, „Fazit:“). „Klar: Das ist ein Durchschnitt …“
  als kurze Einordnung ist gut.
- Eine Szene mit Einordnung (Durchschnitt, Schätzung, Laborwert …), wenn der Plan unter „Hinweis“ eine verlangt. Reine
  Rechenbeispiele („wenn …“) brauchen keine.

## Regeln v2 (seit 05.12.2026, Pflicht für jedes neue Skript)
Gelernt von unseren erfolgreicheren Schwesterkanälen. Jede neue Spec bekommt `"regeln": 2`; `check_spec.py` prüft dann alles
unten. Ältere Specs bleiben, wie sie sind. Vorbild: `remotion/videos/test-v2-suchen/spec.json` (Testvideo, wird nie gepostet und zählt bei Nummern und Folgen nicht mit).

**1. Feste Serie mit Folgennummer.** Jedes Video gehört zu genau einer Serie, `"serie": {"name": …, "folge": n}`. Oben links
steht dann die ganze Zeit ein Chip „HOCHGERECHNET #4“, daneben klein die `note`.
- **Hochgerechnet**: eine Alltagsgewohnheit mal Zeit (Duschen, Suchen, Zähneputzen, Arbeitsweg). Bitte: teilen.
- **Schätz mal**: eine Zahl, die man raten kann. Szene 2 oder 3 ist ein `countdown` („Schätz mal. Drei, zwei, eins.“), dann die
  Auflösung. Bitte: Schätzung in die Kommentare.
- **Preis in Stunden**: Dinge oder Geld in Stunden Arbeit oder Lebenszeit umgerechnet. Bitte: Ja/Nein-Frage („Wär's dir das wert?“).
- `folge` = höchste `folge` dieser Serie in allen `remotion/videos/*/spec.json` (ohne `test-*`) plus 1 (die erste ist 1). Doppelte Nummern
  meldet `check_spec.py`.

**2. Hook-Check statt Wechsel.** Schreibe zum Thema **drei** Hook-Varianten (die aus dem Wochenplan ist eine davon, umgeformt
erlaubt) und trage sie als `"hooks": [..3..]` ein. Bewerte sie mit
`python3 -I scripts/lr/hookcheck.py "<Hook 1>" "<Hook 2>" "<Hook 3>"` und nimm die mit den meisten Punkten als ersten Satz
(mindestens **70 von 100**). Punkte gibt es für: höchstens 9 Wörter, „du“ oder ein Befehl am Anfang (Rechne, Schätz …), eine
Zahl oder ein Zeitwort, einen Einsatz (weg, verlierst, kostet, nur, schon …), Zahl oder „du“ in den ersten vier Wörtern,
höchstens 44 Zeichen. **Verboten als Anfang:** „Warum“, „Was ist“, „Wusstest du“, „Weißt du“, „Stell dir vor“. Erreicht keine
Variante 70, schreibe neue.

**3. Erstes Bild = Objekt plus große Zahl.** Szene 1 darf statt eines `statement` ein Objekt zeigen (`flip`, `tally`, `counter` …),
fertig aufgebaut ab dem ersten Bild. Dann ist `"hookText"` Pflicht: der Hook in 1–2 kurzen Zeilen, höchstens 6 Wörter, das
Schlüsselwort mit `*…*` („2 Tage im Jahr“, „nur *suchen*“). Er ersetzt in Szene 1 die Untertitel. Etwa jede Sekunde muss sich
im Bild etwas ändern (neue Zahl, Seite, Strich, Stempel, Schnitt); kein Bild steht länger als 3 s still.

**4. Die Rechnung baut sich im Bild auf.** Mindestens **3 Szenen** zeigen die Rechnung als Objekt: `flip` (Abreißkalender,
Seiten fallen bis zur Zahl), `tally` (Strichliste in Fünfergruppen), `counter`, `rise`, `grid`, `clock`, `countdown` oder eine
Szene mit `"stamp"` (Stempel, der nach dem Schlüsselwort aufs Bild knallt, höchstens 12 Zeichen: „WEG“, „VERSCHENKT“, „2,5 TAGE“;
höchstens zweimal pro Video, nicht auf statements).

**5. Stille vor der Auflösung.** Genau **eine** Szene (ab Szene 3, nicht die letzte) bekommt `"drop": true`: die große
Auflösung. Die Musik setzt eine Sekunde davor fast aus, das Schlüsselwort landet mit einem Schlag. Am besten ein `statement`.

**6. Genau eine Bitte, passend zur Serie.** Nur ein `statement` mit `chip` (der Schlusssatz vor der Schleife). Die Bitte richtet
sich nach der Serie (teilen, schätzen oder Ja/Nein). Dieselbe Frage wird die erste Zeile des Posttexts (`POSTTEXTE.md`).

**7. Selbstbewertung vor der Stimme.** Bewerte das fertige Skript ehrlich, 1–5 je Punkt, und trage es als `"bewertung"` ein:
`hook` (stoppt es das Scrollen?), `rechnung` (stimmt und ist nachvollziehbar), `bild` (die Rechnung baut sich sichtbar auf),
`bitte` (eine klare Bitte, passt zum Thema), `schluss` (letzter + erster Satz klingen wie einer), `neu` (überrascht die Zahl?),
`klar` (versteht es eine Zwölfjährige beim ersten Hören?), `teilen` (würde man es jemandem schicken?). Mindestens **32 von 40**
und kein Punkt unter 3, sonst umschreiben, bis es stimmt.

**8. Regie-Durchgang (vor der Stimme).** `node scripts/lr/bogen.mjs videos/<id>/spec.json /tmp/bogen-<id>` rendert den
Kontaktbogen `/tmp/bogen-<id>/bogen.jpg` (Cover plus ein Bild je Szene). Sieh ihn dir an, nenne die **drei schwächsten Szenen**
(leer, zu voll, doppelt, langweilig, Zahl nicht zu sehen) und verbessere sie in der Spec. Dann `check_spec.py` und `safezone.mjs`
erneut. Die drei Szenen und was du geändert hast, kommen in die Routine-Meldung.

**Themen-Punkte (für den Wochenplan).** Jedes Thema bekommt 0–2 Punkte je Kriterium: Alltag (jeder kennt es), Überraschung (die
Zahl ist größer oder kleiner als gedacht), Bild (die Rechnung lässt sich als Objekt zeigen), Gesprächsstoff (man will es jemandem
sagen), sicher (Rechnung oder gute Quelle, kein heikles Thema). Nur Themen mit **mindestens 8 von 10** kommen in den Plan.

## Grafiken (`graphic.kind`)
counter {to, decimals?, suffix?, unit, chips?} · bars {bars[{label,value,hi?}], unit, decimals?} · grid {total, hi, cols?, label, hiLabel?, gone?}
· ring {percent, center, chips?} · clock {times[], total} · blocks {n (≤ 24), hi?, label (kurz oder ""), caption?}
· timeline {from, to, unit, marks[{at,label}], hiFrom?, hiTo?} · compare {left{value,label}, right{value,label}, hi?}
· chips {items[2–4]{label,value,hi?}} · curve {base, days, marks?, label} · statement {lines[], chip?, invert?} · none
· rise {bars[{label,value}], show, unit, title?, limit?{value,label}} · grid mit `gone` (alle Felder leuchten, `gone` davon gehen aus: Tage, die verstreichen)
· flip {from, to, unit, top?} (Abreißkalender, `top` = Wort auf dem Kalenderkopf: TAG, WOCHE, SUCHEN) · tally {from?, to, unit} (Strichliste, bis 40 Striche)
· countdown {from? (3), then? ("?")} (Serie Schätz mal) · in der Szene: `stamp` (≤ 12 Zeichen) und `drop` (siehe Regeln v2)
- **Kurz halten** (sonst ragt es in die verdeckte Zone): `unit` höchstens ~20 Zeichen, bei `bars` am besten nur `h`, `min`, `%`,
  `Sekunden`; Chip-Texte höchstens ~22 Zeichen; Timeline-Marken nicht dichter als 15 % der Achse und kurze Labels.
- `rise`: Balken-Labels höchstens 11 Zeichen, `title` höchstens ~20, `unit` kurz (`h`, `min`, `%`, `€`), 3–5 Balken.
- Nicht zweimal dieselbe Grafikart direkt hintereinander (Ausnahme: `rise`). `figure.pose`: stand, phone, slump, think, proud, look, none; `place`: left, center, right.

## Prüfen (Pflicht)
```
cd remotion && npm ci --no-audit --no-fund   # einmal
pip install --break-system-packages pillow || pip install pillow   # einmal, für den Kontaktbogen
python3 -I scripts/lr/hookcheck.py "<Hook 1>" "<Hook 2>" "<Hook 3>" # Hook-Varianten bewerten (beste nehmen, ≥ 70)
python3 -I scripts/lr/check_spec.py videos/<id>/spec.json          # Länge, statements, Schleife, Ziffern, Regeln v2: muss „ok“ melden
node scripts/lr/bogen.mjs videos/<id>/spec.json /tmp/bogen-<id>     # Kontaktbogen ansehen, drei schwächste Szenen verbessern
node scripts/lr/safezone.mjs videos/<id>/spec.json /tmp/zone-<id>   # muss „all clear“ melden (prüft auch die Untertitel)
```
Meldet `check_spec.py` Probleme, behebe sie und prüfe erneut. Meldet die sichere Zone etwas, Beschriftungen kürzen oder
`statement`-Zeilen verlängern (kurze Zeilen werden riesig) und erneut prüfen. Danach Posttexte nach `POSTTEXTE.md`.
