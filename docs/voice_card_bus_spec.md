# Specifica Bus Backplane ↔ Voice Card & Regole Anti-Interferenza (EMC / Signal Integrity) — Rev 2.0

## 1. Connettore Selezionato
- **Tipo:** Connettore **2 × 32 pin (64 pin), passo 2,54 mm** (Card-Edge verticale ad alta affidabilità con chiave di polarizzazione meccanica).
- **Orientamento fisico (coerente con il layout Desktop `620 × 270 mm`, slot Backplane ruotati a `180°`):**
  - **Pin 1–16 (estremità ANTERIORE, lato Motherboard/CPU):** **Dominio Digitale nativo `3,3 V` (`+3V3_DIG`, `DGND`, `SPI`, `SLOT_ID`, `VOICE_GATE`, `VOICE_DAC_CS_N`, `VOICE_SR_CS_N`, `RESET_N`)**.
  - **Pin 17–20:** **Barriera di guardia (`AGND` separato, 4 pin)** — nessuna pista digitale supera mai il pin 16 verso la zona analogica!
  - **Pin 21–54 (zona CENTRALE):** **CV Globali di Timbro (`LFO`, `NOISE`, `VCO/VCF/VCA/ENV CV`)** con pin di riferimento **`AGND` intercalati** ogni 6–8 segnali.
  - **Pin 55–64 (estremità POSTERIORE, lato Retro / vicino al bordo PSU sul Backplane):** **Alimentazioni Analogiche `±15 V` (Banco A `±15V_A` su Slot 1–8; Banco B `±15V_B` su Slot 9–16, tripli pin per bassa impedenza) + `AUDIO_OUT` schermato tra pin `AGND` + `AUTOTUNE_BUS`**.

---

## 2. Tabella Pinout Completa (Connettore `J1` — 64 pin, Rev 2.0)

| Pin (Fila A) | Segnale A | Pin (Fila B) | Segnale B | Dominio / Nota EMC |
| :---: | :--- | :---: | :--- | :--- |
| **1** | `+3V3_DIG` | **2** | `+3V3_DIG` | Alimentazione digitale `3,3 V` nativa (`DAC8564` `IOVDD` + `74HC595`) |
| **3** | `DGND` | **4** | `DGND` | Massa digitale |
| **5** | `SPI_SCK` | **6** | `DGND` | Clock SPI (`3,3 V`) schermato da `DGND` adiacente |
| **7** | `SPI_MOSI` | **8** | `VOICE_DAC_CS_N` | Dati SPI + Chip Select **dedicato DAC** (decodificato `74HC138` da `SLOT_ID`) |
| **9** | `SLOT_ID0` | **10** | `SLOT_ID1` | Indirizzo hardware slot (0..15, codificato `+3V3_DIG` / `DGND`) |
| **11** | `SLOT_ID2` | **12** | `SLOT_ID3` | Indirizzo hardware slot (0..15) |
| **13** | `VOICE_GATE` | **14** | `VOICE_SR_CS_N` | Gate diretto hardware (`< 1 µs`) + Latch/CS **separato `74HC595`** |
| **15** | `RESET_N` | **16** | `DGND` | Reset/Mute all'accensione (evita *pop* sui VCA) |
| **17** | `AGND` | **18** | `AGND` | **BARRIERA DI GUARDIA** (separazione Digitale ↔ Analogico) |
| **19** | `NOISE_IN` | **20** | `AGND` | Rumore bianco analogico dal Module Controller (schermato) |
| **21** | `LFO_IN` | **22** | `AGND` | Uscita LFO analogico dal Module Controller (schermato) |
| **23** | `CV_VCO_LFO` | **24** | `CV_VCO_ENV` | Modulazione pitch VCO (LFO / ENV-1) |
| **25** | `CV_PWM_LVL` | **26** | `CV_XMOD` | Profondità PWM e Cross-Mod |
| **27** | `CV_VCO_MIX` | **28** | `CV_HPF_FREQ` | Source Mix (VCO-1/2) e HPF Cutoff |
| **29** | `AGND` | **30** | `AGND` | Ritorno massa analogica intermedio |
| **31** | `CV_VCF_FREQ` | **32** | `CV_VCF_RES` | Cutoff e Risonanza VCF `AS3109` |
| **33** | `CV_VCF_ENV` | **34** | `CV_VCF_LFO` | Modulazione VCF (ENV / LFO) |
| **35** | `CV_VCF_KF` | **36** | `CV_VCA_LVL` | Key Follow VCF e Livello/LFO VCA |
| **37** | `AGND` | **38** | `AGND` | Ritorno massa analogica intermedio |
| **39** | `CV_ENV1_A` | **40** | `CV_ENV1_D` | ENV-1 (`AS3310`) Attack / Decay |
| **41** | `CV_ENV1_S` | **42** | `CV_ENV1_R` | ENV-1 (`AS3310`) Sustain / Release |
| **43** | `CV_ENV2_A` | **44** | `CV_ENV2_D` | ENV-2 (`AS3310`) Attack / Decay |
| **45** | `CV_ENV2_S` | **46** | `CV_ENV2_R` | ENV-2 (`AS3310`) Sustain / Release |
| **47** | `AGND` | **48** | `AGND` | Ritorno massa analogica intermedio |
| **49** | `VCO_TUNE_REF` | **50** | `AUTOTUNE_BUS` | Uscita onda quadra VCO selezionato verso timer STM32 (tri-state) |
| **51** | `AGND` | **52** | `AGND` | **Guardia dedicata attorno ad `AUDIO_OUT`** |
| **53** | `AUDIO_OUT` | **54** | `AGND` | **Uscita audio analogica della voce** (schermata su 3 lati da `AGND`) |
| **55** | `AGND` | **56** | `AGND` | Ritorno potenza analogica `±15 V` (4 pin paralleli) |
| **57** | `AGND` | **58** | `AGND` | Ritorno potenza analogica `±15 V` |
| **59** | `+15V_A / +15V_B` | **60** | `+15V_A / +15V_B` | Rail `+15,00 V` analogico (Banco A Slot 1–8 / Banco B Slot 9–16) |
| **61** | `+15V_A / +15V_B` | **62** | `-15V_A / -15V_B` | Separazione + ridondanza corrente |
| **63** | `-15V_A / -15V_B` | **64** | `-15V_A / -15V_B` | Rail `-15,00 V` analogico (Banco A Slot 1–8 / Banco B Slot 9–16) |

---

## 3. Regole di Integrità dei Segnali e Anti-Interferenza (PCB 4-Layer)

### A. Stackup 4-Layer della Voice Card (`85 × 135 mm`, JLCPCB JLC04161H-7628)
- **Layer 1 (`F.Cu`):** Segnali analogici principali (VCO, Mix, HPF, VCF, VCA, ENV) + posizionamento componenti SMD/THT.
- **Layer 2 (`In1.Cu`):** **Piano continuo `AGND`** (senza tagli né tracce sotto VCO/VCF/VCA!). Nella sola fascia anteriore digitale (primi `22 mm` dal bordo connettore pin 1–16) isola il piccolo piano `DGND` connesso ad `AGND` con un singolo *net-tie* sotto il DAC 16-bit locale (`DAC8564` / `AD5664`).
- **Layer 3 (`In2.Cu`):** Piani di alimentazione **`+15V_ANA`** e **`-15V_ANA`** + `+5V_DIG` confinato esclusivamente nella zona anteriore (`0..22 mm`).
- **Layer 4 (`B.Cu`):** Routing secondario CV lenti e linee di controllo statiche dei `74HC595` (zero clock veloci sotto i core VCO o il VCF!).

### B. Protezione dei Nodi Analogici Sensibili
1. **Filtraggio locale su ogni Voice Card:** all'ingresso dei pin `+15V_ANA` / `-15V_ANA` di ogni scheda: **ferrite bead (600 Ω @ 100 MHz, 1 A) + `47 µF` elettrolitico low-ESR + `100 nF` ceramico** su entrambi i rail, più `100 nF` locali su ogni IC analogico.
2. **Isolamento del bus SPI:** resistenze serie da **`47 Ω`** su `SPI_SCK` e `SPI_MOSI` all'ingresso della scheda per smorzare i fronti ripidi (elimina l'irradiazione RF verso i VCO!). Inoltre, quando nessuna nota/patch cambia, il clock SPI resta fermo a `0 V` (nessun traffico continuo!).
3. **Connettori PSU sul Backplane (coerenti col layout Desktop):**
   - Sul **Backplane**, il morsetto/connettore **`±15 V / AGND`** proveniente dalla PSU Opzione B (baia sinistra) entra sul **bordo sinistro posteriore**, direttamente allineato con i pin 55–64 degli slot Voice Card (piste larghe ≥ 3 mm + piano dedicato, zero attraversamento del dominio digitale!).
   - Il connettore **`+5 V / DGND`** entra sul **bordo sinistro anteriore**, direttamente allineato con i pin 1–4 degli slot e verso la sezione CPU STM32.
4. **Smorzamento filtro LC nella PSU Opzione B (da verifica `ngspice`):** aggiungere ramo di smorzamento `1 Ω + 2200 µF` in parallelo all'uscita del filtro LC per eliminare il picco di risonanza a `~730 Hz` prima dell'`LM317`/`LM337`.
