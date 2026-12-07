"""
Phase 2 Builder for Jupiter-8 Expander Rack Rev 3.0 (2U Voice Module Rear PCBs):
  1. kicad_rack/JP8_Rack_Voice_Reg  (130 x 95 mm, 2-Layer)
  2. kicad_rack/JP8_Rack_Voice_Ctrl (150 x 95 mm, 4-Layer, galvanic RJ45 keepout)
  3. kicad_rack/JP8_Rack_Voice_Sum  (100 x 95 mm, 4-Layer, zero digital routing)

Placement-only PCBs (NO routing yet — Placement Review Gate).
Run with: C:\Program Files\KiCad\9.0\bin\python.exe
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pcbnew
from rack_builder_lib import RackBoardProject, write_nrj6hf_fp


# ==============================================================================
# 1. JP8_Rack_Voice_Reg (142 x 95 mm, 2-Layer 2oz Cu, SK104 + Aux +/-15V)
# ==============================================================================
def build_voice_reg():
    b = RackBoardProject(
        "JP8_Rack_Voice_Reg",
        "Roland Jupiter-8 Expander — 2U Voice Local Post-Regulator Rev 3.2 (142 x 95 mm)",
        "+/-19.0V (LRS-150-18 Trimmed) -> 2200LL Toroid LC + LM350/LM337 Bank A/B (SK104) + Aux + Fans",
        142.0, 95.0, layers=2
    )
    b.add_std_helpers()
    b.pwr_nets = {"+18V_RAW", "-18V_RAW", "+18V_LC", "-18V_LC", "+15V_A", "-15V_A", "+15V_B", "-15V_B", "+15V_AUX", "-15V_AUX", "+5V_DIG", "+5V_FAN1", "+5V_FAN2", "AGND", "DGND", "SNUB_P", "SNUB_N"}

    b.add_box("TERM_5P", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-5-5.08_1x05_P5.08mm_Horizontal",
              "5-pin +/-18V +5V DC Input", [("1","+18V","passive"),("2","AGND","passive"),("3","-18V","passive"),("4","+5V","passive"),("5","DGND","passive")], [], 12.7)
    b.add_box("TERM_3P", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal",
              "3-pin +/-15V Out to Backplane", [("1","+15V","passive"),("2","AGND","passive"),("3","-15V","passive")], [], 12.7)
    b.add_box("TERM_2P", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
              "2-pin +5V Out to Backplane", [("1","+5V","passive"),("2","DGND","passive")], [], 12.7)
    b.add_box("HDR_2x05", "J", "Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical",
              "10-pin IDC Star Power to Voice_Ctrl", [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(5)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(5)], 12.7)
    b.add_box("JST_VH_3P", "J", "Connector_JST:JST_VH_B3P-VH_1x03_P3.96mm_Vertical",
              "JST-VH 3-pin +/-15V to Voice_Sum", [("1","+15V","passive"),("2","AGND","passive"),("3","-15V","passive")], [], 12.7)
    b.add_box("JST_XH_2P", "J", "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
              "JST-XH 2-pin 5V Silent Fan", [("1","+5V","passive"),("2","DGND","passive")], [], 10.16)
    b.add_2pin("FB_0805", "FB", "Inductor_SMD:L_0805_2012Metric", "Ferrite Bead 600R@100MHz 800mA")
    b.add_box("C_100u_FAN", "C", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", "100uF 25V Fan Filter Cap", [("1","+","passive")], [("2","-","passive")], 10.16)
    b.add_box("L_100uH", "L", "Inductor_THT:L_Toroid_Vertical_L28.6mm_W14.3mm_P11.43mm_Bourns_5700", "100uH 6.8A Bourns 2200LL Toroid", [("1","1","passive")], [("2","2","passive")], 10.16)
    b.add_box("C_470u", "C", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm", "470uF 35V Low-ESR", [("1","+","passive")], [("2","-","passive")], 10.16)
    b.add_box("C_2200u", "C", "Capacitor_THT:CP_Radial_D12.5mm_P5.00mm", "2200uF 25V Damping", [("1","+","passive")], [("2","-","passive")], 10.16)
    b.add_box("C_10u_ADJ", "C", "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm", "10uF 25V ADJ Cap", [("1","+","passive")], [("2","-","passive")], 10.16)
    b.add_2pin("R_1W", "R", "Resistor_THT:R_Axial_DIN0411_L9.9mm_D3.6mm_P12.70mm_Horizontal", "1R 1W Damping")
    b.add_box("D_1N4004", "D", "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal", "1N4004 Protection", [("1","K","passive")], [("2","A","passive")], 10.16)
    b.add_box("LM350", "U", "Package_TO_SOT_THT:TO-220-3_Vertical", "LM350T 3A +15V Reg", [("3","IN","power_in"),("1","ADJ","input")], [("2","OUT","power_out")], 15.24)
    b.add_box("LM317", "U", "Package_TO_SOT_THT:TO-220-3_Vertical", "LM317T +15V Aux Reg", [("3","IN","power_in"),("1","ADJ","input")], [("2","OUT","power_out")], 15.24)
    b.add_box("LM337", "U", "Package_TO_SOT_THT:TO-220-3_Vertical", "LM337T -15V Reg", [("2","IN","power_in"),("1","ADJ","input")], [("3","OUT","power_out")], 15.24)
    b.add_box("HS_SK104", "HS", "Heatsink:Heatsink_Fischer_SK104-STC-STIC_35x13mm_2xDrill2.5mm", "Fischer SK104 + Sil-Pad Insulator Kit", [("1","HS_PAD","no_connect")], [], 12.7)
    b.add_box("HS_FK224", "HS", "Heatsink:Heatsink_Fischer_FK224xx2201_25x8.3mm", "Fischer FK224 + Sil-Pad Insulator Kit", [("1","HS_PAD","no_connect")], [], 12.7)

    for idx, pn in enumerate(["+18V_RAW", "-18V_RAW", "+18V_LC", "-18V_LC", "+5V_DIG", "AGND", "DGND"]):
        b.place_pwr_flag(pn, 30 + idx * 35, 22)

    # Rear input J1 (Phoenix 1x05, +/-19.0V trimmed Analog + 5V) - Star Ground resides on PSU_Dist ONLY
    b.place("TERM_5P", "J1", "DC_IN_+-19V_+5V", 45, 70, {"1":"+18V_RAW","2":"AGND","3":"-18V_RAW","4":"+5V_DIG","5":"DGND"}, (33.5, 9.8, 180.0))

    # LC Filter (Bourns 2200LL-101-V-RC Toroids) + 730Hz snubber on +/-19V (left zone X=5..49)
    b.place("L_100uH", "L1", "100uH_5A", 155, 55, {"1":"+18V_RAW","2":"+18V_LC"}, (20.5, 20.0, 0.0))
    b.place("R_1W", "R2", "1R_1W", 255, 55, {"1":"+18V_LC","2":"SNUB_P"}, (42.5, 32.5, 90.0))
    b.place("C_470u", "C1", "470uF_35V", 105, 55, {"1":"+18V_RAW","2":"AGND"}, (9.0, 42.0, 0.0))
    b.place("C_470u", "C2", "470uF_35V", 205, 55, {"1":"+18V_LC","2":"AGND"}, (21.5, 42.0, 0.0))
    b.place("C_2200u", "C3", "2200uF_35V", 305, 55, {"1":"SNUB_P","2":"AGND"}, (37.5, 42.0, 0.0))

    b.place("L_100uH", "L2", "100uH_5A", 155, 110, {"1":"-18V_RAW","2":"-18V_LC"}, (20.5, 52.5, 0.0))
    b.place("R_1W", "R3", "1R_1W", 255, 110, {"1":"AGND","2":"SNUB_N"}, (42.5, 63.0, 90.0))
    b.place("C_470u", "C4", "470uF_35V", 105, 110, {"1":"AGND","2":"-18V_RAW"}, (9.0, 72.5, 0.0))
    b.place("C_470u", "C5", "470uF_35V", 205, 110, {"1":"AGND","2":"-18V_LC"}, (21.5, 72.5, 0.0))
    b.place("C_2200u", "C6", "2200uF_35V", 305, 110, {"1":"SNUB_N","2":"-18V_LC"}, (37.5, 72.5, 0.0))

    # High-current regulator banks: Bank A (LM350/LM337 + SK104), Bank B (LM350/LM337 + SK104), Aux (LM317/LM337 + FK224)
    r_i, c_i, d_i = 4, 7, 1
    banks = [
        ("A", "LM350", "LM350T_BANK_A", "+15V_A", "-15V_A", 180, ("U1", "U2", "HS1", "HS2"), "SK104", (66.0, 29.0), (66.0, 62.5)),
        ("B", "LM350", "LM350T_BANK_B", "+15V_B", "-15V_B", 310, ("U3", "U4", "HS3", "HS4"), "SK104", (103.0, 29.0), (103.0, 62.5)),
        ("AUX", "LM317", "LM317T_AUX_CTRL_SUM", "+15V_AUX", "-15V_AUX", 440, ("U5", "U6", "HS5", "HS6"), "FK224", (128.0, 26.0), (128.0, 58.0)),
    ]
    for bname, pos_sym, pos_val, pnet, nnet, sy_b, (up, un, hsp, hsn), hs_type, pos_p, pos_n in banks:
        adj_p, adj_n = f"ADJ_P_{bname}", f"ADJ_N_{bname}"
        px, py = pos_p
        nx, ny = pos_n
        if hs_type == "SK104":
            b.place(pos_sym, up, pos_val, 65, sy_b, {"3":"+18V_LC","1":adj_p,"2":pnet}, (px, py, 0.0))
            b.place("HS_SK104", hsp, f"SK104_SILPAD_{up}", 115, sy_b, {}, (px + 2.54, py - 10.2, 0.0), nc_pins=["1"])
            b.place("R_0805", f"R{r_i}", "121R_1%", 165, sy_b - 14, {"1":pnet,"2":adj_p}, (px - 6.0, py + 6.2, 0.0)); r_i += 1
            b.place("R_0805", f"R{r_i}", "1k33_1%", 165, sy_b + 6, {"1":adj_p,"2":"AGND"}, (px + 0.0, py + 6.2, 0.0)); r_i += 1
            b.place("C_0805", f"C{c_i + 1}", "100nF", 215, sy_b + 6, {"1":pnet,"2":"AGND"}, (px + 6.0, py + 6.2, 0.0))
            b.place("C_10u_ADJ", f"C{c_i}", "10uF_25V", 215, sy_b - 14, {"1":adj_p,"2":"AGND"}, (px + 13.0, py + 5.8, 0.0))
            b.place("C_10u_ADJ", f"C{c_i + 2}", "22uF_25V", 215, sy_b + 24, {"1":pnet,"2":"AGND"}, anchor=(px + 14.0, py + 6.0)); c_i += 3
            b.place("D_1N4004", f"D{d_i}", "1N4004", 265, sy_b - 14, {"1":"+18V_LC","2":pnet}, (px - 8.0, py + 11.0, 0.0)); d_i += 1
            b.place("D_1N4004", f"D{d_i}", "1N4004", 265, sy_b + 6, {"1":pnet,"2":adj_p}, (px + 5.0, py + 11.0, 0.0)); d_i += 1

            sy_n = sy_b + 65
            b.place("LM337", un, f"LM337T_BANK_{bname}", 65, sy_n, {"2":"-18V_LC","1":adj_n,"3":nnet}, (nx, ny, 0.0))
            b.place("HS_SK104", hsn, f"SK104_SILPAD_{un}", 115, sy_n, {}, (nx + 2.54, ny - 10.2, 0.0), nc_pins=["1"])
            b.place("R_0805", f"R{r_i}", "121R_1%", 165, sy_n - 14, {"1":adj_n,"2":nnet}, (nx - 6.0, ny + 6.2, 0.0)); r_i += 1
            b.place("R_0805", f"R{r_i}", "1k33_1%", 165, sy_n + 6, {"1":"AGND","2":adj_n}, (nx + 0.0, ny + 6.2, 0.0)); r_i += 1
            b.place("C_0805", f"C{c_i + 1}", "100nF", 215, sy_n + 6, {"1":"AGND","2":nnet}, (nx + 6.0, ny + 6.2, 0.0))
            b.place("C_10u_ADJ", f"C{c_i}", "10uF_25V", 215, sy_n - 14, {"1":"AGND","2":adj_n}, (nx + 13.0, ny + 5.8, 0.0))
            b.place("C_10u_ADJ", f"C{c_i + 2}", "22uF_25V", 215, sy_n + 24, {"1":"AGND","2":nnet}, anchor=(nx + 14.0, ny + 6.0)); c_i += 3
            b.place("D_1N4004", f"D{d_i}", "1N4004", 265, sy_n - 14, {"1":nnet,"2":"-18V_LC"}, (nx - 8.0, ny + 10.8, 0.0)); d_i += 1
            b.place("D_1N4004", f"D{d_i}", "1N4004", 265, sy_n + 6, {"1":adj_n,"2":nnet}, (nx + 5.0, ny + 10.8, 0.0)); d_i += 1
        else:
            b.place(pos_sym, up, pos_val, 65, sy_b, {"3":"+18V_LC","1":adj_p,"2":pnet}, (px, py, 270.0))
            b.place("HS_FK224", hsp, f"FK224_SILPAD_{up}", 115, sy_b, {}, (px + 5.5, py + 14.4, 90.0), nc_pins=["1"])
            b.place("R_0805", f"R{r_i}", "121R_1%", 165, sy_b - 14, {"1":pnet,"2":adj_p}, anchor=(119.0, 41.0)); r_i += 1
            b.place("R_0805", f"R{r_i}", "1k33_1%", 165, sy_b + 6, {"1":adj_p,"2":"AGND"}, anchor=(119.0, 41.0)); r_i += 1
            b.place("C_0805", f"C{c_i + 1}", "100nF", 215, sy_b + 6, {"1":pnet,"2":"AGND"}, anchor=(119.0, 41.0))
            b.place("C_10u_ADJ", f"C{c_i}", "10uF_25V", 215, sy_b - 14, {"1":adj_p,"2":"AGND"}, anchor=(119.0, 41.0))
            b.place("C_10u_ADJ", f"C{c_i + 2}", "22uF_25V", 215, sy_b + 24, {"1":pnet,"2":"AGND"}, anchor=(119.0, 41.0)); c_i += 3
            b.place("D_1N4004", f"D{d_i}", "1N4004", 265, sy_b - 14, {"1":"+18V_LC","2":pnet}, anchor=(122.0, 44.0)); d_i += 1
            b.place("D_1N4004", f"D{d_i}", "1N4004", 265, sy_b + 6, {"1":pnet,"2":adj_p}, anchor=(122.0, 44.0)); d_i += 1

            sy_n = sy_b + 65
            b.place("LM337", un, f"LM337T_BANK_{bname}", 65, sy_n, {"2":"-18V_LC","1":adj_n,"3":nnet}, (nx, ny, 270.0))
            b.place("HS_FK224", hsn, f"FK224_SILPAD_{un}", 115, sy_n, {}, (nx + 5.5, ny + 14.4, 90.0), nc_pins=["1"])
            b.place("R_0805", f"R{r_i}", "121R_1%", 165, sy_n - 14, {"1":adj_n,"2":nnet}, anchor=(119.0, 74.0)); r_i += 1
            b.place("R_0805", f"R{r_i}", "1k33_1%", 165, sy_n + 6, {"1":"AGND","2":adj_n}, anchor=(119.0, 74.0)); r_i += 1
            b.place("C_0805", f"C{c_i + 1}", "100nF", 215, sy_n + 6, {"1":"AGND","2":nnet}, anchor=(119.0, 74.0))
            b.place("C_10u_ADJ", f"C{c_i}", "10uF_25V", 215, sy_n - 14, {"1":"AGND","2":adj_n}, anchor=(119.0, 74.0))
            b.place("C_10u_ADJ", f"C{c_i + 2}", "22uF_25V", 215, sy_n + 24, {"1":"AGND","2":nnet}, anchor=(119.0, 74.0)); c_i += 3
            b.place("D_1N4004", f"D{d_i}", "1N4004", 265, sy_n - 14, {"1":nnet,"2":"-18V_LC"}, anchor=(122.0, 76.0)); d_i += 1
            b.place("D_1N4004", f"D{d_i}", "1N4004", 265, sy_n + 6, {"1":adj_n,"2":nnet}, anchor=(122.0, 76.0)); d_i += 1

    # Outputs on front edge cleanly partitioned: analog (J2,J3,J9,J6) inside AGND (X<=72), digital (J4,J5,J7,J8) inside DGND (X>=75.5)
    b.place("TERM_3P", "J2", "TO_BP_A_+-15V", 370, 175, {"1":"+15V_A","2":"AGND","3":"-15V_A"}, (11.5, 86.0, 0.0))
    b.place("TERM_3P", "J3", "TO_BP_B_+-15V", 370, 225, {"1":"+15V_B","2":"AGND","3":"-15V_B"}, (28.5, 86.0, 0.0))
    b.place("JST_VH_3P", "J9", "TO_VOICE_SUM_PWR", 445, 175, {"1":"+15V_AUX","2":"AGND","3":"-15V_AUX"}, (45.5, 86.0, 0.0))
    b.place("HDR_2x05", "J6", "TO_VOICE_CTRL_PWR", 370, 385, {
        "1":"+15V_AUX","2":"-15V_AUX","3":"AGND","4":"AGND","5":"+5V_DIG",
        "6":"DGND","7":"+5V_DIG","8":"DGND","9":"AGND","10":"DGND",
    }, (63.5, 87.5, 90.0))
    b.place("TERM_2P", "J4", "TO_BP_A_+5V", 370, 275, {"1":"+5V_DIG","2":"DGND"}, (84.0, 86.0, 0.0))
    b.place("TERM_2P", "J5", "TO_BP_B_+5V", 370, 320, {"1":"+5V_DIG","2":"DGND"}, (95.5, 86.0, 0.0))
    # Per-fan Ferrite Bead + 100uF // 100nF local decoupling filters isolating 5V fan brush/PWM spikes from +5V_DIG
    b.place("FB_0805", "FB1", "600R@100MHz", 445, 215, {"1":"+5V_DIG","2":"+5V_FAN1"}, anchor=(112.0, 82.0))
    b.place("C_100u_FAN", "C25", "100uF_25V", 485, 215, {"1":"+5V_FAN1","2":"DGND"}, anchor=(112.0, 82.0))
    b.place("C_0805", "C26", "100nF", 525, 215, {"1":"+5V_FAN1","2":"DGND"}, anchor=(112.0, 82.0))
    b.place("JST_XH_2P", "J7", "FAN_1_5V", 445, 248, {"1":"+5V_FAN1","2":"DGND"}, (107.0, 85.5, 0.0))
    b.place("FB_0805", "FB2", "600R@100MHz", 445, 280, {"1":"+5V_DIG","2":"+5V_FAN2"}, anchor=(112.0, 82.0))
    b.place("C_100u_FAN", "C27", "100uF_25V", 485, 280, {"1":"+5V_FAN2","2":"DGND"}, anchor=(112.0, 82.0))
    b.place("C_0805", "C28", "100nF", 525, 280, {"1":"+5V_FAN2","2":"DGND"}, anchor=(112.0, 82.0))
    b.place("JST_XH_2P", "J8", "FAN_2_5V", 445, 313, {"1":"+5V_FAN2","2":"DGND"}, (116.5, 85.5, 0.0))

    # Bench Test Points along uncluttered top pocket (Y=6.5)
    for idx_t, (tn, tx, ty) in enumerate([("+18V_RAW",44.0,6.5),("-18V_RAW",50.0,6.5),("+15V_A",56.0,6.5),("-15V_A",62.0,6.5),("+15V_B",68.0,6.5),("-15V_B",74.0,6.5),("+5V_DIG",80.0,6.5),("AGND",86.0,6.5)]):
        b.place("TP_1P", f"TP{idx_t+1}", f"TP_{tn}", 30 + idx_t * 42, 435, {"1":tn}, (tx, ty, 0.0))

    b.custom_zones = [
        ("AGND", pcbnew.B_Cu,  0.8,  0.8, 141.2, 74.0, 0),
        ("AGND", pcbnew.B_Cu,  0.8, 72.0,  72.0, 94.2, 1),
        ("DGND", pcbnew.B_Cu, 74.0, 75.5, 141.2, 94.2, 0),
    ]
    b.build("A1")


# ==============================================================================
# 2. JP8_Rack_Voice_Ctrl (150 x 95 mm, 4-Layer, Galvanic RJ45 + Mezzanine A2)
# ==============================================================================
J19_CV_SPI_PINOUT = {
    "1": "NOISE_IN", "2": "AGND", "3": "LFO_IN", "4": "AGND",
    "5": "CV_VCO_LFO", "6": "CV_VCO_ENV", "7": "CV_PWM_LVL", "8": "CV_XMOD",
    "9": "CV_VCO_MIX", "10": "CV_HPF_FREQ", "11": "CV_VCF_FREQ", "12": "CV_VCF_RES",
    "13": "CV_VCF_ENV", "14": "CV_VCF_LFO", "15": "CV_VCF_KF", "16": "CV_VCA_LVL",
    "17": "CV_ENV1_A", "18": "CV_ENV1_D", "19": "CV_ENV1_S", "20": "CV_ENV1_R",
    "21": "CV_ENV2_A", "22": "CV_ENV2_D", "23": "CV_ENV2_S", "24": "CV_ENV2_R",
    "25": "VCO_TUNE_REF", "26": "AUTOTUNE_BUS",
    "27": "AGND", "28": "DGND",
    "29": "SPI_SCK", "30": "DGND", "31": "SPI_MOSI", "32": "DGND",
    "33": "DAC_CS_BUS", "34": "SR_CS_BUS", "35": "RESET_N", "36": "DGND",
    "37": "ADDR_0", "38": "ADDR_1", "39": "ADDR_2", "40": "ADDR_3",
}


def build_voice_ctrl():
    b = RackBoardProject(
        "JP8_Rack_Voice_Ctrl",
        "Roland Jupiter-8 Expander — 2U Voice Controller Upper CV/LFO & Mezzanine Rev 3.1 (150 x 95 mm)",
        "STM32H743 + 3x DAC8568A + 6x TL074 + LFO/Noise + Mezzanine Lower + Flush RJ45 Link",
        150.0, 95.0, layers=4
    )
    b.add_std_helpers()
    b.pwr_nets = {"+15V_A", "-15V_A", "+5V_DIG", "+3V3_DIG", "AGND", "DGND"}
    b.holes = [(4.5, 4.5), (145.5, 24.0), (4.5, 90.5), (145.5, 90.5), (89.5, 4.5), (4.5, 74.5), (89.5, 74.5)]

    # Complete 100-pin STM32H743VIT6 symbol (all GPIOs verified from MCU_ST_STM32H7.kicad_sym)
    stm_l = [
        ("11","VDD_1","power_in"),("27","VDD_2","power_in"),("50","VDD_3","power_in"),
        ("75","VDD_4","power_in"),("100","VDD_5","power_in"),("6","VBAT","power_in"),
        ("21","VDDA","power_in"),("20","VREF+","input"),("10","VSS_1","power_in"),("19","VSSA","power_in"),
        ("26","VSS_2","passive"),("49","VSS_3","passive"),("74","VSS_4","passive"),("99","VSS_5","passive"),
        ("48","VCAP1","power_out"),("73","VCAP2","power_out"),("12","PH0","bidirectional"),("13","PH1","bidirectional"),
        ("14","NRST","input"),("94","BOOT0","input"),("72","PA13_SWDIO","bidirectional"),("76","PA14_SWCLK","bidirectional"),
        ("68","PA9_UART1_TX","bidirectional"),("69","PA10_UART1_RX","bidirectional"),("59","PD12_RS485_DE","bidirectional"),
        ("67","PA8_AUTOTUNE","bidirectional"),("77","PA15_LFO_SYNC_IN","bidirectional"),
        ("78","PC10_MOD_ID0","bidirectional"),("79","PC11_MOD_ID1","bidirectional"),("80","PC12_MOD_ID2","bidirectional"),("81","PD0_MOD_ID3","bidirectional"),
        ("82","PD1_MASTER_SENSE","bidirectional"),("83","PD2_SLAVE_SENSE","bidirectional"),
    ]
    stm_r = [
        ("29","PA5_SPI1_SCK","bidirectional"),("31","PA7_SPI1_MOSI","bidirectional"),
        ("28","PA4_DAC_CS_BUS","bidirectional"),("34","PB0_SR_CS_BUS","bidirectional"),("35","PB1_GATE_CS_N","bidirectional"),
        ("37","PE7_ADDR0","bidirectional"),("38","PE8_ADDR1","bidirectional"),("39","PE9_ADDR2","bidirectional"),("40","PE10_ADDR3","bidirectional"),
        ("41","PE11_RESET_N","bidirectional"),("42","PE12_DAC1_CS","bidirectional"),("43","PE13_DAC2_CS","bidirectional"),("44","PE14_DAC3_CS","bidirectional"),
        ("45","PE15_DAC4_CS","bidirectional"),("46","PB10_DAC5_CS","bidirectional"),("47","PB11_DAC6_CS","bidirectional"),
        ("55","PD8_ROUTE_A0","bidirectional"),("56","PD9_ROUTE_A1","bidirectional"),("57","PD10_MUTE_N","bidirectional"),
    ]
    used_p = {int(p[0]) for p in stm_l + stm_r}
    spare = [p for p in range(1, 101) if p not in used_p]
    for i, gp in enumerate(spare):
        (stm_l if i % 2 == 0 else stm_r).append((str(gp), f"NC_GPIO_{gp}", "no_connect"))
    b.add_box("STM32H743", "U", "Package_QFP:LQFP-100_14x14mm_P0.5mm", "STM32H743VIT6 Voice Rack Slave MCU", stm_l, stm_r, 28.0)

    b.add_box("DAC8568", "U", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm", "TI DAC8568IAPW 8-ch 16-bit SPI DAC (+3.3V Gain=1 A/B)",
              [("16","SCLK","input"),("15","DIN","input"),("2","SYNC_N","input"),("1","LDAC_N","input"),("9","CLR_N","input"),("3","AVDD","power_in"),("14","GND","power_in"),("8","VREF","passive")],
              [("4","VOUTA","output"),("13","VOUTB","output"),("5","VOUTC","output"),("12","VOUTD","output"),("6","VOUTE","output"),("11","VOUTF","output"),("7","VOUTG","output"),("10","VOUTH","output")], 20.32)
    b.add_box("TL074_Q", "U", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "TL074 Quad Op-Amp SOIC-14",
              [("3","IN1+","input"),("2","IN1-","input"),("5","IN2+","input"),("6","IN2-","input"),("10","IN3+","input"),("9","IN3-","input"),("12","IN4+","input"),("13","IN4-","input")],
              [("4","VCC","power_in"),("1","OUT1","output"),("7","OUT2","output"),("8","OUT3","output"),("14","OUT4","output"),("11","VEE","power_in")], 17.78)
    b.add_box("DG409", "U", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "DG409 Dual 4:1 Mux",
              [("1","A0","input"),("16","A1","input"),("2","EN","input"),("4","S1A","passive"),("5","S2A","passive"),("6","S3A","passive"),("7","S4A","passive"),("13","S1B","passive"),("12","S2B","passive"),("11","S3B","passive"),("10","S4B","passive")],
              [("14","V+","power_in"),("8","DA","passive"),("9","DB","passive"),("15","GND","power_in"),("3","V-","power_in")], 17.78)
    b.add_box("HC595", "U", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "74HC595 Gate Shift Reg",
              [("14","SER","input"),("11","SRCLK","input"),("12","RCLK","input"),("10","SRCLR_N","input"),("13","OE_N","input"),("9","QH_S","output")],
              [("16","VCC","power_in"),("15","QA","output"),("1","QB","output"),("2","QC","output"),("3","QD","output"),("4","QE","output"),("5","QF","output"),("6","QG","output"),("7","QH","output"),("8","GND","power_in")], 17.78)
    b.add_box("ADM2587E", "U", "Package_SO:SOIC-20W_7.5x12.8mm_P1.27mm", "ADM2587E Isolated RS-485 Transceiver",
              [("2","VCC_A","power_in"),("8","VCC_B","power_in"),("4","RxD","output"),("5","~RE","input"),("6","DE","input"),("7","TxD","input"),("1","GND1_A","power_in"),("3","GND1_B","power_in"),("9","GND1_C","power_in"),("10","GND1_D","power_in")],
              [("12","Visoout","power_out"),("19","Visoin","power_in"),("18","A","input"),("17","B","input"),("13","Y","output"),("15","Z","output"),("11","GND2_A","power_in"),("14","GND2_B","power_in"),("16","GND2_C","power_in"),("20","GND2_D","power_in")], 20.32)
    b.add_box("ISO7721", "U", "Package_SO:SOIC-8_7.5x5.85mm_P1.27mm", "TI ISO7721DWV Wide-Body Dual Digital Isolator",
              [("1","VCC1","power_in"),("2","OUTA","output"),("3","INB","input"),("4","GND1","power_in")],
              [("8","VCC2","power_in"),("7","INA","input"),("6","OUTB","output"),("5","GND2","power_in")], 15.24)
    b.add_box("RJ45_SH", "J", "Connector_RJ:RJ45_Amphenol_RJHSE5380", "Shielded RJ45 Isolated Link",
              [(str(i), f"P{i}", "passive") for i in range(1, 5)], [(str(i), f"P{i}", "passive") for i in range(5, 9)] + [("SH","SHLD","passive")], 15.24)
    b.add_box("REG_3V3", "U", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "AMS1117-3.3 LDO", [("3","VIN","power_in")], [("2","VOUT","power_out"),("1","GND","power_in")], 12.7)
    b.add_box("XTAL_25M", "Y", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "25MHz HSE", [("1","XIN","passive"),("2","GND1","passive")], [("3","XOUT","passive"),("4","GND2","passive")], 12.7)
    b.add_box("SWD_2x5", "J", "Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical", "SWD Header",
              [("1","VTREF","passive"),("3","GND1","passive"),("5","GND2","passive"),("7","KEY","no_connect"),("9","GND3","passive")],
              [("2","SWDIO","passive"),("4","SWCLK","passive"),("6","SWO","no_connect"),("8","NC","no_connect"),("10","NRST","passive")], 15.24)
    b.add_box("DIP_4", "SW", "Button_Switch_SMD:SW_DIP_SPSTx04_Slide_Copal_CHS-04B_W7.62mm_P1.27mm", "Module ID DIP-4",
              [("1","A1","passive"),("2","A2","passive"),("3","A3","passive"),("4","A4","passive")],
              [("8","B1","passive"),("7","B2","passive"),("6","B3","passive"),("5","B4","passive")], 12.7)
    b.add_box("HDR_2x20", "J", "Connector_IDC:IDC-Header_2x20_P2.54mm_Vertical", "40-pin CV/SPI to Backplane",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(20)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(20)], 15.24)
    b.add_box("HDR_2x15", "J", "Connector_PinHeader_2.54mm:PinHeader_2x15_P2.54mm_Vertical", "30-pin Mezzanine Header to Voice_CV_Lower",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(15)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(15)], 15.24)
    b.add_box("HDR_2x08", "J", "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical", "16-pin Gates to Backplane",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(8)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(8)], 15.24)
    b.add_box("HDR_2x05", "J", "Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical", "10-pin Shrouded IDC",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(5)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(5)], 12.7)
    b.add_box("JMP_2P", "JP", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "RS485 120R Term Jumper", [("1","1","passive"),("2","2","passive")], [], 10.16)
    b.add_box("Q_NPN", "Q", "Package_TO_SOT_SMD:SOT-23", "BC847B Avalanche Noise", [("1","B","passive"),("2","E","passive")], [("3","C","no_connect")], 10.16)
    b.add_box("BAT54S", "D", "Package_TO_SOT_SMD:SOT-23", "BAT54S Dual Series Schottky 3.3V Clamp", [("1","A","passive"),("2","K","passive")], [("3","COM","passive")], 10.16)
    b.add_2pin("C_FILM", "C", "Capacitor_THT:C_Rect_L7.2mm_W3.5mm_P5.00mm_FKS2_FKP2_MKS2_MKP2", "470nF LFO Film")

    # Verify Copal CHS-04B footprint exists; if not, check DIP-4 THT fallback
    dip4_fp = r"C:\Program Files\KiCad\9.0\share\kicad\footprints\Button_Switch_SMD.pretty\SW_DIP_SPSTx04_Slide_Copal_CHS-04B_W7.62mm_P1.27mm.kicad_mod"
    if not os.path.exists(dip4_fp):
        b.add_box("DIP_4", "SW", "Button_Switch_THT:SW_DIP_SPSTx04_Slide_9.78x12.34mm_W7.62mm_P2.54mm", "Module ID DIP-4",
                  [("1","A1","passive"),("2","A2","passive"),("3","A3","passive"),("4","A4","passive")],
                  [("8","B1","passive"),("7","B2","passive"),("6","B3","passive"),("5","B4","passive")], 12.7)

    for idx_p, pn in enumerate(["+15V_A", "-15V_A", "+5V_DIG", "+3V3_ANA", "AGND", "DGND", "ISO_GND_LINK"]):
        b.place_pwr_flag(pn, 30 + (idx_p % 4) * 38, 20 + (idx_p // 4) * 16)

    # 16-bit DAC Bipolar Sallen-Key LFO (232Hz Butterworth) + Noise + VCO_TUNE_REF
    # U1A buffers VREF_3 (+2.500V); U1B forms Vout = 4*DAC_CH20 - 2*VREF_3 (-5V..+5V);
    # U1C is 2nd-order Sallen-Key LPF (fc=232Hz, Q=0.729); U1D buffers LFO_IN
    b.place("TL074_Q", "U1", "TL074_LFO_UPPER", 55, 85, {
        "3":"VREF_3","2":"LFO_U_REF","1":"LFO_U_REF",
        "5":"DAC_CH20","6":"LFO_U_BIP_N","7":"LFO_U_BIP",
        "10":"LFO_U_SK2","9":"LFO_U_FILT","8":"LFO_U_FILT",
        "12":"LFO_U_FILT","13":"LFO_IN","14":"LFO_IN",
        "4":"+15V_A","11":"-15V_A",
    }, (18.0, 14.0, 0.0))
    r_i, c_i = 2, 1
    for n1, n2, val in [
        ("LFO_U_BIP","LFO_U_BIP_N","20k_1%"),
        ("LFO_U_REF","LFO_U_BIP_N","10k_1%"),
        ("AGND","LFO_U_BIP_N","20k_1%"),
        ("LFO_U_BIP","LFO_U_SK1","10k_1%"),
        ("LFO_U_SK1","LFO_U_SK2","10k_1%"),
    ]:
        b.place("R_0603", f"R{r_i}", val, 115, 58 + r_i * 12, {"1":n1,"2":n2}, anchor=(18.0, 14.0)); r_i += 1
    b.place("C_0603", f"C{c_i}", "100nF", 165, 72, {"1":"LFO_U_SK1","2":"LFO_U_FILT"}, anchor=(18.0, 14.0)); c_i += 1
    b.place("C_0603", f"C{c_i}", "47nF", 165, 88, {"1":"LFO_U_SK2","2":"AGND"}, anchor=(18.0, 14.0)); c_i += 1

    b.place("Q_NPN", "Q1", "BC847B_NOISE", 55, 180, {"1":"AGND","2":"NOISE_RAW"}, (8.0, 38.0, 0.0), nc_pins=["3"])
    b.place("R_0603", f"R{r_i}", "100k", 115, 170, {"1":"+15V_A","2":"NOISE_RAW"}, anchor=(18.0, 42.0)); r_i += 1
    b.place("C_0603", f"C{c_i}", "100nF", 115, 184, {"1":"NOISE_RAW","2":"NOISE_AC"}, anchor=(18.0, 42.0)); c_i += 1
    for n1, n2, val in [("NOISE_AC","NOISE_SUM1","10k"),("NOISE_SUM1","NOISE_S1","100k"),("NOISE_S1","NOISE_SUM2","10k"),("NOISE_SUM2","NOISE_IN","100k"),("+15V_A","TUNE_REF_DIV","51k"),("TUNE_REF_DIV","AGND","10k")]:
        b.place("R_0603", f"R{r_i}", val, 115, 198 + (r_i % 6) * 14, {"1":n1,"2":n2}, anchor=(18.0, 42.0)); r_i += 1
    # Section 4 (12/13/14) cleanly tied as unity follower to AGND
    b.place("TL074_Q", "U3", "TL074_NOISE_TUNE", 225, 195, {
        "3":"AGND","2":"NOISE_SUM1","1":"NOISE_S1","5":"AGND","6":"NOISE_SUM2","7":"NOISE_IN",
        "10":"TUNE_REF_DIV","9":"VCO_TUNE_REF","8":"VCO_TUNE_REF","12":"AGND","13":"U3_SPARE_OUT","14":"U3_SPARE_OUT",
        "4":"+15V_A","11":"-15V_A",
    }, (18.0, 42.0, 0.0))

    # 3x DAC8568A + 6x TL074 x2 CV buffers (X=34..62)
    dac_defs = [
        ("U7","DAC1_CS_N",38.0,["DAC_CH0","DAC_CH1","DAC_CH2","DAC_CH3","DAC_CH4","DAC_CH5","DAC_CH6","DAC_CH7"],("U4","U5"),["CV_VCO_LFO","CV_VCO_ENV","CV_PWM_LVL","CV_XMOD","CV_VCO_MIX","CV_HPF_FREQ","CV_VCF_FREQ","CV_VCF_RES"]),
        ("U8","DAC2_CS_N",48.0,["DAC_CH8","DAC_CH9","DAC_CH10","DAC_CH11","DAC_CH12","DAC_CH13","DAC_CH14","DAC_CH15"],("U6","U13"),["CV_VCF_ENV","CV_VCF_LFO","CV_VCF_KF","CV_VCA_LVL","CV_ENV1_A","CV_ENV1_D","CV_ENV1_S","CV_ENV1_R"]),
        ("U12","DAC3_CS_N",58.0,["DAC_CH16","DAC_CH17","DAC_CH18","DAC_CH19","DAC_CH20","DAC_CH21","DAC_CH22","DAC_CH23"],("U14","U15"),["CV_ENV2_A","CV_ENV2_D","CV_ENV2_S","CV_ENV2_R","LFO_U_MON_5V","SPARE_CV_U0","SPARE_CV_U1","SPARE_CV_U2"]),
    ]
    for d_idx, (d_ref, cs_net, pcb_x, dac_nets, (oa_a, oa_b), cv_nets) in enumerate(dac_defs):
        sy_b = 290 + d_idx * 95
        b.place("DAC8568", d_ref, f"DAC8568A_{d_idx+1}", 55, sy_b, {
            "16":"SPI_SCK","15":"SPI_MOSI","2":cs_net,"1":"DGND","9":"+3V3_DIG","3":"+3V3_DIG","14":"AGND","8":f"VREF_{d_idx+1}",
            "4":dac_nets[0],"13":dac_nets[1],"5":dac_nets[2],"12":dac_nets[3],"6":dac_nets[4],"11":dac_nets[5],"7":dac_nets[6],"10":dac_nets[7],
        }, (pcb_x, 15.0, 0.0))
        b.place("C_0603", f"C{c_i}", "100nF", 110, sy_b - 20, {"1":f"VREF_{d_idx+1}","2":"AGND"}, anchor=(pcb_x, 15.0)); c_i += 1
        b.place("C_0603", f"C{c_i}", "100nF", 110, sy_b - 6, {"1":"+3V3_DIG","2":"DGND"}, anchor=(pcb_x, 15.0)); c_i += 1
        for hi, oa_ref in enumerate((oa_a, oa_b)):
            sx_oa = 175 + hi * 115
            off = hi * 4
            oa_pins = {"4":"+15V_A","11":"-15V_A"}
            pmap = [("3","2","1"),("5","6","7"),("10","9","8"),("12","13","14")]
            oa_y = 28.0 + hi * 14.0
            for k, (pp, pm, po) in enumerate(pmap):
                fb = f"{cv_nets[off+k]}_FB"
                oa_pins[pp] = dac_nets[off + k]; oa_pins[pm] = fb; oa_pins[po] = cv_nets[off + k]
                b.place("R_0603", f"R{r_i}", "10k_1%", sx_oa + 55, sy_b - 24 + k * 16, {"1":cv_nets[off+k],"2":fb}, anchor=(pcb_x, oa_y)); r_i += 1
                b.place("R_0603", f"R{r_i}", "10k_1%", sx_oa + 55, sy_b - 16 + k * 16, {"1":fb,"2":"AGND"}, anchor=(pcb_x, oa_y)); r_i += 1
            b.place("TL074_Q", oa_ref, "TL074_CV_X2", sx_oa, sy_b, oa_pins, (pcb_x, oa_y, 0.0))

    # STM32H743 + Support + 74HC595 + DIP-4 ID
    stm_nets = {
        "11":"+3V3_DIG","27":"+3V3_DIG","50":"+3V3_DIG","75":"+3V3_DIG","100":"+3V3_DIG","6":"+3V3_DIG",
        "21":"+3V3_ANA","20":"+3V3_ANA","10":"DGND","19":"DGND","26":"DGND","49":"DGND","74":"DGND","99":"DGND",
        "48":"STM_VCAP1","73":"STM_VCAP2","12":"HSE_IN","13":"HSE_OUT","14":"STM_NRST","94":"STM_BOOT0",
        "72":"SWDIO","76":"SWCLK","68":"RS485_TX","69":"RS485_RX","59":"RS485_DE","67":"AUTOTUNE_BUS","77":"LFO_SYNC_IN",
        "78":"MOD_ID0","79":"MOD_ID1","80":"MOD_ID2","81":"MOD_ID3",
        "82":"+3V3_MASTER_SENSE","83":"+3V3_SLAVE_SENSE",
        "29":"SPI_SCK","31":"SPI_MOSI","28":"DAC_CS_BUS","34":"SR_CS_BUS","35":"GATE_SR_CS_N",
        "37":"ADDR_0","38":"ADDR_1","39":"ADDR_2","40":"ADDR_3","41":"RESET_N",
        "42":"DAC1_CS_N","43":"DAC2_CS_N","44":"DAC3_CS_N",
        "45":"DAC4_CS_N","46":"DAC5_CS_N","47":"DAC6_CS_N",
        "55":"BANK_ROUTE_A0","56":"BANK_ROUTE_A1","57":"AUDIO_MUTE_N",
    }
    b.place("STM32H743", "U9", "STM32H743VIT6", 455, 200, stm_nets, (78.0, 52.0, 0.0), nc_pins=[str(p) for p in spare])
    b.place("BAT54S", "D_TUNE", "BAT54S_AUTOTUNE_CLAMP", 370, 200, {"1":"DGND","2":"+3V3_DIG","3":"AUTOTUNE_BUS"}, anchor=(72.0, 56.0))
    b.place("C_0805", f"C{c_i}", "2.2uF", 550, 80, {"1":"STM_VCAP1","2":"DGND"}, (83.0, 62.6, 0.0)); c_i += 1
    b.place("C_0805", f"C{c_i}", "2.2uF", 550, 94, {"1":"STM_VCAP2","2":"DGND"}, (88.6, 47.0, 90.0)); c_i += 1
    b.place("XTAL_25M", "Y1", "25MHz_HSE", 550, 120, {"1":"HSE_IN","3":"HSE_OUT","2":"DGND","4":"DGND"}, (66.0, 66.0, 0.0))
    b.place("C_0603", f"C{c_i}", "18pF", 605, 110, {"1":"HSE_IN","2":"DGND"}, anchor=(66.0, 66.0)); c_i += 1
    b.place("C_0603", f"C{c_i}", "18pF", 605, 124, {"1":"HSE_OUT","2":"DGND"}, anchor=(66.0, 66.0)); c_i += 1
    b.place("R_0603", f"R{r_i}", "10k", 550, 150, {"1":"+3V3_DIG","2":"STM_NRST"}, anchor=(78.0, 52.0)); r_i += 1
    b.place("C_0603", f"C{c_i}", "100nF", 550, 164, {"1":"STM_NRST","2":"DGND"}, anchor=(78.0, 52.0)); c_i += 1
    b.place("R_0603", f"R{r_i}", "10k", 550, 178, {"1":"STM_BOOT0","2":"DGND"}, anchor=(78.0, 52.0)); r_i += 1
    b.place("FB_0805", "FB1", "600R", 550, 198, {"1":"+3V3_DIG","2":"+3V3_ANA"}, (66.0, 74.0, 0.0))
    b.place("C_0603", f"C{c_i}", "100nF", 605, 198, {"1":"+3V3_ANA","2":"DGND"}, anchor=(70.0, 56.0)); c_i += 1
    b.place("SWD_2x5", "J7", "SWD_DEBUG", 550, 235, {"1":"+3V3_DIG","2":"SWDIO","3":"DGND","4":"SWCLK","5":"DGND","9":"DGND","10":"STM_NRST"}, (115.5, 55.0, 0.0), nc_pins=["6","7","8"])
    b.place("REG_3V3", "U11", "AMS1117-3.3", 550, 285, {"3":"+5V_DIG","1":"DGND","2":"+3V3_DIG"}, (126.0, 62.0, 0.0))
    b.place("C_0805", f"C{c_i}", "10uF", 605, 275, {"1":"+5V_DIG","2":"DGND"}, anchor=(126.0, 62.0)); c_i += 1
    b.place("C_0805", f"C{c_i}", "22uF", 605, 290, {"1":"+3V3_DIG","2":"DGND"}, anchor=(126.0, 62.0)); c_i += 1

    # DIP-4 Module ID + pull-ups (outside Voice_CV_Lower shadow X=1..93, Y=1..77)
    b.place("DIP_4", "SW1", "MOD_ID_0..3", 660, 200, {
        "1":"DGND","2":"DGND","3":"DGND","4":"DGND",
        "8":"MOD_ID0","7":"MOD_ID1","6":"MOD_ID2","5":"MOD_ID3",
    }, (115.5, 70.0, 0.0))
    for k_id in range(4):
        b.place("R_0603", f"R{r_i}", "10k", 720, 175 + k_id * 16, {"1":"+3V3_DIG","2":f"MOD_ID{k_id}"}, anchor=(115.5, 70.0)); r_i += 1

    # 2x 74HC595 Voice Gates
    b.place("HC595", "U16", "HC595_GATES_0_7", 550, 380, {
        "14":"SPI_MOSI","11":"SPI_SCK","12":"GATE_SR_CS_N","10":"RESET_N","13":"DGND","9":"GATE_CHAIN","16":"+3V3_DIG","8":"DGND",
        "15":"VOICE_GATE_0","1":"VOICE_GATE_1","2":"VOICE_GATE_2","3":"VOICE_GATE_3","4":"VOICE_GATE_4","5":"VOICE_GATE_5","6":"VOICE_GATE_6","7":"VOICE_GATE_7",
    }, (73.5, 34.0, 0.0))
    b.place("HC595", "U17", "HC595_GATES_8_15", 635, 380, {
        "14":"GATE_CHAIN","11":"SPI_SCK","12":"GATE_SR_CS_N","10":"RESET_N","13":"DGND","16":"+3V3_DIG","8":"DGND",
        "15":"VOICE_GATE_8","1":"VOICE_GATE_9","2":"VOICE_GATE_10","3":"VOICE_GATE_11","4":"VOICE_GATE_12","5":"VOICE_GATE_13","6":"VOICE_GATE_14","7":"VOICE_GATE_15",
    }, (83.5, 34.0, 0.0), nc_pins=["9"])

    # Galvanic Isolation Bridge (ADM2587E + ISO7721DWV straddling keepout X=95.0..98.2)
    b.place("ADM2587E", "U_ISO1", "ADM2587E_RS485", 700, 300, {
        "2":"+3V3_DIG","8":"+3V3_DIG","4":"RS485_RX","5":"RS485_DE","6":"RS485_DE","7":"RS485_TX",
        "1":"DGND","3":"DGND","9":"DGND","10":"DGND",
        "12":"ISO_VDD_LINK","19":"ISO_VDD_LINK","18":"ISO_RS485_A","13":"ISO_RS485_A",
        "17":"ISO_RS485_B","15":"ISO_RS485_B","11":"ISO_GND_LINK","14":"ISO_GND_LINK","16":"ISO_GND_LINK","20":"ISO_GND_LINK",
    }, (96.6, 20.0, 0.0))
    b.place("ISO7721", "U_ISO2", "ISO7721DWV_SYNC", 700, 405, {
        "1":"+3V3_DIG","2":"LFO_SYNC_IN","3":"DGND","4":"DGND",
        "8":"ISO_VDD_LINK","7":"ISO_LFO_SYNC","5":"ISO_GND_LINK",
    }, (96.6, 36.0, 0.0), nc_pins=["6"])
    b.place("C_0805", f"C{c_i}", "10uF_ISO", 775, 290, {"1":"ISO_VDD_LINK","2":"ISO_GND_LINK"}, anchor=(110.0, 30.0)); c_i += 1
    b.place("C_0603", f"C{c_i}", "100nF_ISO", 775, 310, {"1":"ISO_VDD_LINK","2":"ISO_GND_LINK"}, anchor=(110.0, 30.0)); c_i += 1
    b.place("R_0603", f"R{r_i}", "10k_ISO_PD", 775, 395, {"1":"ISO_LFO_SYNC","2":"ISO_GND_LINK"}, anchor=(110.0, 36.0)); r_i += 1
    b.place("JMP_2P", "JP_TERM", "RS485_120R_TERM", 775, 350, {"1":"ISO_RS485_A","2":"ISO_RS485_B_T"}, (124.0, 32.0, 0.0))
    b.place("R_0805", f"R{r_i}", "120R_1%", 825, 350, {"1":"ISO_RS485_B_T","2":"ISO_RS485_B"}, anchor=(124.0, 32.0)); r_i += 1

    # Flush Rear-Panel RJ45s (front face at Y=0.35mm, F.SilkS clear of Edge.Cuts)
    rj45_nets = {"1":"ISO_RS485_A","2":"ISO_RS485_B","3":"ISO_LFO_SYNC","4":"ISO_GND_LINK","5":"ISO_GND_LINK","6":"ISO_GND_LINK","7":"ISO_GND_LINK","8":"ISO_GND_LINK","SH":"ISO_GND_LINK"}
    b.place("RJ45_SH", "J_LINK_IN", "VOICE_LINK_IN", 700, 495, rj45_nets, (117.0, 8.15, 180.0))
    b.place("RJ45_SH", "J_LINK_THRU", "VOICE_LINK_THRU", 775, 495, rj45_nets, (138.0, 8.15, 180.0))

    # Internal IDC headers to Backplane A/B, Voice_Reg, Voice_Sum, and Mezzanine J_MEZZ
    b.place("HDR_2x20", "J1", "TO_BP_A_UPPER_40P", 700, 75, J19_CV_SPI_PINOUT, (23.0, 85.5, 90.0))

    mezz_nets = {
        "1":"+15V_A","2":"AGND","3":"-15V_A","4":"AGND","5":"NOISE_IN","6":"VCO_TUNE_REF","7":"AUTOTUNE_BUS","8":"AGND",
        "9":"+3V3_DIG","10":"DGND","11":"SPI_SCK","12":"DGND","13":"SPI_MOSI","14":"DGND",
        "15":"DAC_CS_BUS","16":"SR_CS_BUS","17":"RESET_N","18":"ADDR_0","19":"ADDR_1","20":"ADDR_2","21":"ADDR_3",
        "22":"DAC4_CS_N","23":"DAC5_CS_N","24":"DAC6_CS_N","25":"DGND","26":"DGND",
        "27":"+15V_A","28":"-15V_A","29":"+3V3_DIG","30":"DGND",
    }
    b.place("HDR_2x15", "J_MEZZ", "MEZZ_TO_VOICE_CV_LOWER", 620, 465, mezz_nets, (24.0, 70.0, 90.0))

    ga_nets = {str(i+1): f"VOICE_GATE_{i}" for i in range(8)}
    ga_nets.update({"10":"DGND","13":"AGND","14":"AGND","15":"+3V3_MASTER_SENSE","16":"DGND"})
    gb_nets = {str(i+1): f"VOICE_GATE_{8+i}" for i in range(8)}
    gb_nets.update({"10":"DGND","13":"AGND","14":"AGND","15":"+3V3_SLAVE_SENSE","16":"DGND"})
    b.place("HDR_2x08", "J2A", "TO_BANK_A_GATES", 775, 45, ga_nets, (86.0, 85.5, 90.0), nc_pins=["9","11","12"])
    b.place("HDR_2x08", "J2B", "TO_BANK_B_GATES", 775, 115, gb_nets, (117.5, 85.5, 90.0), nc_pins=["9","11","12"])
    b.place("R_0603", f"R{r_i}", "10k_SENSE", 830, 60, {"1":"+3V3_MASTER_SENSE","2":"DGND"}, anchor=(86.0, 76.0)); r_i += 1
    b.place("C_0603", f"C{c_i}", "100nF", 830, 76, {"1":"+3V3_MASTER_SENSE","2":"DGND"}, anchor=(81.0, 42.5)); c_i += 1
    b.place("R_0603", f"R{r_i}", "10k_SENSE", 830, 115, {"1":"+3V3_SLAVE_SENSE","2":"DGND"}, anchor=(117.5, 76.0)); r_i += 1
    b.place("C_0603", f"C{c_i}", "100nF", 830, 131, {"1":"+3V3_SLAVE_SENSE","2":"DGND"}, anchor=(81.0, 42.5)); c_i += 1

    b.place("HDR_2x05", "J_PWR", "FROM_VOICE_REG_J6", 850, 210, {
        "1":"+15V_A","2":"-15V_A","3":"AGND","4":"AGND","5":"+5V_DIG",
        "6":"DGND","7":"+5V_DIG","8":"DGND","9":"AGND","10":"DGND",
    }, (103.5, 56.5, 0.0))
    b.silk_texts.append(("NYLON M3 ONLY", 138.0, 29.5, 0.72, True, pcbnew.F_SilkS))
    b.place("HDR_2x05", "J_SUM_CTRL", "TO_VOICE_SUM_CTRL", 850, 285, {
        "1":"BANK_ROUTE_A0","2":"BANK_ROUTE_A1","3":"AUDIO_MUTE_N","4":"DGND","5":"+3V3_DIG",
        "6":"DGND","7":"AGND","8":"AGND",
    }, (141.0, 56.0, 0.0), nc_pins=["9","10"])

    # Dedicated +/-15V_A bulk & op-amp local 100nF bypass + STM32H743 & isolator local +3V3_DIG bypass
    vc_col1_y = 285
    b.place("C_0805", f"C{c_i}", "10uF", 415, vc_col1_y, {"1":"+15V_A","2":"AGND"}, anchor=(100.0, 58.0)); c_i += 1; vc_col1_y += 16
    b.place("C_0805", f"C{c_i}", "10uF", 415, vc_col1_y, {"1":"AGND","2":"-15V_A"}, anchor=(100.0, 58.0)); c_i += 1; vc_col1_y += 16
    for oa_ax, oa_ay in [(18.0, 14.0), (18.0, 42.0), (38.0, 28.0), (38.0, 42.0), (48.0, 35.0), (58.0, 35.0)]:
        b.place("C_0603", f"C{c_i}", "100nF", 415, vc_col1_y, {"1":"+15V_A","2":"AGND"}, anchor=(oa_ax, oa_ay)); c_i += 1; vc_col1_y += 16
    vc_col2_y = 285
    for oa_ax, oa_ay in [(18.0, 14.0), (18.0, 42.0), (38.0, 28.0), (38.0, 42.0), (48.0, 35.0), (58.0, 35.0)]:
        b.place("C_0603", f"C{c_i}", "100nF", 475, vc_col2_y, {"1":"AGND","2":"-15V_A"}, anchor=(oa_ax, oa_ay)); c_i += 1; vc_col2_y += 16
    for dig_ax, dig_ay in [(70.0, 44.0), (86.0, 44.0), (70.0, 60.0), (86.0, 60.0), (91.0, 20.0), (91.0, 36.0)]:
        b.place("C_0603", f"C{c_i}", "100nF", 475, vc_col2_y, {"1":"+3V3_DIG","2":"DGND"}, anchor=(dig_ax, dig_ay)); c_i += 1; vc_col2_y += 16

    # Complete L-shaped 3.2mm Galvanic Keepout Barrier + Segregated Planes (>= 4.2mm X & Y gap)
    b.keepout_rects = [(95.0, 0.8, 98.2, 47.7, "ISO 3.2mm"), (95.0, 44.5, 149.2, 47.7, "")]
    b.custom_zones = [
        ("AGND",         pcbnew.In1_Cu,  0.8,  0.8,  63.0, 94.2),
        ("DGND",         pcbnew.In1_Cu, 64.0,  0.8,  94.5, 47.7),
        ("DGND",         pcbnew.In1_Cu, 64.0, 48.2, 149.2, 94.2),
        ("ISO_GND_LINK", pcbnew.In1_Cu, 98.7,  0.8, 149.2, 44.0),
        ("+15V_A",       pcbnew.In2_Cu,  0.8,  0.8,  63.0, 46.5),
        ("-15V_A",       pcbnew.In2_Cu,  0.8, 47.5,  63.0, 94.2),
        ("+3V3_DIG",     pcbnew.In2_Cu, 64.0,  0.8,  94.5, 47.7),
        ("+3V3_DIG",     pcbnew.In2_Cu, 64.0, 48.2, 149.2, 94.2),
        ("ISO_VDD_LINK", pcbnew.In2_Cu, 98.7,  0.8, 149.2, 44.0),
    ]
    b.build("A1")


# ==============================================================================
# 2b. JP8_Rack_Voice_CV_Lower (92 x 76 mm, 4-Layer, Stacked Mezzanine Bank B)
# ==============================================================================
def build_voice_cv_lower():
    b = RackBoardProject(
        "JP8_Rack_Voice_CV_Lower",
        "Roland Jupiter-8 Expander — 2U Voice Lower CV & LFO Daughterboard Rev 3.1 (92 x 76 mm)",
        "Stacked Mezzanine above Voice_Ctrl: 3x DAC8568A + 6x TL074 + LFO Lower (TL074/DG409/TL072) -> J1B 40p",
        92.0, 76.0, layers=4
    )
    b.add_std_helpers()
    b.pwr_nets = {"+15V_A", "-15V_A", "+3V3_DIG", "AGND", "DGND"}
    b.holes = [(3.5, 3.5), (88.5, 3.5), (3.5, 73.5), (88.5, 73.5)]

    b.add_box("DAC8568", "U", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm", "TI DAC8568IAPW 8-ch 16-bit SPI DAC (+3.3V Gain=1 A/B)",
              [("16","SCLK","input"),("15","DIN","input"),("2","SYNC_N","input"),("1","LDAC_N","input"),("9","CLR_N","input"),("3","AVDD","power_in"),("14","GND","power_in"),("8","VREF","passive")],
              [("4","VOUTA","output"),("13","VOUTB","output"),("5","VOUTC","output"),("12","VOUTD","output"),("6","VOUTE","output"),("11","VOUTF","output"),("7","VOUTG","output"),("10","VOUTH","output")], 20.32)
    b.add_box("TL074_Q", "U", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "TL074 Quad Op-Amp SOIC-14",
              [("3","IN1+","input"),("2","IN1-","input"),("5","IN2+","input"),("6","IN2-","input"),("10","IN3+","input"),("9","IN3-","input"),("12","IN4+","input"),("13","IN4-","input")],
              [("4","VCC","power_in"),("1","OUT1","output"),("7","OUT2","output"),("8","OUT3","output"),("14","OUT4","output"),("11","VEE","power_in")], 17.78)
    b.add_box("TL072_D", "U", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "TL072 Dual Op-Amp SOIC-8 (LFO Lower Buffer)",
              [("3","IN1+","input"),("2","IN1-","input"),("5","IN2+","input"),("6","IN2-","input")],
              [("8","VCC","power_in"),("1","OUT1","output"),("7","OUT2","output"),("4","VEE","power_in")], 15.24)
    b.add_box("DG409", "U", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "DG409 Dual 4:1 Mux",
              [("1","A0","input"),("16","A1","input"),("2","EN","input"),("4","S1A","passive"),("5","S2A","passive"),("6","S3A","passive"),("7","S4A","passive"),("13","S1B","passive"),("12","S2B","passive"),("11","S3B","passive"),("10","S4B","passive")],
              [("14","V+","power_in"),("8","DA","passive"),("9","DB","passive"),("15","GND","power_in"),("3","V-","power_in")], 17.78)
    b.add_box("HDR_2x20", "J", "Connector_IDC:IDC-Header_2x20_P2.54mm_Vertical", "40-pin Lower CV/SPI to Backplane Bank B",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(20)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(20)], 15.24)
    b.add_box("HDR_2x15_SKT", "J", "Connector_PinSocket_2.54mm:PinSocket_2x15_P2.54mm_Vertical", "30-pin B.Cu Mezzanine Socket from Voice_Ctrl",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(15)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(15)], 15.24)
    b.add_2pin("C_FILM", "C", "Capacitor_THT:C_Rect_L7.2mm_W3.5mm_P5.00mm_FKS2_FKP2_MKS2_MKP2", "470nF LFO Film")

    for idx_p, pn in enumerate(["+15V_A", "-15V_A", "+3V3_DIG", "AGND", "DGND"]):
        b.place_pwr_flag(pn, 35 + idx_p * 42, 20)

    # 16-bit DAC Bipolar Sallen-Key LFO Lower (232Hz Butterworth, left column X=14)
    b.place("TL074_Q", "U1", "TL074_LFO_LOWER", 55, 90, {
        "3":"VREF_6","2":"LFO_L_REF","1":"LFO_L_REF",
        "5":"DAC_CH20","6":"LFO_L_BIP_N","7":"LFO_L_BIP",
        "10":"LFO_L_SK2","9":"LFO_L_FILT","8":"LFO_L_FILT",
        "12":"LFO_L_FILT","13":"LFO_IN","14":"LFO_IN",
        "4":"+15V_A","11":"-15V_A",
    }, (14.0, 14.0, 0.0))
    r_i, c_i = 1, 1
    for n1, n2, val in [
        ("LFO_L_BIP","LFO_L_BIP_N","20k_1%"),
        ("LFO_L_REF","LFO_L_BIP_N","10k_1%"),
        ("AGND","LFO_L_BIP_N","20k_1%"),
        ("LFO_L_BIP","LFO_L_SK1","10k_1%"),
        ("LFO_L_SK1","LFO_L_SK2","10k_1%"),
    ]:
        b.place("R_0603", f"R{r_i}", val, 115, 58 + r_i * 12, {"1":n1,"2":n2}, anchor=(14.0, 14.0)); r_i += 1
    b.place("C_0603", f"C{c_i}", "100nF", 165, 72, {"1":"LFO_L_SK1","2":"LFO_L_FILT"}, anchor=(14.0, 14.0)); c_i += 1
    b.place("C_0603", f"C{c_i}", "47nF", 165, 88, {"1":"LFO_L_SK2","2":"AGND"}, anchor=(14.0, 14.0)); c_i += 1

    # 3x DAC8568A + 6x TL074 x2 CV buffers (columns X=34, 52, 70)
    dac_defs = [
        ("U7","DAC4_CS_N",34.0,["DAC_CH0","DAC_CH1","DAC_CH2","DAC_CH3","DAC_CH4","DAC_CH5","DAC_CH6","DAC_CH7"],("U4","U5"),["CV_VCO_LFO","CV_VCO_ENV","CV_PWM_LVL","CV_XMOD","CV_VCO_MIX","CV_HPF_FREQ","CV_VCF_FREQ","CV_VCF_RES"]),
        ("U8","DAC5_CS_N",52.0,["DAC_CH8","DAC_CH9","DAC_CH10","DAC_CH11","DAC_CH12","DAC_CH13","DAC_CH14","DAC_CH15"],("U6","U13"),["CV_VCF_ENV","CV_VCF_LFO","CV_VCF_KF","CV_VCA_LVL","CV_ENV1_A","CV_ENV1_D","CV_ENV1_S","CV_ENV1_R"]),
        ("U12","DAC6_CS_N",70.0,["DAC_CH16","DAC_CH17","DAC_CH18","DAC_CH19","DAC_CH20","DAC_CH21","DAC_CH22","DAC_CH23"],("U14","U15"),["CV_ENV2_A","CV_ENV2_D","CV_ENV2_S","CV_ENV2_R","LFO_L_MON_5V","SPARE_CV_L0","SPARE_CV_L1","SPARE_CV_L2"]),
    ]
    for d_idx, (d_ref, cs_net, pcb_x, dac_nets, (oa_a, oa_b), cv_nets) in enumerate(dac_defs):
        sy_b = 260 + d_idx * 95
        b.place("DAC8568", d_ref, f"DAC8568A_{d_idx+4}", 55, sy_b, {
            "16":"SPI_SCK","15":"SPI_MOSI","2":cs_net,"1":"DGND","9":"+3V3_DIG","3":"+3V3_DIG","14":"AGND","8":f"VREF_{d_idx+4}",
            "4":dac_nets[0],"13":dac_nets[1],"5":dac_nets[2],"12":dac_nets[3],"6":dac_nets[4],"11":dac_nets[5],"7":dac_nets[6],"10":dac_nets[7],
        }, (pcb_x, 13.0, 0.0))
        b.place("C_0603", f"C{c_i}", "100nF", 110, sy_b - 20, {"1":f"VREF_{d_idx+4}","2":"AGND"}, anchor=(pcb_x, 13.0)); c_i += 1
        b.place("C_0603", f"C{c_i}", "100nF", 110, sy_b - 6, {"1":"+3V3_DIG","2":"DGND"}, anchor=(pcb_x, 13.0)); c_i += 1
        for hi, oa_ref in enumerate((oa_a, oa_b)):
            sx_oa = 175 + hi * 115
            off = hi * 4
            oa_pins = {"4":"+15V_A","11":"-15V_A"}
            pmap = [("3","2","1"),("5","6","7"),("10","9","8"),("12","13","14")]
            oa_y = 26.0 + hi * 14.0
            for k, (pp, pm, po) in enumerate(pmap):
                fb = f"{cv_nets[off+k]}_FB"
                oa_pins[pp] = dac_nets[off + k]; oa_pins[pm] = fb; oa_pins[po] = cv_nets[off + k]
                b.place("R_0603", f"R{r_i}", "10k_1%", sx_oa + 55, sy_b - 24 + k * 16, {"1":cv_nets[off+k],"2":fb}, anchor=(pcb_x, oa_y)); r_i += 1
                b.place("R_0603", f"R{r_i}", "10k_1%", sx_oa + 55, sy_b - 16 + k * 16, {"1":fb,"2":"AGND"}, anchor=(pcb_x, oa_y)); r_i += 1
            b.place("TL074_Q", oa_ref, "TL074_CV_X2", sx_oa, sy_b, oa_pins, (pcb_x, oa_y, 0.0))

    # Bulk decoupling (negative rail C2 Pin 1 '+' on AGND, Pin 2 '-' on -15V_A)
    b.place("C_BULK", f"C{c_i}", "47uF_25V", 415, 70, {"1":"+15V_A","2":"AGND"}, (9.5, 55.0, 0.0)); c_i += 1
    b.place("C_BULK", f"C{c_i}", "47uF_25V", 415, 95, {"1":"AGND","2":"-15V_A"}, (9.5, 64.0, 0.0)); c_i += 1
    b.place("C_0805", f"C{c_i}", "10uF", 415, 120, {"1":"+3V3_DIG","2":"DGND"}, anchor=(82.0, 62.0)); c_i += 1
    b.place("TP_1P", "TP1", "TP_AGND_L", 415, 145, {"1": "AGND"}, (8.0, 36.0, 0.0))
    b.place("TP_1P", "TP2", "TP_AGND_R", 415, 165, {"1": "AGND"}, (83.5, 16.0, 0.0))
    for idx_c, (oa_ax, oa_ay) in enumerate([(14.0, 14.0), (34.0, 33.0), (52.0, 33.0), (70.0, 33.0)]):
        b.place("C_0603", f"C{c_i}", "100nF", 560, 80 + idx_c * 32, {"1":"+15V_A","2":"AGND"}, anchor=(oa_ax, oa_ay)); c_i += 1
        b.place("C_0603", f"C{c_i}", "100nF", 560, 96 + idx_c * 32, {"1":"AGND","2":"-15V_A"}, anchor=(oa_ax, oa_ay)); c_i += 1

    # B.Cu Flipped Mezzanine Socket (rot=270 matches F.Cu PinHeader rot=90 1:1) & F.Cu J1B 40p output
    mezz_nets = {
        "1":"+15V_A","2":"AGND","3":"-15V_A","4":"AGND","5":"NOISE_IN","6":"VCO_TUNE_REF","7":"AUTOTUNE_BUS","8":"AGND",
        "9":"+3V3_DIG","10":"DGND","11":"SPI_SCK","12":"DGND","13":"SPI_MOSI","14":"DGND",
        "15":"DAC_CS_BUS","16":"SR_CS_BUS","17":"RESET_N","18":"ADDR_0","19":"ADDR_1","20":"ADDR_2","21":"ADDR_3",
        "22":"DAC4_CS_N","23":"DAC5_CS_N","24":"DAC6_CS_N","25":"DGND","26":"DGND",
        "27":"+15V_A","28":"-15V_A","29":"+3V3_DIG","30":"DGND",
    }
    b.place("HDR_2x15_SKT", "J_MEZZ", "MEZZ_FROM_VOICE_CTRL", 470, 120, mezz_nets, (23.0, 69.0, 270.0), flip=True)
    b.place("HDR_2x20", "J1B", "TO_BP_B_LOWER_40P", 470, 260, J19_CV_SPI_PINOUT, (26.0, 56.0, 90.0))

    b.custom_zones = [
        ("AGND",     pcbnew.In1_Cu, 0.8,  0.8, 91.2, 47.0),
        ("DGND",     pcbnew.In1_Cu, 0.8, 48.0, 91.2, 75.2),
        ("+15V_A",   pcbnew.In2_Cu, 0.8,  0.8, 45.5, 47.0),
        ("-15V_A",   pcbnew.In2_Cu, 46.5, 0.8, 91.2, 47.0),
        ("+3V3_DIG", pcbnew.In2_Cu, 0.8, 48.0, 91.2, 75.2),
    ]
    b.build("A1")


# ==============================================================================
# 3. JP8_Rack_Voice_Sum (100 x 95 mm, 4-Layer, Zero Digital Routing)
# ==============================================================================
def build_voice_sum():
    b = RackBoardProject(
        "JP8_Rack_Voice_Sum",
        "Roland Jupiter-8 Expander — 2U Voice Balanced Audio Summing & Link Rev 3.0 (100 x 95 mm)",
        "16x 20k Calibrated Sum + DG409 Dynamic Bank A/B Routing + Balanced Audio Link In/Out TRS",
        100.0, 95.0, layers=4
    )
    b.add_std_helpers()
    b.pwr_nets = {"+15V_A", "-15V_A", "AGND"}

    write_nrj6hf_fp(b.fp_dir)

    b.add_box("JACK_TRS", "J", "JP8_Rack_Voice_Sum:Jack_6.35mm_Neutrik_NRJ6HF_Horizontal", "Neutrik NRJ6HF 6.35mm TRS Jack",
              [("T","TIP","passive"),("R","RING","passive"),("S","SLEEVE","passive")],
              [("TN","TN","no_connect"),("RN","RN","no_connect"),("SN","SN","no_connect")], 12.7)
    b.add_box("NE5532", "U", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "NE5532 Dual Audio Op-Amp",
              [("3","IN1+","input"),("2","IN1-","input"),("5","IN2+","input"),("6","IN2-","input")],
              [("8","VCC","power_in"),("1","OUT1","output"),("7","OUT2","output"),("4","VEE","power_in")], 15.24)
    b.add_box("DG409", "U", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "DG409 Dual 4:1 Bank Routing Mux",
              [("1","A0","input"),("16","A1","input"),("2","EN","input"),("4","S1A","passive"),("5","S2A","passive"),("6","S3A","passive"),("7","S4A","passive"),("13","S1B","passive"),("12","S2B","passive"),("11","S3B","passive"),("10","S4B","passive")],
              [("14","V+","power_in"),("8","DA","passive"),("9","DB","passive"),("15","GND","power_in"),("3","V-","power_in")], 17.78)
    b.add_box("HDR_2x08", "J", "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical", "8-Voice Audio Input Header",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(8)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(8)], 15.24)
    b.add_box("HDR_2x05", "J", "Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical", "10-pin Routing Ctrl from Voice_Ctrl",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(5)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(5)], 12.7)
    b.add_box("JST_VH_3P", "J", "Connector_JST:JST_VH_B3P-VH_1x03_P3.96mm_Vertical", "JST-VH 3-pin +/-15V Power In",
              [("1","+15V","passive"),("2","AGND","passive"),("3","-15V","passive")], [], 12.7)

    for idx_p, pn in enumerate(["+15V_A", "-15V_A", "AGND", "DGND"]):
        b.place_pwr_flag(pn, 30 + idx_p * 36, 20)

    # Rear Audio Link TRS Jacks flush to Y=0 (Neutrik NRJ6HF body front at +0.25mm, protruding insulated nose)
    # Inputs J1/J2 use 10R // 100nF RF ground-lift on Sleeve to break multi-rack AGND hum loops
    b.place("JACK_TRS", "J1", "AUDIO_LINK_IN_U", 45, 70, {"T":"IN_U_HOT","R":"IN_U_COLD","S":"IN_U_SHLD"}, (16.0, 17.20, 90.0), nc_pins=["TN","RN","SN"])
    b.place("JACK_TRS", "J2", "AUDIO_LINK_IN_L", 45, 110, {"T":"IN_L_HOT","R":"IN_L_COLD","S":"IN_L_SHLD"}, (36.0, 17.20, 90.0), nc_pins=["TN","RN","SN"])
    b.place("JACK_TRS", "J3", "AUDIO_LINK_OUT_U", 45, 150, {"T":"OUT_U_HOT_J","R":"OUT_U_COLD_J","S":"AGND"}, (56.5, 17.20, 90.0), nc_pins=["TN","RN","SN"])
    b.place("JACK_TRS", "J4", "AUDIO_LINK_OUT_L", 45, 190, {"T":"OUT_L_HOT_J","R":"OUT_L_COLD_J","S":"AGND"}, (76.0, 17.20, 90.0), nc_pins=["TN","RN","SN"])

    # Front headers from Backplane A/B (J14A/J14B), Voice_Ctrl (J_CTRL), Voice_Reg (J_PWR)
    a_nets = {str(i*2+1): f"AUDIO_VOICE_{i}" for i in range(8)}
    a_nets.update({str(i*2+2): "AGND" for i in range(8)})
    b_nets = {str(i*2+1): f"AUDIO_VOICE_{8+i}" for i in range(8)}
    b_nets.update({str(i*2+2): "AGND" for i in range(8)})
    b.place("HDR_2x08", "J14A", "FROM_BP_A_J21", 45, 250, a_nets, (14.0, 85.5, 90.0))
    b.place("HDR_2x08", "J14B", "FROM_BP_B_J21", 45, 320, b_nets, (45.0, 85.5, 90.0))
    b.place("HDR_2x05", "J_CTRL", "FROM_VOICE_CTRL", 45, 385, {
        "1":"BANK_ROUTE_A0","2":"BANK_ROUTE_A1","3":"AUDIO_MUTE_N","4":"DGND",
        "6":"DGND","7":"AGND","8":"AGND",
    }, (76.0, 74.0, 0.0), nc_pins=["5","9","10"])
    b.place("JST_VH_3P", "J_PWR", "FROM_VOICE_REG_J9", 45, 440, {"1":"+15V_A","2":"AGND","3":"-15V_A"}, (86.0, 78.0, 0.0))

    # 16x 20k summing resistors -> U1 Bank A/B summing amps
    for i in range(16):
        bus = "SUM_BANK_A" if i < 8 else "SUM_BANK_B"
        b.place("R_0603", f"R{i+1}", "20k_1%", 125 + (i // 8) * 45, 65 + (i % 8) * 14, {"1":f"AUDIO_VOICE_{i}","2":bus}, anchor=(36.0, 62.0))

    b.place("NE5532", "U1", "NE5532_BANK_SUM", 230, 85, {
        "3":"AGND","2":"SUM_BANK_A","1":"BANK_A_OUT","5":"AGND","6":"SUM_BANK_B","7":"BANK_B_OUT","8":"+15V_A","4":"-15V_A",
    }, (34.0, 56.0, 0.0))
    r_i = 17
    b.place("R_0603", f"R{r_i}", "20k_1%", 295, 70, {"1":"SUM_BANK_A","2":"BANK_A_OUT"}, anchor=(34.0, 56.0)); r_i += 1
    b.place("R_0603", f"R{r_i}", "20k_1%", 295, 85, {"1":"SUM_BANK_B","2":"BANK_B_OUT"}, anchor=(34.0, 56.0)); r_i += 1
    b.place("R_0603", f"R{r_i}", "1k_1%", 295, 100, {"1":"BANK_A_OUT","2":"BANK_AB_SUM"}, anchor=(44.0, 56.0)); r_i += 1
    b.place("R_0603", f"R{r_i}", "1k_1%", 295, 115, {"1":"BANK_B_OUT","2":"BANK_AB_SUM"}, anchor=(44.0, 56.0)); r_i += 1

    # U2 DG409 routing mux (00=16v UPPER, 01=8+8 Dual/Split, 10=16v LOWER, 11=AGND Mute)
    b.place("DG409", "U2", "DG409_ROUTE_MUX", 230, 155, {
        "1":"BANK_ROUTE_A0","16":"BANK_ROUTE_A1","2":"AUDIO_MUTE_N",
        "4":"BANK_AB_SUM","5":"BANK_A_OUT","6":"AGND","7":"AGND",
        "13":"AGND","12":"BANK_B_OUT","11":"BANK_AB_SUM","10":"AGND",
        "14":"+15V_A","8":"ROUTE_UP","9":"ROUTE_LO","15":"AGND","3":"-15V_A",
    }, (52.0, 56.0, 0.0))

    # U3 NE5532 Differential Audio Link Receivers
    b.place("NE5532", "U3", "NE5532_LINK_RX", 230, 235, {
        "3":"RX_U_P","2":"RX_U_N","1":"LINK_RX_U","5":"RX_L_P","6":"RX_L_N","7":"LINK_RX_L","8":"+15V_A","4":"-15V_A",
    }, (26.0, 36.0, 0.0))
    for rx_s, rx_h, rx_c, rx_p, rx_n, rx_o in [
        ("U","IN_U_HOT","IN_U_COLD","RX_U_P","RX_U_N","LINK_RX_U"),
        ("L","IN_L_HOT","IN_L_COLD","RX_L_P","RX_L_N","LINK_RX_L"),
    ]:
        for n1, n2 in [(rx_h, rx_p),(rx_p,"AGND"),(rx_c, rx_n),(rx_n, rx_o)]:
            b.place("R_0603", f"R{r_i}", "10k_1%", 295, 210 + (r_i % 8) * 14, {"1":n1,"2":n2}, anchor=(26.0, 36.0)); r_i += 1

    # U4 & U5 NE5532 Final Balanced Link Output Drivers (Hot + Cold)
    b.place("NE5532", "U4", "NE5532_OUT_UPPER", 230, 315, {
        "3":"AGND","2":"SUM_UP","1":"OUT_U_HOT","5":"AGND","6":"OUT_U_COLD_N","7":"OUT_U_COLD","8":"+15V_A","4":"-15V_A",
    }, (66.0, 36.0, 0.0))
    b.place("NE5532", "U5", "NE5532_OUT_LOWER", 230, 375, {
        "3":"AGND","2":"SUM_LO","1":"OUT_L_HOT","5":"AGND","6":"OUT_L_COLD_N","7":"OUT_L_COLD","8":"+15V_A","4":"-15V_A",
    }, (80.0, 36.0, 0.0))

    sum_out_rs = [
        ("ROUTE_UP","SUM_UP","10k_1%"),("LINK_RX_U","SUM_UP","10k_1%"),("SUM_UP","OUT_U_HOT","10k_1%"),
        ("OUT_U_HOT","OUT_U_COLD_N","10k_1%"),("OUT_U_COLD_N","OUT_U_COLD","10k_1%"),
        ("OUT_U_HOT","OUT_U_HOT_J","100R_1%"),("OUT_U_COLD","OUT_U_COLD_J","100R_1%"),
        ("ROUTE_LO","SUM_LO","10k_1%"),("LINK_RX_L","SUM_LO","10k_1%"),("SUM_LO","OUT_L_HOT","10k_1%"),
        ("OUT_L_HOT","OUT_L_COLD_N","10k_1%"),("OUT_L_COLD_N","OUT_L_COLD","10k_1%"),
        ("OUT_L_HOT","OUT_L_HOT_J","100R_1%"),("OUT_L_COLD","OUT_L_COLD_J","100R_1%"),
    ]
    for k_r, (n1, n2, val) in enumerate(sum_out_rs):
        b.place("R_0603", f"R{r_i}", val, 360 + (k_r // 7) * 52, 280 + (k_r % 7) * 14, {"1":n1,"2":n2}, anchor=(72.0, 42.0)); r_i += 1

    # Fail-safe pulldowns on DG409 control lines + Balanced Audio Input Sleeve RF ground-lift (10R // 100nF)
    for k_fs, fs_net in enumerate(["BANK_ROUTE_A0", "BANK_ROUTE_A1", "AUDIO_MUTE_N"]):
        b.place("R_0603", f"R{r_i}", "10k_1%", 295, 145 + k_fs * 14, {"1":fs_net,"2":"AGND"}, anchor=(52.0, 62.0)); r_i += 1
    b.place("R_0805", f"R{r_i}", "10R_1%", 125, 295, {"1":"IN_U_SHLD","2":"AGND"}, anchor=(16.0, 28.0)); r_i += 1
    b.place("R_0805", f"R{r_i}", "10R_1%", 125, 315, {"1":"IN_L_SHLD","2":"AGND"}, anchor=(36.0, 28.0)); r_i += 1

    c_i = 1
    b.place("C_BULK", f"C{c_i}", "47uF_25V", 125, 420, {"1":"+15V_A","2":"AGND"}, (86.0, 50.0, 0.0)); c_i += 1
    b.place("C_BULK", f"C{c_i}", "47uF_25V", 175, 420, {"1":"AGND","2":"-15V_A"}, (86.0, 64.0, 0.0)); c_i += 1
    b.place("C_0603", f"C{c_i}", "100nF", 175, 295, {"1":"IN_U_SHLD","2":"AGND"}, anchor=(16.0, 28.0)); c_i += 1
    b.place("C_0603", f"C{c_i}", "100nF", 175, 315, {"1":"IN_L_SHLD","2":"AGND"}, anchor=(36.0, 28.0)); c_i += 1
    for ic_x, ic_y in [(34.0,56.0),(52.0,56.0),(26.0,36.0),(66.0,36.0),(80.0,36.0)]:
        b.place("C_0603", f"C{c_i}", "100nF", 360, 100 + c_i * 12, {"1":"+15V_A","2":"AGND"}, anchor=(ic_x, ic_y)); c_i += 1
        b.place("C_0603", f"C{c_i}", "100nF", 415, 100 + (c_i - 1) * 12, {"1":"-15V_A","2":"AGND"}, anchor=(ic_x, ic_y)); c_i += 1

    b.custom_zones = [
        ("AGND",   pcbnew.In1_Cu, 0.8, 0.8, 99.2, 94.2),
        ("+15V_A", pcbnew.In2_Cu, 0.8, 0.8, 49.5, 94.2),
        ("-15V_A", pcbnew.In2_Cu, 50.5, 0.8, 99.2, 94.2),
    ]
    b.build("A1")


if __name__ == "__main__":
    import argparse as _ap
    _p = _ap.ArgumentParser()
    _p.add_argument("--with-reg", action="store_true")
    _args = _p.parse_args()
    if _args.with_reg:
        build_voice_reg()
    build_voice_ctrl()
    build_voice_cv_lower()
    build_voice_sum()
