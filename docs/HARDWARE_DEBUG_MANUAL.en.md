# Bench Hardware Debug, Verification & Calibration Manual — Jupiter-8 Analog Expander

> 🇮🇹 **Versione italiana disponibile qui**: [HARDWARE_DEBUG_MANUAL.it.md](HARDWARE_DEBUG_MANUAL.it.md)  
> 📋 **Deep Verification Audit Report (Rev 1.0)**: [VERIFICATION_AUDIT_REPORT.en.md](VERIFICATION_AUDIT_REPORT.en.md) | [VERIFICATION_AUDIT_REPORT.it.md](VERIFICATION_AUDIT_REPORT.it.md)

**Required Bench Instruments**:
- **Oscilloscope + Built-in DDS Signal Generator**: **FNIRSI 1014D / ADS1014D** (`2 channels`, `100 MHz`, `1 GSa/s`, built-in DDS generator `~2.5 Vpp` `1 Hz` step, `FFT` spectrum analysis, `Lissajous X-Y` mode, `Roll Mode`, `Auto / Normal / Single` trigger).
- **Digital Multimeter (DMM)**: DC Voltage (`mV / V`), Resistance / Continuity, Diode Test mode.

> [!CAUTION]
> **MANDATORY PRE-TEST WARNING**: **Rev 1.0** contains blocking **P0/P1** hardware defects documented in [VERIFICATION_AUDIT_REPORT.en.md](VERIFICATION_AUDIT_REPORT.en.md) (including `230 VAC ↔ DGND` clearance violation on `JP8_PSU`, wrong pinouts on `STM32`/`AD5676`/`AS3310`, and unprotected OTA `I_ABC` inputs). **Do NOT fabricate or power up Rev 1.0 boards**: use this manual exclusively on **corrected Rev 2.0 boards** or isolated, corrected bench test subcircuits.

---

## 1. Bench Setup & Instrument Safety (`ADS1014D` + DMM)

### 1.1 Critical Safety Rules for the `ADS1014D` Oscilloscope
1. **Shared Ground Across CH1, CH2, and DDS Output**: The BNC ground shells of `CH1`, `CH2`, and `DDS OUT` are tied together internally and referenced to the oscilloscope's 5V USB power ground. **NEVER clip the probe ground lead to any non-ground node**, and **NEVER** connect it to `230 VAC` mains (`J2`/`PS1` primary on `JP8_PSU`). Use only a **CAT III DMM** or an isolation transformer on mains circuits.
2. **`1×` vs `10×` Probes**:
   - Use **`1×`** (AC coupling, `10–20 mV/div`) strictly for **low-level rail ripple** measurements (`< 5 V`), ideally using the short ground spring tip instead of the long alligator clip lead.
   - Use **`10×`** for all `±15 V` analog stages, VCO, VCF, ADSR, and SPI/MIDI digital signals (ensure the `ADS1014D` channel menu matches `1X` or `10X`).
3. **`10×` Probe Compensation**: Connect `CH1` to `DDS OUT` set to a **`1 kHz` Square Wave** and adjust the probe's compensation trimmer until edges are crisp and flat (no rounding or overshoot).

### 1.2 Mandatory Passive DDS Attenuator Adapter (`2.5 Vpp` → Synth Signal Levels)
The `ADS1014D` built-in DDS outputs a fixed amplitude of roughly **`2.5 Vpp`**. Differential OTA stages (`BA662` and `LM13700`) operate linearly within **`±20–50 mVpp`**: feeding `2.5 Vpp` directly will hard-clip them. Build this simple 2-resistor passive adapter on a small BNC breakout or breadboard:

| Adapter Tap | Passive Network (from `DDS OUT`) | Resulting Amplitude | Debug Use Case |
| :--- | :--- | :---: | :--- |
| **`OUT_1:100` (OTA)** | `100 nF` AC cap in series → `R_ser = 100 kΩ` → output node + `R_gnd = 1 kΩ` to `AGND` | **`~25 mVpp`** | Direct injection into `BA662` (`MIX`, `XMOD`, `HPF`, `VCA`) & `LM13700` inputs |
| **`OUT_1:10` (Audio)** | `100 nF` AC cap in series → `R_ser = 10 kΩ` → output node + `R_gnd = 1 kΩ` to `AGND` | **`~227 mVpp`** | Testing `AudioIO` summers (`AUDIO_VOICE_0..15`) & op-amp stages |
| **`OUT_DIRECT` (Logic/Gate)** | Direct from `DDS OUT` (`~2.5 Vpp` square wave) | **`~2.5 Vpp`** | Triggering `VOICE_GATE`, `ARP_CLK`, digital inputs (`1 Hz – 10 kHz`) |

### 1.3 First-Power-Up Protection
- Power individual DC boards initially from a **current-limited bench PSU** set to `100–150 mA` before connecting the Mean Well supplies.
- For initial `230 VAC` mains testing of `JP8_PSU`, always wire an incandescent **Dim-Bulb Tester (40–60 W)** in series after completing all cold insulation checks.

---

## 2. Stage 0 — Cold Checks (Power OFF, Multimeter Only)

Perform on **every board** prior to first power-up:

1. **Visual Inspection**:
   - Electrolytic capacitor polarity (`C1..C4`, `C6..C9`, `C11` on PSU; `C1`, `C3`, `C5` on VoiceCard; `C1..C3` on Backplane).
   - Pin 1 orientation on all ICs (`AS3109`, `AS3310`, `DAC8564`, `BCM847DS`/`BCM857DS`, `ADuM3160`, `STM32H743`, `74HC595`, `LM13700M`).
   - Solder bridge check on fine-pitch pins (`0.5 mm` `STM32`, `0.65 mm` `DAC8564`, `AD5676`, `CD74HC4067`).
2. **Cold Resistance Measurements (DMM Ohms, black probe on `AGND` or `DGND`)**:

| Measured Node | Reference | Minimum Acceptable | Diagnostic Note |
| :--- | :---: | :---: | :--- |
| `+15V_ANA` | `AGND` | `> 1 kΩ` (after cap charge) | `< 50 Ω` = solder short or reversed IC/cap |
| `-15V_ANA` | `AGND` | `> 1 kΩ` (after cap charge) | `< 50 Ω` = negative rail short |
| `+5V_DIG` | `DGND` | `> 300 Ω` | `< 30 Ω` = logic / LED / USB short |
| `+3V3` | `DGND` | `> 200 Ω` | `< 20 Ω` = `STM32`, `VCAP`, or `CD74HC4067` short |
| `AGND` ↔ `DGND` | — | **`< 0.3 Ω`** (if `0 Ω` star tie fitted) | Verify star-ground bridge continuity |
| `AC_L` / `AC_N` ↔ `DGND` / `AGND` | — | **`OL` (`> 20 MΩ`)** | **STOP**: if `< 20 MΩ`, do NOT connect `230 VAC` mains! |

3. **Diode-Mode Checks (DMM Diode Mode)**:
   - Check `D1`, `D2` (`1N4004` on `JP8_PSU`): `0.50–0.65 V` forward, `OL` reverse.
   - On `JP8_VoiceCard` with **sockets empty**, check `B-E` junctions of `BCM847DS` / `BCM857DS`: `0.55–0.72 V` symmetrically across all 5 `BA662` cells.
   - **Mandatory check BEFORE inserting `AS3310` (`U17`, `U20`)**: measure Ohms between `pin 6` of `U17`/`U20` sockets and `-15V_ANA` → must read **`750 Ω ± 2%`** (`R50`, `R56`). *Without this resistor the AS3310 internal Zener burns out immediately.*

---

## 3. Stage 1 — `JP8_PSU` Standalone Bring-Up & Ripple Test

> Disconnect `J3` and `J4` from the Backplane before testing.

1. **DC Rail Verification (DMM)**:
   - Apply `±18 V` (current-limited bench PSU or `2 × Mean Well LRS-50-18`) and check `J1`: `+18.0 V ± 0.5 V`, `-18.0 V ± 0.5 V`.
   - Measure post-LC filter nodes (`L1`, `L2` output): minimal DC drop (`< 0.1 V`).
   - Measure `J3` output: **`+15.00 V ± 0.05 V`** and **`-15.00 V ± 0.05 V`**.
   - Power the `+5 V` supply (`PS1` or test input) and verify `J4`: **`+5.00 V ± 0.10 V`**.
2. **Load & Thermal Soak Test**:
   - Connect dummy load resistors to `J3` (e.g., `15 Ω / 25 W` for `1 A` test or `33 Ω / 10 W` for `~450 mA`).
   - After 10 minutes confirm voltage stability (`ΔV < 20 mV`) and heatsink temperature (`< 65 °C`).
3. **Ripple & `FFT` Spectrum Test (`ADS1014D`)**:
   - Set `CH1`: **AC coupling**, **`1×`** probe, **`10 mV/div`**, **`10 µs/div`** (using short ground spring directly on `J3` pin 2 `AGND`).
   - Target: residual switching ripple **`< 1–2 mVpp`** at `65 kHz` under load.
   - Enable **`FFT`** on the `ADS1014D`: confirm `65 kHz` (and `130 kHz / 195 kHz` harmonics) are strongly suppressed and verify zero LC resonance peaking around **`730 Hz`** (sweep timebase to `500 µs/div – 1 ms/div`).

---

## 4. Stage 2 — `JP8_Backplane` Power Distribution & Slot Addressing

1. Connect `JP8_PSU` to `J17` (`±15 V`) and `J18` (`+5 V`) with **zero Voice Cards inserted**.
2. **Verify Rails Across All `16` Slots (`J1..J16`)**:
   - DMM between `AGND` (pins `55..58`) and pins `59, 60, 61`: **`+15.00 V ± 0.05 V`** on all 16 slots.
   - Between `AGND` and pins `62, 63, 64`: **`-15.00 V ± 0.05 V`** on all 16 slots.
   - Between `DGND` (pins `3, 4`) and pins `1, 2`: **`+5.00 V ± 0.10 V`** on all 16 slots.
3. **Verify Binary `SLOT_ID0..3` (Pins `9..12`)**:
   - Measure relative to `DGND`: Slot `1` (`J1`) = `0000` (`0 V` on all 4 pins), Slot `2` (`J2`) = `0001` (`+5 V` on pin 9), ..., up to Slot `16` (`J16`) = `1111` (`+5 V` on pins `9..12`).
4. **Verify `74HC138` Slot Decoders (`U1` Slots 1–8, `U2` Slots 9–16)**:
   - With Motherboard disconnected, pull `ADDR_0..3` to binary `0..15` (via `1 kΩ` resistors) and pull `SPI_CS_BUS` LOW (`0 V`).
   - Confirm **only** pin `8` (`VOICE_CS_N`) of the addressed slot drops to `< 0.4 V`, while the remaining `15` slots stay `> 4.5 V`.

---

## 5. Stage 3 — `JP8_Motherboard` Bring-Up (3.3V, STM32, SPI, Global DACs, LFO & Noise)

1. **`+3.3 V` LDO & STM32 Support**:
   - Power without Voice Cards; verify `U11` (`AMS1117-3.3`) output = **`+3.30 V ± 0.05 V`**.
   - Check `VCAP` (`~1.20 V`), `NRST` (`+3.30 V`), HSE crystal oscillation (`CH1` `10×` high-Z on `OSC_OUT`), and `SWD` debugger connection.
2. **SPI Bus Capture (`ADS1014D`)**:
   - Set `CH1 = SPI_SCK`, `CH2 = SPI_MOSI` (`10×`, `2 V/div`, `1–2 µs/div`, **Normal** or **Single** trigger on `CH1` rising edge).
   - Trigger a firmware parameter write: confirm clean square edges without excessive ringing, proper `V_OH` levels (after level translation), and **zero clock activity (`0 V` idle) during silence**.
3. **Global DACs (`U7`, `U8`) & CV Buffers (`U4..U6`)**:
   - Command firmware ramps `0% → 50% → 100%` across all global CV channels (`CV_VCO_LFO` .. `CV_ENV2_R`) and verify DC linearity on `J1` with DMM.
4. **Analog LFO & White Noise (`ADS1014D`)**:
   - **LFO (`LFO_IN`, `LFO_L_OUT`)**: set `ADS1014D` to **Roll Mode** (`200 ms/div – 1 s/div`, `2 V/div`, DC) and confirm symmetric waveforms (`Sin`, `Tri`, `Saw`, `Random`) centered around `0 V`.
   - **Noise (`NOISE_IN`)**: set `CH1` AC `500 mV/div`, `50 µs/div`, enable **`FFT`** and verify flat broadband white noise across `20 Hz – 20 kHz` (no `50/100 Hz` hum).

---

## 6. Stage 4 — `JP8_VoiceCard` Bring-Up & Calibration (One Card at a Time)

> [!IMPORTANT]
> **Voice Card Safety Rule**: Test **one Voice Card at a time** (ideally on an extender or Slot 1), keeping `U13` (`AS3109`), `U17`, and `U20` (`AS3310`) **removed from their sockets** until socket power & resistor checks pass.

### 4A. Local Power & Star-Tie
- Check after ferrite beads `FB1..FB3`: `+15V_ANA` (`+15.00 V ± 0.05 V`), `-15V_ANA` (`-15.00 V ± 0.05 V`), `+5V_DIG` (`+5.00 V ± 0.10 V`), `R1` (`AGND ↔ DGND < 0.2 Ω`).
- Check empty sockets: `U13` (`pin 16=+15V`, `pin 8=-15V`, `pin 1=0V`) and `U17`/`U20` (`pin 11=+15V`, `pin 7=0V`, `pin 6` to `-15V` = `750 Ω`).

### 4B. Local 16-Bit DAC (`01_digital_dac`)
- Measure `DAC_VREF` (`U1` pin `3`): must read **`2.500 V ± 0.005 V`**.
- Command DAC codes `0x0000`, `0x8000`, `0xFFFF` on channels A/B (`U1` pins `1, 2`) and measure scaled `KCV_VCO1` / `KCV_VCO2` (`U2` pins `1, 7`): must read **`0.000 V`**, **`5.000 V`**, **`10.000 V`** (`±2 mV`).
- Confirm `DAC8564` and `74HC595` use separate Chip Selects and `SW_*` latch outputs remain static during DAC updates.

### 4C. Dual VCO Core & `1 V/Oct` Calibration (`02_vco_dual`)
1. **Sawtooth Core (`VCO1_SAW`, `VCO2_SAW`)**:
   - `ADS1014D`: `CH1` on `VCO1_SAW` (`U5` pin `1`), `CH2` on `VCO1_RST` (`U5` pin `7`), `2 V/div`, `500 µs/div`.
   - Verify a clean linear ramp and narrow reset flyback pulse (a few `µs`).
2. **Waveshapers & PWM**:
   - Step through waveforms (`SAW`, `PLS`, `TRI`, `SQ`/`SIN`) and sweep `PWM_CV_OUT`: verify smooth duty-cycle sweep from `~5%` to `~95%`.
3. **`1 V/Oct` Tracking Calibration (`RV1` for VCO-1, `RV2` for VCO-2)**:
   - Allow **15 minutes warm-up** for thermal equilibrium of `Q1`/`Q3` and `RT1`/`RT2` (`+3300 ppm/°C`).
   - Drive exact `KCV` steps verified on DMM: **`1.000 V` → `2.000 V` → `3.000 V` → `4.000 V` → `5.000 V`**.
   - Read exact frequency on the `ADS1014D` hardware frequency counter (`CH1` on `VCO1_OUT`):

| `KCV` Voltage (DMM) | Example Target Frequency (`A2..A6`) | Octave Ratio | Target Tolerance |
| :---: | :---: | :---: | :---: |
| `1.000 V` | `110.0 Hz` | Ref | — |
| `2.000 V` | `220.0 Hz` | `2.000×` | `±0.4 Hz` (`±3 cents`) |
| `3.000 V` | `440.0 Hz` | `2.000×` | `±0.8 Hz` (`±3 cents`) |
| `4.000 V` | `880.0 Hz` | `2.000×` | `±1.5 Hz` (`±3 cents`) |
| `5.000 V` | `1760.0 Hz` | `2.000×` | `±3.0 Hz` (`±3 cents`) |

   - Trim **`RV1`** (then **`RV2`** for VCO-2) until exact `2.000×` doubling holds across all 5 octaves, then refine pitch offset via Auto-Tune firmware.
4. **VCO-2 Hard Sync**: Enable `SW_VCO2_SYNC`, probe `CH1 = VCO1_SAW` (trigger) and `CH2 = VCO2_SAW`, raise `KCV_VCO2` above `KCV_VCO1`, and confirm `VCO2_SAW` resets cleanly on every `VCO1` flyback.

### 4D. Mix, Cross-Mod, HPF & Discrete `BA662` Cells (`03_mix_xmod_hpf`)
1. **Linearity & Symmetry Check**:
   - Inject `DDS OUT` (`1 kHz` sine) through **`OUT_1:100` (`~25 mVpp`)** into the cell input (VCOs muted).
   - Probe buffered output (`MIX1_OUT`, `MIX2_OUT`, `HPF_OUT`) on `CH1` (`500 mV/div`, `200 µs/div`) with **`FFT`** enabled.
   - Sweep `I_ABC` (`25 µA → 250 µA`): output amplitude must scale linearly without asymmetric clipping or high harmonic distortion.
2. **HPF (`6 dB/oct`) Check**:
   - Feed `OUT_1:100` into Mix with `CV_HPF_FREQ` high and sweep DDS from `50 Hz` to `10 kHz`: verify `6 dB/oct` low-frequency attenuation.

### 4E. VCF `AS3109` & Calibration (`04_vcf_as3109`)
1. Power OFF, insert `U13` (`AS3109`) observing Pin 1, power ON.
2. Feed a sawtooth (`VCO1_SAW` or `DDS OUT` `200 Hz` via `OUT_1:10`).
3. Compare `VCF_O2` (`12 dB/oct`) vs `VCF_O4` (`24 dB/oct`) on `CH1`/`CH2` with **`FFT`** active: lowering `CV_VCF_FREQ` must attenuate upper harmonics twice as steeply in `24 dB` mode as in `12 dB` mode.
4. **Self-Oscillation & `RV3` (`VCF_TUNE`) Calibration**:
   - Raise `CV_VCF_RES` to maximum: `VCF_OUT` must produce a clean self-oscillating **sine wave**.
   - At `A4 = 440 Hz` calibration CV on `CV_VCF_FREQ`, trim **`RV3`** using the `ADS1014D` frequency counter until `f = 440.0 Hz ± 1 Hz`, then verify `1 V/oct` tracking via `CV_VCF_KF`.

### 4F. Dual ADSR `AS3310` (`06_env_dual_as3310`)
1. Power OFF, insert `U17` and `U20` (`AS3310`), power ON.
2. **Immediate Zener Check (DMM)**:
   - Measure `pin 6` (`ENV1_VEE` / `ENV2_VEE`) to `AGND`: **MUST read `-7.5 V ± 0.5 V`**. If it reads `-15 V` or `0 V`, power OFF immediately and check `R50`/`R56` (`750 Ω`).
   - Measure `ENV_VPEAK` (`U18` pin `7`): **`+5.00 V ± 0.10 V`**.
3. **ADSR Envelope Capture (`ADS1014D`)**:
   - Drive `VOICE_GATE` with a `0.5–1 Hz` square wave (`DDS OUT` direct `2.5 Vpp` or Motherboard gate) and feed `CH2` (**Normal** rising-edge trigger).
   - Probe `ENV1_RAW` (`U17` pin `2`) and `ENV2_OUT` (`U20` pin `2`) on `CH1` (`2 V/div`, `200 ms/div`): verify complete **Attack → Decay → Sustain → Release** stages and inverted `ENV1_INV` (`U18` pin `1`).

### 4G. Final VCA & `VCA_BAL` Zero-Thump Calibration (`05_vca_audio`)
1. **Mute Audio Input**: Silence `VCF_OUT` (`0 Vpp` AC at `R42`).
2. **Repetitive Gate Trigger**: Drive `VOICE_GATE` with `DDS OUT` **`2 Hz` square wave** (also on `CH2` trigger).
3. **Inspect `AUDIO_OUT` DC Offset**:
   - Probe `AUDIO_OUT` on `CH1` (`1×`, DC first then AC high sensitivity **`20 mV/div`**, `50 ms/div`).
   - Observe the DC step ("thump") when `ENV2` opens and closes.
4. **Trim `RV4` (`100k_VCA_BAL`)**:
   - Slowly adjust multi-turn trimmer **`RV4`** until the envelope control feedthrough step drops below **`< 2 mVpp`**.
5. **Final Voice Audio Check**: Re-enable `VCF_OUT` and verify clean `AUDIO_OUT` swing up to `±5 Vpp` (`10 Vpp` max) with zero clipping.

---

## 7. Stage 5 — `JP8_AudioIO` Verification (Balanced Audio, MIDI, Pedals & Isolated USB)

1. **USB-C Galvanic Isolation Check (`ADuM3160`, Power OFF)**:
   - Measure DMM resistance between USB-C shield/`USB_EXT_GND` and board `DGND`: **MUST read `OL` (`> 20 MΩ`)**. Any continuity breaks galvanic isolation!
   - Plug USB-C into a PC (with isolation verified): confirm `VBUS1 = 5.0 V`, `VDD1 = 3.3 V` (ref `USB_EXT_GND`), `VDD2 = 3.3 V` (ref `DGND`), and clean USB-MIDI device enumeration.
2. **Audio Summing & Balanced TRS Outputs (`J1..J4`)**:
   - Inject `DDS OUT` `1 kHz` sine via `OUT_1:10` sequentially into `AUDIO_VOICE_0..7` (`UPPER`) and `AUDIO_VOICE_8..15` (`LOWER`).
   - Probe `Tip (HOT)` on `CH1` and `Ring (COLD)` on `CH2` of `J1`, `J2`, `J3`: verify identical amplitude and exact **`180°` phase inversion**.
   - Switch `ADS1014D` to **`Lissajous (X-Y)`** mode: must display a crisp **`135°` straight diagonal line** (no phase ellipse).
   - Verify `J4` (`PHONES`) driving `32 Ω` dummy load resistors per channel.
3. **`MIDI IN` (`6N138`), `MIDI OUT`, `MIDI THRU`**:
   - Send MIDI notes into `J10` (`MIDI IN`) and capture `MIDI_RX` on `CH1` (**Single** falling-edge trigger, `50 µs/div`, `1 V/div`): verify clean **`31.250 baud`** (`32 µs/bit`) serial frames strictly **`≤ 3.3 V`**.
4. **Pedal Inputs (`J5..J9`)**:
   - Sweep expression pedals and confirm `PED_VCF` / `PED_VCA` at the STM32 ADC never exceed **`+3.30 V`**.

---

## 8. Stage 6 — Panel Boards (`JP8_Panel_Left`, `Center`, `Right`)

1. **Power**: Confirm stable `+5V_DIG` and `+3V3` at `J1`.
2. **Sliders & Pots (`CD74HC4067`)**:
   - Step `S0..S3` through channels `0..15` and sweep each control full-travel while monitoring `ADC_OUT` on DMM / `ADS1014D` (`Roll Mode`): smooth monotonic **`0.00 V – 3.30 V`** sweep with zero dead spots.
3. **Switches & Buttons (`74HC165`)**:
   - Actuate every `PB86-A1`, rotary, and toggle switch while probing `CH1 = PAN_SPI_SCK`, `CH2 = PAN_SPI_MISO` to verify corresponding bit transitions.
4. **LED Drivers (`TLC5916`) & `3621AS` Displays**:
   - Measure `R-EXT` voltage (`~1.2 V` constant-current reference) and verify uniform illumination across all 32 `PB86-A1` LEDs and all `A..G + DP` segments on the dual `3621AS` displays.

---

## 9. Quick Troubleshooting Matrix (Symptom → Measurement → Root Cause → Fix)

| Symptom | `DMM` / `ADS1014D` Measurement | Probable Cause | Corrective Action |
| :--- | :--- | :--- | :--- |
| **`±15 V` regulator overheating / rail sagging** | `J3` drops `< 14 V`; case `> 100 °C` | Short on Backplane/VoiceCard or undersized heatsink | Unplug cards one by one; re-check cold resistance & load current |
| **`65 kHz` switching hum or `~730 Hz` oscillation** | `ADS1014D` AC `10 mV/div` + `FFT` on `±15 V` | Missing/reversed `C_ADJ` (`10 µF`) or open `1 Ω + 2200 µF` snubber | Check `C3`, `C8`, `C_ADJ` polarity & solder joints on `JP8_PSU` |
| **Voice Card silent in specific slots** | DMM/scope on `J1` pin `8` (`CS_N`) & pin `13` (`GATE`) | Wrong `SLOT_ID0..3` binary strap or unrouted `VOICE_GATE_x` | Verify `74HC138` truth table and continuity back to `Motherboard` |
| **VCO fails to oscillate (`VCO_SAW` pinned at `±13 V`)** | `ADS1014D` on `VCO_ICORE` & `VCO_RST` | Forward-biased `MMBF4392` gate or open `C13`/`C14` (`1000 pF`) | Check JFET gate clamp diode, `U5`/`U8` (`TL072`), and `Q1`/`Q3` soldering |
| **VCO flat/compressed at high octaves (`1 V/Oct`)** | Frequency at `4 V`/`5 V` below target | Untrimmed `RV1`/`RV2`, `RT` not thermally coupled, or `DAC_VREF != 2.500 V` | Trim `RV1`/`RV2` after 15 min warm-up; thermally bond `RT` to `Q` |
| **Audible DC click / "thump" per note (VCO muted)** | `ADS1014D` `20 mV/div` on `AUDIO_OUT` at gate | Untrimmed `RV4` (`VCA_BAL`) or mismatched `VCA` `BCM847DS` pair | Trim `RV4` with VCF muted until DC step `< 2 mVpp` |
| **VCF silent or fails to self-oscillate at max `RES`** | `ADS1014D` on `VCF_C1..C4` & `AS3109` pin `9` | `RV3` misadjusted, bent `AS3109` pin, or overloaded pin `9` | Verify series summing resistor on `RV3` and all four `470 pF` FKP2 caps |
| **`AS3310` hot or dead envelope output** | DMM on `AS3310` pin `6` (`VEE`) & pins `13..15` | Wrong `R50`/`R56` (`750 Ω`), swapped `A/R` pins, or positive CV | Confirm `-7.5 V` at pin 6 and negative `0..-5 V` CV on `A/D/R` |
| **`CD4052B`/`CD4053B` switches fail to toggle** | `ADS1014D` select pins vs analog output | `3.3 V`/`5 V` logic below `CD4000B` `±15 V` `V_IH` threshold | Verify level translators or `DG4xx` compatible analog switches |
| **Ground-loop hum when USB connected to PC** | DMM Ohms between `USB_EXT_GND` & `DGND` | Accidental bridge across `ADuM3160` barrier or chassis | Clear solder bridges under `U5`; verify `> 20 MΩ` isolation |
| **PC fails to enumerate USB-C MIDI** | DMM on `CC1`/`CC2`, `VBUS1`, `VDD1`, `VDD2` | Missing `5.1 kΩ` `Rd` resistors or unpowered `SPU`/`PDEN`/`SPD` | Check `5.1 kΩ` on `J13` and `ADuM3160` config pull-ups |
| **Panel sliders stuck or returning erratic values** | DMM on `J1` pin `7` (`+3V3`) & `ADC_OUT` | Missing `+3V3` on panel ribbon or stuck `S0..S3` / `SH_LD` | Verify `+3.3 V` supply on panel and Motherboard scan lines |

---

## 10. Printable Bench Sign-Off & Calibration Log Sheet

### A. System Boards (`PSU`, `Backplane`, `Motherboard`, `AudioIO`, `Panels`)
| Verification Item | Target Spec | Measured | Result (`PASS/FAIL`) |
| :--- | :---: | :---: | :---: |
| `JP8_PSU`: `+15.00 V` / `-15.00 V` / `+5.00 V` | `±0.05 V` / `±0.05 V` / `±0.10 V` | `_____ / _____ / _____` | `[ ]` |
| `JP8_PSU`: `65 kHz` Loaded Ripple (`ADS1014D` `1×`) | `< 2 mVpp` | `_____ mVpp` | `[ ]` |
| `JP8_AudioIO`: USB Isolation `USB_EXT_GND ↔ DGND` | `OL (> 20 MΩ)` | `_____` | `[ ]` |
| `JP8_AudioIO`: TRS Balanced `Lissajous 135°` | Symmetric `180°` | `_____` | `[ ]` |
| `JP8_Motherboard`: `+3.30 V`, idle `SPI` `0 Hz` | `3.30 V ±0.05 V`, `0 Hz` | `_____` | `[ ]` |

### B. Voice Card Calibration Log (`Slots 1..16`)
| Slot | Board S/N | `+15V/-15V/+5V` | `DAC_VREF` (`2.500V`) | `VCO-1` `5-Oct` Err | `VCO-2` `5-Oct` Err | `VCF` `A4` (`440 Hz`) | `AS3310` Pin 6 (`-7.5V`) | `VCA_BAL` Thump (`<2 mVpp`) | Sign-Off |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **01** | `VC-01` | `___ / ___ / ___` | `_____ V` | `____ cents` | `____ cents` | `____ Hz` | `___ / ___ V` | `____ mVpp` | `___` |
| **02** | `VC-02` | `___ / ___ / ___` | `_____ V` | `____ cents` | `____ cents` | `____ Hz` | `___ / ___ V` | `____ mVpp` | `___` |
| **03** | `VC-03` | `___ / ___ / ___` | `_____ V` | `____ cents` | `____ cents` | `____ Hz` | `___ / ___ V` | `____ mVpp` | `___` |
| **04** | `VC-04` | `___ / ___ / ___` | `_____ V` | `____ cents` | `____ cents` | `____ Hz` | `___ / ___ V` | `____ mVpp` | `___` |
| **05** | `VC-05` | `___ / ___ / ___` | `_____ V` | `____ cents` | `____ cents` | `____ Hz` | `___ / ___ V` | `____ mVpp` | `___` |
| **06** | `VC-06` | `___ / ___ / ___` | `_____ V` | `____ cents` | `____ cents` | `____ Hz` | `___ / ___ V` | `____ mVpp` | `___` |
| **07** | `VC-07` | `___ / ___ / ___` | `_____ V` | `____ cents` | `____ cents` | `____ Hz` | `___ / ___ V` | `____ mVpp` | `___` |
| **08** | `VC-08` | `___ / ___ / ___` | `_____ V` | `____ cents` | `____ cents` | `____ Hz` | `___ / ___ V` | `____ mVpp` | `___` |
