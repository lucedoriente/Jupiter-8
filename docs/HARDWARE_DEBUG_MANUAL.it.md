# Manuale di Debug, Verifica e Taratura da Banco — Jupiter-8 Analog Expander

> 🇬🇧 **English version available here**: [HARDWARE_DEBUG_MANUAL.en.md](HARDWARE_DEBUG_MANUAL.en.md)  
> 📋 **Rapporto di Audit Tecnico (Rev 1.0)**: [VERIFICATION_AUDIT_REPORT.it.md](VERIFICATION_AUDIT_REPORT.it.md) | [VERIFICATION_AUDIT_REPORT.en.md](VERIFICATION_AUDIT_REPORT.en.md)

**Strumentazione Richiesta**:
- **Oscilloscopio + Generatore DDS integrato**: **FNIRSI 1014D / ADS1014D** (`2 canali`, `100 MHz`, `1 GSa/s`, generatore DDS integrato `~2,5 Vpp` passo `1 Hz`, analisi `FFT`, modalità `Lissajous X-Y`, `Roll Mode`, trigger `Auto / Normal / Single`).
- **Multimetro Digitale (DMM)**: misure DC (`mV / V`), Ohm / Continuità, Prova Diodi.

> [!CAUTION]
> **AVVISO OBBLIGATORIO PRE-COLLAUDO**: La **Rev 1.0** presenta difetti bloccanti **P0/P1** documentati in [VERIFICATION_AUDIT_REPORT.it.md](VERIFICATION_AUDIT_REPORT.it.md) (tra cui violazione clearance `230 VAC ↔ DGND` su `JP8_PSU`, pinout errati su `STM32`/`AD5676`/`AS3310`, ingressi `I_ABC` senza resistori serie). **Non alimentare né mandare in produzione schede Rev 1.0**: applicare questo manuale esclusivamente su **schede Rev 2.0 corrette** o su singoli sottocircuiti da banco già emendati.

---

## 1. Preparazione del Banco e Sicurezza Strumenti (`ADS1014D` + Multimetro)

### 1.1 Regole Critiche di Sicurezza con l'Oscilloscopio `ADS1014D`
1. **Massa Comune tra CH1, CH2 e Generatore DDS**: Le calze BNC di `CH1`, `CH2` e `DDS OUT` sono collegate internamente tra loro e al riferimento USB-5V dell'oscilloscopio. **NON collegare mai il coccodrillo di massa a un nodo non a massa** (e **MAI** al primario `230 VAC` di `J2`/`PS1` sulla PSU!). Per misure sul primario di rete usare esclusivamente un **DMM CAT III** o un trasformatore di isolamento.
2. **Sonde `1×` vs `10×`**:
   - Usa **`1×`** (AC coupling, `10–20 mV/div`) solo per misure di **ripple a basso livello** (`< 5 V`), preferibilmente con la molletta di massa corta al posto del cavetto lungo a coccodrillo.
   - Usa **`10×`** per tutti i segnali `±15 V`, VCO, VCF, ADSR e bus digitali SPI/MIDI (e verifica che nel menu `CH1`/`CH2` dell'ADS1014D sia impostato l'attenuatore coerente `1X` o `10X`).
3. **Compensazione Sonde `10×`**: Collega `CH1` al connettore `DDS OUT` impostato su **Onda Quadra `1 kHz`** e regola la vite capacitiva sulla sonda finché i fronti sono perfettamente piatti (senza arrotondamenti né sovraelongazioni).

### 1.2 Adattatore Passivo Obbligatorio per il Generatore DDS (`2,5 Vpp` → Livelli Synth)
Il generatore DDS integrato nell'`ADS1014D` eroga un'ampiezza fissa di circa **`2,5 Vpp`**. Gli stadi differenziali OTA (`BA662` e `LM13700`) operano linearmente entro **`±20–50 mVpp`**: iniettare `2,5 Vpp` diretti satura immediatamente gli stadi. Costruisci su breadboard o connettore BNC questo semplice adattatore passivo:

| Uscita Adattatore | Circuito Passivo (da `DDS OUT`) | Ampiezza Risultante | Utilizzo nel Debug |
| :--- | :--- | :---: | :--- |
| **`OUT_1:100` (OTA)** | `C_AC = 100 nF` in serie → `R_ser = 100 kΩ` → nodo uscita + `R_gnd = 1 kΩ` verso `AGND` | **`~25 mVpp`** | Test diretto ingressi `BA662` (`MIX`, `XMOD`, `HPF`, `VCA`) e `LM13700` |
| **`OUT_1:10` (Audio)** | `C_AC = 100 nF` in serie → `R_ser = 10 kΩ` → nodo uscita + `R_gnd = 1 kΩ` verso `AGND` | **`~227 mVpp`** | Test sommatore `AudioIO` (`AUDIO_VOICE_0..15`) e stadi op-amp |
| **`OUT_DIRECT` (Logica/Gate)** | Diretto da `DDS OUT` (`0..+2,5 V` / `±1,25 V` impostando offset/onda quadra) | **`~2,5 Vpp`** | Trigger `VOICE_GATE`, `ARP_CLK`, test ingressi digitali (`1 Hz – 10 kHz`) |

### 1.3 Protezione di Prima Accensione
- Per le prime accensioni dei rail DC usare un **alimentatore da banco con limite di corrente** impostato a `100–150 mA` per singola scheda (prima di collegare i `Mean Well`).
- Per la prima accensione lato `230 VAC` di `JP8_PSU`, interporre sempre una **lampadina a incandescenza in serie (Dim-Bulb Tester, 40–60 W)** e verificare l'assenza di cortocircuiti a freddo.

---

## 2. Fase 0 — Controlli a Freddo (Alimentazione SPENTA, Solo Multimetro)

Eseguire su **ogni scheda** prima della prima alimentazione:

1. **Ispezione Visiva**:
   - Polarità condensatori elettrolitici (`C1..C4`, `C6..C9`, `C11` su PSU; `C1`, `C3`, `C5` su VoiceCard; `C1..C3` su Backplane).
   - Tacca / Pin 1 di tutti gli IC (`AS3109`, `AS3310`, `DAC8564`, `BCM847DS`/`BCM857DS`, `ADuM3160`, `STM32H743`, `74HC595`, `LM13700M`).
   - Verifica assenza ponti di saldatura sui pin `0.5 mm` (`STM32`) e `0.65 mm` (`DAC8564`, `AD5676`, `CD74HC4067`).
2. **Misure di Resistenza a Freddo (DMM in Ohm, puntale nero su `AGND` o `DGND`)**:

| Nodo Misurato | Riferimento | Soglia Minima Accettabile | Nota Diagnostica |
| :--- | :---: | :---: | :--- |
| `+15V_ANA` | `AGND` | `> 1 kΩ` (dopo carica cap) | `< 50 Ω` = corto di montaggio o IC invertito |
| `-15V_ANA` | `AGND` | `> 1 kΩ` (dopo carica cap) | `< 50 Ω` = corto su rail negativo |
| `+5V_DIG` | `DGND` | `> 300 Ω` | `< 30 Ω` = corto su logica / LED / USB |
| `+3V3` | `DGND` | `> 200 Ω` | `< 20 Ω` = corto su `STM32`, `VCAP` o `CD74HC4067` |
| `AGND` ↔ `DGND` | — | **`< 0.3 Ω`** (se ponticello `0 Ω` montato) | Verificare continuità della stella di massa |
| `AC_L` / `AC_N` ↔ `DGND` / `AGND` | — | **`OL` (`> 20 MΩ`)** | **BLOCCANTE**: se `< 20 MΩ`, non collegare alla rete `230 VAC`! |

3. **Prova Diodi (DMM in modalità Diodo)**:
   - Verificare `D1`, `D2` (`1N4004` su `JP8_PSU`): `0.50–0.65 V` diretto, `OL` inverso.
   - Su `JP8_VoiceCard` a zoccoli **vuoti**, verificare le giunzioni `B-E` dei transistor `BCM847DS` / `BCM857DS`: `0.55–0.72 V` (simmetrico su tutte le 5 celle `BA662`).
   - **Verifica obbligatoria prima di inserire `AS3310` (`U17`, `U20`)**: misurare in Ohm tra `pin 6` degli zoccoli `U17`/`U20` e `-15V_ANA` → deve leggere esattamente **`750 Ω ± 2%`** (`R50`, `R56`). *Senza questa resistenza la Zener interna dell'AS3310 brucia all'istante.*

---

## 3. Fase 1 — Collaudo `JP8_PSU` (Scheda Isolata dal Sistema)

> Scollegare `J3` e `J4` dal Backplane prima del test.

1. **Verifica Tensioni DC (DMM)**:
   - Alimentare `±18 V` (da banco limitato in corrente o dai due `Mean Well LRS-50-18`) e verificare su `J1`: `+18.0 V ± 0.5 V`, `-18.0 V ± 0.5 V`.
   - Misurare sui nodi post-filtro LC (`L1`, `L2` uscita): stessa tensione DC senza cadute anomale (`< 0.1 V`).
   - Misurare sull'uscita `J3`: **`+15.00 V ± 0.05 V`** e **`-15.00 V ± 0.05 V`**.
   - Alimentare la sezione `+5 V` (`PS1` o ingresso DC di test) e misurare su `J4`: **`+5.00 V ± 0.10 V`**.
2. **Test Sotto Carico + Verifica Termica**:
   - Collegare carichi resistivi su `J3` (`+15 V` e `-15 V` verso `AGND`, es. `15 Ω / 25 W` per `1 A` di prova o `33 Ω / 10 W` per `~450 mA`).
   - Dopo 10 minuti verificare stabilità di tensione (`ΔV < 20 mV`) e temperatura dei dissipatori (`< 65 °C`).
3. **Misura Ripple & Spettro `FFT` con `ADS1014D`**:
   - Impostare `CH1`: accoppiamento **AC**, sonda **`1×`**, sensibilità **`10 mV/div`**, base tempi **`10 µs/div`** (usare la molletta corta di massa direttamente su `J3` pin 2 `AGND`).
   - Obiettivo: ripple residuo **`< 1–2 mVpp`** a `65 kHz` anche sotto carico.
   - Attivare la funzione **`FFT`** sull'`ADS1014D`: verificare che il picco switching a **`65 kHz`** (e armoniche `130 kHz`, `195 kHz`) sia fortemente attenuato e che non esista alcun picco di risonanza LC intorno a **`730 Hz`** (spostando base tempi a `500 µs/div` – `1 ms/div`).

---

## 4. Fase 2 — Collaudo `JP8_Backplane` (Senza Voice Card Inserite)

1. Collegare `JP8_PSU` a `J17` (`±15 V`) e `J18` (`+5 V`).
2. **Verifica Distribuzione Alimentazioni su Tutti i `16` Slot (`J1..J16`)**:
   - Con il DMM tra `AGND` (pin `55..58`) e i pin `59, 60, 61`: leggere **`+15.00 V ± 0.05 V`** su **tutti i 16 slot**.
   - Tra `AGND` e i pin `62, 63, 64`: leggere **`-15.00 V ± 0.05 V`** su **tutti i 16 slot**.
   - Tra `DGND` (pin `3, 4`) e i pin `1, 2`: leggere **`+5.00 V ± 0.10 V`** su **tutti i 16 slot**.
3. **Verifica Indirizzi Slot `SLOT_ID0..3` (Pin `9..12`)**:
   - Misurare con DMM rispetto a `DGND`: lo Slot `1` (`J1`) deve presentare `0000` (`0 V` su tutti e 4 i pin), lo Slot `2` (`J2`) `0001` (`+5 V` su pin 9), ..., fino allo Slot `16` (`J16`) `1111` (`+5 V` su pin `9..12`).
4. **Verifica Decoder `74HC138` (`U1` Slot 1–8, `U2` Slot 9–16)**:
   - Con Motherboard scollegata, applicare combinazioni binarie su `ADDR_0..3` di `J19`/`J20` (via resistenze `1 kΩ` verso `+5 V` o `DGND`) e portare `SPI_CS_BUS` basso (`0 V`).
   - Verificare con DMM/ADS1014D che **solo** il pin `8` (`VOICE_CS_N`) dello slot selezionato scenda a `< 0.4 V`, mentre tutti gli altri `15` slot restino a `> 4.5 V`.

---

## 5. Fase 3 — Collaudo `JP8_Motherboard` (CPU, SPI, DAC Globali, LFO & Noise)

1. **Regolatore `+3.3 V` e Supporto STM32**:
   - Alimentare senza Voice Card collegate; misurare con DMM su `U11` (`AMS1117-3.3`): **`+3.30 V ± 0.05 V`**.
   - Verificare `VCAP` (`~1.20 V`), `NRST` (`+3.30 V`), oscillazione quarzo HSE (`CH1` in `10×` ad alta impedenza su pin `OSC_OUT`) e collegamento programmatore `SWD`.
2. **Verifica Bus SPI verso DAC/Voice Card (`ADS1014D`)**:
   - Impostare `CH1 = SPI_SCK`, `CH2 = SPI_MOSI` (`10×`, `2 V/div`, `1–2 µs/div`, trigger **Normal** o **Single** su fronte di salita `CH1`).
   - Inviare un aggiornamento patch/nota dal firmware test: verificare fronti puliti senza ringing eccessivo, livelli `V_OH` conformi alle specifiche (dopo traslatore di livello) e **assenza totale di clock (`0 V` fisso) a riposo** quando nessuna nota/parametro cambia.
3. **Verifica DAC Globali (`U7`, `U8`) e Buffer CV (`U4..U6`)**:
   - Comandare via firmware una rampa `0% → 50% → 100%` su ogni canale CV del bus (`CV_VCO_LFO` .. `CV_ENV2_R`) e misurare sui pin corrispondenti di `J1` con DMM la stabilità e linearità DC.
4. **Verifica LFO Analogici & Rumore Bianco (`ADS1014D`)**:
   - **LFO (`LFO_IN`, `LFO_L_OUT`)**: impostare l'`ADS1014D` in **Roll Mode** (`200 ms/div` – `1 s/div`, `2 V/div`, DC) e verificare l'escursione simmetrica attorno a `0 V` per tutte le forme d'onda (`Sin`, `Tri`, `Saw`, `Random`).
   - **Noise (`NOISE_IN`)**: impostare `CH1` in AC `500 mV/div`, `50 µs/div`, attivare **`FFT`** e verificare uno spettro piatto continuo tra `20 Hz` e `20 kHz` (assenza di ronzio a `50/100 Hz`).

---

## 6. Fase 4 — Collaudo e Taratura `JP8_VoiceCard` (Una Scheda per Volta)

> [!IMPORTANT]
> **Regola di Sicurezza Voice Card**: Inserire **una sola Voice Card alla volta** (preferibilmente su extender o Slot 1), tenendo **rimossi dagli zoccoli** `U13` (`AS3109`), `U17` e `U20` (`AS3310`) finché le tensioni sui pin degli zoccoli non siano state verificate al DMM.

### 4A. Alimentazione Locale e Star-Tie
- Misurare con DMM dopo le ferriti `FB1..FB3`: `+15V_ANA` (`+15.00 V ± 0.05 V`), `-15V_ANA` (`-15.00 V ± 0.05 V`), `+5V_DIG` (`+5.00 V ± 0.10 V`), `R1` (`AGND ↔ DGND < 0.2 Ω`).
- Verificare sugli zoccoli **vuoti** `U13` (`pin 16=+15V`, `pin 8=-15V`, `pin 1=0V`) e `U17`/`U20` (`pin 11=+15V`, `pin 7=0V`, `pin 6` verso `-15V` = `750 Ω`).

### 4B. DAC Locale 16-Bit (`01_digital_dac`)
- Misurare `DAC_VREF` (`U1` pin `3`): deve leggere **`2.500 V ± 0.005 V`**.
- Comandare via firmware i codici DAC `0x0000`, `0x8000`, `0xFFFF` sui canali A e B (`U1` pin `1, 2`) e misurare le uscite scalate `KCV_VCO1` e `KCV_VCO2` (`U2` pin `1, 7`): devono leggere esattamente **`0.000 V`**, **`5.000 V`**, **`10.000 V`** (`±2 mV`).
- Verificare che `DAC8564` e `74HC595` usino Chip Select separati e che le uscite `SW_*` di `U3`/`U4` restino stabili durante l'aggiornamento dei DAC.

### 4C. Dual VCO Core e Taratura `1 V/Oct` (`02_vco_dual`)
1. **Forma d'Onda Dente di Sega (`VCO1_SAW`, `VCO2_SAW`)**:
   - `ADS1014D`: `CH1` su `VCO1_SAW` (`U5` pin `1`), `CH2` su `VCO1_RST` (`U5` pin `7`), `2 V/div`, `500 µs/div`.
   - Verificare rampa perfettamente lineare e impulso di reset netto e stretto (pochi `µs`).
2. **Forme d'Onda Derivate e PWM**:
   - Scorrere le selezioni d'onda (`SAW`, `PLS`, `TRI`, `SQ`/`SIN`) e variare `PWM_CV_OUT`: verificare variazione continua del duty-cycle dell'onda quadra dal `~5%` al `~95%`.
3. **Taratura Precisione `1 V/Oct` (`RV1` per VCO-1, `RV2` per VCO-2)**:
   - Lasciare la scheda accesa almeno **15 minuti** per stabilizzare termicamente `Q1`/`Q3` e `RT1`/`RT2` (`+3300 ppm/°C`).
   - Impostare il DAC di calibrazione (o alimentatore di precisione su `KCV_VCO1`) in passi esatti misurati con DMM: **`1.000 V` → `2.000 V` → `3.000 V` → `4.000 V` → `5.000 V`**.
   - Leggere la frequenza sul frequenzimetro hardware dell'`ADS1014D` (`CH1` sull'uscita `VCO1_OUT`):

| Tensione `KCV` (DMM) | Frequenza Target Esempio (`A2..A6`) | Rapporto Ottava | Tolleranza Target |
| :---: | :---: | :---: | :---: |
| `1.000 V` | `110.0 Hz` | Rif. | — |
| `2.000 V` | `220.0 Hz` | `2.000×` | `±0.4 Hz` (`±3 cent`) |
| `3.000 V` | `440.0 Hz` | `2.000×` | `±0.8 Hz` (`±3 cent`) |
| `4.000 V` | `880.0 Hz` | `2.000×` | `±1.5 Hz` (`±3 cent`) |
| `5.000 V` | `1760.0 Hz` | `2.000×` | `±3.0 Hz` (`±3 cent`) |

   - Regolare **`RV1`** (e poi **`RV2`** per VCO-2) fino a centrare esattamente il raddoppio di frequenza su tutte e 5 le ottave; affinare poi l'offset/calibrazione fine tramite firmware di Auto-Tune.
4. **Test Hard-Sync VCO-2**: Attivare `SW_VCO2_SYNC`, collegare `CH1 = VCO1_SAW` (trigger) e `CH2 = VCO2_SAW`, aumentare `KCV_VCO2` sopra `KCV_VCO1`: verificare che `VCO2_SAW` si resetti ad ogni fronte di reset di `VCO1`.

### 4D. Mix, Cross-Mod, HPF e Celle Discrete `BA662` (`03_mix_xmod_hpf`)
1. **Verifica Linearità e Simmetria Cella `BA662`**:
   - Collegare `DDS OUT` (`1 kHz` sinusoide) tramite **`OUT_1:100` (`~25 mVpp`)** all'ingresso della cella in esame (a VCO disabilitato).
   - Impostare `CH1` sull'uscita bufferizzata (`MIX1_OUT`, `MIX2_OUT`, `HPF_OUT`) a `500 mV/div`, `200 µs/div` + attivare **`FFT`**.
   - Variando la corrente `I_ABC` (`25 µA → 250 µA`), l'ampiezza deve crescere linearmente senza tosature asimmetriche e con armoniche pari/dispari trascurabili nella vista `FFT`.
2. **Verifica HPF (`6 dB/ottava`)**:
   - Con `DDS OUT` tramite `OUT_1:100` sull'ingresso Mix e `CV_HPF_FREQ` alto, eseguire sweep manuale da `50 Hz` a `10 kHz`: verificare attenuazione a `6 dB/oct` alle basse frequenze.

### 4E. Filtro VCF `AS3109` (`04_vcf_as3109`)
1. Spegnere l'alimentazione, inserire `U13` (`AS3109`) nello zoccolo rispettando il pin 1, riaccendere.
2. Iniettare onda dente di sega (`VCO1_SAW` o `DDS OUT` `200 Hz` via `OUT_1:10`).
3. Confrontare `VCF_O2` (`12 dB/oct`) e `VCF_O4` (`24 dB/oct`) su `CH1` e `CH2` attivando la vista **`FFT`**: al diminuire di `CV_VCF_FREQ`, verificare la pendenza doppia di abbattimento delle armoniche superiori in modalità `24 dB` rispetto a `12 dB`.
4. **Taratura Frequenza & Auto-Oscillazione (`RV3`)**:
   - Portare `CV_VCF_RES` al massimo: su `VCF_OUT` deve comparire una **sinusoide pura** di auto-oscillazione.
   - Con `CV_VCF_FREQ` impostato al riferimento di calibrazione (`A4 = 440 Hz`), regolare **`RV3` (`VCF_TUNE`)** leggendo la frequenza sul frequenzimetro dell'`ADS1014D` fino a `440.0 Hz ± 1 Hz`, poi verificare il tracking `1 V/oct` variando `CV_VCF_KF`.

### 4F. Doppio Inviluppo `AS3310` (`06_env_dual_as3310`)
1. Spegnere, inserire `U17` e `U20` (`AS3310`), riaccendere.
2. **Controllo Zener Immediato (DMM)**:
   - Misurare `pin 6` (`ENV1_VEE` / `ENV2_VEE`) verso `AGND`: **DEVE leggere `-7.5 V ± 0.5 V`**. Se legge `-15 V` o `0 V`, spegnere subito e controllare `R50`/`R56` (`750 Ω`).
   - Misurare `ENV_VPEAK` (`U18` pin `7`): deve leggere **`+5.00 V ± 0.10 V`**.
3. **Cattura Forma ADSR (`ADS1014D`)**:
   - Iniettare su `VOICE_GATE` un'onda quadra `0.5–1 Hz` (`DDS OUT` diretto `2.5 Vpp`, oppure segnale gate dalla Motherboard) collegata anche a `CH2` (trigger **Normal** su fronte di salita).
   - Sondare `ENV1_RAW` (`U17` pin `2`) e `ENV2_OUT` (`U20` pin `2`) su `CH1` (`2 V/div`, `200 ms/div`): verificare le 4 fasi **Attack → Decay → Sustain → Release** e il raddoppio/inversione su `ENV1_INV` (`U18` pin `1`).

### 4G. VCA Finale e Taratura `VCA_BAL` Zero-Thump (`05_vca_audio`)
1. **Azzeramento Segnale Audio**: Scollegare o silenziare `VCF_OUT` (`0 Vpp` audio in ingresso a `R42`).
2. **Trigger Ripetitivo**: Pilotare `VOICE_GATE` con `DDS OUT` onda quadra **`2 Hz`** (collegato anche a `CH2` come trigger).
3. **Misura Offset su `AUDIO_OUT`**:
   - Sondare `AUDIO_OUT` con `ADS1014D` `CH1` (`1×`, accoppiamento DC prima, poi AC ad alta sensibilità **`20 mV/div`**, `50 ms/div`).
   - All'apertura del gate di `ENV2` apparirà uno scalino DC (*thump* / *click* di controllo).
4. **Taratura `RV4` (`100k_VCA_BAL`)**:
   - Ruotare lentamente il trimmer multigiro **`RV4`** finché lo scalino DC in apertura/chiusura di `ENV2` scompare completamente scendendo sotto **`< 2 mVpp`**.
5. **Test Audio Finale Voce**: Riattivare `VCF_OUT` e verificare su `AUDIO_OUT` una sinusoide/sega pulita fino a `±5 Vpp` (`10 Vpp` max) senza distorsione di crossover o clipping.

---

## 7. Fase 5 — Collaudo `JP8_AudioIO` (Audio Bilanciato, MIDI, Pedali & USB Isolato)

1. **Verifica Isolamento Galvanico USB-C (`ADuM3160`, a Scheda SPENTA)**:
   - Con DMM in Ohm tra schermatura/GND del connettore USB-C (`USB_EXT_GND`) e `DGND` lato scheda: **DEVE leggere `OL` (`> 20 MΩ`)**. Qualsiasi continuità invalida l'isolamento galvanico!
   - A cavo USB-C collegato al PC (con isolamento intatto): verificare `VBUS1 = 5.0 V`, `VDD1 = 3.3 V` (riferiti a `USB_EXT_GND`) e `VDD2 = 3.3 V` (riferito a `DGND`), quindi verificare enumerazione USB-MIDI sul PC.
2. **Sommatore Audio & Uscite TRS Bilanciate (`J1..J4`)**:
   - Iniettare `DDS OUT` `1 kHz` tramite `OUT_1:10` su ciascun ingresso `AUDIO_VOICE_0..7` (`UPPER`) e `AUDIO_VOICE_8..15` (`LOWER`).
   - Sondare `Tip (HOT)` su `CH1` e `Ring (COLD)` su `CH2` del relativo jack TRS (`J1`, `J2`, `J3`): ampiezza identica e sfasamento esattamente **`180°`**.
   - Attivare sull'`ADS1014D` la modalità **`Lissajous (X-Y)`**: si deve osservare una **linea retta inclinata a `135°`** netta e senza ellissi/sfasamenti.
   - Verificare `J4` (`PHONES`) collegando un carico resistivo `32 Ω` per canale.
3. **Verifica `MIDI IN` (`6N138`), `MIDI OUT`, `MIDI THRU`**:
   - Collegare un controller MIDI a `J10` (`MIDI IN`) e inviare note ripetute.
   - Con `ADS1014D` `CH1` su `MIDI_RX` (trigger **Single** su fronte di discesa, `50 µs/div`, `1 V/div`), verificare pacchetti seriali netti a **`31.250 baud`** (`32 µs` per bit, livello alto strettamente `≤ 3.3 V` verso STM32).
4. **Verifica Pedali (`J5..J9`)**:
   - Verificare con DMM su `PED_VCF` e `PED_VCA` che con pedale a fine corsa la tensione verso l'ADC STM32 non superi mai **`+3.30 V`**.

---

## 8. Fase 6 — Collaudo Schede Pannello (`JP8_Panel_Left`, `Center`, `Right`)

1. **Alimentazioni**: Verificare su `J1` la presenza stabile di `+5V_DIG` e `+3V3` (indispensabile per i partitori analogici e `CD74HC4067`).
2. **Scansione Slider & Potenziometri (`CD74HC4067`)**:
   - Selezionare ciascun canale `0..15` tramite `S0..S3` e muovere il relativo slider/potenziometro da minimo a massimo leggendo `ADC_OUT` con DMM / `ADS1014D` (`Roll Mode`): rampa continua e monotona da **`0.00 V` a `3.30 V`** senza buchi o rumore meccanico.
3. **Shift Register Pulsanti/Switch (`74HC165`)**:
   - Premere ciascun pulsante `PB86-A1` / selettore rotativo / levetta verificando i cambi di bit nei burst su `PAN_SPI_MISO` (`ADS1014D` `CH1 = PAN_SPI_SCK`, `CH2 = PAN_SPI_MISO`).
4. **Driver LED (`TLC5916`) & Display `3621AS`**:
   - Verificare la tensione su `R-EXT` (`~1.2 V` → corrente costante impostata) e l'accensione uniforme di tutti i 32 LED `PB86-A1` e di tutti i segmenti `A..G + DP` dei display doppi `3621AS`.

---

## 9. Matrice Rapida di Troubleshooting (Sintomo → Misura → Causa → Soluzione)

| Sintomo | Misura (`DMM` / `ADS1014D`) | Causa Probabile | Azione Correttiva |
| :--- | :--- | :--- | :--- |
| **Regolatore `±15 V` caldissimo / tensione crolla** | DMM su `J3` cala sotto `14 V`; termica `> 100 °C` | Corto su Backplane/VoiceCard o dissipatore insufficiente | Scollegare schede una alla volta; controllare resistenze a freddo e corrente assorbita |
| **Ronzio `65 kHz` o oscillazione `~730 Hz` in audio** | `ADS1014D` AC `10 mV/div` + `FFT` su `±15 V` | `C_ADJ` (`10 µF`) mancante/inverso o ramo smorzamento `1 Ω + 2200 µF` aperto | Verificare saldatura/polarità `C3`, `C8`, `C_ADJ` su `JP8_PSU` |
| **Voice Card muta su Slot specifici** | DMM su `J1` pin `8` (`CS_N`) e pin `13` (`GATE`) | Errore indirizzamento `SLOT_ID0..3` o `VOICE_GATE_x` non connesso | Verificare tabella binaria `74HC138` e continuità pin fino a `Motherboard` |
| **VCO non oscilla (`VCO_SAW` bloccato a `±13 V`)** | `ADS1014D` su `VCO_ICORE` e `VCO_RST` | Giunzione gate `MMBF4392` in conduzione o `C13`/`C14` (`1000 pF`) aperto | Verificare diodo clamp gate JFET, `U5`/`U8` (`TL072`) e saldatura `Q1`/`Q3` |
| **VCO stonato sulle ottave alte (`1 V/Oct` comprime)** | Frequenza a `4 V`/`5 V` sotto il target | `RV1`/`RV2` starato, `RT1`/`RT2` non accoppiato termicamente o `DAC_VREF != 2.500 V` | Calibrare `RV1`/`RV2` dopo 15 min warm-up; verificare accoppiamento termico `RT`–`Q` |
| **Click / "Thump" ad ogni nota anche senza VCO** | `ADS1014D` `20 mV/div` su `AUDIO_OUT` al gate | `RV4` (`VCA_BAL`) starato o sbilanciamento `BCM847DS` nella cella `VCA` | Tarare `RV4` con audio muto finché il gradino DC è `< 2 mVpp` |
| **VCF muto o non auto-oscilla a `RES` max** | `ADS1014D` su `VCF_C1..C4` e `AS3109` pin `9` | `RV3` sbilanciato, `AS3109` mal inserito o pin `9` sovraccaricato | Verificare resistenza serie su `RV3` e presenza `470 pF` FKP2 |
| **AS3310 caldo o inviluppo assente** | DMM su `AS3310` pin `6` (`VEE`) e pin `13..15` | `R50`/`R56` (`750 Ω`) errato, pin `A/R` scambiati o polarità CV positiva | Verificare `-7.5 V` su pin 6 e polarità negativa `0..-5 V` sui CV `A/D/R` |
| **Switch `CD4052B`/`CD4053B` non commutano** | `ADS1014D` su pin select vs uscita analogica | Segnali logici `3.3 V`/`5 V` insufficienti per `CD4000B` a `±15 V` | Verificare presenza traslatori di livello o switch serie `DG4xx` |
| **Ronzio / Ground loop quando si collega USB al PC** | DMM Ohm tra `USB_EXT_GND` e `DGND` | Ponte accidentale tra i due lati di `ADuM3160` o con chassis | Eliminare ponti sotto `U5`; verificare isolamento `> 20 MΩ` |
| **Host USB-C non riconosce la scheda** | DMM su `CC1`/`CC2`, `VBUS1`, `VDD1`, `VDD2` | Resistenze `Rd 5.1 kΩ` assenti o `SPU`/`PDEN`/`SPD` non a `VDD1/VDD2` | Controllare `5.1 kΩ` su `J13` e pull-up di configurazione su `ADuM3160` |
| **Slider pannello bloccati o valori casuali** | DMM su `J1` pin `7` (`+3V3`) e `ADC_OUT` | `+3V3` assente su flat pannello o `S0..S3` / `SH_LD` non commutanti | Verificare tensione `+3.3 V` sul pannello e segnali di controllo da Motherboard |

---

## 10. Scheda di Collaudo & Firma Qualità (Log di Banco Stampabile)

### A. Schede di Sistema (`PSU`, `Backplane`, `Motherboard`, `AudioIO`, `Panels`)
| Verifica | Valore Target | Misurato | Esito (`PASS/FAIL`) |
| :--- | :---: | :---: | :---: |
| `JP8_PSU`: `+15.00 V` / `-15.00 V` / `+5.00 V` | `±0.05 V` / `±0.05 V` / `±0.10 V` | `_____ / _____ / _____` | `[ ]` |
| `JP8_PSU`: Ripple `65 kHz` a carico (`ADS1014D` `1×`) | `< 2 mVpp` | `_____ mVpp` | `[ ]` |
| `JP8_AudioIO`: Isolamento USB `USB_EXT_GND ↔ DGND` | `OL (> 20 MΩ)` | `_____` | `[ ]` |
| `JP8_AudioIO`: Bilanciamento TRS `Lissajous 135°` | Simmetrico `180°` | `_____` | `[ ]` |
| `JP8_Motherboard`: `+3.30 V`, `SPI` a riposo `0 Hz` | `3.30 V ±0.05 V`, `0 Hz` | `_____` | `[ ]` |

### B. Registro Taratura Voice Card (`Slot 1..16`)
| Slot | Seriale Scheda | `+15V/-15V/+5V` | `DAC_VREF` (`2.500V`) | `VCO-1` Errore `5 oct` | `VCO-2` Errore `5 oct` | `VCF` `A4` (`440 Hz`) | `AS3310` Pin 6 (`-7.5V`) | `VCA_BAL` Thump (`<2 mVpp`) | Firma |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **01** | `VC-01` | `___ / ___ / ___` | `_____ V` | `____ cent` | `____ cent` | `____ Hz` | `___ / ___ V` | `____ mVpp` | `___` |
| **02** | `VC-02` | `___ / ___ / ___` | `_____ V` | `____ cent` | `____ cent` | `____ Hz` | `___ / ___ V` | `____ mVpp` | `___` |
| **03** | `VC-03` | `___ / ___ / ___` | `_____ V` | `____ cent` | `____ cent` | `____ Hz` | `___ / ___ V` | `____ mVpp` | `___` |
| **04** | `VC-04` | `___ / ___ / ___` | `_____ V` | `____ cent` | `____ cent` | `____ Hz` | `___ / ___ V` | `____ mVpp` | `___` |
| **05** | `VC-05` | `___ / ___ / ___` | `_____ V` | `____ cent` | `____ cent` | `____ Hz` | `___ / ___ V` | `____ mVpp` | `___` |
| **06** | `VC-06` | `___ / ___ / ___` | `_____ V` | `____ cent` | `____ cent` | `____ Hz` | `___ / ___ V` | `____ mVpp` | `___` |
| **07** | `VC-07` | `___ / ___ / ___` | `_____ V` | `____ cent` | `____ cent` | `____ Hz` | `___ / ___ V` | `____ mVpp` | `___` |
| **08** | `VC-08` | `___ / ___ / ___` | `_____ V` | `____ cent` | `____ cent` | `____ Hz` | `___ / ___ V` | `____ mVpp` | `___` |
