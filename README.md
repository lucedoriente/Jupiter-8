# Jupiter-8 — Analog Polyphonic Synthesizer Expander

**Autore / Hardware Designer**: Alessio Iodice (<alessio67@gmail.com>)  
**Suite EDA**: KiCad 9.0  
**Licenza**: Dual Non-Commercial — `CC BY-NC-SA 4.0` (Hardware & Docs) + `PolyForm Noncommercial 1.0.0` (Firmware & Scripts) — vedi [LICENSE](LICENSE) | [LICENSE.it.md](LICENSE.it.md)

---

## 1. Panoramica del Progetto

Progetto open-hardware di **expander polifonico analogico** ispirato all'architettura classica del Roland JP-8:

- **Percorso sonoro e di modulazione 100% analogico**: VCO-1, VCO-2, Cross-Mod, PWM, Noise, HPF, VCF 12/24 dB, VCA, ENV-1, ENV-2 e LFO Upper/Lower.
- **Controllo digitale moderno**: assegnazione voci, DAC 16-bit, memorie patch su FRAM, Auto-Tune, interfaccia MIDI/USB e scansione pannello fisico tramite MCU STM32.
- **Voice Card ibrida SMD + THT** (`85 × 135 mm`, 4-layer):
  - 5 OTA critici sul percorso audio implementati come cloni discreti SMD del `BA662` (`BCM847DS` / `BCM857DS`, validati in `ngspice`).
  - 6 OTA di modulazione/CV con `3 × LM13700M`.
  - VCF `AS3109` e inviluppi `2 × AS3310` su zoccolo DIP-16.
  - Doppio VCO discreto sawtooth con array esponenziale, condensatori a film WIMA FKP2 e tempco `+3300 ppm/°C`.
- **Backplane espandibile 8 → 16 voci** (`340 × 140 mm`): 16 slot con indirizzamento hardware a 4 bit `SLOT_ID0..3` (8 voci Whole / 4+4 Dual-Split di base, espandibile fino a 16 voci Whole / 8+8 Dual-Split).
- **Formato Desktop Orizzontale a leggio** (`620 × 270 mm`, profilo inclinato ~`13,5°`).
- **Alimentazione Low-Noise (Opzione B)**: `2 × Mean Well LRS-50-18` (`±18 V`) con filtro LC pi-greco e post-regolazione lineare `LM317`/`LM337` (`±15,00 V` analogico) + `Mean Well` `+5 V` isolato per la sezione digitale con massa stellata separata (`AGND`/`DGND`).
- **Connettività posteriore**: uscite audio TRS bilanciate (`UPPER`, `LOWER`, `MIX`, `PHONES`), ingressi pedali/clock (`VCF PEDAL`, `VCA/EXP PEDAL`, `PORTAMENTO`, `HOLD`, `ARP CLK IN`), `MIDI IN/OUT/THRU` DIN-5 optoisolato e `USB-C` isolato galvanicamente (`ADuM3160` + protezione ESD).

---

## 2. Schede del Sistema (KiCad 9.0)

| Modulo | Cartella KiCad | Schema Elettrico (PDF) | Ruolo |
| :--- | :--- | :--- | :--- |
| **Voice Card** | [kicad/JP8_VoiceCard](kicad/JP8_VoiceCard) | [JP8_VoiceCard_Schematic.pdf](docs/JP8_VoiceCard_Schematic.pdf) | Scheda voce analogica (1 voce/scheda, 4-layer) |
| **Backplane** | [kicad/JP8_Backplane](kicad/JP8_Backplane) | [JP8_Backplane_Schematic.pdf](docs/JP8_Backplane_Schematic.pdf) | Backplane a 16 slot con bus analogico/digitale |
| **Motherboard / CPU** | [kicad/JP8_Motherboard](kicad/JP8_Motherboard) | [JP8_Motherboard_Schematic.pdf](docs/JP8_Motherboard_Schematic.pdf) | STM32, FRAM, DAC globali, 2 × LFO e Noise analogici |
| **Audio Out & I/O** | [kicad/JP8_AudioIO](kicad/JP8_AudioIO) | [JP8_AudioIO_Schematic.pdf](docs/JP8_AudioIO_Schematic.pdf) | Sommatore Upper/Lower, uscite bilanciate, cuffie, MIDI DIN-5, USB-C |
| **PSU (Opzione B)** | [kicad/JP8_PSU](kicad/JP8_PSU) | [JP8_PSU_Schematic.pdf](docs/JP8_PSU_Schematic.pdf) | Filtro LC + `LM317`/`LM337` `±15 V` + `+5 V` digitale isolato |
| **Panel Left** | [kicad/JP8_Panel_Left](kicad/JP8_Panel_Left) | [JP8_Panel_Left_Schematic.pdf](docs/JP8_Panel_Left_Schematic.pdf) | Sezione sinistra controlli pannello frontale |
| **Panel Center** | [kicad/JP8_Panel_Center](kicad/JP8_Panel_Center) | [JP8_Panel_Center_Schematic.pdf](docs/JP8_Panel_Center_Schematic.pdf) | Sezione centrale controlli pannello frontale |
| **Panel Right** | [kicad/JP8_Panel_Right](kicad/JP8_Panel_Right) | [JP8_Panel_Right_Schematic.pdf](docs/JP8_Panel_Right_Schematic.pdf) | Sezione destra controlli pannello frontale |

---

## 3. Documentazione Tecnica e Struttura del Repository

- [docs/](docs) — Documentazione architetturale, schemi PDF e render di revisione meccanica/piazzamento (`placement_review/`):
  - [docs/architecture_spec.md](docs/architecture_spec.md) — Specifica architetturale completa di sistema
  - [docs/voice_card_bus_spec.md](docs/voice_card_bus_spec.md) — Specifica pinout e bus delle Voice Card
  - [docs/panel_controls_bom.md](docs/panel_controls_bom.md) — Distinta controlli del pannello frontale
- [kicad/](kicad) — Progetti KiCad 9.0, librerie locali (`*.kicad_sym`, `*.pretty/`), modelli 3D e script Python di verifica/automazione (`kicad/scripts/`).
- [spice/](spice) — Circuiti SPICE e script di verifica `ngspice` (clone discreto `BA662` e stadio `PSU Opzione B`).

> [!NOTE]
> La cartella locale `datasheets/` (contenente manuali e documentazione tecnica di terze parti coperta da copyright) e i file temporanei/intermedi di KiCad/Freerouting (`*.kicad_prl`, `*.dsn`, `*.ses`, `*.net`, `logs/`) sono intenzionalmente esclusi dal tracciamento Git tramite [.gitignore](.gitignore).

---

## 4. Disclaimer Marchi e Licenza

`Roland` e `Jupiter-8` sono marchi registrati di **Roland Corporation**. Questo progetto è un'iniziativa open-hardware hobbistica e didattica indipendente, **non affiliata, approvata o sponsorizzata da Roland Corporation**.

Questo repository è distribuito con **Dual Non-Commercial License**:
- **Hardware, PCB, Modelli 3D, SPICE e Documentazione**: [Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)](https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode) (con *Hobbyist PCB Fab Exception* per l'eccesso di lotto minimo di PCB nude al puro costo vivo).
- **Firmware, Script e Codice Software**: [PolyForm Noncommercial License 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0).

Per tutti i termini completi e le restrizioni sull'uso commerciale, consulta [LICENSE](LICENSE) (EN) o [LICENSE.it.md](LICENSE.it.md) (IT).
