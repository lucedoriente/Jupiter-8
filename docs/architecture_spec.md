# Specifica Architetturale — Roland Jupiter-8 Expander Analogico

Documento di riferimento con tutte le decisioni di sistema congelate prima della progettazione schematica in KiCad 9.

---

## 1. Obiettivo e Riferimento Tecnico
- **Riferimento circuitale:** **Roland JP-8 Service Notes — Second Edition (Dec. 1982)** ([JP-8_SERVICE_NOTES_2nd.pdf](file:///c:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/datasheets/JP-8_SERVICE_NOTES_2nd.pdf)).
- **Filosofia:** **100% analogico puro** per l'intero percorso sonoro e di modulazione (VCO-1, VCO-2, Cross-Mod, PWM, Noise, HPF, VCF 12/24 dB, VCA, ENV-1, ENV-2, LFO Upper/Lower). **Digitale moderno** solo per controllo, assegnazione voci, DAC 16-bit, memorie patch, Auto-Tune, MIDI/USB e scansione pannello fisico.

---

## 2. Formato Meccanico e Disposizione Schede
- **Formato:** **Desktop Orizzontale a leggio** (layout controlli su fila unica fedele al JP-8 originale).
  - Riferimenti visivi: [layout_desktop_620x240.jpg](file:///c:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/layout_desktop_620x240.jpg) e [layout_interno_desktop_620x270.jpg](file:///c:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/layout_interno_desktop_620x270.jpg).
- **Dimensioni esterne chassis:** **`620 × 270 mm`**, profilo inclinato `~13,5°`, altezza **`95 mm` (fronte) → `160 mm` (retro)**.
- **Materiale consigliato:** guscio in alluminio `2 mm` + fianchi in legno + frontalino in PCB alluminio/FR4 `2 mm` nero serigrafato (peso totale stimato: **~5,3–6,3 kg** con PSU Mean Well).
- **Schede del sistema (Architettura Modulare Compatta Rev 2.1):**
  1. **`Voice Card` (`135 × 85 mm`, 4-layer, 1 voce/scheda — Rev 2.0):** montaggio verticale su backplane, passo `20 mm`.
  2. **`Backplane` (`185 × 135 mm`, 4-layer, 8 slot — Rev 2.1):** scheda unica replicabile `×1` (8 voci Whole / 4+4 Dual-Split) o `×2` in cascata (16 voci Whole / 8+8 Dual-Split) mediante flat cable **IDC shrouded** `J19_IN`/`J19_THRU` (`2×20` pin 1:1) e jumper di selezione banco **`JP1`** (`BANK A: 1-2` / `BANK B: 2-3` con XOR `74HC86` su `ADDR_3` → `SLOT_ID3`).
  3. **`Motherboard / Module Controller + CPU` (`200 × 97 mm`, 4-layer — Rev 2.1):** `2 × LFO` analogici + Noise analogico + CPU STM32 + FRAM patch + DAC 16-bit globali + header IDC shrouded `J1` (`2×20`), `J2A`/`J2B` (`2×08`), `J3` (`2×08`), `J4/J5/J6` (`2×08`).
  4. **`Audio Out & I/O Board` (`97 × 140 mm`, 4-layer — Rev 2.1):** sommatore audio Upper/Lower con doppio ingresso `J14A`/`J14B` (`2 × IDC 2×08`), controllo `J15` (`IDC 2×08`), uscite bilanciate/sbilanciate, cuffie, MIDI DIN-5, USB-C isolato galvanicamente (`ADuM3160`).
  5. **`PSU (Opzione B)` (`170 × 112 mm`, 2-layer — Rev 2.0):** filtro LC + `LM317`/`LM337` `±15 V` + `+5 V` digitale isolato + uscite dedicate `J3` (Bank A), `J5` (Bank B) e `J4` (`+5 V`).
  6. **`Panel Boards` (`190 × 200 mm` Left, `220 × 200 mm` Center, `190 × 200 mm` Right, 2-layer — Rev 2.1):** collegati via flat cable IDC shrouded `2×08`; distinta controlli in [panel_controls_bom.md](file:///c:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/panel_controls_bom.md).
  - **Render 3D e Revisione Piazzamento Completa (`Rev 2.1`):** [docs/placement_review/Rev2.1/](file:///c:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/placement_review/Rev2.1) (`24` render Top / Bottom / Routed Top per tutte le 8 schede).

---

## 3. Strategia Componenti della Voice Card (Approccio Misto — Ibrida A)
- **Assemblaggio:** parte SMD montata da **JLCPCB PCBA** (package comodi `0805` / `SOIC` / `SOT-457`); THT mirato a mano.
- **OTA (`BA662`, 11 celle/voce):**
  - **5 OTA percorso audio critico** (`VCO-1 Level`, `VCO-2 Level`, `X-Mod`, `HPF`, `VCA finale`): **clone discreto SMD del `BA662`** integrato su PCB con coppie matchate `BCM847DS` / `BCM857DS` (SOT-457), validato in `ngspice`.
  - **6 OTA di modulazione/CV:** **`3 × LM13700M`** (SOIC-16, diodi linearizzanti scollegati).
- **VCF (12/24 dB):** **`1 × AS3109`** (Alfa Rpar) in **zoccolo DIP-16** (THT).
- **Inviluppi analogici (ENV-1, ENV-2):** **`2 × AS3310`** (Alfa Rpar) in **zoccolo DIP-16** (THT).
- **VCO (×2/voce):** core sawtooth discreto del JP-8 con array esponenziale `LM3046`/`AS3046` (o `BCM847DS`), JFET `MMBF4392`, condensatori a film **WIMA FKP2** (`1000 pF`), **Tempco `1k +3300 ppm/°C`** (THT a contatto termico).
- **Controllo locale per-voce:** **DAC quad 16-bit SPI** a bordo della Voice Card (`KCV1`, `KCV2`, offset calibrazione/auto-tune) + switch indirizzato via `SLOT_ID0..3`.

---

## 4. Alimentazione (Opzione B — Confermata)
- **Stadio primario AC/DC (baia sinistra schermata EMI):**
  - **`2 × Mean Well LRS-50-18`** (fanless, `99 × 82 × 30 mm` ciascuno) collegati in serie per ottenere **`±18 V` fino a `2,5 A` simmetrici** (regge comodamente sia 8 che 16 voci).
  - **`1 × Mean Well` `+5 V` dedicato** (es. `LRS-35-5` o `IRM-20-5`) completamente separato per MCU, LED dei 32 `PB86-A1`, display 7-segmenti e logica digitale.
- **Stadio secondario low-noise (PCB PSU interna):**
  - Filtro **LC pi-greco** + **post-regolazione lineare `LM317` / `LM337`** da `±18 V → ±15,00 V` (caduta di soli `3 V` = bassa dissipazione, ripple `< 1 mVpp` sui rail analogici).
  - **Massa stellata** separata tra `AGND` (analogico ±15 V) e `DGND` (digitale +5 V), con punto di unione unico vicino all'alimentatore.

---

## 5. Connettività Posteriore (Audio, Pedali, MIDI & USB)
- **Uscite Audio (Jack 6,35 mm TRS bilanciati, compatibili TS sbilanciati):**
  - `UPPER OUT`, `LOWER OUT`, `MIX OUT` (stereo/mono) + `PHONES` (6,35 mm stereo con driver cuffie dedicato).
- **Ingressi Pedali e Clock (fedeli a p. 19 del manuale originale):**
  - **`VCF PEDAL` (TRS 6,35 mm):** pedale di espressione (tipo Roland EV-5) o CV 0–5 V → ADC protetto STM32 (in parallelo a MIDI CC/Aftertouch).
  - **`VCA / EXP PEDAL` (TRS 6,35 mm):** pedale di espressione o CV 0–5 V → ADC protetto STM32 (in parallelo a MIDI Expression).
  - **`PORTAMENTO` (TS 6,35 mm):** footswitch ON/OFF → ingresso digitale protetto STM32 (in parallelo a MIDI CC65).
  - **`HOLD` (TS 6,35 mm):** footswitch sustain/hold → ingresso digitale protetto STM32 (in parallelo a MIDI CC64).
  - **`ARP CLK IN` (TS 6,35 mm o 3,5 mm):** ingresso clock analogico per l'arpeggiatore (in alternativa al MIDI Clock).
- **MIDI DIN-5 (3 porte posteriori):**
  - **`MIDI IN`:** optoisolato galvanicamente (`6N138` / `H11L1M` + diodo protezione) su UART hardware STM32 a 31.250 baud.
  - **`MIDI OUT`** e **`MIDI THRU`:** bufferizzati (`74HCT14` / `74LVC2G17`).
- **USB-C (posteriore):**
  - **USB-MIDI Class Compliant** (plug & play su Windows/macOS/Linux senza driver) + aggiornamento firmware / backup SysEx delle patch.
  - **Isolamento galvanico USB integrato** (es. **`ADuM3160`**, ~€4–5) + protezione ESD (`USBLC6-2SC6`), per eliminare alla radice i ground loop da PC sui circuiti audio analogici.
