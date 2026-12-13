# Arbeitsphasen in `model.ipynb`

Protokoll der Überarbeitung von [model.ipynb](../model.ipynb), Stand 2026-12-13. Grundlage ist der 11-Schritte-Workflow aus Lecture 9 („Solution practice“): Daten und Aufgabe verstehen, einfaches Modell, evaluieren, **Fehler verstehen**, Verbesserungen ableiten, verbessertes Modell, vergleichen. Jede Änderung ist ein eigener, kleiner Commit.

Kennzahlen:
- **AP** (Average Precision) ist die schwellenfreie Auswahlkennzahl (Lecture 9, S. 81).
- **Diagnose-Cutoff:** 99. Perzentil der Normal-Scores in der Validierung, also etwa 1 % Fehlalarme. Das ist dieselbe Regel wie in den Kursnotebooks 07a und 09b.
- **Fehlalarm (FP):** Normal-Eingabe über dem Cutoff.
- **Verpasster DoS (FN):** DoS-Eingabe unter dem Cutoff.

## Phase 0 – Vorbereitung

| Commit | Inhalt |
|---|---|
| `0912c7f` | Das KI-generierte Notebook heißt jetzt `modeling_ki_generated.ipynb`; die Links in `skills/` sind angepasst. |

Außerhalb des Repos: Das Foto der Lecture-9-Folie heißt jetzt `Lecture09_solution_practice_11_step_workflow.jpeg`.

## Phase 1 – Fehleranalyse für jede Familie

**Ziel:** Für jede Modellfamilie verstehen, *wo* sie bei der Diagnose-Schwelle versagt (Lecture 9, S. 96–100). Vorher gab es das nur für PCA und Autoencoder.

| Commit | Inhalt |
|---|---|
| `c278c9e` | `analyze_errors` funktioniert auch ohne Beiträge pro Merkmal. Das ist nötig für Familien wie Isolation Forest oder LOF, deren Score sich nicht auf Merkmale aufteilen lässt. |
| `350d16f` | Die Hilfsfunktionen der Fehleranalyse stehen jetzt in den gemeinsamen Setup-Zellen statt im PCA-Abschnitt. |
| `8267b21` | Fehleranalyse für lineare Regression (1.9); Recap 1.7 ausgefüllt. |
| `93c45cf` | Fehleranalyse für Isolation Forest (3.4); Recap 3.2 ausgefüllt. |
| `43f5447` | Fehleranalyse für LOF (4.5); Recap 4.3 ausgefüllt. |
| `d88e05d` | Fehleranalyse für One-Class SVM (5.5); Recap 5.3 ausgefüllt. |
| `406450a` | Fehleranalyse für das Gaussian Mixture Model (8.5); Recap 8.2 ausgefüllt. |
| `1242b96` | Fehleranalyse für die logistische Regression als überwachten Vergleich (2.3). |
| `6efc6a6` | Vergleich über alle Familien (9.1): Fehlerraten für auffällige Gruppen sowie Recall und Präzision bei Cutoffs am 95., 99. und 99,9. Perzentil. |

Jede Analyse zeigt:
- die Anzahl Fehlalarme und verpasster DoS,
- die Gruppen mit der höchsten Fehlalarm- bzw. Verpasst-Rate,
- Streudiagramme der Merkmalspaare mit allen Fehlern,
- Beispiele und eine kurze Befundzelle.

Wichtigste Erkenntnisse:
- **Leicht:** DoS auf Protokollen, die im Normal-Training nicht vorkommen. Fast alle Familien erkennen ihn, Isolation Forest nicht.
- **Schwer:** DoS auf bekannten Protokollen, vor allem TCP/FIN und HTTP. Alle Familien verpassen ihn, auch das überwachte Modell. Das spricht für eine Grenze der 13 genutzten Merkmale.
- **Fehlalarme** entstehen je nach Familie bei anderen seltenen Normal-Gruppen, z. B. ARP/CON, seltenen Protokollen oder UDP/INT.

Phase 1 ist über PR #1 (`f7c0498`) in `master` gemergt.

## Phase 2 – Prüfung und Korrektur des Versuchsaufbaus

**Ziel:** Prüfen, ob die Zahlen belastbar sind, bevor verbessert wird. Phase 2 hat mehr als nur Kleinigkeiten korrigiert: Der Daten-Split wurde grundlegend umgebaut, und dadurch haben sich **alle Ergebnisse geändert**.

### 2a – Texte an den Code angeglichen

| Commit | Inhalt |
|---|---|
| `b63725e` | Drei Beschreibungen waren falsch: der veraltete Split-Hinweis und die Contamination-Werte bei LOF und Isolation Forest. Contamination ändert die Scores nicht, also auch nicht die AP. |

### 2b und 2c – Duplikate gefunden und ihre Wirkung gemessen

| Commit | Inhalt |
|---|---|
| `4f334b5` | Duplikat-Diagnose: Im alten zufälligen Zeilen-Split wiederholten 77 % der DoS-Zeilen in Validierung und Test eine Eingabe aus `train_pool`. 24 Eingaben kamen mit beiden Labels vor. |
| `e390212` | Auswertung nur auf Validierungszeilen ohne Duplikat. Der Recall der besten Familien fiel von 0,73–0,82 auf 0,12–0,27, und die Rangfolge der Familien änderte sich. |

### Neuer Split nach Eingabegruppen

Entscheidung:
- Identische Eingaben liegen immer im selben Teil des Splits.
- Gruppen mit beiden Labels (24 Gruppen, 782 Zeilen) sind ausgeschlossen.
- Das Training behält alle Zeilen.
- Validierung und Test zählen jede Eingabe einmal.
- Eine nach Zeilen gewichtete AP wird zusätzlich berichtet.

Begründung: UNSW-NB15 hat keine Zeitstempel und keine Hosts, also ist das die stärkste mögliche Trennung. Die Wiederholungen stammen aus einem Testbed mit wenigen Angriffsskripten und spiegeln nicht nachweisbar den realen Verkehr.

| Commit | Inhalt |
|---|---|
| `272ccba` | Split umgebaut. |
| `52eea17` … `36ceff0` | Je ein Commit pro Abschnitt (1–10): neue Ausgaben, Recaps und Befunde neu geschrieben. Abschnitt 9.2 ist jetzt der Vergleich mit der zeilengewichteten AP. |

Folgen:
- Die DoS-Quote in der Validierung sinkt von 15 % auf 5,6 %. Eine zufällige Rangfolge erreicht damit eine AP von 0,056.
- Die Validierungs-AP der Novelty-Familien liegt jetzt zwischen 0,12 und 0,51, vorher zwischen 0,34 und 0,90.
- Die Test-AP des Autoencoders liegt jetzt bei 0,545 ± 0,026, vorher bei 0,905.

### 2e – PCA-Scores geprüft

| Commit | Inhalt |
|---|---|
| `746e5ed` | Die winzigen PCA-Scores (etwa 1e-10) sind **keine Rundungsfehler**: Ein unabhängiger Löser liefert dieselbe AP. PCA mit 29 von 31 Komponenten wirkt aber fast nur als Detektor für seltene Kategorien. 98,8 % der Eingaben haben einen Score unter 1e-6, und innerhalb dieser Gruppe liegt die AP nur bei 0,125. |

### 2f – One-Class SVM offen getunt

| Commit | Inhalt |
|---|---|
| `1ce7255` | Der nicht nachvollziehbare Kandidat „previously tuned“ ist durch ein eigenes Grid ersetzt (unskaliert + RobustScaler). Das Log-Grid reicht jetzt bis gamma 1. Ergebnis: AP 0,250 → **0,499**, fast gleichauf mit dem Autoencoder (0,505 ± 0,027). Die One-Class SVM hat die niedrigste Verpasst-Rate (49 %), und bei DoS auf bekannten Protokollen ist sie klar die beste Familie. Das beste gamma liegt wieder am Rand des Grids. |

### 2d – Test mit eingefrorenem Cutoff

| Commit | Inhalt |
|---|---|
| `c19b7ea` | Der Cutoff wird pro Seed nur auf der Validierung festgelegt und unverändert auf den Test angewendet (10.1). Autoencoder auf dem Test: Fehlalarmrate 0,98 % ± 0,10 %, Recall 0,42 ± 0,03, Präzision 0,72 ± 0,01. Die 1%-Kalibrierung hält also auf neuen Eingaben. |

Phase 2 liegt auf dem Branch `phase2-fixes` und ist noch nicht gemergt.

## Einschränkungen, die bestehen bleiben

- Das Projekt hat die Daten und eine frühere Test-Aufteilung schon gesehen. Der Test ist daher nicht vollständig unberührt.
- Fast identische Flows aus demselben Angriffslauf können weiterhin verschiedenen Teilen des Splits zugeordnet sein.
- Der Diagnose-Cutoff wird auf denselben Normal-Eingaben der Validierung festgelegt, auf denen die Fehleranalyse rechnet. Unabhängig ist er nur auf dem Test (10.1).
- Der finale Test ist im Code fest auf den Autoencoder verdrahtet. Die One-Class SVM liegt aber innerhalb der Seed-Streuung gleichauf.

## Phase 3 – Verbesserungen (offen)

Kandidaten, abgeleitet aus den Fehleranalysen:

1. **Weitere Spalten des Datensatzes:** TTLs (`sttl`, `dttl`), TCP-Fenster und Round-Trip-Zeiten (`swin`, `dwin`, `tcprtt`, `synack`, `ackdat`), mittlere Paketgrößen (`smean`, `dmean`), Jitter, Verlust und die Verbindungszähler (`ct_*`). Ziel sind die verpassten TCP/FIN- und HTTP-DoS. Bekannt ist, dass `sttl` und `ct_state_ttl` in UNSW-NB15 wegen der Aufzeichnung fast perfekt trennen. Bei ihnen ist zu prüfen, ob sie realistische Signale sind.
2. **One-Class SVM:** gamma über 1 hinaus erweitern.
3. **PCA:** Score nur auf den Zahlenmerkmalen, wie beim Autoencoder in 7.5.
4. **Merkmal für unbekannte Kategorien:** hilft vor allem Isolation Forest.
5. **Familienwahl:** Autoencoder oder One-Class SVM bewusst festlegen, bevor der finale Test erneut läuft.
