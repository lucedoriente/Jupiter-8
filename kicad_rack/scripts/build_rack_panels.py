"""
Phase 4 Builder for Jupiter-8 Expander Rack Rev 3.0 (Top 7U Control Panel Modules):
  1. kicad_rack/JP8_Rack_Panel_Left  (215 x 290 mm, 2-Layer)
  2. kicad_rack/JP8_Rack_Panel_Right (215 x 290 mm, 2-Layer)
  3. kicad_rack/JP8_Rack_Panel_MCU   (80 x 55 mm,  2-Layer, STM32G070 + MAX3485 + RJ45)

Placement-only PCBs (NO routing yet — Placement Review Gate).
Run with: C:\Program Files\KiCad\9.0\bin\python.exe
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pcbnew
from rack_builder_lib import RackBoardProject, write_custom_tht_fp, write_lorlin_fp, write_pb86_fp, write_ptv09a_fp


def build_rack_panel(proj_name, subtitle, panel_side, sliders, pots, rotaries, switches, buttons, displays=None):
    b = RackBoardProject(
        proj_name,
        f"Roland Jupiter-8 Expander — {proj_name} Rev 3.0 (215 x 290 mm)",
        subtitle,
        215.0, 290.0, layers=2
    )
    b.add_std_helpers()
    b.pwr_nets = {"+5V_DIG", "+3V3_DIG", "DGND"}
    b.holes = [(6, 6), (107.5, 6), (209, 6), (6, 284), (107.5, 284), (209, 284)]

    # Verified real-component footprints (C&K 7101 / Lorlin CK1049 / Honyone PB86-A1 + KiCad 9 Bourns PTA6043 / PTV09A-1 / Kingbright DC04-11)
    write_lorlin_fp(b.fp_dir, b.models_dir)
    write_custom_tht_fp(b.fp_dir, b.models_dir, "Switch_MTS_Toggle", 8.0, 13.0, 12.0,
                        [("1", 0, -4.7, 2.2, 1.25), ("2", 0, 0, 2.2, 1.25), ("3", 0, 4.7, 2.2, 1.25)], (0.18, 0.18, 0.22), "C&K 7101 Toggle Switch", pin1_dot=(-2.20, -4.70))
    write_pb86_fp(b.fp_dir, b.models_dir)
    write_ptv09a_fp(b.fp_dir, b.models_dir)

    b.add_box("POT_3P", "RV", "Potentiometer_THT:Potentiometer_Bourns_PTA6043_Single_Slide", "Bourns PTA6043 60mm B10K Slider",
              [("1","CCW_GND","passive"),("3","CW_VCC","passive"),("MP","SHLD","passive")], [("2","WIPER","passive")], 10.16)
    b.add_box("POT_ROT", "RV", f"{proj_name}:Pot_Bourns_PTV09A_4020F_Vertical", "Bourns PTV09A-4020F 9mm Vertical-Shaft Pot",
              [("1","CCW_GND","passive"),("3","CW_VCC","passive"),("MP","SHLD","passive")], [("2","WIPER","passive")], 10.16)
    b.add_box("ROT_4P", "SW", f"{proj_name}:Rotary_Lorlin_CK1049", "Lorlin CK1049 1P4T Rotary",
              [("A","COM_A","passive"),("B","COM_B","no_connect"),("C","COM_C","no_connect"),("D","COM_D","no_connect")] + [(str(k), f"P{k}", "no_connect") for k in range(5, 13)],
              [("1","P1","passive"),("2","P2","passive"),("3","P3","passive"),("4","P4","passive")], 12.7)
    b.add_box("TOG_SW", "SW", f"{proj_name}:Switch_MTS_Toggle", "C&K 7101 / Dailywell 1MS1 Toggle", [("2","COM","passive")], [("1","ON1","passive"),("3","ON2","passive")], 10.16)
    b.add_box("PB86", "SW", f"{proj_name}:Button_PB86_A1", "Honyone PB86-A1 Illuminated Switch",
              [("1A","COM_A","passive"),("1B","COM_B","passive"),("2","NO","passive"),("3","NC","no_connect")],
              [("A","LED_A","passive"),("K","LED_K","passive")], 12.7)
    b.add_box("MUX_4067", "U", "Package_SO:SSOP-24_5.3x8.2mm_P0.65mm", "CD74HC4067 16:1 Analog Mux",
              [("24","VCC","power_in"),("1","COM","bidirectional"),("10","S0","input"),("11","S1","input"),("14","S2","input"),("13","S3","input"),("15","EN_N","input"),("12","GND","power_in")],
              [(str(p), f"C{i}", "passive") for i, p in enumerate([9,8,7,6,5,4,3,2,23,22,21,20,19,18,17,16])], 17.78)
    b.add_box("SR_165", "U", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "74HC165 8-bit Input SR (+3V3)",
              [("1","~PL","input"),("2","CP","input"),("15","~CE","input"),("11","D0","input"),("12","D1","input"),("13","D2","input"),("14","D3","input"),("3","D4","input"),("4","D5","input"),("5","D6","input"),("6","D7","input")],
              [("16","VCC","power_in"),("9","Q7","output"),("7","~Q7","output"),("10","DS","input"),("8","GND","power_in")], 17.78)
    b.add_box("DRV_TLC5916", "U", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "TLC5916 8-ch LED Driver",
              [("2","SDI","input"),("3","CLK","input"),("4","LE","input"),("13","OE_N","input"),("15","R_EXT","passive")],
              [("16","VDD","power_in"),("5","OUT0","passive"),("6","OUT1","passive"),("7","OUT2","passive"),("8","OUT3","passive"),("9","OUT4","passive"),("10","OUT5","passive"),("11","OUT6","passive"),("12","OUT7","passive"),("14","SDO","output"),("1","GND","power_in")], 17.78)
    b.add_box("HC00_QUAD", "U", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "74HC00 CS Gating",
              [("1","1A","input"),("2","1B","input"),("4","2A","input"),("5","2B","input"),("9","3A","input"),("10","3B","input"),("12","4A","input"),("13","4B","input")],
              [("14","VCC","power_in"),("3","1Y","output"),("6","2Y","output"),("8","3Y","output"),("11","4Y","output"),("7","GND","power_in")], 15.24)
    if displays:
        b.add_box("HCT08_QUAD", "U", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "74HCT08 3.3V->5V Shifter",
                  [("1","1A","input"),("2","1B","input"),("4","2A","input"),("5","2B","input"),("9","3A","input"),("10","3B","input"),("12","4A","input"),("13","4B","input")],
                  [("14","VCC","power_in"),("3","1Y","output"),("6","2Y","output"),("8","3Y","output"),("11","4Y","output"),("7","GND","power_in")], 15.24)
        b.add_box("MAX7219", "U", "Package_SO:SOIC-24W_7.5x15.4mm_P1.27mm", "MAX7219CWG 7-Seg Driver",
                  [("1","DIN","input"),("12","LOAD","input"),("13","CLK","input"),("18","ISET","passive"),("19","V+","power_in"),("4","GND1","power_in"),("9","GND2","power_in"),("2","DIG0","output"),("11","DIG1","output"),("6","DIG2","output"),("7","DIG3","output"),("3","DIG4","output")],
                  [("5","DIG6","output"),("8","DIG7","output"),("10","DIG5","output"),("24","DOUT","output"),("14","SEG_A","output"),("16","SEG_B","output"),("20","SEG_C","output"),("23","SEG_D","output"),("21","SEG_E","output"),("15","SEG_F","output"),("17","SEG_G","output"),("22","SEG_DP","output")], 20.32)
        b.add_box("DISP_DC04", "DS", "Display_7Segment:DA04-11SURKWA", "Kingbright DC04-11SURKWA Dual 7-Seg CC",
                  [("15","D1_A","passive"),("13","D1_B","passive"),("1","D1_C","passive"),("3","D1_D","passive"),("2","D1_E","passive"),("14","D1_F","passive"),("16","D1_G","passive"),("4","D1_CC","passive")],
                  [("10","D2_A","passive"),("12","D2_B","passive"),("8","D2_C","passive"),("6","D2_D","passive"),("7","D2_E","passive"),("11","D2_F","passive"),("9","D2_G","passive"),("5","D2_CC","passive")], 17.78)
    b.add_box("HDR_2x08", "J", "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical", "16-pin IDC to Panel_MCU",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(8)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(8)], 15.24)

    for idx_p, pn in enumerate(["+5V_DIG", "+3V3_DIG", "DGND"]):
        b.place_pwr_flag(pn, 25 + idx_p * 38, 20)

    adc_net = f"ADC_PAN_{panel_side}"
    miso_net = f"PAN_MISO_{panel_side}"
    cs_net = f"PAN_CS_{panel_side}_N"

    # Analog sliders & pots -> CD74HC4067
    mux_nets = {"24":"+3V3_DIG","1":adc_net,"12":"DGND","10":"MUX_S0","11":"MUX_S1","14":"MUX_S2","13":"MUX_S3","15":"DGND"}
    mux_pins = [9,8,7,6,5,4,3,2,23,22,21,20,19,18,17,16]
    ana_ch = 0
    for idx_s, (nm, px, py) in enumerate(sliders):
        an = f"ANA_{ana_ch}"
        b.place("POT_3P", f"RV{idx_s+1}", f"SLIDER_{nm}", 40 + (idx_s % 3) * 55, 65 + (idx_s // 3) * 30,
                {"1":"DGND","3":"+3V3_DIG","2":an,"MP":"DGND"}, (px - 1.75, py + 36.75, 90.0))
        mux_nets[str(mux_pins[ana_ch])] = an; ana_ch += 1
    for idx_p, (nm, px, py) in enumerate(pots):
        an = f"ANA_{ana_ch}"
        b.place("POT_ROT", f"RV{len(sliders)+idx_p+1}", f"POT_{nm}", 220 + idx_p * 50, 65,
                {"1":"DGND","3":"+3V3_DIG","2":an,"MP":"DGND"}, (px - 7.0, py + 2.5, 0.0))
        mux_nets[str(mux_pins[ana_ch])] = an; ana_ch += 1
    while ana_ch < 16:
        mux_nets[str(mux_pins[ana_ch])] = "DGND"; ana_ch += 1
    b.place("MUX_4067", "U1", "CD74HC4067_ANALOG", 370, 115, mux_nets, (120.0, 206.0, 0.0))
    b.place("C_0603", "C1", "100nF", 430, 80, {"1":"+3V3_DIG","2":"DGND"}, anchor=(120.0, 206.0))

    # Digital inputs -> 74HC165 chain with individual 10k pullups
    dig_inputs = []
    r_i, c_i, sw_i = 1, 2, 1
    lorlin_nc = ["B","C","D","5","6","7","8","9","10","11","12"]
    for idx_r, (nm, px, py) in enumerate(rotaries):
        r_nets = {"A":"DGND","1":f"DIG_ROT{idx_r}_1","2":f"DIG_ROT{idx_r}_2","3":f"DIG_ROT{idx_r}_3","4":f"DIG_ROT{idx_r}_4"}
        b.place("ROT_4P", f"SW{sw_i}", f"ROT_{nm}", 40 + idx_r * 55, 225, r_nets, (px, py, 0.0), nc_pins=lorlin_nc); sw_i += 1
        for k in range(1, 5): dig_inputs.append(f"DIG_ROT{idx_r}_{k}")
    for idx_t, (nm, px, py) in enumerate(switches):
        t_nets = {"2":"DGND","1":f"DIG_SW{idx_t}_A","3":f"DIG_SW{idx_t}_B"}
        b.place("TOG_SW", f"SW{sw_i}", f"TOG_{nm}", 40 + idx_t * 50, 290, t_nets, (px, py, 0.0)); sw_i += 1
        dig_inputs.extend([f"DIG_SW{idx_t}_A", f"DIG_SW{idx_t}_B"])
    for idx_b, (nm, px, py) in enumerate(buttons):
        b.place("PB86", f"SW{sw_i}", f"PB86_{nm}", 40 + (idx_b % 5) * 55, 355 + (idx_b // 5) * 36,
                {"1A":"DGND","1B":"DGND","2":f"DIG_BTN_{idx_b}","A":"+5V_DIG","K":f"LED_K_{idx_b}"}, (px, py, 0.0), nc_pins=["3"])
        sw_i += 1
        dig_inputs.append(f"DIG_BTN_{idx_b}")

    for k_d, dnet in enumerate(dig_inputs):
        b.place("R_0603", f"R{r_i}", "10k_PU", 360 + (k_d // 16) * 52, 210 + (k_d % 16) * 14, {"1":"+3V3_DIG","2":dnet}, anchor=(104.0, 224.0)); r_i += 1

    n_165 = (len(dig_inputs) + 7) // 8
    sr_pins = ["11","12","13","14","3","4","5","6"]
    for i_sr in range(n_165):
        sr_nets = {
            "1":"PAN_SR_SHLD_N","2":"PAN_SPI_SCK","15":"DGND","16":"+3V3_DIG","8":"DGND",
            "10":"DGND" if i_sr == 0 else f"SR_SER_{i_sr}",
            "9":miso_net if i_sr == n_165 - 1 else f"SR_SER_{i_sr + 1}",
        }
        for b_i in range(8):
            idx_di = i_sr * 8 + b_i
            sr_nets[sr_pins[b_i]] = dig_inputs[idx_di] if idx_di < len(dig_inputs) else "+3V3_DIG"
        b.place("SR_165", f"U{2+i_sr}", f"74HC165_{i_sr+1}", 540 + i_sr * 68, 120, sr_nets, (16.0 + i_sr * 16.0, 206.0, 0.0), nc_pins=["7"])
        b.place("C_0603", f"C{c_i}", "100nF", 540 + i_sr * 68, 180, {"1":"+3V3_DIG","2":"DGND"}, anchor=(16.0 + i_sr * 16.0, 206.0)); c_i += 1

    # 74HC00 CS-gated LED latch + TLC5916 LED drivers
    u_hc00 = 2 + n_165
    b.place("HC00_QUAD", f"U{u_hc00}", "74HC00_CS_GATE", 540, 240, {
        "1":cs_net,"2":cs_net,"3":"CS_ACTIVE",
        "4":"CS_ACTIVE","5":"PAN_LED_LE","6":"LE_LOCAL_N",
        "9":"LE_LOCAL_N","10":"LE_LOCAL_N","8":"LE_LOCAL",
        "12":"DGND","13":"DGND","14":"+3V3_DIG","7":"DGND",
    }, (144.0, 206.0, 0.0), nc_pins=["11"])
    b.place("C_0603", f"C{c_i}", "100nF", 540, 285, {"1":"+3V3_DIG","2":"DGND"}, anchor=(144.0, 206.0)); c_i += 1

    n_tlc = (len(buttons) + 7) // 8
    for i_t in range(n_tlc):
        u_t = u_hc00 + 1 + i_t
        rext = f"TLC_REXT_{i_t}"
        t_nets = {
            "2":"PAN_SPI_MOSI" if i_t == 0 else f"TLC_SDO_{i_t}",
            "3":"PAN_SPI_SCK","4":"LE_LOCAL","13":"PAN_LED_OE_N","15":rext,"16":"+3V3_DIG","1":"DGND",
        }
        if i_t < n_tlc - 1:
            t_nets["14"] = f"TLC_SDO_{i_t + 1}"
        nc_t = ["14"] if i_t == n_tlc - 1 else []
        for ch_i in range(8):
            bi = i_t * 8 + ch_i
            if bi < len(buttons):
                t_nets[str(5 + ch_i)] = f"LED_K_{bi}"
            else:
                nc_t.append(str(5 + ch_i))
        b.place("DRV_TLC5916", f"U{u_t}", f"TLC5916_{i_t+1}", 615 + i_t * 72, 240, t_nets, (164.0 + i_t * 16.0, 206.0, 0.0), nc_pins=nc_t)
        b.place("R_0603", f"R{r_i}", "1k8_1%", 615 + i_t * 72, 295, {"1":rext,"2":"DGND"}, anchor=(164.0 + i_t * 16.0, 206.0)); r_i += 1
        b.place("C_0603", f"C{c_i}", "100nF", 615 + i_t * 72, 315, {"1":"+3V3_DIG","2":"DGND"}, anchor=(164.0 + i_t * 16.0, 206.0)); c_i += 1
    if panel_side == "L":
        b.place("C_0805", f"C{c_i}", "10uF", 615, 345, {"1":"+5V_DIG","2":"DGND"}, anchor=(164.0, 206.0)); c_i += 1
        b.place("C_0603", f"C{c_i}", "100nF", 665, 345, {"1":"+5V_DIG","2":"DGND"}, anchor=(164.0, 206.0)); c_i += 1

    # 2x 3621AS 7-seg displays (MAX7219 + 74HCT08 3.3V->5V level shifter) on Panel_Right
    if displays:
        u_sh = u_hc00 + 1 + n_tlc
        u_max = u_sh + 1
        b.place("HCT08_QUAD", f"U{u_sh}", "74HCT08_LVL_SHIFT", 540, 385, {
            "1":"PAN_SPI_SCK","2":"+3V3_DIG","3":"CLK_5V",
            "4":"PAN_SPI_MOSI","5":"+3V3_DIG","6":"DIN_5V",
            "9":"PAN_DISP_CS_N","10":"+3V3_DIG","8":"LOAD_5V",
            "12":"DGND","13":"DGND","14":"+5V_DIG","7":"DGND",
        }, (24.0, 226.0, 0.0), nc_pins=["11"])
        b.place("MAX7219", f"U{u_max}", "MAX7219CWG", 625, 385, {
            "1":"DIN_5V","12":"LOAD_5V","13":"CLK_5V","18":"MAX_ISET","19":"+5V_DIG","4":"DGND","9":"DGND",
            "2":"DIG_U0","11":"DIG_U1","6":"DIG_L0","7":"DIG_L1",
            "14":"SEG_A","16":"SEG_B","20":"SEG_C","23":"SEG_D","21":"SEG_E","15":"SEG_F","17":"SEG_G",
        }, (46.0, 226.0, 0.0), nc_pins=["3","5","8","10","22","24"])
        b.place("R_0603", f"R{r_i}", "22k_ISET", 540, 445, {"1":"MAX_ISET","2":"+5V_DIG"}, anchor=(46.0, 226.0)); r_i += 1
        b.place("C_0805", f"C{c_i}", "10uF", 600, 445, {"1":"+5V_DIG","2":"DGND"}, anchor=(46.0, 226.0)); c_i += 1
        b.place("C_0603", f"C{c_i}", "100nF", 650, 445, {"1":"+5V_DIG","2":"DGND"}, anchor=(46.0, 226.0)); c_i += 1
        b.place("C_0603", f"C{c_i}", "100nF", 540, 465, {"1":"+5V_DIG","2":"DGND"}, anchor=(24.0, 226.0)); c_i += 1
        b.place("C_0603", f"C{c_i}", "100nF", 590, 465, {"1":"+3V3_DIG","2":"DGND"}, anchor=(24.0, 226.0)); c_i += 1
        for i_d, (dnm, dx, dy) in enumerate(displays):
            pfx = "DIG_U" if i_d == 0 else "DIG_L"
            b.place("DISP_DC04", f"DS{i_d+1}", dnm, 720 + i_d * 75, 385, {
                "15":"SEG_A","10":"SEG_A","13":"SEG_B","12":"SEG_B","1":"SEG_C","8":"SEG_C",
                "3":"SEG_D","6":"SEG_D","2":"SEG_E","7":"SEG_E","14":"SEG_F","11":"SEG_F","16":"SEG_G","9":"SEG_G",
                "4":f"{pfx}0","5":f"{pfx}1",
            }, (dx, dy, 90.0))

    # J1 16-pin IDC header on B.Cu (-Z rear-facing to Panel_MCU, clear of 7U front panel)
    b.place("HDR_2x08", "J1", f"TO_PANEL_MCU_{panel_side}", 880, 120, {
        "1":"PAN_SPI_SCK","2":"PAN_SPI_MOSI","3":miso_net,"4":adc_net,
        "5":"+5V_DIG","6":"DGND","7":"+3V3_DIG","8":"PAN_DISP_CS_N" if panel_side == "R" else "DGND",
        "9":"MUX_S0","10":"MUX_S1","11":"MUX_S2","12":"MUX_S3",
        "13":"PAN_SR_SHLD_N","14":"PAN_LED_LE","15":cs_net,"16":"PAN_LED_OE_N",
    }, (192.0, 120.0, 0.0) if panel_side == "L" else (204.0, 112.0, 0.0), flip=True)

    b.build("A1")


# ==============================================================================
# 3. JP8_Rack_Panel_MCU (80 x 55 mm, 2-Layer, STM32G070 + 74HC125 + MAX3485 + RJ45)
# ==============================================================================
def build_panel_mcu():
    b = RackBoardProject(
        "JP8_Rack_Panel_MCU",
        "Roland Jupiter-8 Expander — Top 7U Local Panel Scanner MCU Rev 3.0 (80 x 55 mm)",
        "STM32G070CBT6 + AMS1117-3.3 + 74HC125 MISO Mux + MAX3485 + RJ45 to Logic 1U",
        80.0, 55.0, layers=2
    )
    b.add_std_helpers()
    b.pwr_nets = {"+5V_DIG", "+3V3_DIG", "DGND"}

    # Exact KiCad 9 STM32G070CBTx LQFP-48 pinout verified from MCU_ST_STM32G0.kicad_sym
    g0_l = [
        ("6","VDD","power_in"),("4","VBAT","power_in"),("5","VREF+","input"),("7","VSS","power_in"),
        ("10","NRST","input"),("8","PF0_OSC_IN","bidirectional"),("9","PF1_OSC_OUT","bidirectional"),
        ("35","PA13_SWDIO","bidirectional"),("36","PA14_SWCLK","bidirectional"),
        ("11","PA0_ADC_L","bidirectional"),("12","PA1_ADC_R","bidirectional"),
        ("28","PA8_RS485_DE","bidirectional"),("33","PA9_RS485_TX","bidirectional"),("34","PA10_RS485_RX","bidirectional"),
    ]
    g0_r = [
        ("15","PA4_PAN_CS_L","bidirectional"),("16","PA5_PAN_SCK","bidirectional"),("17","PA6_PAN_MISO","bidirectional"),("18","PA7_PAN_MOSI","bidirectional"),
        ("19","PB0_MUX_S0","bidirectional"),("20","PB1_MUX_S1","bidirectional"),("21","PB2_MUX_S2","bidirectional"),("22","PB10_MUX_S3","bidirectional"),
        ("23","PB11_SHLD_N","bidirectional"),("24","PB12_LED_LE","bidirectional"),("25","PB13_LED_OEN","bidirectional"),("26","PB14_PAN_CS_R","bidirectional"),("27","PB15_DISP_CS_N","bidirectional"),
    ]
    used_g0 = {int(p[0]) for p in g0_l + g0_r}
    spare_g0 = [p for p in range(1, 49) if p not in used_g0]
    for i, gp in enumerate(spare_g0):
        (g0_l if i % 2 == 0 else g0_r).append((str(gp), f"NC_{gp}", "no_connect"))
    b.add_box("STM32G070", "U", "Package_QFP:LQFP-48_7x7mm_P0.5mm", "STM32G070CBTx LQFP-48", g0_l, g0_r, 24.0)
    b.add_box("REG_3V3", "U", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "AMS1117-3.3 LDO", [("3","VIN","power_in")], [("2","VOUT","power_out"),("1","GND","power_in")], 12.7)
    b.add_box("HC125", "U", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "74HC125 MISO Mux",
              [("1","OE1_N","input"),("2","A1","input"),("4","OE2_N","input"),("5","A2","input"),("10","OE3_N","input"),("9","A3","input"),("13","OE4_N","input"),("12","A4","input")],
              [("14","VCC","power_in"),("3","Y1","tri_state"),("6","Y2","tri_state"),("8","Y3","tri_state"),("11","Y4","tri_state"),("7","GND","power_in")], 17.78)
    b.add_box("MAX3485", "U", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "MAX3485 RS-485 Transceiver",
              [("1","RO","output"),("2","~RE","input"),("3","DE","input"),("4","DI","input")],
              [("8","VCC","power_in"),("6","A","bidirectional"),("7","B","bidirectional"),("5","GND","power_in")], 15.24)
    b.add_box("RJ45_SH", "J", "Connector_RJ:RJ45_Amphenol_RJHSE5380", "RJ45 Control Link to 1U",
              [(str(i), f"P{i}", "passive") for i in range(1, 5)], [(str(i), f"P{i}", "passive") for i in range(5, 9)] + [("SH","SHLD","passive")], 15.24)
    b.add_box("HDR_2x08", "J", "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical", "16-pin IDC to Panel L/R",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(8)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(8)], 15.24)
    b.add_box("SWD_2x5", "J", "Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical", "SWD Header",
              [("1","VTREF","passive"),("3","GND1","passive"),("5","GND2","passive"),("7","KEY","no_connect"),("9","GND3","passive")],
              [("2","SWDIO","passive"),("4","SWCLK","passive"),("6","SWO","no_connect"),("8","NC","no_connect"),("10","NRST","passive")], 15.24)

    for idx_p, pn in enumerate(["+5V_DIG", "DGND"]):
        b.place_pwr_flag(pn, 25 + idx_p * 38, 20)

    b.place("STM32G070", "U1", "STM32G070CBT6", 75, 130, {
        "6":"+3V3_DIG","4":"+3V3_DIG","5":"+3V3_DIG","7":"DGND","10":"NRST_N",
        "35":"SWDIO","36":"SWCLK",
        "11":"ADC_PAN_L","12":"ADC_PAN_R","28":"RS485_DE","33":"RS485_TX","34":"RS485_RX",
        "15":"PAN_CS_L_N","16":"PAN_SPI_SCK","17":"PAN_SPI_MISO","18":"PAN_SPI_MOSI",
        "19":"MUX_S0","20":"MUX_S1","21":"MUX_S2","22":"MUX_S3",
        "23":"PAN_SR_SHLD_N","24":"PAN_LED_LE","25":"PAN_LED_OE_N","26":"PAN_CS_R_N","27":"PAN_DISP_CS_N",
    }, (36.0, 26.0, 0.0), nc_pins=[str(p) for p in spare_g0] + ["8", "9"])

    b.place("R_0603", "R1", "10k", 155, 65, {"1":"+3V3_DIG","2":"NRST_N"}, anchor=(36.0, 26.0))
    b.place("C_0603", "C1", "100nF", 155, 80, {"1":"NRST_N","2":"DGND"}, anchor=(36.0, 26.0))
    b.place("C_0603", "C2", "100nF", 155, 95, {"1":"+3V3_DIG","2":"DGND"}, anchor=(36.0, 26.0))
    b.place("SWD_2x5", "J_SWD", "SWD_DEBUG", 155, 130, {"1":"+3V3_DIG","2":"SWDIO","3":"DGND","4":"SWCLK","5":"DGND","9":"DGND","10":"NRST_N"}, (22.0, 44.0, 0.0), nc_pins=["6","7","8"])
    b.place("R_0603", "R4", "10k_BOOT0_PD", 210, 130, {"1":"SWCLK","2":"DGND"}, anchor=(22.0, 44.0))

    b.place("REG_3V3", "U2", "AMS1117-3.3", 155, 185, {"3":"+5V_DIG","1":"DGND","2":"+3V3_DIG"}, (52.0, 32.0, 0.0))
    b.place("C_0805", "C3", "10uF", 210, 175, {"1":"+5V_DIG","2":"DGND"}, anchor=(52.0, 32.0))
    b.place("C_0805", "C4", "22uF", 210, 190, {"1":"+3V3_DIG","2":"DGND"}, anchor=(52.0, 32.0))

    b.place("HC125", "U3", "74HC125_MISO_MUX", 155, 250, {
        "1":"PAN_CS_L_N","2":"PAN_MISO_L","3":"PAN_SPI_MISO",
        "4":"PAN_CS_R_N","5":"PAN_MISO_R","6":"PAN_SPI_MISO",
        "10":"+3V3_DIG","9":"DGND","13":"+3V3_DIG","12":"DGND","14":"+3V3_DIG","7":"DGND",
    }, (26.0, 12.0, 0.0), nc_pins=["8","11"])
    b.place("R_0603", "R2", "10k_PU", 215, 240, {"1":"+3V3_DIG","2":"PAN_SPI_MISO"}, anchor=(26.0, 12.0))
    b.place("C_0603", "C5", "100nF", 215, 260, {"1":"+3V3_DIG","2":"DGND"}, anchor=(26.0, 12.0))

    b.place("MAX3485", "U4", "MAX3485_TO_1U", 275, 100, {
        "1":"RS485_RX","2":"RS485_DE","3":"RS485_DE","4":"RS485_TX",
        "8":"+3V3_DIG","6":"CTRL_RS485_A","7":"CTRL_RS485_B","5":"DGND",
    }, (42.0, 14.0, 0.0))
    b.place("R_0805", "R3", "120R_1%", 330, 100, {"1":"CTRL_RS485_A","2":"CTRL_RS485_B"}, anchor=(42.0, 14.0))
    b.place("C_0603", "C6", "100nF", 330, 118, {"1":"+3V3_DIG","2":"DGND"}, anchor=(42.0, 14.0))

    b.place("RJ45_SH", "J_CTRL_OUT", "TO_LOGIC_CPU_J_CTRL_IN", 275, 190, {
        "1":"CTRL_RS485_A","2":"CTRL_RS485_B","3":"+5V_DIG","4":"+5V_DIG",
        "5":"DGND","6":"DGND","7":"DGND","8":"DGND","SH":"DGND",
    }, (65.0, 8.15, 180.0))

    b.place("HDR_2x08", "J_PAN_L", "TO_PANEL_LEFT", 275, 280, {
        "1":"PAN_SPI_SCK","2":"PAN_SPI_MOSI","3":"PAN_MISO_L","4":"ADC_PAN_L",
        "5":"+5V_DIG","6":"DGND","7":"+3V3_DIG","8":"DGND",
        "9":"MUX_S0","10":"MUX_S1","11":"MUX_S2","12":"MUX_S3",
        "13":"PAN_SR_SHLD_N","14":"PAN_LED_LE","15":"PAN_CS_L_N","16":"PAN_LED_OE_N",
    }, (11.0, 16.0, 0.0))
    b.place("HDR_2x08", "J_PAN_R", "TO_PANEL_RIGHT", 355, 280, {
        "1":"PAN_SPI_SCK","2":"PAN_SPI_MOSI","3":"PAN_MISO_R","4":"ADC_PAN_R",
        "5":"+5V_DIG","6":"DGND","7":"+3V3_DIG","8":"PAN_DISP_CS_N",
        "9":"MUX_S0","10":"MUX_S1","11":"MUX_S2","12":"MUX_S3",
        "13":"PAN_SR_SHLD_N","14":"PAN_LED_LE","15":"PAN_CS_R_N","16":"PAN_LED_OE_N",
    }, (45.0, 45.0, 90.0))

    b.build("A1")


if __name__ == "__main__":
    import argparse as _ap
    _p = _ap.ArgumentParser()
    _p.add_argument("--with-lr", action="store_true")
    _args = _p.parse_args()
    if _args.with_lr:
        build_rack_panel(
            "JP8_Rack_Panel_Left",
            "Top 7U Left: Master/LFO/VCO_Mod/VCF/VCA + 16 PB86-A1 + PTA6043 + PTV09A + CK1049",
            panel_side="L",
            sliders=[
                ("LFO_RATE", 72, 56), ("LFO_DLY", 88, 56),
                ("VCO_LFO", 136, 56), ("VCO_ENV", 154, 56), ("VCO_PWM", 184, 56),
                ("VCF_FREQ", 20, 158), ("VCF_RES", 40, 158), ("VCF_ENV", 78, 158), ("VCF_LFO", 116, 158), ("VCF_KF", 136, 158),
                ("VCA_LVL", 168, 158),
            ],
            pots=[("MASTER_VOL_DIG", 20, 42), ("BALANCE", 44, 42), ("TUNE", 20, 74), ("PORTAMENTO", 44, 74)],
            rotaries=[("LFO_WAVE", 110, 56)],
            switches=[("PORTA_ON", 44, 102), ("VCO_MOD_DEST", 168, 56), ("PWM_SRC", 200, 56), ("VCF_12_24", 58, 158), ("VCF_E1_E2", 96, 158), ("VCA_LFO", 190, 158)],
            buttons=[(lbl, 24.0 + i * 20.0 if i < 9 else 38.0 + (i - 9) * 20.0, 244.0 if i < 9 else 266.0)
                     for i, lbl in enumerate(["TUNE", "ARP1", "ARP2", "ARP3", "ARP4", "UP", "DN", "UD", "RND", "SOLO", "UNIS", "PLY1", "PLY2", "DUAL", "SPLT", "WHOL"])],
        )
        build_rack_panel(
            "JP8_Rack_Panel_Right",
            "Top 7U Right: VCO1/2 + Mix/HPF + ENV1/2 + 2x DC04-11 + 19 PB86-A1 + PTA6043 + CK1049",
            panel_side="R",
            sliders=[
                ("VCO1_XMOD", 20, 56), ("SRC_MIX", 166, 56), ("HPF_FREQ", 188, 56),
                ("ENV1_A", 20, 158), ("ENV1_D", 38, 158), ("ENV1_S", 56, 158), ("ENV1_R", 74, 158),
                ("ENV2_A", 122, 158), ("ENV2_D", 140, 158), ("ENV2_S", 158, 158), ("ENV2_R", 176, 158),
            ],
            pots=[("VCO2_FINE", 126, 44)],
            rotaries=[("VCO1_RNG", 44, 42), ("VCO1_WAV", 44, 76), ("VCO2_RNG", 98, 42), ("VCO2_WAV", 126, 76)],
            switches=[("VCO2_SYNC", 74, 44), ("ENV1_POL", 92, 158), ("ENV1_KF", 106, 158), ("ENV2_KF", 194, 158)],
            buttons=[(lbl, 74.0 + i * 15.0 if i < 9 else 62.0 + (i - 9) * 15.0, 244.0 if i < 9 else 266.0)
                     for i, lbl in enumerate(["P1","P2","P3","P4","P5","P6","P7","P8","MAN","A","B","C","D","E","F","G","H","WRT","MIDI"])],
            displays=[("DC04_11SURKWA_UPPER", 9.5, 262.0), ("DC04_11SURKWA_LOWER", 33.0, 262.0)],
        )
    build_panel_mcu()
