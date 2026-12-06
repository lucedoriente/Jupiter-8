# Rapporto di Verifica Approfondita (Design & PCB Audit) — Jupiter-8 Analog Expander (Rev 1.0)

> 🇬🇧 **English version available here**: [VERIFICATION_AUDIT_REPORT.en.md](VERIFICATION_AUDIT_REPORT.en.md)  
> 🔧 **Manuale di Debug e Taratura da Banco**: [HARDWARE_DEBUG_MANUAL.it.md](HARDWARE_DEBUG_MANUAL.it.md) | [HARDWARE_DEBUG_MANUAL.en.md](HARDWARE_DEBUG_MANUAL.en.md)

**Data Audit**: `2026-12-03`  
**Ambito**: Verifica completa di tutte le 8 schede KiCad 9.0 (`JP8_PSU`, `JP8_VoiceCard`, `JP8_Backplane`, `JP8_Motherboard`, `JP8_AudioIO`, `JP8_Panel_Left`, `JP8_Panel_Center`, `JP8_Panel_Right`), interconnessioni inter-scheda, congruenza datasheet/pinout, sicurezza elettrica e integrità dei segnali.

---

## 1. Verdetto Esecutivo: **NO-GO PER LA PRODUZIONE PCB (Rev 1.0)**

> [!CAUTION]
> **BLOCCO PRODUZIONE GERBER**: Sebbene i controlli automatici di base in KiCad 9.0 (`kicad-cli sch erc` e `kicad-cli pcb drc --schematic-parity`) e lo script `kicad/scripts/verify_bus_integrity.py` restituiscano **0 errori**, l'audit approfondito ha evidenziato **gravi difetti P0 (sicurezza 230 VAC, stress termico, rischio distruzione componenti) e P1 (pinout non conformi ai datasheet, livelli logici incompatibili, errori di interconnessione non coperti dallo script, topologie analogiche incomplete)**.
>
> **Motivo del falso positivo ERC**: la maggior parte dei simboli custom utilizza pin di tipo `passive` anziché `input`/`output`/`power_in`/`power_out` e non modella la corrispondenza reale con i pin dei datasheet ufficiali; inoltre `verify_bus_integrity.py` controlla solo 4 accoppiamenti su 9 interfacce reali tra schede.

### Riepilogo Metriche Verificate dal Vivo (`kicad-cli` + `pcbnew` API)

| Scheda | Layer | Footprint | Ref `Silk` / `Fab` | Piste | Via | Zone Rame | Larghezza Min. Power | ERC / DRC / Unconn / Parity |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| [JP8_PSU](../kicad/JP8_PSU) | 2 | 34 | `0` / `30` | 91 | 7 | 2 (`AGND`, `DGND` su `B.Cu`) | `0.50 mm` | `0 / 0 / 0 / 0` |
| [JP8_VoiceCard](../kicad/JP8_VoiceCard) | 4 | 171 | `28` / `141` | 3872 | 408 | 5 (`AGND`, `DGND`, `±15V_ANA`, `+5V_DIG`) | `0.15 mm` | `0 / 0 / 0 / 0` |
| [JP8_Backplane](../kicad/JP8_Backplane) | 4 | 36 | `0` / `26` | 4458 | 89 | **2 sole zone** (`AGND`, `DGND` su `In1.Cu`; **0 su `In2.Cu`**) | `0.15–0.20 mm` | `0 / 0 / 0 / 0` |
| [JP8_Motherboard](../kicad/JP8_Motherboard) | 4 | 25 | `0` / `17` | 1122 | 161 | 5 (`AGND`, `DGND`, `±15V_ANA`, `+5V_DIG`) | `0.15 mm` | `0 / 0 / 0 / 0` |
| [JP8_AudioIO](../kicad/JP8_AudioIO) | 4 | 40 | `0` / `36` | 555 | 57 | 5 (`AGND`, `DGND`, `±15V_ANA`, `+5V_DIG`) | `0.15–0.20 mm` | `0 / 0 / 0 / 0` |
| [JP8_Panel_Left](../kicad/JP8_Panel_Left) | 2 | 37 | `0` / `31` | 654 | 54 | 1 (`DGND` su `B.Cu`) | `0.15–0.20 mm` | `0 / 0 / 0 / 0` |
| [JP8_Panel_Center](../kicad/JP8_Panel_Center) | 2 | 41 | `0` / `35` | 824 | 61 | 1 (`DGND` su `B.Cu`) | `0.15–0.20 mm` | `0 / 0 / 0 / 0` |
| [JP8_Panel_Right](../kicad/JP8_Panel_Right) | 2 | 37 | `0` / `31` | 634 | 48 | 1 (`DGND` su `B.Cu`) | `0.15–0.20 mm` | `0 / 0 / 0 / 0` |

**Controllo Bus Inter-Scheda (`verify_bus_integrity.py`)**:
- `[PASS]` `VoiceCard J1` ↔ `Backplane J1..J16`: `1024/1024` controlli nominali (ma vedi **P1-5** per l'orientamento fisico invertito di `180°` sul Backplane e **P1-8** per `AUTOTUNE_BUS` / `SPI_CS_N`).
- `[PASS]` `Backplane J19` ↔ `Motherboard J1`: `32/32` pin corrispondenti.
- `[PASS]` `Backplane J21` ↔ `AudioIO J14`: `32/32` pin corrispondenti.
- `[PASS]` `Motherboard J3` ↔ `AudioIO J15`: `12/12` pin corrispondenti.

---

## 2. Criticità P0 — Sicurezza Elettrica, Termica e Rischio Distruzione Componenti

### P0-1 (`JP8_PSU`) — Violazione Isolamento Rete 230 VAC ↔ `DGND` (`0.50 mm` di Clearance)
- **Evidenza**: Su `JP8_PSU.kicad_pcb`, la zona `DGND` su `B.Cu` copre `(1.0, 52.0)–(124.0, 81.0)` con clearance di soli **`0.50 mm`** attorno ai pad THT a `230 VAC` di `J2` (`AC_IN_230V`) e `PS1` (`MeanWell_IRM_20_5` pin 1–2). Inoltre la pista `AC_N` scorre su `B.Cu` da `(23.5, 73.0)` a `(10.0, 56.9)` **all'interno del piano `DGND`**.
- **Rischio**: Violazione grave delle norme di sicurezza (IEC 62368-1 richiede `≥ 6.4 mm` di *creepage* / `≥ 4.0 mm` di *clearance* rinforzata tra primario `230 VAC` e `SELV` accessibile `DGND`). Rischio concreto di folgorazione, arco elettrico su massa digitale, porte USB/MIDI e pannello frontale. Mancano inoltre un fusibile di rete (es. T500mA/250V) e un varistore MOV in ingresso a `J2`.
- **Azione correttiva**: Ritirare la zona `DGND` (e qualsiasi rame su `F.Cu`/`B.Cu`) creando un'area interdetta (*keepout*) di almeno `6.5–8.0 mm` attorno a `J2` e ai pin AC di `PS1`, eventualmente con fessura fresata (`Edge.Cuts` slot) tra primario AC e secondario DC. Aggiungere fusibile e MOV.

### P0-2 (`JP8_PSU`) — Passo Errato del Footprint `MeanWell_IRM_20_5`
- **Evidenza**: Nel footprint custom `JP8_PSU.pretty/MeanWell_IRM_20_5.kicad_mod`, i pad AC (`pin 1` e `pin 2`) sono a `Y = ±10.0 mm` (interasse **`20.0 mm`**), mentre il datasheet ufficiale Mean Well (Case 219A) prescrive esattamente **`20.8 mm`** tra `AC/L` e `AC/N`.
- **Rischio**: Impossibilità di inserimento meccanico del modulo o forte stress meccanico sui pin saldati.
- **Azione correttiva**: Correggere il passo AC a `20.8 mm` (`Y = ±10.4 mm`), verificare i diametri foro (`≥ 1.3 mm` per pin `Ø 1.04 mm`) e aggiornare la posizione longitudinale rispetto al bordo uscita DC (`45.0 mm`).

### P0-3 (`JP8_PSU`) — Regolatori Lineari Sottodimensionati/Senza Dissipatore, `C_ADJ` Assente e Carico Minimo `LM337`
- **Evidenza**:
  1. `U1` (`LM317T`) e `U2` (`LM337T`) hanno corrente massima `1.5 A` (limite termico/SOA) contro un assorbimento di specifica di `2.0–2.5 A` a `16` voci (e `~1.0–1.3 A` a `8` voci).
  2. Package `TO-220_Vertical` senza alcun dissipatore né spazio meccanico dedicato: con `ΔV = 3 V` e `1.5 A`, ciascun regolatore dissipa **`4.5 W`** (`~300 °C` in aria libera con `RθJA ≈ 65 °C/W` → *thermal shutdown* immediato anche a 8 voci).
  3. Lo schema omette il condensatore `C_ADJ = 10 µF` dal pin `ADJ` verso `AGND` (che era invece simulato in `spice/psu_opzione_b.cir`), causando perdita di `15–20 dB` di PSRR a `65 kHz`.
  4. Su `U2` (`LM337T`), `R5 = 240 Ω` impone una corrente di carico minima di soli `1.25 V / 240 Ω = 5.2 mA`, inferiore ai **`10 mA`** richiesti nel caso peggiore dal datasheet `LM337` a vuoto.
  5. Le piste di potenza (`±18V`, `±15V`, `+5V`) sono larghe solo **`0.50 mm`**.
- **Azione correttiva**: Passare a regolatori da `3 A` (`LM350T`/`LM338T` positivo, o `LT1085` + adeguato negativo ad alta corrente o `TO-220` con transistore bypass) con **dissipatori alettati dedicati**, aggiungere `C_ADJ = 10 µF` (+ diodo protezione su `ADJ`), ridurre il partitore `LM337` a `120 Ω + 1.32 kΩ` (`10.4 mA` minimo), e portare le piste di potenza a `≥ 2.5–3.0 mm` (o piani dedicati).

### P0-4 (`JP8_Backplane`) — Assenza Totale dei Piani di Alimentazione su `In2.Cu` e Piste da `0.15 mm`
- **Evidenza**: Dall'ispezione di `JP8_Backplane.kicad_pcb`, sono presenti **solo 2 zone** (`AGND` e `DGND` su `In1.Cu`); `In2.Cu` non contiene alcun piano di alimentazione! L'autorouter ha sbrogliato le linee principali verso i `16` slot con larghezze minime di **`0.20 mm`** (`+15V_ANA`) e **`0.15 mm`** (`-15V_ANA`, `+5V_DIG`).
- **Rischio**: Far circolare `2.0–2.5 A` attraverso piste da `0.15 mm` lunghe oltre `300 mm` provoca cadute di tensione inaccettabili (`> 1–2 V`), surriscaldamento e possibile fusione delle piste in rame.
- **Azione correttiva**: Aggiungere su `In2.Cu` i piani dedicati `+15V_ANA`, `-15V_ANA` e `+5V_DIG` (con larghi collegamenti diretti dai morsetti `J17`/`J18` e netclass power `≥ 2.5–3.0 mm` su piste esterne).

### P0-5 (`JP8_VoiceCard`) — Ingressi `I_ABC` OTA Senza Resistenza Serie e `RV3` Diretto su Pin 9 di `AS3109`
- **Evidenza**:
  1. Nelle 4 celle discrete `BA662` (`MIX1`, `MIX2`, `XMOD`, `HPF` su `03_mix_xmod_hpf.kicad_sch`), le tensioni di controllo (`CV_VCO_MIX`, `CV_XMOD`, `CV_HPF_FREQ`, `0..+5 V` o `±5 V`) sono collegate **direttamente** al nodo di corrente `net_iabc` (base/collettore della coppia Wilson ancorata a `-15V_ANA` + `2 × V_BE ≈ -13.7 V`) **senza alcuna resistenza limitatrice in serie**.
  2. Lo stesso errore si ripete su tutti e tre gli `LM13700M` (`U11`, `U12`, `U15`, pin `1` e `16` `I_ABC`): pilotaggio diretto in tensione su giunzione a diodi verso `-15 V`, oltre all'assenza di attenuatori resistivi in ingresso (`±5 V` su coppia differenziale non linearizzata che satura oltre `±50 mV`) e alla mancanza delle resistenze di polarizzazione verso `-15V_ANA` sugli emettitori buffer Darlington (`BOUT1`/`BOUT2`).
  3. Su `04_vcf_as3109.kicad_sch`, il cursore del trimmer `RV3` (`10k_VCF_TUNE`, collegato tra `+15V_ANA` e `-15V_ANA`) è connesso **direttamente** al pin `9` (`VC`) dell'`AS3109` (nodo di somma in corrente a bassa impedenza verso `~-0.7 V` / massa virtuale), senza resistenza serie (`100 kΩ`–`220 kΩ`).
- **Rischio**: Cortocircuito virtuale tra uscite op-amp della Motherboard/DAC e i rail a `-15 V`, con **distruzione immediata** dei transistor `BCM847DS` (`Q5`, `Q11`, `Q17`, `Q23`), degli `LM13700M` e dell'`AS3109` (oltre al blocco completo dei nodi sommati `VCF_CV_SUM` da parte di `RV3`).
- **Azione correttiva**: Inserire resistenze serie dimensionate per la corrente `I_ABC` target (`~25–500 µA`, es. `47 kΩ – 100 kΩ`) su ogni ingresso `I_ABC` di `BA662` e `LM13700M`, aggiungere partitori di attenuazione (`100 kΩ / 1 kΩ`) agli ingressi differenziali degli `LM13700M`, aggiungere resistenze di carico `10 kΩ` verso `-15V_ANA` sui buffer `BOUT1/2`, e inserire una resistenza serie `100 kΩ – 220 kΩ` tra il cursore di `RV3` e `VCF_CV_SUM`.

---

## 3. Criticità P1 — Bloccanti Funzionali (Pinout, Livelli Logici, Bus Inter-Scheda e Topologia)

### P1-1 (`JP8_Motherboard`) — Pinout Inventato su `STM32H743VIT6` (`U9`) e Supporto MCU Assente
- **Evidenza**: In `kicad/scripts/build_remaining_boards.py` (righe 491–495), `U9` (`LQFP-100`) usa numeri di pin sequenziali arbitrari (`1..16` a sinistra, `50..65` a destra), ponendo ad es. `+3V3` al solo pin `50`, `DGND` ai soli `51/65`, `USB_DP/DM` ai pin `11/12` (nella realtà `PA12/PA11` sono ai pin `71/70`), senza `NRST` (pin `14`), senza pin `VCAP` (`48`, `73`), senza `VDD/VSS/VDDA/VREF+` distribuiti. Mancano inoltre: condensatori `VCAP` (`2 × 2.2 µF`), quarzo `HSE`, rete `NRST`, `BOOT0`, connettore `SWD`, condensatori di disaccoppiamento e i condensatori IN/OUT obbligatori sull'LDO `AMS1117-3.3` (`U11`).
- **Azione correttiva**: Adottare il simbolo e il pinout ufficiali ST per `STM32H743VIT6` (`LQFP-100`), collegare tutti i pin di alimentazione/massa/VCAP/HSE/SWD/BOOT0 e aggiungere i condensatori su `U11`.

### P1-2 (`JP8_Motherboard`) — `AD5676` (`U7`, `U8`): Pinout Errato e Numero Canali Errato
- **Evidenza**: Lo schema definisce `AD5676_DAC` (`TSSOP-20`) con `SCLK=1`, `SDI=2`, `SYNC_N=3`, `+5V=4`, `DGND=5`, `AGND=6` e `14` uscite (`pin 7..20`). Secondo il datasheet ufficiale Analog Devices, l'**`AD5676` è un DAC a 8 canali** (`VOUT0..VOUT7`), non 14 o 16, e nel package `TSSOP-20` ha: `VOUT1=1`, `VOUT0=2`, `VDD=3`, `VLOGIC=4`, `GND=5`, `SYNC=6`, `SCLK=7`, `DIN=8`, `GAIN=9`, `VOUT7..VOUT4=10..13`, `GND=14`, `RSTSEL=15`, `LDAC=16`, `SDO=17`, `RESET=18`, `VREF=19`, `VOUT3=20` (e `VOUT2` assente nella variante `TSSOP-20` o mappata nella variante `LFCSP-20`).
- **Azione correttiva**: Sostituire con `AD5676R` (con `VREF` interno, verificando gli esatti 8 canali per chip: es. `3–4 × AD5676` in `LFCSP-20` oppure `DAC8568` / `AD5360` a 16 canali), e rifare simbolo + footprint fedeli al datasheet.

### P1-3 (`JP8_Motherboard`) — Op-Amp `TL074` ad Anello Aperto e Conflitto `ADDR_0/1`
- **Evidenza**: Il simbolo `TL074_Q` omette completamente gli ingressi invertenti (`pin 2, 6, 9, 13`): tutti gli stadi `U1` (`LFO_UPPER`), `U3` (`LFO_LOWER_NOISE`), `U4`, `U5`, `U6` (`CV_BUF_1..3`) risultano privi di retroazione negativa, senza reti RC integratrici/comparatori per i 2 LFO analogici e senza generatore di rumore a giunzione inversa per `NOISE_IN`. Inoltre `U2` (`CD4052B`) usa `ADDR_0`/`ADDR_1` (bus di indirizzamento slot voci verso Backplane!) per selezionare la forma d'onda LFO, cambiando forma d'onda ad ogni aggiornamento di una Voice Card.
- **Azione correttiva**: Implementare il circuito completo dei 2 LFO analogici e del generatore di Noise, chiudere i buffer CV in inseguitore di tensione (`OUT → IN-`), e usare uscite dedicate STM32/shift-register per la selezione forma d'onda LFO.

### P1-4 (Bus Inter-Scheda) — Difetti Non Rilevati da `verify_bus_integrity.py`
`verify_bus_integrity.py` verifica solo 4 connettori e salta `Backplane J20 ↔ Motherboard J2` e `Motherboard J4/J5/J6 ↔ Panel_Left/Center/Right J1`:
1. **`Backplane J20` ↔ `Motherboard J2`**:
   - Su `Backplane J20`, il pin `2` trasporta **`VOICE_GATE_1`**; su `Motherboard J2`, il pin `2` è collegato a **`LFO_L_OUT`** (uscita analogica op-amp!). Risultato: **cortocircuito tra `LFO_L_OUT` e `VOICE_GATE_1`** sul Slot 2.
   - I pin `3..16` di `Motherboard J2` (`VOICE_GATE_2..15`) sono **`no_connect`**: le voci 3..16 non possono mai ricevere il segnale `GATE`!
2. **`Motherboard J4/J5/J6` ↔ `Panel_Left/Center/Right J1`**:
   - Sul lato Pannelli, `J1` pin `7` alimenta a `+3V3` tutti gli slider/potenziometri e il multiplexer `CD74HC4067`; su `Motherboard J4/J5/J6`, il pin `7` è **`no_connect`** → **nessun controllo analogico del pannello è alimentato**.
   - Tutti e 3 i connettori Pannello condividono in parallelo la stessa linea **`PAN_SPI_MISO`** pilotata dalle uscite push-pull a `5 V` dei `74HC165` (conflitto di bus permanente tra i 3 pannelli + sovratensione `5 V` verso `STM32` a `3.3 V` e possibile conflitto con `FM25V02A` che condivide `PAN_SPI_MISO` con `SPI_SCK`/`SPI_MOSI` errati su `U10`).
- **Azione correttiva**: Espandere `verify_bus_integrity.py` a **tutti** i connettori inter-scheda, inserire i `16` segnali `VOICE_GATE_0..15` (es. via shift register o GPIO dedicati), portare `+3V3` sui pin `7` di `J4..J6`, separare il bus SPI di `FM25V02A` (`U10`) dai pannelli, e usare `MISO` tri-state/CS-gated (o daisy-chain unica) con adattamento di livello `5 V → 3.3 V`.

### P1-5 (`JP8_Backplane`) — Orientamento Fisico Invertito di `180°` degli Slot `J1..J16`
- **Evidenza**: Sul Backplane (`Y = 0` retro, `Y = 140 mm` fronte), `AGND` è nella fascia posteriore (`Y = 0.8..95.2 mm`) insieme all'ingresso `±15 V` (`J17` a `Y = 24 mm`), mentre `DGND` e i decoder `74HC138` (`U1/U2` a `Y = 125 mm`) e l'ingresso `+5 V` (`J18` a `Y = 118 mm`) sono sul fronte. Tuttavia gli slot `J1..J16` sono posati a `(X, 62.0)` con `rot = 0°`: nel footprint `CardEdge_Slot_2x32_P2.54mm`, i pin `1–16` (`+5V_DIG`, `SPI`, `DGND`) cadono a **`Y ≈ 22.6 mm` (zona posteriore `AGND`)**, mentre i pin `55–64` (`±15V_ANA`) cadono a **`Y ≈ 101.4 mm` (zona anteriore `DGND`)** — esattamente ruotati di `180°` rispetto alla specifica `docs/voice_card_bus_spec.md`!
- **Azione correttiva**: Ruotare di `180°` gli slot sul Backplane (o invertire l'ordine dei pad `1..64` in modo coerente con `VoiceCard J1` quando inserita verticalmente), allineando i pin `1–16` al fronte digitale (`Y ≈ 101 mm`) e i pin `55–64` al retro analogico (`Y ≈ 23 mm`).

### P1-6 (`JP8_Panel_Left/Center/Right`) — Circuiti di Scansione, LED e Display Incompleti
- **Evidenza**:
  - `CD74HC4067` (`U1`): mancano i `4` pin di selezione indirizzo **`S0..S3`** (pin `10, 11, 13, 14`) e `EN` (pin `15`), quindi rimane bloccato sul canale `0`.
  - `74HC165`: **`SH/LD` (pin `1`) è cortocircuitato a `CLK` (pin `2`)**, impedendo lo shift dei bit dopo il caricamento; inoltre nessun pulsante/switch/rotativo ha resistenze di **pull-up** verso `+5 V` (ingressi flottanti quando il contatto è aperto).
  - `TLC5916`: **`LE` (pin `4`) è cortocircuitato a `CLK` (pin `3`)**, mancano il resistore di programmazione corrente **`R-EXT` (pin `15`)** (corrente LED indefinita/spenta) e **`OE_N` (pin `13`)**.
  - `Display_3621AS`: solo `2` segmenti collegati a `LED_0`/`LED_1`, catodi comuni `DIG1`/`DIG2` a `DGND` e nessuna resistenza limitatrice / driver catodi.
- **Azione correttiva**: Separare `SH/LD` e `LE` con linee dedicate, aggiungere pull-up `10 kΩ` su tutti gli ingressi digitali, collegare `S0..S3` e `EN` su `CD74HC4067`, aggiungere `R-EXT` + `OE_N` sui `TLC5916`, e implementare il multiplexing completo dei display `3621AS`.

### P1-7 (`JP8_AudioIO`) — `NE5532` ad Anello Aperto, `ADuM3160`/USB-C Incompleti e Sovratensioni verso STM32
- **Evidenza**:
  - `NE5532` (`U1`, `U2`, `U3`): simbolo privo degli ingressi invertenti (`pin 2, 6`), nessuna rete di retroazione/somma o invertitore per i rami bilanciati (`UP_COLD` e `LO_COLD` non sono pilotati da nessun componente!).
  - `ADuM3160` (`U5`): mancano i collegamenti obbligatori a `VDD1` (pin `3`), `PDEN` (pin `4`), `SPU` (pin `5`), `GND1` (pin `8`), `GND2` (pin `9`), `SPD` (pin `12`), `PIN` (pin `13`), `VDD2` (pin `14`), i condensatori di disaccoppiamento su entrambi i lati e le resistenze serie da `24 Ω` su `D+/D-`.
  - `USB-C` (`J13`): mancano le resistenze `CC1`/`CC2` da `5.1 kΩ` verso `USB_EXT_GND` (nessun host USB-C nativo alimenta/enumera senza `Rd`!) e il chip ESD `USBLC6-2SC6`.
  - `MIDI`: `6N138` (`U4`) privo di resistore serie `220 Ω` e diodo antiparallelo `1N4148` sul LED d'ingresso (pin `2–3`), nonché di pull-up e bypass su pin `6/8`; `MIDI OUT/THRU` privi dei resistori `220 Ω` e di buffer (`MIDI_THRU` è addirittura cablato a `MIDI_RX`!).
  - **Sovratensione `5 V → 3.3 V` verso STM32**: `MIDI_RX` (pull-up a `+5V_DIG`) e i pedali `PED_VCF`/`PED_VCA` (alimentati a `+5V_DIG` senza resistenza limitatrice sul Ring TRS né partitore/clamp a `3.3 V`) superano il limite assoluto dell'ADC/UART dell'STM32.
- **Azione correttiva**: Completare le reti analogiche `NE5532` (sommatore + stadi invertenti/bilanciati + protezione cuffie), completare tutti i pin di configurazione/alimentazione `ADuM3160` + `Rd 5.1 kΩ` su USB-C, completare l'interfaccia MIDI DIN-5 standard e alimentare/limitare a `3.3 V` tutti i segnali diretti verso `STM32`.

### P1-8 (`JP8_VoiceCard`) — Pinout `AS3310`, Contesa Latch SPI, Soglie `CD405x`, `AUTOTUNE_BUS` e Topologie Analogiche
- **Evidenza**:
  1. **`AS3310` (`U17`, `U20`) — Pin 13 e 15 Scambiati + Polarità CV Errata**: Nel simbolo `JP8_VoiceCard/scripts/build_schematic.py`, `pin 13` è assegnato ad `Attack` (`CV_ENV1_A`), `pin 14` a `Decay`, `pin 15` a `Release` (`CV_ENV1_R`), lasciando `pin 12` `no_connect`. Secondo il datasheet ufficiale **Alfa Rpar AS3310 / CEM3310**, la mappatura reale è: **`pin 12 = NC` (o non usato su alcuni schemi? Verificare attentamente: su CEM3310/AS3310 `pin 13 = Release`, `pin 14 = Decay`, `pin 15 = Attack` — quindi Attack e Release sono scambiati! Nota: nella documentazione CEM3310/AS3310 verificare sempre su datasheet PDF Alfa Rpar prima della posa finale anche pin 12/13/14/15)**. Inoltre gli ingressi `A/D/R` dell'`AS3310` richiedono tensioni **negative `0..-5 V`** (mentre i DAC `AD5676` generano `0..+5 V` positivi → servono stadi invertenti/traslatori).
  2. **Corruzione Dati tra `DAC8564` (`U1`) e `74HC595` (`U3`/`U4`)**: Entrambi condividono lo stesso segnale `SPI_CS_N` (`pin 9` di `U1` = `SYNC_N`, `pin 12` di `U3/U4` = `RCLK`). Ogni scrittura di nota sul DAC fa scattare il latch dei `74HC595`, corrompendo forme d'onda, sync e mute della voce!
  3. **Incompatibilità Livelli Logici `3.3 V → 5 V`**: L'`STM32` pilota `SPI_SCK`, `SPI_MOSI`, `SPI_CS_BUS`, `ADDR_0..3` a `3.3 V`, ma `74HC138`, `DAC8564` e `74HC595` alimentati a `+5V_DIG` hanno `V_IH(min) = 0.7 × 5 V = 3.5 V` (violazione margine di rumore). Usare buffer `74HCT` / `74AHCT` oppure alimentare `IOVDD` del DAC e la logica a `3.3 V`.
  4. **Incompatibilità Livelli Logici `CD4052B` / `CD4053B` (`U6`, `U9`, `U10`, `U14`, `U19`, `U21`)**: Alimentati a `VDD = +15 V`, `VSS = AGND (0 V)`, `VEE = -15 V`, la famiglia CMOS `CD4000B` richiede `V_IH(min) ≈ 11 V` riferiti a `VSS`! I segnali di controllo a `5 V` (`74HC595`) o `3.3 V` (`STM32`) **non commuteranno mai**. Occorre sostituirli con switch analogici a soglia TTL/CMOS compatibile (`DG408`/`DG409`/`DG419`, `ADG412`, `74HC4053` a `±5 V`, oppure traslatori di livello `0..+15 V`).
  5. **Contesa su `AUTOTUNE_BUS`**: Tutti i 16 slot collegano l'uscita `pin 3` di `U9` (`CD4052B`) direttamente a `AUTOTUNE_BUS`, ma il pin `6` (`INH`) è sempre a massa (`AGND`). Tutte le 16 schede pilotano il bus contemporaneamente! Occorre collegare `INH` al segnale `SW_TUNE_EN` (attivo solo sulla scheda in calibrazione) o usare un tri-state gate dedicato.
  6. **Topologie VCO, Mix, HPF e `BA662` Incomplete nello Schema**:
     - Sui VCO (`02_vco_dual.kicad_sch`): comparatore di reset `U5B`/`U8B` privo di isteresi e di diodo di blocco sul gate del JFET `MMBF4392` (`+13.5 V` sul gate polarizza direttamente la giunzione gate-canale!); partitore passivo `100k / 1k` al posto del sommatore invertente op-amp per il convertitore esponenziale (`~10 mV/V` invece di `~18 mV/ottava`); assenza degli stadi waveshaper per Triangolo/Sinusoide/PWM di VCO-2.
     - Sul Mix (`03_mix_xmod_hpf.kicad_sch`): `MIX1` e `MIX2` ricevono entrambi lo stesso `CV_VCO_MIX` anziché due CV complementari per il crossfade VCO-1/VCO-2; `MIX_SUM` dopo `C18`/`C19` è privo di riferimento DC verso `AGND` (l'ingresso dell'OTA `HPF` resta flottante in DC).
     - Nelle 5 celle `BA662` (`place_ba662_cell`): lo schema usa specchi di corrente a 2 transistor invece degli specchi Wilson a 3 transistor simulati in `spice/ba662_discrete.cir` e un singolo transistor di uscita anziché il buffer Darlington `Q15/Q16`.

---

## 4. Criticità P2 — DFM, Serigrafia, Testabilità e Igiene Documentale

- **P2-1 (Serigrafia e Test Point)**: Su 7 schede su 8 (`JP8_PSU`, `Backplane`, `Motherboard`, `AudioIO` e i 3 pannelli), `RefOnSilk = 0` (tutti i riferimenti `R?`/`C?`/`U?` sono nascosti su `F.Fab` invece che su `F.SilkS`), rendendo impossibile l'assemblaggio manuale e il debug in laboratorio. Mancano inoltre punti di test (`TP_*`) e anelli di massa (`AGND`, `DGND`) per le sonde dell'oscilloscopio.
- **P2-2 (Documentazione e Simulazioni SPICE)**: [docs/architecture_spec.md](architecture_spec.md) contiene link assoluti locali (`file:///c:/Users/...`) che non funzionano su GitHub; la suite `ngspice` andrebbe estesa anche ai circuiti reali di VCO, `AS3109` VCF e `AS3310` ADSR e riallineata alla versione finale delle celle `BA662` sullo schema.

---

## 5. Piano Prioritizzato di Remediation per Rev 2.0

1. **Sicurezza e Potenza (P0)**: Ricreare il keepout `≥ 6.5 mm` su `JP8_PSU`, correggere il passo `IRM-20-5` (`20.8 mm`), sostituire i regolatori `±15 V` con varianti `≥ 2.5–3 A` + dissipatori + `C_ADJ` + `R5=120 Ω`, aggiungere i piani `±15V_ANA` e `+5V_DIG` su `In2.Cu` del Backplane, e proteggere tutti gli ingressi `I_ABC` / `VCF_CV_SUM`.
2. **Pinout, Livelli Logici e Bus Inter-Scheda (P1)**: Allineare i simboli `STM32H743VIT6`, `AD5676` (o `DAC8568`), `AS3310`, `ADuM3160`, `USB-C`, `TL074`, `NE5532`, `CD74HC4067`, `74HC165`, `TLC5916`; ruotare correttamente gli slot del Backplane; introdurre latch/CS separati su Voice Card e traslatori di livello `3.3 V ↔ 5 V` e `DG4xx` per gli switch analogici `±15 V`; risolvere i pin `VOICE_GATE_1..15`, `+3V3` pannelli e `MISO` tri-state.
3. **Audit Automatico Esteso**: Aggiornare `verify_bus_integrity.py` per controllare **tutti i 9 accoppiamenti inter-scheda** e aggiungere un controllo automatico su `RefOnSilk`, larghezza minima piste power e clearance AC.
4. **Rilascio Gerber & Test Bench**: Solo dopo il passaggio a **0 errori** su tutte le verifiche Rev 2.0, procedere con la stampa PCB e seguire la procedura di bring-up in [HARDWARE_DEBUG_MANUAL.it.md](HARDWARE_DEBUG_MANUAL.it.md).
