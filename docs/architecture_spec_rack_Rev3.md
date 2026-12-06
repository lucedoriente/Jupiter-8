# Roland Jupiter-8 Analog Polyphonic Synthesizer Expander — 19" × 350 mm Slant-Top Rack Architecture Specification (Rev 3.2.4 — Production-Verified)

**Author / Hardware Designer:** Alessio Iodice  
**License:** CC BY-NC-SA 4.0  
**CAD Toolchain:** KiCad 9.0 + Freerouting 2.5.0 (Native Schema `20250114`, Full 15-Board Routed Gate SMD + THT — 0 ERC / 0 DRC / 0 Unconnected / 0 Parity + 7 Verified 1:1 mm R12 DXFs)  
**Legacy Baseline (Intact):** `kicad/` Desktop Rev 2.1 (`620 × 270 mm`)

---

## 1. Executive Summary & Modular Rack Envelope

The **Rev 3.2.4 (Production-Verified)** revision locks all electromechanical footprints to real, datasheet-verified orderable MPNs (`EDAC 345-064-520-201` + dual-side `FRONT PIN 1/2` & `PIN 63/64 REAR` silkscreen alignment labels on `VoiceCard` and `Backplane_Bank_A/B`, `Bourns 2200LL-101-V-RC`, `Neutrik NRJ6HF` / `NJ3FD-V`, `Same Sky SDS-50J`, `Bourns PTA6043`, `Bourns PTV09A-4020F-B103` custom vertical Style-4, `Lorlin CK1049`, `Honyone PB86-A1`, `C&K 7101`, `Kingbright DC04-11SURKWA`), adds explicit `F.SilkS` Pin-1/`+/-` orientation symbols across all 30 boards, moves `Logic_Audio C9` clear of `Weipu SP2112/P5` `(35.0, 25.5)`, specifies slim `60×60×15 mm` 5V non-PWM cooling fans (`Sunon MF60150V3` / `KD0506PHB3.(2).GN` / `Noctua NF-A6x15 5V`) with `+10 mm` `Voice_Reg` chassis setback & `SK 104 38,1 STC` heatsinks, upgrades `VoiceCard R50/R56` to `R_1206` (`LCSC C17985`), enforces 2 oz (`≥ 0.20 mm`) Cu clearance + `FAB_NOTES_JLCPCB.txt`, sets verified JLCPCB CPL rotation offsets (`SOT-23-6`/`SOT-457` `+270°`), locks `ENIG + 45°` gold-finger chamfer (`82.80 × 10.20 mm`), and generates `7×` 1:1 mm mechanical panel DXFs across both [`kicad_rack/SMD/`](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/kicad_rack/SMD) and [`kicad_rack/THT/`](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/kicad_rack/THT):

| Subsystem | Rack Height | Chassis Envelope | Modules (PCBs) | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **Top Slant-Top Control Console** | **7U Tilted** | `482.6 × 310 mm` | `JP8_Rack_Panel_Left`, `JP8_Rack_Panel_Right`, `JP8_Rack_Panel_MCU` | Hinged mixer-style control surface (`Bourns PTA6043`, `PTV09A-1`, `Lorlin CK1049`, `Honyone PB86-A1`, `C&K 7101`, `Kingbright DC04-11SURKWA`) connected to 1U Logic via **single Cat6/RJ45 cable** (`1 Mbps RS-485 + 1.1 A Polyfused +5V`). |
| **1U Logic & Master Audio Core** | **1U** | `482.6 × 350 × 44 mm` | `JP8_Rack_Logic_CPU`, `JP8_Rack_Logic_IO` (`185×95`), `JP8_Rack_Logic_Audio` (`128×95` / `134×95` THT), `JP8_Rack_1U_Front` | 4 PCBs (`128+120+185 = 433 mm` SMD, `134+120+185 = 439 mm` THT `≤ 445 mm` usable rails) with **flush rear ports at `Y = 0`** (`Neutrik NRJ6HF` insulated nose, `Same Sky SDS-50J`) and rear `Weipu SP2112/P5` `(35.0, 25.5)` (`Logic_Audio C9` relocated clear); `1U Front` panel max `1.2–1.5 mm` (`NJ3FD-V` `Ø12.0 mm` bore) + `RK097` (`M1/M2` lugs); isolated USB-C & Voice Link; `10 Ω // 100 nF` RF sleeve lift. |
| **2U Voice Expansion Rack(s)** | **2U per Unit** | `482.6 × 350 × 88 mm` | `JP8_Rack_VoiceCard` (×8 or ×16), `JP8_Rack_Backplane_Bank_A` + `Bank_B`, `JP8_Rack_Voice_Ctrl`, `JP8_Rack_Voice_CV_Lower` (`11 mm` mezzanine), `JP8_Rack_Voice_Reg` (`142×95` / `148×95` THT), `JP8_Rack_Voice_Sum` (`100×95` / `125×95` THT) | Low-profile vertical 2U voice cards (`210 × 62 mm`, **ENIG + 45° chamfer**, **`83.06 mm`** tongue for `EDAC 345-064-520-201`, installed height `~75.6 mm + 6 mm backplane standoffs`). True Dual-Timbral **Upper 8v + Lower 8v** inside 1 chassis; `Voice_Reg` **2 oz Cu (`≥ 0.20 mm`)** + `Bourns 2200LL-101-V-RC` + active `J7`/`J8` airflow. |
| **2U Central Star PSU** | **2U Isolated** | `482.6 × ≥420–450 × 88 mm` | `JP8_Rack_PSU_Dist` (`185 × 155 mm`, **2 oz Cu, `≥ 0.20 mm`**) + `2× Mean Well LRS-150-18` (trimmed `±19.0V`; `LRS-200/350-18` for 3–4 racks) + `1× LRS-50-5` | Deep 2U enclosure (`≥420–450 mm` for `LRS-350-18` + `PSU_Dist`) remotely housing switching supplies away from VCO/VCF planes, delivering 5 star-fused DC trunks (`Phoenix MKDS-3` `24 A` inputs) and hosting the **sole system Star Ground `1 W` tie (`R1`)**. |

---

## 2. Mechanical Envelope & Architettura A2 Polyphony Scaling (`8 → 64` Voices)

- **Rack Footprint:** Standard `19"` (`482.6 mm` width, `445 mm` usable internal width between rails) × `350 mm` usable chassis depth.
- **2U Internal Vertical Clearance:** `~82 mm` usable height inside steel 2U enclosure. [`JP8_Rack_VoiceCard`](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/kicad_rack/SMD/JP8_Rack_VoiceCard/JP8_Rack_VoiceCard.kicad_pro) measures **`210 × 62 mm`** (`4L`) with an asymmetric **`4 × 4 mm` keying notch `(59..63, 50..54)`** on the Pin-1 digital shoulder (plus dual-side silkscreen warnings); plugged into a `13.6 mm` vertical card-edge socket, total stack height is **`~75.6 mm` (`> 6 mm` top air gap)**.
- **Mirrored Twin Backplanes A2 (`206 × 135 mm` each, `206 + 10 + 206 = 422 mm < 445 mm`):**
  - **[`JP8_Rack_Backplane_Bank_A`](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/kicad_rack/SMD/JP8_Rack_Backplane_Bank_A/JP8_Rack_Backplane_Bank_A.kicad_pro) (Upper, V0..7):** Slots `J1..J8` at `X = 16.0..142.0 mm` (`pitch = 18.0 mm`, `Y = 67.5 mm`), middle M3 standoffs at `X = 156.0 mm`, **right wing (`X = 162..206 mm`)** with `J19_IN`, `J20`, `J21`, `J17`, `J18`, `U1/U2` (`74HC138` hardwired active on `ADDR_3 = 0`: `E2=ADDR_3, E3=+3V3_DIG`), `SLOT_ID3 = DGND`.
  - **[`JP8_Rack_Backplane_Bank_B`](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/kicad_rack/SMD/JP8_Rack_Backplane_Bank_B/JP8_Rack_Backplane_Bank_B.kicad_pro) (Lower, V8..15):** Mirror layout with **left wing (`X = 0..44 mm`)**, middle M3 standoffs at `X = 50.0 mm`, slots `J1..J8` at `X = 64.0..190.0 mm`, `U1/U2` hardwired active on **`ADDR_3 = 1` (`E2=DGND, E3=ADDR_3`)**, `SLOT_ID3 = +3V3_DIG`. Zero `74HC86`, `JP1`, or `J19_THRU`. Power rails (`+15V_A, -15V_A, +5V_DIG, +3V3_DIG`) routed at `0.45 mm` (`POWER_2A`).
- **Stacked Mezzanine `Voice_Ctrl` (`150 × 95 mm`) + `Voice_CV_Lower` (`92 × 76 mm`):**
  - `Voice_CV_Lower` mounts on `4× M3` standoffs (`H1/H5/H6/H7`) above `Voice_Ctrl`'s non-isolated host zone (`X = 1..93, Y = 1..77 mm`), mating via **`J_MEZZ` 30-pin (`PinHeader_2x15` ↔ `B.Cu PinSocket_2x15`)** with `0.00 mm` pad alignment error, and drives `Backplane_Bank_B J19_IN` straight via its own 40-pin `J1B` header.
  - All external service/power headers on `Voice_Ctrl` (`J_PWR` at `103.5, 56.5`, `J7` SWD at `115.5, 55.0`, `SW1` ID DIP-4 at `115.5, 70.0`) sit cleanly **outside** `Voice_CV_Lower`'s mechanical shadow (`X > 93.0 mm`). Note: standoff **`H2`** (`145.5, 24.0`, marked `NYLON M3 ONLY` on silkscreen) sits inside `ISO_GND_LINK` and **must** use a nylon standoff/washer.
- **Flush Rear-Panel Connectors (`Y = 0.0` Rear Edge):** All rear-facing ports (`RJ45` at `Y=8.15`, `TRS` at `Y=8.25`, `DIN-5` at `Y=7.75`, `USB-C` at `Y=4.20`) align flush to the rear bezel across `Voice_Ctrl`, `Voice_Sum`, `Logic_CPU`, `Logic_IO`, `Logic_Audio`, and `Panel_MCU`, with all copper pads, courtyards, and `F.SilkS` outlines inside `Edge.Cuts`.
- **Per-Rack & Inter-Rack Scaling:**
  - **Base Configuration (8 Voices Mono-Timbral):** `1× Backplane_Bank_A` + `8× VoiceCard` + `1× Voice_Reg` + `1× Voice_Ctrl` + `1× Voice_Sum`.
  - **Dual-Timbral 2U Rack (16 Voices = Upper 8v + Lower 8v):** Add `Backplane_Bank_B` + `8× VoiceCard` + **`Voice_CV_Lower`** stacked on `Voice_Ctrl` `J_MEZZ`, detected automatically at boot via **`J2A.15` (`+3V3_MASTER_SENSE` → `U9.82`)** and **`J2B.15` (`+3V3_SLAVE_SENSE` → `U9.83`)**.
  - **Multi-Rack Daisy Chain (`24 / 32 / 48 / 64` Voices):** Connect Rack `#k J_LINK_THRU` → Rack `#(k+1) J_LINK_IN` (`Cat6 Shielded RJ45`: isolated `1 Mbps RS-485` + `ISO_LFO_SYNC` via `ISO7721DWV`, `120 Ω` jumper `JP_TERM` installed only on the final rack) and cascade balanced Stereo Audio Link (`Voice_Sum J3/J4 OUT` → next rack `J1/J2 IN` → `1U Logic_Audio J1/J2 IN`).

### Visual Architecture & Interactive 3D CAD

- **Top 7U Console Layout:** [layout_rack_top_7U_482x311.png](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/layout_rack_top_7U_482x311.png)
- **Internal 350 mm Multi-Board Rack Architecture:** [layout_interno_rack_Rev3_350mm.png](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/layout_interno_rack_Rev3_350mm.png)

---

## 3. Complete 15-Module Summary & KiCad Verification Index (`SMD` & `THT`)

All **15 modules** in both [`kicad_rack/SMD/`](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/kicad_rack/SMD) and [`kicad_rack/THT/`](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/kicad_rack/THT) have passed **KiCad 9 ERC (`0 Errors`)**, **KiCad 9 Routed DRC (`0 Violations, 0 Unconnected, 0 Parity, 0 Tracks Outside Edge`)**, **Cross-Board Integrity (`verify_rack_bus_integrity.py`)**, and 3D Raytraced Rendering:

| # | Module Folder | SMD Size (`mm`) | Layers | Copper | Comps | Nets | SMD Routing Review (Top 3D) |
| :-: | :--- | :--- | :-: | :-: | :-: | :-: | :--- |
| 1 | `JP8_Rack_VoiceCard` | `210 × 62` | 4L | 1 oz | 315 | 292 | [Top 3D](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/routing_review/Rev3.0_Rack_SMD/JP8_Rack_VoiceCard_Routed_Top_3D.png) |
| 2 | `JP8_Rack_Backplane_Bank_A` | `206 × 135` | 4L | 1 oz | 30 | 71 | [Top 3D](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/routing_review/Rev3.0_Rack_SMD/JP8_Rack_Backplane_Bank_A_Routed_Top_3D.png) |
| 3 | `JP8_Rack_Backplane_Bank_B` | `206 × 135` | 4L | 1 oz | 30 | 71 | [Top 3D](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/routing_review/Rev3.0_Rack_SMD/JP8_Rack_Backplane_Bank_B_Routed_Top_3D.png) |
| 4 | `JP8_Rack_Voice_Reg` | `142 × 95` | 2L | **2 oz (`≥0.20mm`)** | 81 | 27 | [Top 3D](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/routing_review/Rev3.0_Rack_SMD/JP8_Rack_Voice_Reg_Routed_Top_3D.png) |
| 5 | `JP8_Rack_Voice_Ctrl` | `150 × 95` | 4L | 1 oz | 121 | 221 | [Top 3D](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/routing_review/Rev3.0_Rack_SMD/JP8_Rack_Voice_Ctrl_Routed_Top_3D.png) |
| 6 | `JP8_Rack_Voice_CV_Lower` | `92 × 76` | 4L | 1 oz | 78 | 102 | [Top 3D](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/routing_review/Rev3.0_Rack_SMD/JP8_Rack_Voice_CV_Lower_Routed_Top_3D.png) |
| 7 | `JP8_Rack_Voice_Sum` | `100 × 95` | 4L | 1 oz | 74 | 69 | [Top 3D](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/routing_review/Rev3.0_Rack_SMD/JP8_Rack_Voice_Sum_Routed_Top_3D.png) |
| 8 | `JP8_Rack_Logic_CPU` | `120 × 95` | 4L | 1 oz | 36 | 108 | [Top 3D](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/routing_review/Rev3.0_Rack_SMD/JP8_Rack_Logic_CPU_Routed_Top_3D.png) |
| 9 | `JP8_Rack_Logic_IO` | `185 × 95` | 4L | 1 oz | 54 | 72 | [Top 3D](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/routing_review/Rev3.0_Rack_SMD/JP8_Rack_Logic_IO_Routed_Top_3D.png) |
| 10 | `JP8_Rack_Logic_Audio` | `128 × 95` | 4L | 1 oz | 67 | 58 | [Top 3D](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/routing_review/Rev3.0_Rack_SMD/JP8_Rack_Logic_Audio_Routed_Top_3D.png) |
| 11 | `JP8_Rack_1U_Front` | `95 × 36` | 2L | 1 oz | 8 | 17 | [Top 3D](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/routing_review/Rev3.0_Rack_SMD/JP8_Rack_1U_Front_Routed_Top_3D.png) |
| 12 | `JP8_Rack_PSU_Dist` | `185 × 155` | 2L | **2 oz (`≥0.20mm`)** | 37 | 25 | [Top 3D](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/routing_review/Rev3.0_Rack_SMD/JP8_Rack_PSU_Dist_Routed_Top_3D.png) |
| 13 | `JP8_Rack_Panel_Left` | `215 × 290` | 2L | 1 oz | 91 | 120 | [Top 3D](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/routing_review/Rev3.0_Rack_SMD/JP8_Rack_Panel_Left_Routed_Top_3D.png) |
| 14 | `JP8_Rack_Panel_Right` | `215 × 290` | 2L | 1 oz | 115 | 201 | [Top 3D](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/routing_review/Rev3.0_Rack_SMD/JP8_Rack_Panel_Right_Routed_Top_3D.png) |
| 15 | `JP8_Rack_Panel_MCU` | `80 × 55` | 2L | 1 oz | 18 | 56 | [Top 3D](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/routing_review/Rev3.0_Rack_SMD/JP8_Rack_Panel_MCU_Routed_Top_3D.png) |

---

## 4. Inter-Board Bus, Analog/DAC & Rev 3.2 Hardening Summary

Verified automatically across all 15 modules by [`verify_rack_bus_integrity.py`](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/kicad_rack/scripts/verify_rack_bus_integrity.py):

1. **Card-Edge 64-Pin Bus (`VoiceCard J1` ↔ `Backplane_Bank_A/B J1..J8`):**
   - `1..2=+3V3_DIG`, `3..4,6,16=DGND`, `5=SPI_SCK`, `7=SPI_MOSI`, `8=VOICE_DAC_CS_n_N`, `9..11=SLOT_ID0..2`, `12=BANK_ID3` (`DGND` on Bank A, `+3V3_DIG` on Bank B), `13=VOICE_GATE_n`, `14=VOICE_SR_CS_n_N`, `15=RESET_N`, `17..58=AGND/NOISE_IN/LFO_IN/20× CV/AUTOTUNE_BUS/AUDIO_VOICE_n`, `49=NC` on `VoiceCard` (`no_connect`), `59..61=+15V`, `62..64=-15V`.
   - **Rev 3.2 `VoiceCard` Analog/Thermal/Mechanical Fixes:**
     - `AS3310` envelope feedback fixed: **`R51` (`24k 1%`)** wired to **`ENV1_RAW`** and **`R57` (`24k 1%`)** wired to **`ENV2_OUT`**.
     - `U1` updated to TI **`DAC8564A`** (`Gain=1`, `0..2.500 V` full scale at `AVDD=+3.3 V`), **`C8`** upgraded to `220 nF`, unused mux input **`U22.S3A`** grounded to `AGND`.
     - **`4 × 4 mm` asymmetric keying notch** cut at `(59..63, 50..54)` on the `PIN 1 DIG` shoulder + dual-side silkscreen warnings.
     - **`RT1`/`RT2` (`+3300 ppm/°C` PTC tempco resistors)** moved immediately adjacent `Q1`/`Q3` for VCO exponential thermal tracking (`rot=270°`), **`C_TRIG`/`R_TRIG` (`2.2 nF C0G + 10k 1%`)** placed beside `U17`/`U20`, and `POWER_2A` class (`0.35 mm`) applied; gold-finger `J1` excluded from SMD BOM/CPL.
2. **Dual Independent 40-Pin CV/SPI Buses (`Voice_Ctrl J1` → `Bank_A J19_IN`; `Voice_CV_Lower J1B` → `Bank_B J19_IN`):** No 40-pin cascade between backplanes. Pinout: `1=NOISE_IN, 2=AGND, 3=LFO_IN, 4=AGND, 5..24=20× CV_*, 25=VCO_TUNE_REF, 26=AUTOTUNE_BUS, 27=AGND, 28=DGND, 29=SPI_SCK, 30=DGND, 31=SPI_MOSI, 32=DGND, 33=DAC_CS_BUS, 34=SR_CS_BUS, 35=RESET_N, 36=DGND, 37..40=ADDR_0..3`. Dedicated `AGND`/`DGND` guard pins (`27/28`, `30/32/36`) isolate `AUTOTUNE_BUS` from `SPI_SCK/MOSI`.
3. **30-Pin Mezzanine Link (`Voice_Ctrl J_MEZZ` `F.Cu` `rot=90` ↔ `Voice_CV_Lower J_MEZZ` `B.Cu` `rot=270`):** Carries `±15V_A, +3V3_DIG, AGND, DGND, NOISE_IN, VCO_TUNE_REF, AUTOTUNE_BUS, SPI_SCK, SPI_MOSI, DAC_CS_BUS, SR_CS_BUS, RESET_N, ADDR_0..3`, and dedicated chip selects **`DAC4_CS_N` (`PE15`), `DAC5_CS_N` (`PB10`), `DAC6_CS_N` (`PB11`)**.
4. **16-Bit `DAC8568A/B` + Bipolar Sallen-Key LFOs (`Voice_Ctrl` & `Voice_CV_Lower`):** Must assemble TI **`DAC8568A/B`** (`Gain=1`, `0..2.500 V` on `3.3 V`), scaled `×2` to `0..5.00 V`; `U1B` differential bipolar LFO (`±5.000 V`) + 2nd-order Sallen-Key (`f_c = 232 Hz, Q = 0.729`); `BAT54S` clamp on `AUTOTUNE_BUS`.
5. **16-Pin Gate & Sense Header (`Backplane J20` ↔ `Voice_Ctrl J2A`/`J2B`):** `1..8 = VOICE_GATE_0..7` / `8..15`; Pin `15` carries `+3V3_MASTER_SENSE` (`U9.82`) and `+3V3_SLAVE_SENSE` (`U9.83`) with `10k` pulldowns.
6. **Voice Routing & Audio Sleeve RF Ground-Lift (`Voice_Sum` & `Logic_Audio`):**
   - `Voice_Sum` maps `U2.11` (`S3B`) to **`BANK_AB_SUM`**, `R19/R20 = 1k 1%`, `10k 1%` fail-safe pulldowns on `A0/A1/MUTE_N`.
   - **Rev 3.2:** Balanced TRS input sleeves `J1/J2` on both `Voice_Sum` and `Logic_Audio` use dedicated **`IN_U_SHLD`/`IN_L_SHLD`** nets bonded to `AGND` through **`10 Ω 1% // 100 nF`** RF ground-lift networks (blocking inter-rack ground-loop hum while preserving HF shielding).
7. **Galvanically Isolated Voice Link (`Logic_CPU J_VOICE_LINK` ↔ `Voice_Ctrl J_LINK_IN`/`J_LINK_THRU`):** `ADM2587E` + authentic `ISO7721DWV` pinout across a `3.2 mm` full 4-layer keepout (`≥ 4.2 mm` zone separation).
8. **1U Core & Front Panel (`Logic_CPU`, `Logic_IO`, `Logic_Audio`, `1U_Front`):**
   - `Logic_CPU` uses **`F1 = 1.1A_POLYFUSE`** (`+5V_TOP_FUSED` power class, coordinated below `PSU_Dist F3 = T2A` trunk fuse) and `390 Ω` RS-485 fail-safe biasing.
   - `Logic_IO J6` (`MIDI_IN`) floats Pin `2`, pulls `MIDI_RX` via `470 Ω` to `+3V3_DIG`, includes `5× BAT54S` clamps and `ADuM3160` USB-C isolation.
   - `1U_Front` uses official KiCad 9 **`Neutrik_NJ3FD-V_Vertical`** (`J_PHONES`) and **`Pot_RK097_Dual_10KA`** with `M1/M2` chassis mounting lugs (`J_AUDIO`/`J_LED` rear `B.Cu`).
9. **Star-Power Distribution & Linear Regulation (`PSU_Dist` → `Voice_Reg` — Both 2 oz Cu):**
   - **`PSU_Dist` (`185 × 155 mm`, 2 oz Cu):** Removed bottleneck 3 A common-trunk chokes `L1/L2`; upgraded `J_IN_18V`/`J_IN_5V` to **`Phoenix MKDS-3`** (`24 A IEC / 15 A UL`); replaced SMD `R1` with **`R_1W` `0R_STAR_LINK_5A`** at the `AGND/DGND` bridge (`X=100`); upgraded `C3/C6` to **`2200 µF 35V`**, `R4/R5` to `3k9 1%`, `F3` to **`T2A`**, aligned `J_OUT_LOGIC, J_OUT_V1..V4` with `F1..F15` at `X=118/170`, routed all trunks at **`2.00 mm`** (`2 oz Cu`).
   - **`Voice_Reg` (`130 × 95 mm`, 2 oz Cu):** Added all 6 mandatory **`22 µF 25V`** output electrolytics (`±15V_A, ±15V_B, ±15V_AUX` with negative caps `Pin 1=AGND, Pin 2=-15V_*`), upgraded `L1/L2` to **`100 µH 5A`** and `C3/C6` to **`2200 µF 35V`**, fixed `SK104` heatsink footprints (`HS1..HS4`), segregated `AGND`/`DGND` front-edge connectors (`J2/J3/J9/J6` vs `J4/J5/J7/J8`), isolated `J7`/`J8` (`JST-XH 2-pin`) via dedicated per-fan **`FB1/FB2` (`600 Ω @ 100 MHz`, `800 mA` `C21286` SMD / vertical axial bead THT) + `100 µF 25V // 100 nF`** filters to `DGND`, and routed power rails at **`1.50 mm` (`2 oz Cu`)**.
10. **Top 7U Console (`Panel_MCU` ↔ `Panel_Left`/`Panel_Right`):**
    - `Panel_Left`/`Panel_Right` move `J1` to `B.Cu` (`-Z`), upgrade switches to **6-pin `PB86-A1`** (`S1..S4 + A/K`), fix **`POT_ROT` CW polarity** (`1:DGND, 3:+3V3_DIG`), and add **`10 µF + 100 nF`** `+5V_DIG` decoupling on `Panel_Left`. `Panel_MCU` (`80 × 55 mm`) routes `POWER_2A` cleanly at `0.45 mm`.

---

## 5. Star-Ground, Galvanic Isolation, Polarity & Thermal Engineering Rules

- **Sole System Star Ground (`PSU_Dist` Only):** `AGND` and `DGND` are cleanly partitioned across all boards and bonded **exclusively via the `1 W` `0 Ω` star net-tie (`R1` on `JP8_Rack_PSU_Dist`)** — zero secondary `AGND-DGND` bridges exist elsewhere across all 15 boards.
- **Floating Isolated Heatsinks (`Sil-Pad` + Shoulder Washer Kit):** Every heatsink footprint (`HS1/HS2` `FK224` on `Logic_Audio`; `HS1..HS4` `SK104` and `HS5/HS6` `FK224` on `Voice_Reg`) has Pad `1` as **`no_connect`** so regulator collector/input tabs (`+15V` / `-19V`) never short to copper planes.
- **Negative-Rail Electrolytic Polarity Enforced:** Verified automatically across all boards that negative-rail electrolytics (`VoiceCard C3`, `Logic_Audio`, `Voice_Reg` input/ADJ/`22 µF` output caps) place Pin `1` (`+`) at `AGND`/`0V`, never `-15V` or `-19V`.
- **Full 4-Layer `3.2 mm` Copper Keepouts:** Implemented on `F.Cu`, `In1.Cu`, `In2.Cu`, `B.Cu` under `ADM2587E`/`ISO7721DWV` (`Logic_CPU`, `Voice_Ctrl`) and `ADuM3160` (`Logic_IO`).

---

## 5.1 Inter-Rack DC Panel Connector & Umbilical Standard (`Weipu SP21 5-Pin` + `AWG16`)

`PSU_Dist`, `Voice_Reg`, and `Logic_Audio` use internal `Phoenix MKDS-1,5` (`17.5 A` / `24 A MKDS-3`) screw terminals wired with short internal **`5 × 1.5 mm²` (AWG16)** pigtails terminated with bootlace ferrules to standardized rear-panel circular keyed IP68 connectors (**`Weipu SP21` Series**, Nylon66 insulating shell so ground loops cannot couple through chassis steel):

| Link End | Weipu Model | Polarity / Gender | Panel Cutout | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **2U PSU Output (`LOGIC_1U`, `VOICE_1..4`)** | **`Weipu SP2112/S5`** | 5-pin **Female** Socket (`Ø3.0 mm`, `30 A / 500 V`) | **`Ø21.0 mm` (`M21×1`)** | Touch-safe female sockets prevent accidental shorts on live PSU outputs |
| **Umbilical Cable (PSU side)** | **`Weipu SP2110/P5`** | 5-pin **Male** Plug (`OD 7–12 mm` gland) | — | Soldered straight 1-to-1 to **`5 × 1.5 mm²` (AWG16)** flexible control cable (no Yellow/Green conductor) |
| **Umbilical Cable (Rack side)** | **`Weipu SP2110/S5`** | 5-pin **Female** Socket (`OD 7–12 mm` gland) | — | Mates exclusively to rack panel inlet (`Ø21 mm` flange fits both `1U = 44 mm` and `2U = 88 mm` steel bezels) |
| **1U Logic & 2U Voice Rack Input** | **`Weipu SP2112/P5`** | 5-pin **Male** Inlet (`Ø3.0 mm`, `30 A / 500 V`) | **`Ø21.0 mm` (`M21×1`)** | Mounted at `X = 48.5 mm, Y = 64.0 mm` (2U rear above `Voice_Reg J1`) and `X = 35.0 mm, Y = 25.5 mm` (1U rear clear of relocated `Logic_Audio C9`) |

- **1-to-1 Pinout:** `Pin 1 = +19.0V_RAW` | `Pin 2 = AGND` | `Pin 3 = -19.0V_RAW` | `Pin 4 = +5.0V_DIG` | `Pin 5 = DGND`. Never mix with audio/MIDI XLR connectors.
- Complete quantities (`1 / 2 / 4` rack scaling) and auxiliary chassis hardware are tabulated in `Master_BOM_Chassis_Harness.csv` inside `_ORDER_SUMMARY/`.

---

## 6. Pre-Order Verification, Global Sourcing & Physical/Firmware Constraints

1. **100% LCSC SMD BOM Mapping Verified (`136 / 136` Unique Parts, `0` Blank Cells):** All SMD BOMs now ship fully populated with live-verified JLCPCB LCSC part numbers (including verified drop-ins `C113274` `HCPL-0701-500E` SO-8 for `6N138`, `C111851` `RC4558IDR` SOIC-8 150-mil for `NJM4558`, `C17437` `120 Ω 0805`, `C2894187` `10 nF C0G`, and `C486051` `DAC8568IAPWR` Gain=1). **Action required at JLCPCB PCBA checkout:** 4 `VoiceCard` parts currently show `stock = 0` in JLCPCB standard warehouse (`C2680186 DAC8564IAPWR`, `C549558 BCM847DS,115`, `C549564 BCM857DS,115`, `C2673884 MAX333ACAP+T`) and must be ordered via **JLCPCB Global Sourcing / Consigned**.
2. **Mandatory Order Stackup Overrides (JLCPCB):** Order **`JP8_Rack_PSU_Dist`** and **`JP8_Rack_Voice_Reg`** with **`2 oz (70 µm)` outer copper**; all remaining 13 boards use standard `1 oz`.
3. **Panel-Mount Inter-Rack DC Harnessing:** Fully specified in `Master_BOM_Chassis_Harness.csv` (`Weipu SP2112/S5`, `SP2112/P5`, `SP2110/P5`, `SP2110/S5` + `5×1.5 mm²` AWG16 cable + `1.5 mm²` ferrules). Never bond `AGND`/`DGND` to chassis AC Protective Earth (`PE`).
4. **Main PSU Sizing for 3–4 Voice Racks (`48–64` Voices):** `2× Mean Well LRS-150-18` (`8.5 A`/rail) comfortably powers `1–2` racks (`~2.3–4.6 A`), runs near limit on `3` racks (`~6.9 A`), and is **insufficient for `4` racks (`~9.2 A` steady)** — order **`2× LRS-200-18` (`11.2 A`)** or **`2× LRS-350-18` (`19.5 A`)** when scaling beyond 2 Voice Racks.
5. **Mandatory Active Airflow on `Voice_Reg`:** At `19V → 15V` and `1.1–1.4 A`/bank (`4.4–5.6 W` per `LM350T/LM337T`), **`SK 104 38,1 STC`** heatsinks (`Voice_Reg` recessed **`+10 mm`** behind the 2U rear bezel on chassis standoffs) **require forced exhaust airflow** from both rear **`60×60×15 mm` slim `5V` non-PWM brushless fans** (`Sunon MF60150V3-1000U-A99` on AliExpress / `KD0506PHB3.(2).GN` on Mouser, or `Noctua NF-A6x15 5V` 3-pin from authorized dealers) connected to **`Voice_Reg J7`/`J8` (`JST-XH 2-pin`, Pin `1=+5V_FAN1/2`, Pin `2=DGND`)** behind per-fan **`FB1/FB2` (`600 Ω @ 100 MHz`) + `100 µF // 100 nF`** LC/RC filters to stay safely below `T_J = 125 °C` at `45 °C` chassis ambient while guaranteeing `≥ 7 mm` fan-to-heatsink clearance and zero commutation ripple on `+5V_DIG`.
6. **THT Variant Constraints:** `THT/JP8_Rack_VoiceCard` remains **SMD-only** (`0603`/`1206`/`TSSOP-16`/`SOT-457`, with `J1` excluded from SMD BOM/CPL); in `Panel_Left`/`Panel_Right` THT, **`CD74HC4067E` PDIP-24 (600-mil)** is NRND/scarce (prefer SMD console panels or SSOP-24-to-DIP adapter); always verify clone **`PB86-A1`** LED (`A/K`) vs switch (`S1..S4`) continuity with a multimeter before soldering.
7. **Rev 3.2.4 Electromechanical, Orientation Silkscreen, CPL & Mechanical DXF Production Readiness:**
   - **Card-Edge Alignment & ENIG Chamfer (`VoiceCard` ↔ `Backplane`):** `VoiceCard` tongue sized to **`82.80 mm`** (`X = 63.60..146.40 mm`, **`10.20 mm` shoulder relief `Y=51.80`** exceeding EDAC `8.38 mm` contact wipe) matching **`EDAC 345-064-520-201`** (`1.10 mm` drills / `1.75 mm` pads on `Backplane`); no internal polarizing key needed — both `VoiceCard` (`F.SilkS`/`B.SilkS`: `<-- FRONT PIN 1/2` & `PIN 63/64 REAR -->`) and `Backplane_Bank_A/B` (`REAR (PIN 63 / 64)`, `FRONT (PIN 1 / 2) [COMP SIDE ->]`, and per-slot `64 63` / `2 1`) carry aligned visual orientation legends; mandatory **ENIG + 45° Gold Finger Chamfer** (`FAB_NOTES_JLCPCB.txt` inside Gerber ZIP).
   - **Full SMD & THT Component Orientation Symbols:** `apply_orientation_silkscreen.py` + builder scripts embed crisp `F.SilkS` Pin-1/`+`/`-`/Cathode indicators on every directional SMD & THT part (`Button_PB86_A1`, `Rotary_Lorlin_CK1049`, `Pot_Bourns_PTV09A_4020F_Vertical`, `Switch_MTS_Toggle`, `Pot_RK097_Dual_10KA`, `MIDI_DIN5_SDS50J`, plus all KiCad standard ICs/diodes/LEDs/electrolytics) with `0` `silk_overlap` / `0` `silk_over_copper` across all 30 boards.
   - **1206 1/4W Power Resistors (`VoiceCard R50/R56`):** `750R_0.25W` upgraded from `0805` to **`R_1206_3216Metric`** with verified LCSC **`C17985`** (`UNI-ROYAL 1206W4F7500T5E`, `250 mW`).
   - **2 oz Cu Clearances & Mezzanine/Backplane Standoffs:** Minimum default clearance raised to **`0.20 mm`** on `PSU_Dist` and `Voice_Reg` (`FAB_NOTES_JLCPCB.txt` included in ZIPs); `Mezzanine_Standoffs` **`M3 × 11 mm`** (`PinSocket_2x15` **`8.50 mm`** body height ONLY), plus `Backplane_Standoffs` **`M3 × 6 mm`**; PSU 2U enclosure **`≥ 420–450 mm`** internal depth.
   - **JLCPCB CPL Rotation Compensation + 2-Phase Order Guide + 7 Mechanical DXFs:** `export_manufacturing_packages.py` embeds verified JLCPCB feeder offsets (`LQFP/SOIC/TSSOP/SSOP/SOT-23-6/SOT-457 +270°`, `SOT-223/SOT-23/USB-C/CHS-04B +180°`, `SOD-123/LED_0603/Crystal_3225 0°`); [`export_panel_dxfs.py`](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/kicad_rack/scripts/export_panel_dxfs.py) exports and geometrically validates all `7×` 1:1 mm R12 DXFs (including **`Rack_1U_Rear_THT.dxf`** & **`Rack_2U_Voice_Rear_THT.dxf`**, `NJ3FD-V` `Ø12.0 mm` at `1.2–1.5 mm` panel thickness + `H1..H4`, `NRJ6HF +7.230 mm`, `RJHSE5380 -3.560 mm`, true datasheet Z-heights above `PCB_TOP_Y = 11.0 mm`, `Weipu` `(35.0, 25.5)` 1U & `(48.5, 64.0)` 2U, slim `6015` fans `(115/195, 57)`) in [`docs/mechanical_dxf/`](file:///C:/Users/aless/OneDrive/temp/Manutenzione/Kicad_Project/Jupiter8/docs/mechanical_dxf).
8. **Assembly & Firmware Requirements:** Zero all `VoiceCard` `74HC595` (`U3/U4`) shift registers in firmware at boot before running AutoTune; program MCUs (`Logic_CPU J7`, `Voice_Ctrl J7`, `Voice_CV_Lower J_SWD`, `Panel_MCU J_SWD`) via `2×5 1.27 mm` SWD (`ST-LINK/V3MINIE`); install **nylon M3 standoff** on `Voice_Ctrl H2`; check JLCPCB 3D CPL preview before confirming PCBA checkout.
