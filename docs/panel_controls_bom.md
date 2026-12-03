# Distinta Controlli Pannello Frontale — Jupiter-8 Expander (Desktop 620 × 240 mm)

Riferimento componenti selezionati per acquisto su **AliExpress** (con note meccaniche vincolanti per il futuro disegno dei PCB `Panel Boards`).

## 1. Tabella Componenti

| Funzione | Q.tà (+scorta) | Modello / Sigla di ricerca AliExpress | Specifiche Obbligatorie | Prezzo indicativo (AliExpress) |
| :--- | :---: | :--- | :--- | :---: |
| **Slider sintesi (21)** | 21 (+4) | `60mm B10K 45mm travel slide potentiometer dustproof` | Corpo **60 mm**, corsa **45 mm**, **B10K lineare** singolo, **con dust-cover**, albero piatto `4 × 1,2 mm` (o T-bar) | €0,50 – €1,00 cad. *(~€15–€25)* |
| **Cap per slider** | 21 (+4) | `Fader cap knob 4mm Roland style` | Compatibile con lo slot dell'albero dello slider scelto (verificare `4×1,2 mm` vs `8 mm`!) | €0,15 – €0,25 cad. *(~€5)* |
| **Pulsanti illuminati LED (32)** | 32 (+8) | `PB86-A1 momentary LED tactile switch` | **OBBLIGATORIO: Momentary (senza blocco)**, cap rettangolare `12,4 × 17 mm` nei colori JP-8 (Rosso, Arancio, Giallo, Bianco, Verde, Blu) | €0,20 – €0,50 cad. *(~€12–€20)* |
| **Potenziometri pannello (5)** | 5 (+2) | `RK097N` o `RV09` `B10K` (albero 15 mm o 20 mm) | **B10K lineare**, montaggio PCB verticale, albero zigrinato/D-shaft `6 mm` | €0,20 – €0,40 cad. *(~€3)* |
| **Master Volume analogico (1)** | 1 (+1) | `RK097G` o `WH148` **Dual `A50K`** | **Doppio logaritmico A50K** (direttamente sul percorso audio stereo Upper/Lower) | €0,50 – €1,00 cad. *(~€2)* |
| **Selettori rotativi 4 pos. (4)** | 4 (+1) | `SR16` / `RS16` `1P4T` (o `2P4T`) PCB verticale | 4 posizioni a scatti (LFO Wave, VCO-1 Range, VCO-2 Range, VCO-2 Wave), albero `6 mm` | €0,40 – €0,60 cad. *(~€3)* |
| **Manopole rotative (10)** | 10 (+2) | `6mm synth knob Roland style` | Compatibili con albero `6 mm` (zigrinato T18 o D-shaft a seconda dei pot/rotary scelti) | €0,30 – €0,50 cad. *(~€5)* |
| **Switch 2 e 3 posizioni (10)** | 10 (+3) | `MTS-102` (ON-ON) e `MTS-103` (ON-OFF-ON) *oppure* `SS-12D00` / `SK-13D07` (slitta PCB) | Mini toggle 6 mm o slitta PCB verticale (a seconda dell'estetica desiderata) | €0,20 – €0,40 cad. *(~€4)* |
| **Display 7-segmenti (2)** | 2 (+1) | `3621AS` (0.36") o `5621AS` (0.56") **2-digit Red Common Cathode** | **Catodo comune** (compatibile con driver `MAX7219`), colore Rosso | €0,50 – €1,00 cad. *(~€3)* |

**Totale stimato controlli pannello (AliExpress, scorte incluse):** **~€50 – €70** (risparmio di ~€80–€100 rispetto a Mouser/Thonk).

---

## 2. Vincoli Critici Prima del PCB Pannello
1. **MAI usare `PB86-A1` latching (con blocco):** devono essere tutti **momentary (tattili)** perché lo stato ON/OFF e i LED sono gestiti dalla MCU al cambio patch.
2. **Acquistare prima 1 campione (o verificare il datasheet meccanico esatto)** di slider 60 mm, `PB86-A1` e `SR16` prima di finalizzare i footprint delle `Panel Boards` in KiCad 9: i cloni AliExpress di slider 60 mm hanno spesso variazioni di `1–2 mm` sul passo dei pin di fissaggio.
3. **Allineamento altezze (asse Z):** verificare che l'altezza dal PCB al piano del pannello frontale sia coerente tra **slider 60 mm**, **`PB86-A1`**, **potenziometri `RK097`/`RV09`** e **selettori `SR16`** (eventualmente usando distanziali differenziati o schede pannello separate per fascia alta e fascia pulsanti).
4. **Master Volume:** unico potenziometro realmente attraversato dal segnale audio (`Dual A50K` logaritmico); tutti gli altri potenziometri e slider sono `B10K` lineari letti dall'ADC della MCU.
