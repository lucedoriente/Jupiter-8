# Deep Verification Audit Report (Design & PCB Audit) — Jupiter-8 Analog Expander (Rev 1.0)

> 🇮🇹 **Versione italiana disponibile qui**: [VERIFICATION_AUDIT_REPORT.it.md](VERIFICATION_AUDIT_REPORT.it.md)  
> 🔧 **Bench Hardware Debug & Calibration Manual**: [HARDWARE_DEBUG_MANUAL.en.md](HARDWARE_DEBUG_MANUAL.en.md) | [HARDWARE_DEBUG_MANUAL.it.md](HARDWARE_DEBUG_MANUAL.it.md)

**Audit Date**: `2026-12-03`  
**Scope**: Full engineering audit across all 8 KiCad 9.0 boards (`JP8_PSU`, `JP8_VoiceCard`, `JP8_Backplane`, `JP8_Motherboard`, `JP8_AudioIO`, `JP8_Panel_Left`, `JP8_Panel_Center`, `JP8_Panel_Right`), inter-board wiring, datasheet/pinout compliance, electrical safety, and signal integrity.

---

## 1. Executive Verdict: **NO-GO FOR PCB FABRICATION (Rev 1.0)**

> [!CAUTION]
> **FABRICATION HOLD**: Although live KiCad 9.0 automated checks (`kicad-cli sch erc` and `kicad-cli pcb drc --schematic-parity`) and `kicad/scripts/verify_bus_integrity.py` report **0 violations**, this deep verification identified **critical P0 (230 VAC mains safety, thermal overload, component destruction) and P1 (non-datasheet pinouts, logic-level incompatibilities, unverified inter-board bus faults, incomplete analog topologies) defects**.
>
> **Why ERC/DRC gave a false sense of security**: Custom symbols use `passive` pin types instead of `input`/`output`/`power_in`/`power_out` and do not enforce physical datasheet pin mappings; furthermore, `verify_bus_integrity.py` only inspects 4 out of 9 physical board-to-board connections.

### Live Verified Board Metrics (`kicad-cli` + `pcbnew` API)

| Board | Layers | Footprints | Ref `Silk` / `Fab` | Tracks | Vias | Copper Zones | Min Power Track | ERC / DRC / Unconn / Parity |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| [JP8_PSU](../kicad/JP8_PSU) | 2 | 34 | `0` / `30` | 91 | 7 | 2 (`AGND`, `DGND` on `B.Cu`) | `0.50 mm` | `0 / 0 / 0 / 0` |
| [JP8_VoiceCard](../kicad/JP8_VoiceCard) | 4 | 171 | `28` / `141` | 3872 | 408 | 5 (`AGND`, `DGND`, `±15V_ANA`, `+5V_DIG`) | `0.15 mm` | `0 / 0 / 0 / 0` |
| [JP8_Backplane](../kicad/JP8_Backplane) | 4 | 36 | `0` / `26` | 4458 | 89 | **2 zones only** (`AGND`, `DGND` on `In1.Cu`; **0 on `In2.Cu`**) | `0.15–0.20 mm` | `0 / 0 / 0 / 0` |
| [JP8_Motherboard](../kicad/JP8_Motherboard) | 4 | 25 | `0` / `17` | 1122 | 161 | 5 (`AGND`, `DGND`, `±15V_ANA`, `+5V_DIG`) | `0.15 mm` | `0 / 0 / 0 / 0` |
| [JP8_AudioIO](../kicad/JP8_AudioIO) | 4 | 40 | `0` / `36` | 555 | 57 | 5 (`AGND`, `DGND`, `±15V_ANA`, `+5V_DIG`) | `0.15–0.20 mm` | `0 / 0 / 0 / 0` |
| [JP8_Panel_Left](../kicad/JP8_Panel_Left) | 2 | 37 | `0` / `31` | 654 | 54 | 1 (`DGND` on `B.Cu`) | `0.15–0.20 mm` | `0 / 0 / 0 / 0` |
| [JP8_Panel_Center](../kicad/JP8_Panel_Center) | 2 | 41 | `0` / `35` | 824 | 61 | 1 (`DGND` on `B.Cu`) | `0.15–0.20 mm` | `0 / 0 / 0 / 0` |
| [JP8_Panel_Right](../kicad/JP8_Panel_Right) | 2 | 37 | `0` / `31` | 634 | 48 | 1 (`DGND` on `B.Cu`) | `0.15–0.20 mm` | `0 / 0 / 0 / 0` |

**Inter-Board Bus Script (`verify_bus_integrity.py`)**:
- `[PASS]` `VoiceCard J1` ↔ `Backplane J1..J16`: `1024/1024` nominal checks (however, see **P1-5** for `180°` reversed physical slot orientation on the Backplane and **P1-8** for `AUTOTUNE_BUS` / `SPI_CS_N`).
- `[PASS]` `Backplane J19` ↔ `Motherboard J1`: `32/32` match.
- `[PASS]` `Backplane J21` ↔ `AudioIO J14`: `32/32` match.
- `[PASS]` `Motherboard J3` ↔ `AudioIO J15`: `12/12` match.

---

## 2. P0 Findings — Critical Safety, Thermal & Component Burnout Hazards

### P0-1 (`JP8_PSU`) — 230 VAC Mains-to-`DGND` Clearance Violation (`0.50 mm`)
- **Finding**: In `JP8_PSU.kicad_pcb`, the `DGND` copper pour on `B.Cu` spans `(1.0, 52.0)–(124.0, 81.0)` with only **`0.50 mm` clearance** around the 230 VAC THT pads of `J2` (`AC_IN_230V`) and `PS1` (`MeanWell_IRM_20_5` pins 1–2). Furthermore, the `AC_N` trace runs on `B.Cu` from `(23.5, 73.0)` to `(10.0, 56.9)` **directly through the `DGND` zone**.
- **Risk**: Severe violation of IEC 62368-1 safety standards (which require `≥ 6.4 mm` reinforced creepage / `≥ 4.0 mm` clearance between 230 VAC mains and touchable SELV `DGND`). High risk of electric shock, PCB flashover onto digital ground, USB/MIDI ports, and front panel. Also missing a primary AC fuse and surge MOV at `J2`.
- **Fix**: Pull back `DGND` (and all copper on both layers) to create a `≥ 6.5–8.0 mm` keepout around `J2` and the AC pins of `PS1` (ideally with a milled isolation slot on `Edge.Cuts`), and add a mains fuse + MOV.

### P0-2 (`JP8_PSU`) — `MeanWell_IRM_20_5` Footprint Pitch Mismatch
- **Finding**: `JP8_PSU.pretty/MeanWell_IRM_20_5.kicad_mod` places the AC input pins (`pin 1` and `pin 2`) at `Y = ±10.0 mm` (**`20.0 mm` pitch**), whereas the official Mean Well IRM-20-5 datasheet (Case 219A) specifies **`20.8 mm`** between `AC/L` and `AC/N`.
- **Risk**: Mechanical misfit or severe pin stress during assembly.
- **Fix**: Update AC pin spacing to `20.8 mm` (`Y = ±10.4 mm`), verify drill diameter (`≥ 1.3 mm` for `Ø 1.04 mm` pins), and confirm `45.0 mm` longitudinal pitch to DC pins.

### P0-3 (`JP8_PSU`) — Undersized/Uncooled Regulators, Missing `C_ADJ`, and `LM337` Minimum-Load Violation
- **Finding**:
  1. `U1` (`LM317T`) and `U2` (`LM337T`) are rated for `1.5 A` max, below the `2.0–2.5 A` 16-voice spec (and marginal even for 8 voices).
  2. Bare vertical `TO-220` packages with no heatsink space: at `ΔV = 3 V` and `1.5 A`, each regulator dissipates **`4.5 W`** (`~300 °C` junction rise in free air at `RθJA ≈ 65 °C/W` → immediate thermal shutdown).
  3. `C_ADJ = 10 µF` (used in `spice/psu_opzione_b.cir`) is omitted from the schematic, costing `15–20 dB` of 65 kHz ripple rejection.
  4. On `U2` (`LM337T`), `R5 = 240 Ω` sets a quiescent divider load of only `1.25 V / 240 Ω = 5.2 mA`, below the `LM337` worst-case **`10 mA`** minimum load requirement.
  5. Power traces (`±18V`, `±15V`, `+5V`) are routed at only **`0.50 mm`** width.
- **Fix**: Upgrade to `≥ 3 A` regulators (or `LM350`/`LT1085` + high-current negative regulator / pass-transistor stage) with **dedicated heatsinks**, add `C_ADJ = 10 µF` (+ `ADJ` protection diodes), change `LM337` feedback divider to `120 Ω + 1.32 kΩ` (`10.4 mA` minimum load), and widen power traces to `≥ 2.5–3.0 mm` or copper pours.

### P0-4 (`JP8_Backplane`) — Missing `In2.Cu` Power Planes and `0.15 mm` Power Traces
- **Finding**: `JP8_Backplane.kicad_pcb` contains **only 2 zones** (`AGND`, `DGND` on `In1.Cu`) and **zero power planes on `In2.Cu`**. The main `+15V_ANA` (`0.20 mm`), `-15V_ANA` (`0.15 mm`), and `+5V_DIG` (`0.15 mm`) rails feeding all 16 slots are routed as thin signal-width traces.
- **Risk**: Carrying `2.0–2.5 A` over `300+ mm` of `0.15 mm` copper trace causes severe voltage drop (`> 1–2 V`), thermal runaway, and trace burnout.
- **Fix**: Add dedicated `+15V_ANA`, `-15V_ANA`, and `+5V_DIG` copper zones on `In2.Cu` and enforce `≥ 2.5–3.0 mm` power netclasses on outer layers.

### P0-5 (`JP8_VoiceCard`) — Unprotected OTA `I_ABC` Inputs and `RV3` Shorted Directly to `AS3109` Pin 9
- **Finding**:
  1. All 4 discrete `BA662` cells (`MIX1`, `MIX2`, `XMOD`, `HPF` in `03_mix_xmod_hpf.kicad_sch`) wire voltage CV nets (`CV_VCO_MIX`, `CV_XMOD`, `CV_HPF_FREQ`) directly into `net_iabc` (a diode-clamped node sitting near `-13.7 V`) **with zero current-limiting series resistors**.
  2. The same missing `I_ABC` series resistors affect all 3 `LM13700M` ICs (`U11`, `U12`, `U15`, pins `1` and `16`), alongside missing input attenuators (`±5 V` into unlinearized OTA inputs saturating above `±50 mV`) and missing `10 kΩ` pull-down resistors to `-15V_ANA` on Darlington emitter outputs (`BOUT1/2`).
  3. In `04_vcf_as3109.kicad_sch`, trimmer `RV3` (`10k_VCF_TUNE` across `±15V_ANA`) connects its wiper **directly** to `AS3109` pin `9` (`VC`, a low-impedance summing node near `-0.7 V` / virtual ground) with no series summing resistor.
- **Risk**: Immediate overcurrent **destruction** of `BCM847DS` (`Q5`, `Q11`, `Q17`, `Q23`), `LM13700M` ICs, `AS3109`, and Motherboard op-amps; `RV3` also overrides `R36..R39`.
- **Fix**: Add properly scaled `I_ABC` series resistors (`~47 kΩ – 100 kΩ`) to every `BA662` and `LM13700M` control pin, add `100 kΩ / 1 kΩ` input attenuators on `LM13700M` inputs, add `10 kΩ` bias resistors to `-15V_ANA` on `BOUT1/2`, and insert a `100 kΩ – 220 kΩ` series resistor between `RV3` wiper and `VCF_CV_SUM`.

---

## 3. P1 Findings — Blocking Functional, Pinout, Logic-Level & Topology Defects

### P1-1 (`JP8_Motherboard`) — Fabricated `STM32H743VIT6` (`U9`) Pinout & Missing MCU Support
- **Finding**: `U9` (`LQFP-100`) uses arbitrary sequential pin numbers (`1..16` left, `50..65` right) rather than the actual STM32H743VIT6 LQFP-100 map (e.g., `USB_DP/DM` are pins `71/70`, not `11/12`; `NRST` is pin `14`; `VCAP` pins `48/73` and distributed `VDD/VSS/VDDA` pins are missing). Also missing: `VCAP` caps (`2 × 2.2 µF`), `HSE` crystal, `NRST` RC, `BOOT0`, `SWD` header, decoupling caps, and `AMS1117-3.3` (`U11`) IN/OUT capacitors.
- **Fix**: Replace with the official ST LQFP-100 symbol/pinout and add all required power, VCAP, clock, reset, boot, and SWD circuitry.

### P1-2 (`JP8_Motherboard`) — `AD5676` (`U7`, `U8`) Wrong Pinout & Wrong Channel Count
- **Finding**: `AD5676_DAC` (`TSSOP-20`) defines `14` output channels (`pins 7..20`) and `SCLK=1, SDI=2, SYNC_N=3, +5V=4, DGND=5, AGND=6`. Per the official Analog Devices datasheet, the **`AD5676` is an 8-channel DAC** (`VOUT0..VOUT7`), and `TSSOP-20` assigns `VOUT1=1`, `VOUT0=2`, `VDD=3`, `VLOGIC=4`, `GND=5`, `SYNC=6`, `SCLK=7`, `DIN=8`, `GAIN=9`, `VOUT7..4=10..13`, `GND=14`, `RSTSEL=15`, `LDAC=16`, `SDO=17`, `RESET=18`, `VREF=19`, `VOUT3=20`.
- **Fix**: Replace with `3–4 × AD5676R` (using internal `VREF`, matching exact `LFCSP-20`/`TSSOP-20` datasheet pinouts) or a true 16-channel DAC (`AD5360`/`DAC8568`×2).

### P1-3 (`JP8_Motherboard`) — Open-Loop `TL074` Op-Amps & `LFO_U_WAVE` Address Conflict
- **Finding**: `TL074_Q` omits all inverting inputs (`pins 2, 6, 9, 13`); `U1` (`LFO_UPPER`), `U3` (`LFO_LOWER_NOISE`), and `U4..U6` (`CV_BUF_1..3`) have zero feedback loops, zero analog oscillator/noise-diode components. Moreover, `U2` (`CD4052B`) shares `ADDR_0`/`ADDR_1` with Backplane voice slot addressing, corrupting LFO waveform selection whenever a voice is addressed.
- **Fix**: Implement full LFO/Noise analog circuits, close CV buffer feedback loops, and drive `U2` from dedicated GPIO/shift-register lines.

### P1-4 (Inter-Board Bus) — Defects Missed by `verify_bus_integrity.py`
`verify_bus_integrity.py` skips `Backplane J20 ↔ Motherboard J2` and `Motherboard J4/J5/J6 ↔ Panel J1`:
1. **`Backplane J20` ↔ `Motherboard J2`**: Pin `2` is `VOICE_GATE_1` on Backplane and analog `LFO_L_OUT` on Motherboard (**direct analog-to-digital short**); pins `3..16` (`VOICE_GATE_2..15`) are `no_connect` on Motherboard (voices 3–16 can never trigger!).
2. **`Motherboard J4/J5/J6` ↔ `Panel_Left/Center/Right J1`**: Pin `7` (`+3V3`) is `no_connect` on Motherboard (`J4..J6`), leaving all panel pots, sliders, and `CD74HC4067` unpowered!
3. **Panel SPI MISO Contention & `FM25V02A` Conflict**: All 3 panels drive shared `PAN_SPI_MISO` via push-pull `5 V` `74HC165` outputs simultaneously (bus contention + `5 V` overvoltage into `3.3 V` STM32), and `U10` (`3.3 V` `FM25V02A`) shares `PAN_SPI_MISO` with `SPI_SCK`/`SPI_MOSI`.
- **Fix**: Expand `verify_bus_integrity.py` to audit **all 9 inter-board links**, connect all 16 `VOICE_GATE_0..15` lines, supply `+3V3` on `J4..J6` pin 7, isolate `FM25V02A` on a `3.3 V` SPI bus, and use daisy-chained or tri-state `MISO` with `5 V → 3.3 V` level shifting.

### P1-5 (`JP8_Backplane`) — 180° Reversed Card-Edge Slot Orientation
- **Finding**: On `JP8_Backplane`, `AGND` and `±15 V` PSU input (`J17`) sit at the **rear** (`Y ≈ 24 mm`), while `DGND`, `+5 V` PSU input (`J18`), and `74HC138` (`U1/U2`) sit at the **front** (`Y ≈ 118–125 mm`). However, `J1..J16` are placed at `rot = 0°`, putting Digital pins `1–16` at `Y ≈ 22.6 mm` (rear `AGND` zone) and Analog `±15 V` pins `55–64` at `Y ≈ 101.4 mm` (front `DGND` zone) — `180°` reversed relative to `docs/voice_card_bus_spec.md`!
- **Fix**: Rotate slots `180°` (or mirror pad ordering consistently with `VoiceCard J1`) so digital pins `1–16` face the front `DGND` zone and analog power pins `55–64` face the rear `AGND` zone.

### P1-6 (`JP8_Panel_Left/Center/Right`) — Non-Functional Scan, LED & Display Circuits
- **Finding**:
  - `CD74HC4067` (`U1`) omits `S0..S3` (pins `10, 11, 13, 14`) and `EN` (pin `15`).
  - `74HC165` shorts `SH/LD` (pin `1`) to `CLK` (pin `2`) and lacks pull-up resistors on all switches/buttons.
  - `TLC5916` shorts `LE` (pin `4`) to `CLK` (pin `3`) and omits `R-EXT` (pin `15`) and `OE_N` (pin `13`).
  - `Display_3621AS` wires only 2 segments to `LED_0/LED_1`, grounds `DIG1/DIG2`, and omits segment current-limiting resistors.
- **Fix**: Add dedicated `SH/LD`, `LE`, `OE_N`, `S0..S3`, `R-EXT`, `10 kΩ` pull-ups, and full 7-segment multiplexing drivers.

### P1-7 (`JP8_AudioIO`) — Open-Loop `NE5532`, Incomplete `ADuM3160`/USB-C, Unprotected Pedals & MIDI
- **Finding**:
  - `NE5532` (`U1..U3`) omits inverting inputs (`pins 2, 6`), feedback resistors, summing nodes, and inverting drivers (`UP_COLD` and `LO_COLD` are completely undriven).
  - `ADuM3160` (`U5`) omits `VDD1(3)`, `PDEN(4)`, `SPU(5)`, `GND1(8)`, `GND2(9)`, `SPD(12)`, `PIN(13)`, `VDD2(14)`, decoupling caps, and `24 Ω` USB series resistors.
  - `USB-C` (`J13`) omits `5.1 kΩ` `CC1`/`CC2` resistors and `USBLC6-2SC6` ESD protection.
  - `6N138` (`U4`) omits `220 Ω` input resistor, `1N4148` diode, and pull-up/bypass; `MIDI OUT/THRU` omit `220 Ω` resistors/buffers; `MIDI_RX` (`5 V`) and `PED_VCF/VCA` (`+5V_DIG` direct to TRS Ring) overvoltage the `3.3 V` STM32 pins.
- **Fix**: Complete the `NE5532` summing/balancing circuits, wire all `ADuM3160` configuration/power pins + USB-C `Rd` resistors + ESD, add standard MIDI passive/buffer parts, and run pedals/MIDI_RX strictly at `3.3 V` with series/clamp protection.

### P1-8 (`JP8_VoiceCard`) — `AS3310` Pin Swap, Shared `SPI_CS_N`, `CD405x` Voltage Threshold, `AUTOTUNE_BUS` Contention & Incomplete Analog Circuits
- **Finding**:
  1. **`AS3310` (`U17`, `U20`) Pin Swap & Polarity**: Schematic wires `pin 13 = Attack`, `pin 14 = Decay`, `pin 15 = Release`, `pin 12 = NC`. Official `CEM3310/AS3310` pinout has **`pin 13 = Release`, `pin 14 = Decay`, `pin 15 = Attack`** (Attack & Release are swapped; verify exact Alfa Rpar PDF pinout before layout), and A/D/R inputs require **`0..-5 V`** negative CV (vs `0..+5 V` DAC output).
  2. **Shared `SPI_CS_N` Corruption**: `DAC8564` (`U1`) and `74HC595` (`U3/U4`) share `SPI_CS_N`, so every DAC note update corrupts the voice switches latched in `74HC595`.
  3. **`3.3 V → 5 V` SPI Threshold Violation**: `3.3 V` STM32 signals drive `5 V` `74HC138`/`DAC8564`/`74HC595` (`V_IH(min) = 3.5 V`).
  4. **`CD4052B`/`CD4053B` Logic Threshold Failure**: Powered from `±15 V` (`VDD=+15V, VSS=0V, VEE=-15V`), `CD4000B` switches require `V_IH ≥ 11 V`; `5 V` (`74HC595`) or `3.3 V` (`STM32`) control signals will **never switch** them.
  5. **`AUTOTUNE_BUS` Multi-Voice Contention**: All 16 slots tie `U9` (`CD4052B`) `INH` (`pin 6`) to `AGND`, so all 16 voices simultaneously drive `AUTOTUNE_BUS`.
  6. **Incomplete VCO / Mix / HPF / Discrete `BA662` Circuits**: VCOs lack comparator hysteresis, JFET gate clamp diode (`+13.5 V` forward-biases JFET gate!), exponential op-amp summer (`100k/1k` divider gives `10 mV/V`), and VCO-2 waveshapers; `MIX1`/`MIX2` share one `CV_VCO_MIX` (no crossfade); `HPF` `MIX_SUM` has no DC path to `AGND`; schematic `BA662` cells use 2-transistor mirrors + single follower instead of the SPICE-verified 3-transistor Wilson mirrors + Darlington buffer.

---

## 4. P2 Findings — DFM, Silkscreen, Testability & Documentation Hygiene

- **P2-1 (Silkscreen & Test Points)**: `RefOnSilk = 0` on 7 of 8 boards (`28/171` on VoiceCard), hiding component designators on `F.Fab`. Dedicated scope test points (`TP_*`) and ground loops (`AGND`/`DGND`) are missing on all 8 boards.
- **P2-2 (Docs & SPICE)**: [docs/architecture_spec.md](architecture_spec.md) contains local Windows `file:///c:/Users/...` paths; `ngspice` verification should be expanded to cover the exact schematic `BA662` netlist, VCO core, `AS3109` VCF, and `AS3310` ADSR.

---

## 5. Prioritized Rev 2.0 Remediation Roadmap

1. **Safety & Power (P0)**: Enforce `≥ 6.5 mm` AC-to-SELV keepout + fuse/MOV on `JP8_PSU`; fix `IRM-20-5` pitch (`20.8 mm`); upgrade `±15 V` regulators to `≥ 2.5–3 A` with heatsinks, `C_ADJ`, and `120 Ω` divider; add `±15V_ANA`/`+5V_DIG` planes on Backplane `In2.Cu`; add `I_ABC` and `VCF_CV_SUM` series resistors on Voice Card.
2. **Pinouts, Logic Levels & Inter-Board Bus (P1)**: Fix `STM32H743VIT6`, `AD5676` (or `DAC8568`), `AS3310`, `ADuM3160`, `USB-C`, `TL074`, `NE5532`, `CD74HC4067`, `74HC165`, `TLC5916`; fix Backplane slot orientation (`180°`); separate `DAC8564` vs `74HC595` chip-selects; add `3.3 V ↔ 5 V` level shifting and `DG4xx` / level-shifted analog switches; fix `VOICE_GATE_1..15`, panel `+3V3`, and tri-state `MISO`.
3. **Extended Automated Gate**: Upgrade `verify_bus_integrity.py` to check **all 9 inter-board connections**, silkscreen reference visibility, power trace widths, and AC clearance.
4. **Fabrication & Bring-Up**: Proceed to Gerbers only after Rev 2.0 passes all checks with zero findings, then follow [HARDWARE_DEBUG_MANUAL.en.md](HARDWARE_DEBUG_MANUAL.en.md).
