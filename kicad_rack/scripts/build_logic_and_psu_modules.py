"""
Phase 3 Builder for Jupiter-8 Expander Rack Rev 3.0 (1U Logic Modules & 2U PSU Dist):
  1. kicad_rack/JP8_Rack_Logic_CPU   (120 x 95 mm, 4-Layer, galvanic Voice Link keepout)
  2. kicad_rack/JP8_Rack_Logic_IO    (175 x 95 mm, 4-Layer, 9 rear I/O ports + USB-C keepout)
  3. kicad_rack/JP8_Rack_Logic_Audio (125 x 95 mm, 4-Layer, rear Audio I/O + local +/-15V reg)
  4. kicad_rack/JP8_Rack_PSU_Dist    (170 x 112 mm, 2-Layer, LC + 5x fused star-DC outputs)

Placement-only PCBs (NO routing yet — Placement Review Gate).
Run with: C:\Program Files\KiCad\9.0\bin\python.exe
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pcbnew
from rack_builder_lib import RackBoardProject, write_custom_tht_fp, write_nrj6hf_fp, write_sds50j_fp


# ==============================================================================
# 1. JP8_Rack_Logic_CPU (120 x 95 mm, 4-Layer)
# ==============================================================================
def build_logic_cpu():
    b = RackBoardProject(
        "JP8_Rack_Logic_CPU",
        "Roland Jupiter-8 Expander — 1U Master CPU, FRAM & Links Rev 3.0 (120 x 95 mm)",
        "STM32H743 Master + FM25V02A FRAM + ADM2587E/ISO7721DWV Voice Link + MAX3485 Top 7U Link",
        120.0, 95.0, layers=4
    )
    b.add_std_helpers()
    b.pwr_nets = {"+5V_DIG", "+5V_TOP_FUSED", "+3V3_DIG", "DGND"}

    stm_l = [
        ("11","VDD_1","power_in"),("27","VDD_2","power_in"),("50","VDD_3","power_in"),
        ("75","VDD_4","power_in"),("100","VDD_5","power_in"),("6","VBAT","power_in"),
        ("21","VDDA","power_in"),("20","VREF+","input"),("10","VSS_1","power_in"),("19","VSSA","power_in"),
        ("26","VSS_2","passive"),("49","VSS_3","passive"),("74","VSS_4","passive"),("99","VSS_5","passive"),
        ("48","VCAP1","power_out"),("73","VCAP2","power_out"),("12","PH0","bidirectional"),("13","PH1","bidirectional"),
        ("14","NRST","input"),("94","BOOT0","input"),("72","PA13_SWDIO","bidirectional"),("76","PA14_SWCLK","bidirectional"),
        ("70","PA11_USB_DM","bidirectional"),("71","PA12_USB_DP","bidirectional"),
        ("68","PA9_MIDI_TX","bidirectional"),("69","PA10_MIDI_RX","bidirectional"),
        ("22","PA0_PED_VCF","bidirectional"),("23","PA1_PED_VCA","bidirectional"),
        ("24","PA2_PED_PRT","bidirectional"),("25","PA3_PED_HLD","bidirectional"),("30","PA6_ARP_CLK","bidirectional"),
    ]
    stm_r = [
        ("37","PE7_V_RX","bidirectional"),("38","PE8_V_TX","bidirectional"),("39","PE9_V_DE","bidirectional"),
        ("77","PA15_LFO_SYNC","bidirectional"),
        ("63","PC6_CTRL_TX","bidirectional"),("64","PC7_CTRL_RX","bidirectional"),("65","PC8_CTRL_DE","bidirectional"),
        ("52","PB13_FRAM_SCK","bidirectional"),("53","PB14_FRAM_MISO","bidirectional"),("54","PB15_FRAM_MOSI","bidirectional"),("51","PB12_FRAM_CS","bidirectional"),
        ("55","PD8_LED_PWR","bidirectional"),("56","PD9_LED_MIDI","bidirectional"),("57","PD10_LED_ACT","bidirectional"),("58","PD11_LED_TUNE","bidirectional"),
    ]
    used_p = {int(p[0]) for p in stm_l + stm_r}
    spare = [p for p in range(1, 101) if p not in used_p]
    for i, gp in enumerate(spare):
        (stm_l if i % 2 == 0 else stm_r).append((str(gp), f"NC_GPIO_{gp}", "no_connect"))
    b.add_box("STM32H743", "U", "Package_QFP:LQFP-100_14x14mm_P0.5mm", "STM32H743VIT6 Master MCU", stm_l, stm_r, 28.0)

    b.add_box("FRAM_SO8", "U", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "FM25V02A 256Kb SPI FRAM",
              [("1","CS_N","input"),("6","SCK","input"),("5","MOSI","input"),("3","WP_N","input"),("7","HOLD_N","input")],
              [("8","VDD","power_in"),("2","MISO","output"),("4","GND","power_in")], 15.24)
    b.add_box("ADM2587E", "U", "Package_SO:SOIC-20W_7.5x12.8mm_P1.27mm", "ADM2587E Isolated RS-485 Master",
              [("2","VCC_A","power_in"),("8","VCC_B","power_in"),("4","RxD","output"),("5","~RE","input"),("6","DE","input"),("7","TxD","input"),("1","GND1_A","power_in"),("3","GND1_B","power_in"),("9","GND1_C","power_in"),("10","GND1_D","power_in")],
              [("12","Visoout","power_out"),("19","Visoin","power_in"),("18","A","input"),("17","B","input"),("13","Y","output"),("15","Z","output"),("11","GND2_A","power_in"),("14","GND2_B","power_in"),("16","GND2_C","power_in"),("20","GND2_D","power_in")], 20.32)
    b.add_box("ISO7721", "U", "Package_SO:SOIC-8_7.5x5.85mm_P1.27mm", "TI ISO7721DWV Wide-Body Dual Digital Isolator",
              [("1","VCC1","power_in"),("2","OUTA","output"),("3","INB","input"),("4","GND1","power_in")],
              [("8","VCC2","power_in"),("7","INA","input"),("6","OUTB","output"),("5","GND2","power_in")], 15.24)
    b.add_box("MAX3485", "U", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "MAX3485 RS-485 Top Panel Transceiver",
              [("1","RO","output"),("2","~RE","input"),("3","DE","input"),("4","DI","input")],
              [("8","VCC","power_in"),("6","A","bidirectional"),("7","B","bidirectional"),("5","GND","power_in")], 15.24)
    b.add_box("RJ45_SH", "J", "Connector_RJ:RJ45_Amphenol_RJHSE5380", "Shielded RJ45 Connector",
              [(str(i), f"P{i}", "passive") for i in range(1, 5)], [(str(i), f"P{i}", "passive") for i in range(5, 9)] + [("SH","SHLD","passive")], 15.24)
    b.add_2pin("FUSE_1206", "F", "Fuse:Fuse_1206_3216Metric", "1.5A Polyfuse Top 7U +5V")
    b.add_box("REG_3V3", "U", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "AMS1117-3.3 LDO", [("3","VIN","power_in")], [("2","VOUT","power_out"),("1","GND","power_in")], 12.7)
    b.add_box("XTAL_25M", "Y", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "25MHz HSE", [("1","XIN","passive"),("2","GND1","passive")], [("3","XOUT","passive"),("4","GND2","passive")], 12.7)
    b.add_box("SWD_2x5", "J", "Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical", "SWD Header",
              [("1","VTREF","passive"),("3","GND1","passive"),("5","GND2","passive"),("7","KEY","no_connect"),("9","GND3","passive")],
              [("2","SWDIO","passive"),("4","SWCLK","passive"),("6","SWO","no_connect"),("8","NC","no_connect"),("10","NRST","passive")], 15.24)
    b.add_box("HDR_2x08", "J", "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical", "16-pin IDC to Logic_IO",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(8)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(8)], 15.24)
    b.add_box("HDR_2x05", "J", "Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical", "10-pin IDC Front 1U LEDs",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(5)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(5)], 12.7)
    b.add_box("TERM_2P", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "2-pin +5V Power In",
              [("1","+5V","passive"),("2","DGND","passive")], [], 12.7)

    for idx_p, pn in enumerate(["+5V_DIG", "+3V3_ANA", "DGND", "ISO_GND_LINK"]):
        b.place_pwr_flag(pn, 30 + idx_p * 38, 22)

    stm_nets = {
        "11":"+3V3_DIG","27":"+3V3_DIG","50":"+3V3_DIG","75":"+3V3_DIG","100":"+3V3_DIG","6":"+3V3_DIG",
        "21":"+3V3_ANA","20":"+3V3_ANA","10":"DGND","19":"DGND","26":"DGND","49":"DGND","74":"DGND","99":"DGND",
        "48":"STM_VCAP1","73":"STM_VCAP2","12":"HSE_IN","13":"HSE_OUT","14":"STM_NRST","94":"STM_BOOT0",
        "72":"SWDIO","76":"SWCLK","70":"USB_DM","71":"USB_DP","68":"MIDI_TX","69":"MIDI_RX",
        "22":"PED_VCF","23":"PED_VCA","24":"PED_PORTA","25":"PED_HOLD","30":"ARP_CLK",
        "37":"RS485_V_RX","38":"RS485_V_TX","39":"RS485_V_DE","77":"LFO_SYNC_OUT",
        "63":"CTRL_RS485_TX","64":"CTRL_RS485_RX","65":"CTRL_RS485_DE",
        "52":"FRAM_SCK","53":"FRAM_MISO","54":"FRAM_MOSI","51":"FRAM_CS_N",
        "55":"LED_PWR_MCU","56":"LED_MIDI_MCU","57":"LED_VOICE_ACT_MCU","58":"LED_TUNE_MCU",
    }
    b.place("STM32H743", "U1", "STM32H743VIT6", 85, 165, stm_nets, (42.0, 52.0, 0.0), nc_pins=[str(p) for p in spare])

    r_i, c_i = 1, 1
    b.place("C_0805", f"C{c_i}", "2.2uF", 180, 60, {"1":"STM_VCAP1","2":"DGND"}, (47.0, 62.6, 0.0)); c_i += 1
    b.place("C_0805", f"C{c_i}", "2.2uF", 180, 74, {"1":"STM_VCAP2","2":"DGND"}, (52.6, 47.0, 90.0)); c_i += 1
    b.place("XTAL_25M", "Y1", "25MHz_HSE", 180, 100, {"1":"HSE_IN","3":"HSE_OUT","2":"DGND","4":"DGND"}, (26.0, 48.0, 0.0))
    b.place("C_0603", f"C{c_i}", "18pF", 235, 90, {"1":"HSE_IN","2":"DGND"}, anchor=(26.0, 48.0)); c_i += 1
    b.place("C_0603", f"C{c_i}", "18pF", 235, 104, {"1":"HSE_OUT","2":"DGND"}, anchor=(26.0, 48.0)); c_i += 1
    b.place("R_0603", f"R{r_i}", "10k", 180, 132, {"1":"+3V3_DIG","2":"STM_NRST"}, anchor=(42.0, 52.0)); r_i += 1
    b.place("C_0603", f"C{c_i}", "100nF", 180, 146, {"1":"STM_NRST","2":"DGND"}, anchor=(42.0, 52.0)); c_i += 1
    b.place("R_0603", f"R{r_i}", "10k", 180, 160, {"1":"STM_BOOT0","2":"DGND"}, anchor=(42.0, 52.0)); r_i += 1
    b.place("FB_0805", "FB1", "600R", 180, 180, {"1":"+3V3_DIG","2":"+3V3_ANA"}, (26.0, 58.0, 0.0))
    b.place("C_0603", f"C{c_i}", "100nF", 235, 180, {"1":"+3V3_ANA","2":"DGND"}, anchor=(34.0, 55.0)); c_i += 1
    b.place("SWD_2x5", "J7", "SWD_DEBUG", 180, 218, {"1":"+3V3_DIG","2":"SWDIO","3":"DGND","4":"SWCLK","5":"DGND","9":"DGND","10":"STM_NRST"}, (60.0, 64.0, 0.0), nc_pins=["6","7","8"])
    b.place("REG_3V3", "U2", "AMS1117-3.3", 180, 270, {"3":"+5V_DIG","1":"DGND","2":"+3V3_DIG"}, (14.0, 68.0, 0.0))
    b.place("C_0805", f"C{c_i}", "10uF", 235, 260, {"1":"+5V_DIG","2":"DGND"}, anchor=(14.0, 68.0)); c_i += 1
    b.place("C_0805", f"C{c_i}", "22uF", 235, 274, {"1":"+3V3_DIG","2":"DGND"}, anchor=(14.0, 68.0)); c_i += 1
    b.place("FRAM_SO8", "U3", "FM25V02A", 180, 320, {"1":"FRAM_CS_N","6":"FRAM_SCK","5":"FRAM_MOSI","2":"FRAM_MISO","3":"+3V3_DIG","7":"+3V3_DIG","8":"+3V3_DIG","4":"DGND"}, (42.0, 32.0, 0.0))
    b.place("C_0603", f"C{c_i}", "100nF", 235, 320, {"1":"+3V3_DIG","2":"DGND"}, anchor=(42.0, 32.0)); c_i += 1

    # Top 7U Link (MAX3485 + 1.5A Polyfuse -> J_CTRL_IN RJ45)
    b.place("MAX3485", "U4", "MAX3485_TOP_7U", 320, 95, {
        "1":"CTRL_RS485_RX","2":"CTRL_RS485_DE","3":"CTRL_RS485_DE","4":"CTRL_RS485_TX",
        "8":"+3V3_DIG","6":"CTRL_RS485_A","7":"CTRL_RS485_B","5":"DGND",
    }, (26.0, 28.0, 0.0))
    b.place("R_0805", f"R{r_i}", "120R_1%", 375, 95, {"1":"CTRL_RS485_A","2":"CTRL_RS485_B"}, anchor=(26.0, 28.0)); r_i += 1
    b.place("R_0603", f"R{r_i}", "390R_1%", 375, 110, {"1":"+3V3_DIG","2":"CTRL_RS485_A"}, anchor=(26.0, 28.0)); r_i += 1
    b.place("R_0603", f"R{r_i}", "390R_1%", 375, 125, {"1":"CTRL_RS485_B","2":"DGND"}, anchor=(26.0, 28.0)); r_i += 1
    b.place("FUSE_1206", "F1", "1.1A_POLYFUSE", 320, 145, {"1":"+5V_DIG","2":"+5V_TOP_FUSED"}, anchor=(42.0, 20.0))
    b.place("RJ45_SH", "J_CTRL_IN", "TO_TOP_7U_PANEL", 435, 115, {
        "1":"CTRL_RS485_A","2":"CTRL_RS485_B","3":"+5V_TOP_FUSED","4":"+5V_TOP_FUSED",
        "5":"DGND","6":"DGND","7":"DGND","8":"DGND","SH":"DGND",
    }, (42.0, 8.15, 180.0))

    # Galvanic Voice Link (ADM2587E + ISO7721DWV straddling keepout X=76.0..79.2 -> J_VOICE_LINK)
    b.place("ADM2587E", "U5", "ADM2587E_VOICE_LINK", 320, 235, {
        "2":"+3V3_DIG","8":"+3V3_DIG","4":"RS485_V_RX","5":"RS485_V_DE","6":"RS485_V_DE","7":"RS485_V_TX",
        "1":"DGND","3":"DGND","9":"DGND","10":"DGND",
        "12":"ISO_VDD_LINK","19":"ISO_VDD_LINK","18":"ISO_RS485_A","13":"ISO_RS485_A",
        "17":"ISO_RS485_B","15":"ISO_RS485_B","11":"ISO_GND_LINK","14":"ISO_GND_LINK","16":"ISO_GND_LINK","20":"ISO_GND_LINK",
    }, (77.6, 20.0, 0.0))
    b.place("ISO7721", "U6", "ISO7721DWV_LFO_SYNC", 320, 345, {
        "1":"+3V3_DIG","3":"LFO_SYNC_OUT","4":"DGND","8":"ISO_VDD_LINK","6":"ISO_LFO_SYNC","7":"ISO_GND_LINK","5":"ISO_GND_LINK",
    }, (77.6, 36.0, 0.0), nc_pins=["2"])
    b.place("C_0805", f"C{c_i}", "10uF_ISO", 390, 225, {"1":"ISO_VDD_LINK","2":"ISO_GND_LINK"}, anchor=(94.0, 26.0)); c_i += 1
    b.place("C_0603", f"C{c_i}", "100nF_ISO", 390, 240, {"1":"ISO_VDD_LINK","2":"ISO_GND_LINK"}, anchor=(94.0, 26.0)); c_i += 1
    b.place("R_0805", f"R{r_i}", "120R_TERM", 390, 275, {"1":"ISO_RS485_A","2":"ISO_RS485_B"}, anchor=(94.0, 20.0)); r_i += 1
    b.place("RJ45_SH", "J_VOICE_LINK", "TO_VOICE_RACK_1", 445, 290, {
        "1":"ISO_RS485_A","2":"ISO_RS485_B","3":"ISO_LFO_SYNC",
        "4":"ISO_GND_LINK","5":"ISO_GND_LINK","6":"ISO_GND_LINK","7":"ISO_GND_LINK","8":"ISO_GND_LINK","SH":"ISO_GND_LINK",
    }, (102.0, 8.15, 180.0))

    # Internal Headers (J_PWR from Logic_Audio, J_FRONT w/ 330R LED limiters, J_IO to Logic_IO)
    b.place("TERM_2P", "J_PWR", "FROM_LOGIC_AUDIO_+5V", 535, 80, {"1":"+5V_DIG","2":"DGND"}, (18.0, 84.0, 0.0))
    for k_l, (mcu_l, drv_l) in enumerate([("LED_PWR_MCU","LED_PWR"),("LED_MIDI_MCU","LED_MIDI"),("LED_VOICE_ACT_MCU","LED_VOICE_ACT"),("LED_TUNE_MCU","LED_TUNE")]):
        b.place("R_0603", f"R{r_i}", "330R_1%", 485, 130 + k_l * 16, {"1":mcu_l,"2":drv_l}, anchor=(48.0, 68.0)); r_i += 1
    b.place("HDR_2x05", "J_FRONT", "TO_1U_FRONT_LEDS", 545, 145, {
        "1":"LED_PWR","2":"LED_MIDI","3":"LED_VOICE_ACT","4":"LED_TUNE",
        "5":"+3V3_DIG","6":"DGND","7":"+3V3_DIG","8":"DGND",
    }, (50.0, 78.0, 0.0), nc_pins=["9","10"])
    b.place("HDR_2x08", "J_IO", "TO_LOGIC_IO", 535, 235, {
        "1":"MIDI_RX","2":"MIDI_TX","3":"PED_VCF","4":"PED_VCA","5":"PED_PORTA","6":"PED_HOLD",
        "7":"ARP_CLK","8":"DGND","9":"USB_DP","10":"DGND","11":"USB_DM","12":"DGND",
        "13":"+5V_DIG","14":"DGND","15":"+3V3_DIG","16":"DGND",
    }, (96.0, 82.0, 90.0))
    for idx_d, (dig_ax, dig_ay) in enumerate([(34.0, 44.0), (50.0, 44.0), (34.0, 60.0), (50.0, 60.0), (71.5, 20.0), (71.5, 36.0)]):
        b.place("C_0603", f"C{c_i}", "100nF", 615, 80 + idx_d * 18, {"1":"+3V3_DIG","2":"DGND"}, anchor=(dig_ax, dig_ay)); c_i += 1

    b.keepout_rects = [(76.0, 0.8, 79.2, 47.7, "ISO 3.2mm"), (76.0, 44.5, 119.2, 47.7, "")]
    b.custom_zones = [
        ("DGND",         pcbnew.In1_Cu,  0.8,  0.8,  75.5, 47.7),
        ("DGND",         pcbnew.In1_Cu,  0.8, 48.2, 119.2, 94.2),
        ("ISO_GND_LINK", pcbnew.In1_Cu, 79.7,  0.8, 119.2, 44.0),
        ("+3V3_DIG",     pcbnew.In2_Cu,  0.8,  0.8,  75.5, 47.7),
        ("+3V3_DIG",     pcbnew.In2_Cu,  0.8, 48.2, 119.2, 94.2),
        ("ISO_VDD_LINK", pcbnew.In2_Cu, 79.7,  0.8, 119.2, 44.0),
    ]
    b.build("A1")


# ==============================================================================
# 2. JP8_Rack_Logic_IO (185 x 95 mm, 4-Layer, Single Rear Row + USB-C Keepout)
# ==============================================================================
def build_logic_io():
    b = RackBoardProject(
        "JP8_Rack_Logic_IO",
        "Roland Jupiter-8 Expander — 1U Rear MIDI, Isolated USB-C & Pedals Rev 3.2 (185 x 95 mm)",
        "5x Neutrik NRJ6HF Pedals/Clock + 3x SDS-50J MIDI + Isolated USB-C (ADuM3160)",
        185.0, 95.0, layers=4
    )
    b.add_std_helpers()
    b.pwr_nets = {"+5V_DIG", "+3V3_DIG", "DGND", "USB_VBUS", "USB_EXT_GND"}

    write_nrj6hf_fp(b.fp_dir)
    write_sds50j_fp(b.fp_dir, b.models_dir)

    b.add_box("JACK_TRS", "J", "JP8_Rack_Logic_IO:Jack_6.35mm_Neutrik_NRJ6HF_Horizontal", "Neutrik NRJ6HF 6.35mm TRS Pedal/Clock Jack",
              [("T","TIP","passive"),("R","RING","passive"),("S","SLEEVE","passive")],
              [("TN","TN","no_connect"),("RN","RN","no_connect"),("SN","SN","no_connect")], 12.7)
    b.add_box("MIDI_DIN5", "J", "JP8_Rack_Logic_IO:MIDI_DIN5_SDS50J", "Same Sky SDS-50J MIDI DIN-5 Connector",
              [("1","P1","no_connect"),("2","SHLD","passive"),("3","P3","no_connect"),("4","PIN4","passive"),("5","PIN5","passive")], [], 12.7)
    b.add_box("USB_C_16P", "J", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "USB-C 16-Pin Receptacle",
              [("A4","VBUS_A4","passive"),("B4","VBUS_B4","passive"),("A9","VBUS_A9","passive"),("B9","VBUS_B9","passive"),("A6","DP1","bidirectional"),("B6","DP2","bidirectional"),("A7","DM1","bidirectional"),("B7","DM2","bidirectional"),("A5","CC1","bidirectional"),("B5","CC2","bidirectional")],
              [("A1","GND_A1","passive"),("B1","GND_B1","passive"),("A12","GND_A12","passive"),("B12","GND_B12","passive"),("S1","SHLD","passive"),("A8","SBU1","no_connect"),("B8","SBU2","no_connect")], 20.32)
    b.add_box("USBLC6", "U", "Package_TO_SOT_SMD:SOT-23-6", "USBLC6-2SC6 ESD Protection",
              [("1","IO1_A","passive"),("3","IO2_A","passive"),("2","GND","power_in")], [("6","IO1_B","passive"),("4","IO2_B","passive"),("5","VBUS","power_in")], 15.24)
    b.add_box("ADUM3160", "U", "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm", "ADuM3160 USB Isolator",
              [("1","VBUS1","power_in"),("3","VDD1","power_in"),("4","PDEN","input"),("5","SPU","input"),("6","UD-","bidirectional"),("7","UD+","bidirectional"),("2","GND1_A","power_in"),("8","GND1_B","power_in")],
              [("16","VBUS2","power_in"),("14","VDD2","power_in"),("12","PIN","input"),("13","SPD","input"),("10","DD+","bidirectional"),("11","DD-","bidirectional"),("9","GND2_A","power_in"),("15","GND2_B","power_in")], 20.32)
    b.add_box("OPTO_6N138", "U", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "6N138 MIDI Optocoupler",
              [("2","ANODE","passive"),("3","CATH","passive"),("1","NC1","no_connect"),("4","NC4","no_connect")], [("8","VCC","power_in"),("6","VO2","open_collector"),("7","VO1","passive"),("5","GND","power_in")], 15.24)
    b.add_box("HC14", "U", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "74HCT14 Hex Schmitt Inverter (+5V)",
              [("1","A1","input"),("3","A2","input"),("5","A3","input"),("9","A4","input"),("11","A5","input"),("13","A6","input"),("7","GND","power_in")],
              [("14","VCC","power_in"),("2","Y1","output"),("4","Y2","output"),("6","Y3","output"),("8","Y4","output"),("10","Y5","output"),("12","Y6","output")], 17.78)
    b.add_box("BAT54S", "D", "Package_TO_SOT_SMD:SOT-23", "BAT54S Dual Series Schottky 3.3V Clamp",
              [("1","A","passive"),("2","K","passive")], [("3","COM","passive")], 10.16)
    b.add_box("HDR_2x08", "J", "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical", "16-pin IDC to Logic_CPU",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(8)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(8)], 15.24)

    for i_p, pnet in enumerate(["+5V_DIG", "+3V3_DIG", "DGND", "USB_VBUS", "USB_EXT_GND", "USB_VDD1"]):
        b.place_pwr_flag(pnet, 25 + (i_p % 3) * 45, 20 + (i_p // 3) * 14)

    r_i, c_i, d_i = 1, 1, 1
    # 5x BAT54S Schottky-clamped Pedals & Arp Clock along rear edge (NRJ6HF rot=90, y=17.20 -> body front at +0.25mm)
    pedals = [
        ("J1", "VCF_PEDAL", 12.0, "PED_VCF", True),
        ("J2", "VCA_PEDAL", 29.5, "PED_VCA", True),
        ("J3", "PORTAMENTO_SW", 47.0, "PED_PORTA", False),
        ("J4", "HOLD_SW", 64.5, "PED_HOLD", False),
        ("J5", "ARP_CLK_IN", 82.0, "ARP_CLK", False),
    ]
    for idx_p, (jref, jval, jx, pnet, is_expr) in enumerate(pedals):
        sy_p = 75 + idx_p * 52
        rnode = f"{jref}_RING" if is_expr else "DGND"
        tnode = f"{jref}_TIP"
        b.place("JACK_TRS", jref, jval, 45, sy_p, {"T":tnode,"R":rnode,"S":"DGND"}, (jx, 17.20, 90.0), nc_pins=["TN","RN","SN"])
        if is_expr:
            b.place("R_0603", f"R{r_i}", "1k_1%", 115, sy_p - 14, {"1":"+3V3_DIG","2":rnode}, anchor=(jx, 36.0)); r_i += 1
        else:
            b.place("R_0603", f"R{r_i}", "10k_1%", 115, sy_p - 14, {"1":"+3V3_DIG","2":tnode}, anchor=(jx, 36.0)); r_i += 1
        b.place("R_0603", f"R{r_i}", "1k_1%", 115, sy_p, {"1":tnode,"2":pnet}, anchor=(jx, 36.0)); r_i += 1
        b.place("C_0603", f"C{c_i}", "100nF", 115, sy_p + 14, {"1":pnet,"2":"DGND"}, anchor=(jx, 36.0)); c_i += 1
        b.place("BAT54S", f"D{d_i}", "BAT54S", 175, sy_p, {"1":"DGND","2":"+3V3_DIG","3":pnet}, anchor=(jx, 36.0)); d_i += 1

    # MIDI IN/OUT/THRU (Same Sky SDS-50J at y=12.85, rot=0 -> front face at +0.31mm)
    b.place("MIDI_DIN5", "J6", "MIDI_IN", 255, 80, {"4":"MIDI_IN_4","5":"MIDI_IN_5"}, (99.5, 12.85, 0.0), nc_pins=["1","2","3"])
    b.place("R_0603", f"R{r_i}", "220R_1%", 315, 70, {"1":"MIDI_IN_4","2":"MIDI_LED_A"}, anchor=(107.0, 36.0)); r_i += 1
    b.place("D_1N4148", f"D{d_i}", "1N4148", 315, 90, {"1":"MIDI_LED_A","2":"MIDI_IN_5"}, anchor=(107.0, 36.0)); d_i += 1
    b.place("OPTO_6N138", "U1", "6N138_MIDI_IN_+5V", 380, 85, {"2":"MIDI_LED_A","3":"MIDI_IN_5","8":"+5V_DIG","6":"MIDI_RX","7":"MIDI_VO1","5":"DGND"}, (107.0, 44.0, 0.0), nc_pins=["1","4"])
    b.place("R_0603", f"R{r_i}", "470R_1%", 445, 70, {"1":"+3V3_DIG","2":"MIDI_RX"}, anchor=(107.0, 44.0)); r_i += 1
    b.place("R_0603", f"R{r_i}", "22k_1%", 445, 85, {"1":"MIDI_VO1","2":"DGND"}, anchor=(107.0, 44.0)); r_i += 1
    b.place("C_0603", f"C{c_i}", "100nF", 445, 100, {"1":"+5V_DIG","2":"DGND"}, anchor=(107.0, 44.0)); c_i += 1

    b.place("HC14", "U2", "74HCT14_MIDI_DRV", 380, 165, {
        "1":"MIDI_TX","2":"MIDI_TX_INV","3":"MIDI_TX_INV","4":"MIDI_TX_BUF",
        "5":"MIDI_RX","6":"MIDI_THRU_INV","9":"MIDI_THRU_INV","8":"MIDI_THRU_BUF",
        "11":"DGND","13":"DGND","14":"+5V_DIG","7":"DGND",
    }, (128.0, 44.0, 0.0), nc_pins=["10","12"])
    b.place("C_0603", f"C{c_i}", "100nF", 445, 145, {"1":"+5V_DIG","2":"DGND"}, anchor=(128.0, 44.0)); c_i += 1
    b.place("R_0603", f"R{r_i}", "220R_1%", 445, 165, {"1":"+5V_DIG","2":"MIDI_OUT_4"}, anchor=(128.0, 36.0)); r_i += 1
    b.place("R_0603", f"R{r_i}", "220R_1%", 445, 180, {"1":"MIDI_TX_BUF","2":"MIDI_OUT_5"}, anchor=(128.0, 36.0)); r_i += 1
    b.place("MIDI_DIN5", "J7", "MIDI_OUT", 510, 165, {"4":"MIDI_OUT_4","5":"MIDI_OUT_5","2":"DGND"}, (120.5, 12.85, 0.0), nc_pins=["1","3"])
    b.place("R_0603", f"R{r_i}", "220R_1%", 445, 210, {"1":"+5V_DIG","2":"MIDI_THRU_4"}, anchor=(148.5, 36.0)); r_i += 1
    b.place("R_0603", f"R{r_i}", "220R_1%", 445, 225, {"1":"MIDI_THRU_BUF","2":"MIDI_THRU_5"}, anchor=(148.5, 36.0)); r_i += 1
    b.place("MIDI_DIN5", "J8", "MIDI_THRU", 510, 225, {"4":"MIDI_THRU_4","5":"MIDI_THRU_5","2":"DGND"}, (141.0, 12.85, 0.0), nc_pins=["1","3"])

    # Galvanically Isolated USB-C flush at Y=0 (F.SilkS at +0.24mm inside Edge.Cuts; clear of H2 at 180.5, 4.5)
    b.place("USB_C_16P", "J9", "USB_C_ISOLATED", 255, 295, {
        "A4":"USB_VBUS","B4":"USB_VBUS","A9":"USB_VBUS","B9":"USB_VBUS",
        "A6":"USB_EXT_DP","B6":"USB_EXT_DP","A7":"USB_EXT_DM","B7":"USB_EXT_DM",
        "A5":"USB_CC1","B5":"USB_CC2",
        "A1":"USB_EXT_GND","B1":"USB_EXT_GND","A12":"USB_EXT_GND","B12":"USB_EXT_GND","S1":"USB_EXT_GND",
    }, (169.0, 4.2, 180.0), nc_pins=["A8","B8"])
    b.place("R_0603", f"R{r_i}", "5.1k", 320, 260, {"1":"USB_CC1","2":"USB_EXT_GND"}, anchor=(169.0, 20.0)); r_i += 1
    b.place("R_0603", f"R{r_i}", "5.1k", 320, 275, {"1":"USB_CC2","2":"USB_EXT_GND"}, anchor=(169.0, 20.0)); r_i += 1
    b.place("USBLC6", "U3", "USBLC6_ESD", 320, 310, {"1":"USB_EXT_DP","3":"USB_EXT_DM","2":"USB_EXT_GND","6":"USB_ESD_DP","4":"USB_ESD_DM","5":"USB_VBUS"}, (171.0, 22.0, 0.0))
    b.place("R_0603", f"R{r_i}", "24R_1%", 380, 290, {"1":"USB_ESD_DP","2":"USB_UD_P"}, anchor=(171.0, 26.0)); r_i += 1
    b.place("R_0603", f"R{r_i}", "24R_1%", 380, 305, {"1":"USB_ESD_DM","2":"USB_UD_N"}, anchor=(171.0, 26.0)); r_i += 1
    b.place("ADUM3160", "U4", "ADUM3160_USB_ISO", 445, 310, {
        "1":"USB_VBUS","3":"USB_VDD1","4":"USB_VDD1","5":"USB_VDD1","6":"USB_UD_N","7":"USB_UD_P","2":"USB_EXT_GND","8":"USB_EXT_GND",
        "16":"+3V3_DIG","14":"+3V3_DIG","12":"+3V3_DIG","13":"+3V3_DIG","10":"USB_DD_P","11":"USB_DD_N","9":"DGND","15":"DGND",
    }, (171.0, 31.1, 270.0))
    b.place("C_0805", f"C{c_i}", "1uF", 510, 285, {"1":"USB_VDD1","2":"USB_EXT_GND"}, anchor=(166.0, 22.0)); c_i += 1
    b.place("C_0603", f"C{c_i}", "100nF", 510, 300, {"1":"USB_VBUS","2":"USB_EXT_GND"}, anchor=(166.0, 22.0)); c_i += 1
    b.place("C_0805", f"C{c_i}", "1uF", 510, 325, {"1":"+3V3_DIG","2":"DGND"}, anchor=(171.0, 42.0)); c_i += 1
    b.place("C_0603", f"C{c_i}", "100nF", 510, 340, {"1":"+3V3_DIG","2":"DGND"}, anchor=(171.0, 42.0)); c_i += 1
    b.place("R_0603", f"R{r_i}", "24R_1%", 510, 360, {"1":"USB_DD_P","2":"USB_DP"}, anchor=(171.0, 46.0)); r_i += 1
    b.place("R_0603", f"R{r_i}", "24R_1%", 510, 375, {"1":"USB_DD_N","2":"USB_DM"}, anchor=(171.0, 46.0)); r_i += 1

    # J_CPU 16-pin IDC header matching Logic_CPU J_IO 1:1 (coplanar GSGSG USB-FS pair guarding)
    b.place("HDR_2x08", "J_CPU", "TO_LOGIC_CPU_J_IO", 590, 115, {
        "1":"MIDI_RX","2":"MIDI_TX","3":"PED_VCF","4":"PED_VCA","5":"PED_PORTA","6":"PED_HOLD",
        "7":"ARP_CLK","8":"DGND","9":"USB_DP","10":"DGND","11":"USB_DM","12":"DGND",
        "13":"+5V_DIG","14":"DGND","15":"+3V3_DIG","16":"DGND",
    }, (88.0, 82.0, 90.0))

    # Galvanic Keepout Barrier separating USB_EXT_GND island (X=162.6..184.2, Y=0.8..29.0) from DGND
    b.keepout_rects = [(161.0, 29.5, 184.2, 32.7, ""), (159.0, 0.8, 162.2, 32.7, "")]
    b.custom_zones = [
        ("USB_EXT_GND", pcbnew.In1_Cu, 162.6,  0.8, 184.2, 29.0),
        ("DGND",        pcbnew.In1_Cu,   0.8,  0.8, 158.5, 94.2),
        ("DGND",        pcbnew.In1_Cu, 158.0, 33.2, 184.2, 94.2, 1),
        ("USB_VBUS",    pcbnew.In2_Cu, 162.6,  0.8, 184.2, 29.0),
        ("+3V3_DIG",    pcbnew.In2_Cu,   0.8,  0.8,  86.0, 94.2),
        ("+5V_DIG",     pcbnew.In2_Cu,  87.0,  0.8, 158.5, 94.2),
        ("+3V3_DIG",    pcbnew.In2_Cu, 158.5, 33.2, 184.2, 94.2),
    ]
    b.build("A1")


# ==============================================================================
# 3. JP8_Rack_Logic_Audio (128 x 95 mm, 4-Layer, Single Rear Row + Local +/-15V)
# ==============================================================================
def build_logic_audio():
    b = RackBoardProject(
        "JP8_Rack_Logic_Audio",
        "Roland Jupiter-8 Expander — 1U Master Audio, Balanced Out & Reg Rev 3.2 (128 x 95 mm)",
        "DC In +/-18V/+5V + Local LM317/337 +/-15V + Neutrik NRJ6HF TRS In/Out + Phones",
        128.0, 95.0, layers=4
    )
    b.add_std_helpers()
    b.pwr_nets = {"+18V_RAW", "-18V_RAW", "+15V_A", "-15V_A", "+5V_DIG", "AGND", "DGND"}

    write_nrj6hf_fp(b.fp_dir)

    b.add_box("TERM_5P", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-5-5.08_1x05_P5.08mm_Horizontal",
              "5-pin DC Input +/-18V +5V", [("1","+18V","passive"),("2","AGND","passive"),("3","-18V","passive"),("4","+5V","passive"),("5","DGND","passive")], [], 12.7)
    b.add_box("TERM_2P", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
              "2-pin +5V Out to Logic_CPU", [("1","+5V","passive"),("2","DGND","passive")], [], 12.7)
    b.add_box("JACK_TRS", "J", "JP8_Rack_Logic_Audio:Jack_6.35mm_Neutrik_NRJ6HF_Horizontal", "Neutrik NRJ6HF 6.35mm TRS Audio Jack",
              [("T","TIP","passive"),("R","RING","passive"),("S","SLEEVE","passive")],
              [("TN","TN","no_connect"),("RN","RN","no_connect"),("SN","SN","no_connect")], 12.7)
    b.add_box("NE5532", "U", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "NE5532 Dual Audio Op-Amp",
              [("3","IN1+","input"),("2","IN1-","input"),("5","IN2+","input"),("6","IN2-","input")],
              [("8","VCC","power_in"),("1","OUT1","output"),("7","OUT2","output"),("4","VEE","power_in")], 15.24)
    b.add_box("LM317", "U", "Package_TO_SOT_THT:TO-220-3_Vertical", "LM317T +15V Reg", [("3","IN","power_in"),("1","ADJ","input")], [("2","OUT","power_out")], 15.24)
    b.add_box("LM337", "U", "Package_TO_SOT_THT:TO-220-3_Vertical", "LM337T -15V Reg", [("2","IN","power_in"),("1","ADJ","input")], [("3","OUT","power_out")], 15.24)
    b.add_box("HS_FK224", "HS", "Heatsink:Heatsink_Fischer_FK224xx2201_25x8.3mm", "Fischer FK224 + Sil-Pad Insulator Kit", [("1","HS_PAD","no_connect")], [], 12.7)
    b.add_box("C_10u_ADJ", "C", "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm", "10uF 25V ADJ Cap", [("1","+","passive")], [("2","-","passive")], 10.16)
    b.add_box("D_1N4004", "D", "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal", "1N4004 Diode", [("1","K","passive")], [("2","A","passive")], 10.16)
    b.add_box("HDR_2x05", "J", "Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical", "10-pin IDC Front Phones/Vol",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(5)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(5)], 12.7)

    for idx_p, pn in enumerate(["+18V_RAW", "-18V_RAW", "+5V_DIG", "AGND", "DGND"]):
        b.place_pwr_flag(pn, 30 + idx_p * 38, 22)

    # Rear single row flush to Y=0 (Neutrik NRJ6HF body front at +0.25mm): DC In + 5 Audio TRS jacks
    # Balanced TRS Inputs J1/J2 use 10R // 100nF RF ground-lift on Sleeve to break multi-rack AGND hum loops
    # Move J_DC_IN to Y=24.0 so front-left (X=0..34.4, Y=0..18.6) stays clear for Weipu SP2112/P5 and ref clears HS1 (32.7mm)
    b.place("TERM_5P", "J_DC_IN", "DC_IN_+-18V_+5V", 45, 70, {"1":"+18V_RAW","2":"AGND","3":"-18V_RAW","4":"+5V_DIG","5":"DGND"}, (28.0, 24.0, 180.0))
    b.place("JACK_TRS", "J1", "AUDIO_LINK_IN_U", 45, 160, {"T":"IN_U_HOT","R":"IN_U_COLD","S":"IN_U_SHLD"}, (37.0, 17.20, 90.0), nc_pins=["TN","RN","SN"])
    b.place("JACK_TRS", "J2", "AUDIO_LINK_IN_L", 45, 200, {"T":"IN_L_HOT","R":"IN_L_COLD","S":"IN_L_SHLD"}, (54.0, 17.20, 90.0), nc_pins=["TN","RN","SN"])
    b.place("JACK_TRS", "J3", "UPPER_OUT_TRS", 45, 240, {"T":"UP_HOT_J","R":"UP_COLD_J","S":"AGND"}, (71.0, 17.20, 90.0), nc_pins=["TN","RN","SN"])
    b.place("JACK_TRS", "J4", "LOWER_OUT_TRS", 45, 280, {"T":"LO_HOT_J","R":"LO_COLD_J","S":"AGND"}, (88.0, 17.20, 90.0), nc_pins=["TN","RN","SN"])
    b.place("JACK_TRS", "J5", "MIX_OUT_TRS", 45, 320, {"T":"MIX_HOT_J","R":"MIX_COLD_J","S":"AGND"}, (105.0, 17.20, 90.0), nc_pins=["TN","RN","SN"])

    # Local +/-15V low-current linear post-regulation (floating FK224 + Sil-Pad kit)
    r_i, c_i, d_i = 2, 1, 1
    b.place("R_0805", f"R{r_i}", "10R_1%", 125, 170, {"1":"IN_U_SHLD","2":"AGND"}, anchor=(37.0, 28.0)); r_i += 1
    b.place("C_0603", f"C{c_i}", "100nF", 125, 185, {"1":"IN_U_SHLD","2":"AGND"}, anchor=(37.0, 28.0)); c_i += 1
    b.place("R_0805", f"R{r_i}", "10R_1%", 125, 210, {"1":"IN_L_SHLD","2":"AGND"}, anchor=(54.0, 28.0)); r_i += 1
    b.place("C_0603", f"C{c_i}", "100nF", 125, 225, {"1":"IN_L_SHLD","2":"AGND"}, anchor=(54.0, 28.0)); c_i += 1
    b.place("LM317", "U1", "LM317T_+15V", 125, 70, {"3":"+18V_RAW","1":"ADJ_P","2":"+15V_A"}, (16.0, 46.0, 0.0))
    b.place("HS_FK224", "HS1", "FK224_SILPAD_U1", 175, 70, {}, (30.44, 40.5, 180.0), nc_pins=["1"])
    b.place("LM337", "U2", "LM337T_-15V", 125, 130, {"2":"-18V_RAW","1":"ADJ_N","3":"-15V_A"}, (16.0, 68.0, 0.0))
    b.place("HS_FK224", "HS2", "FK224_SILPAD_U2", 175, 130, {}, (30.44, 62.5, 180.0), nc_pins=["1"])
    for net_r, adj, ap in [("+15V_A","ADJ_P",(22.0,48.0)),("-15V_A","ADJ_N",(22.0,68.0))]:
        b.place("R_0805", f"R{r_i}", "121R_1%", 230, 60 if adj=="ADJ_P" else 120, {"1":net_r,"2":adj}, anchor=ap); r_i += 1
        b.place("R_0805", f"R{r_i}", "1k33_1%", 230, 75 if adj=="ADJ_P" else 135, {"1":adj,"2":"AGND"}, anchor=ap); r_i += 1
        b.place("C_10u_ADJ", f"C{c_i}", "10uF_25V", 280, 60 if adj=="ADJ_P" else 120,
                {"1":adj,"2":"AGND"} if adj=="ADJ_P" else {"1":"AGND","2":adj}, anchor=ap); c_i += 1
        b.place("C_BULK", f"C{c_i}", "47uF_25V", 280, 75 if adj=="ADJ_P" else 135, {"1":net_r if adj=="ADJ_P" else "AGND","2":"AGND" if adj=="ADJ_P" else net_r}, anchor=ap); c_i += 1
    b.place("D_1N4004", f"D{d_i}", "1N4004", 335, 65, {"1":"+18V_RAW","2":"+15V_A"}, anchor=(22.0,48.0)); d_i += 1
    b.place("D_1N4004", f"D{d_i}", "1N4004", 335, 125, {"1":"-15V_A","2":"-18V_RAW"}, anchor=(22.0,68.0)); d_i += 1
    # Local input decoupling caps on +/-18V_RAW at LM317T/LM337T inputs (prevents regulator oscillation)
    b.place("C_0603", f"C{c_i}", "100nF", 335, 45, {"1":"+18V_RAW","2":"AGND"}, anchor=(16.0, 44.0)); c_i += 1
    b.place("C_0603", f"C{c_i}", "100nF", 335, 145, {"1":"-18V_RAW","2":"AGND"}, anchor=(16.0, 66.0)); c_i += 1
    b.place("C_10u_ADJ", f"C{c_i}", "10uF_25V", 385, 45, {"1":"+18V_RAW","2":"AGND"}, anchor=(38.0, 50.0)); c_i += 1
    b.place("C_10u_ADJ", f"C{c_i}", "10uF_25V", 385, 145, {"1":"AGND","2":"-18V_RAW"}, anchor=(14.0, 74.0)); c_i += 1

    # Audio stages: U3 Diff RX -> U4 Bal Inverting U/L (IN+=AGND) -> U5 Mix -> U6 Phones
    b.place("NE5532", "U3", "NE5532_LINK_RX", 175, 210, {"3":"RX_U_P","2":"RX_U_N","1":"UP_PRE","5":"RX_L_P","6":"RX_L_N","7":"LO_PRE","8":"+15V_A","4":"-15V_A"}, (48.0, 48.0, 0.0))
    b.place("NE5532", "U4", "NE5532_BAL_OUT", 175, 270, {"3":"AGND","2":"UP_COLD_N","1":"UP_COLD","5":"AGND","6":"LO_COLD_N","7":"LO_COLD","8":"+15V_A","4":"-15V_A"}, (66.0, 48.0, 0.0))
    b.place("NE5532", "U5", "NE5532_MIX", 175, 330, {"3":"AGND","2":"SUM_MIX","1":"MIX_HOT","5":"AGND","6":"MIX_COLD_N","7":"MIX_COLD","8":"+15V_A","4":"-15V_A"}, (84.0, 48.0, 0.0))
    b.place("NE5532", "U6", "NE5532_PHONES", 175, 390, {"3":"UP_VOL_RET","2":"PHN_L","1":"PHN_L","5":"LO_VOL_RET","6":"PHN_R","7":"PHN_R","8":"+15V_A","4":"-15V_A"}, (102.0, 48.0, 0.0))

    audio_rs = [
        ("IN_U_HOT","RX_U_P","10k"),("RX_U_P","AGND","10k"),("IN_U_COLD","RX_U_N","10k"),("RX_U_N","UP_PRE","10k"),
        ("IN_L_HOT","RX_L_P","10k"),("RX_L_P","AGND","10k"),("IN_L_COLD","RX_L_N","10k"),("RX_L_N","LO_PRE","10k"),
        ("UP_VOL_RET","UP_COLD_N","10k"),("UP_COLD_N","UP_COLD","10k"),("LO_VOL_RET","LO_COLD_N","10k"),("LO_COLD_N","LO_COLD","10k"),
        ("UP_VOL_RET","SUM_MIX","10k"),("LO_VOL_RET","SUM_MIX","10k"),("SUM_MIX","MIX_HOT","10k"),
        ("MIX_HOT","MIX_COLD_N","10k"),("MIX_COLD_N","MIX_COLD","10k"),
        ("UP_VOL_RET","UP_HOT_J","100R"),("UP_COLD","UP_COLD_J","100R"),
        ("LO_VOL_RET","LO_HOT_J","100R"),("LO_COLD","LO_COLD_J","100R"),
        ("MIX_HOT","MIX_HOT_J","100R"),("MIX_COLD","MIX_COLD_J","100R"),
        ("PHN_L","PHN_L_J","47R"),("PHN_R","PHN_R_J","47R"),
    ]
    for k_r, (n1, n2, val) in enumerate(audio_rs):
        b.place("R_0603", f"R{r_i}", val, 265 + (k_r // 13) * 58, 200 + (k_r % 13) * 14, {"1":n1,"2":n2}, anchor=(72.0, 62.0)); r_i += 1
    for ic_x in (48.0, 66.0, 84.0, 102.0):
        b.place("C_0603", f"C{c_i}", "100nF", 390, 200 + c_i * 10, {"1":"+15V_A","2":"AGND"}, anchor=(ic_x, 48.0)); c_i += 1
        b.place("C_0603", f"C{c_i}", "100nF", 445, 200 + (c_i - 1) * 10, {"1":"-15V_A","2":"AGND"}, anchor=(ic_x, 48.0)); c_i += 1

    b.place("TERM_2P", "J_5V_OUT", "TO_LOGIC_CPU_J_PWR", 390, 360, {"1":"+5V_DIG","2":"DGND"}, (20.0, 84.0, 0.0))
    b.place("HDR_2x05", "J_FRONT_AUDIO", "TO_1U_FRONT_VOL_PHONES", 390, 420, {
        "1":"UP_PRE","2":"UP_VOL_RET","3":"LO_PRE","4":"LO_VOL_RET","5":"AGND",
        "6":"PHN_L_J","7":"PHN_R_J","8":"AGND","9":"AGND","10":"AGND",
    }, (92.0, 78.0, 0.0))

    b.custom_zones = [
        ("AGND",   pcbnew.In1_Cu,  0.8, 0.8, 127.2, 74.0),
        ("DGND",   pcbnew.In1_Cu,  0.8, 75.5, 42.0, 94.2),
        ("+15V_A", pcbnew.In2_Cu,  0.8, 0.8,  63.0, 74.0),
        ("-15V_A", pcbnew.In2_Cu, 64.0, 0.8, 127.2, 74.0),
        ("+5V_DIG",pcbnew.In2_Cu,  0.8, 75.5, 42.0, 94.2),
    ]
    b.build("A1")


# ==============================================================================
# 4. JP8_Rack_PSU_Dist (185 x 155 mm, 2-Layer 2oz Cu, High-Current 5x Star Outputs)
# ==============================================================================
def build_psu_dist():
    b = RackBoardProject(
        "JP8_Rack_PSU_Dist",
        "Roland Jupiter-8 Expander — 2U Central Star PSU Distribution Rev 3.2 (185 x 155 mm)",
        "MeanWell +/-19.0V +5V High-Current Star Trunk (MKDS-3) + 35V Snubber + 5A Star GND + 5x Fused Outputs",
        185.0, 155.0, layers=2
    )
    b.add_std_helpers()
    b.pwr_nets = {
        "+18V_RAW", "-18V_RAW", "+5V_DIG", "AGND", "DGND", "SNUB_P", "SNUB_N",
        "OUT0_P18", "OUT0_N18", "OUT0_P5",
        "OUT1_P18", "OUT1_N18", "OUT1_P5",
        "OUT2_P18", "OUT2_N18", "OUT2_P5",
        "OUT3_P18", "OUT3_N18", "OUT3_P5",
        "OUT4_P18", "OUT4_N18", "OUT4_P5",
    }

    b.add_box("TERM_3P_HC", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-3-3-5.08_1x03_P5.08mm_Horizontal",
              "3-pin High-Current 24A +/-18V MeanWell In", [("1","+18V","passive"),("2","AGND","passive"),("3","-18V","passive")], [], 12.7)
    b.add_box("TERM_2P_HC", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-3-2-5.08_1x02_P5.08mm_Horizontal",
              "2-pin High-Current 24A +5V MeanWell In", [("1","+5V","passive"),("2","DGND","passive")], [], 12.7)
    b.add_box("TERM_5P", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-5-5.08_1x05_P5.08mm_Horizontal",
              "5-pin Star DC Output +/-18V +5V", [("1","+18V","passive"),("2","AGND","passive"),("3","-18V","passive"),("4","+5V","passive"),("5","DGND","passive")], [], 12.7)
    b.add_box("FUSE_5x20", "F", "Fuse:Fuseholder_Clip-5x20mm_Littelfuse_111_Inline_P20.00x5.00mm_D1.05mm_Horizontal",
              "5x20mm DC Output Fuse", [("1","1","passive")], [("2","2","passive")], 10.16)
    b.add_box("C_470u", "C", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm", "470uF 35V Low-ESR", [("1","+","passive")], [("2","-","passive")], 10.16)
    b.add_box("C_2200u", "C", "Capacitor_THT:CP_Radial_D12.5mm_P5.00mm", "2200uF 35V Snubber Cap", [("1","+","passive")], [("2","-","passive")], 10.16)
    b.add_2pin("R_1W", "R", "Resistor_THT:R_Axial_DIN0411_L9.9mm_D3.6mm_P12.70mm_Horizontal", "1R 1W Damping / 5A Star Link")
    b.add_box("LED_0603", "D", "LED_SMD:LED_0603_1608Metric", "Rail Status LED", [("1","K","passive")], [("2","A","passive")], 10.16)

    for idx_p, pn in enumerate(["+18V_RAW", "-18V_RAW", "+5V_DIG", "AGND", "DGND"]):
        b.place_pwr_flag(pn, 30 + idx_p * 38, 22)

    b.place("TERM_3P_HC", "J_IN_18V", "FROM_2x_LRS150_18", 45, 70, {"1":"+18V_RAW","2":"AGND","3":"-18V_RAW"}, (14.0, 34.0, 90.0))
    b.place("TERM_2P_HC", "J_IN_5V", "FROM_LRS50_5", 45, 115, {"1":"+5V_DIG","2":"DGND"}, (14.0, 134.0, 90.0))
    # Heavy-duty THT 0R wire bridge straddling AGND/DGND split at Y=99..101mm (Pin1=107mm DGND, Pin2=94.3mm AGND)
    b.place("R_1W", "R1", "0R_STAR_LINK_5A", 45, 160, {"1":"AGND","2":"DGND"}, (22.0, 107.0, 90.0))

    # Direct Bulk Filter + 730Hz Snubbers (35V rated, zero common-trunk choke bottleneck)
    b.place("C_470u", "C1", "470uF_35V", 110, 60, {"1":"+18V_RAW","2":"AGND"}, (36.0, 22.0, 0.0))
    b.place("C_470u", "C2", "470uF_35V", 165, 60, {"1":"+18V_RAW","2":"AGND"}, (52.0, 22.0, 0.0))
    b.place("R_1W", "R2", "1R_1W", 220, 60, {"1":"+18V_RAW","2":"SNUB_P"}, (68.0, 22.0, 0.0))
    b.place("C_2200u", "C3", "2200uF_35V", 280, 60, {"1":"SNUB_P","2":"AGND"}, (52.0, 42.0, 0.0))

    b.place("C_470u", "C4", "470uF_35V", 110, 115, {"1":"AGND","2":"-18V_RAW"}, (36.0, 82.0, 0.0))
    b.place("C_470u", "C5", "470uF_35V", 165, 115, {"1":"AGND","2":"-18V_RAW"}, (52.0, 82.0, 0.0))
    b.place("R_1W", "R3", "1R_1W", 220, 115, {"1":"AGND","2":"SNUB_N"}, (68.0, 82.0, 0.0))
    b.place("C_2200u", "C6", "2200uF_35V", 280, 115, {"1":"SNUB_N","2":"-18V_RAW"}, (52.0, 62.0, 0.0))

    # 3 Rail Status LEDs (3k9_1% limits +/-19V dissipation to 74 mW in 0805)
    for k_l, (lnet, lgnd, ly, lval) in enumerate([("+18V_RAW","AGND",16.0,"3k9_1%"),("-18V_RAW","AGND",50.0,"3k9_1%"),("+5V_DIG","DGND",134.0,"470R_1%")]):
        b.place("R_0805", f"R{4+k_l}", lval, 355, 160 + k_l * 26, {"1":lnet if lnet!="-18V_RAW" else lgnd,"2":f"LED_A_{k_l}"}, anchor=(82.0, ly))
        b.place("LED_0603", f"D{1+k_l}", f"LED_{lnet}", 415, 160 + k_l * 26, {"2":f"LED_A_{k_l}","1":lgnd if lnet!="-18V_RAW" else lnet}, anchor=(88.0, ly))

    # 5x Fused Star DC Outputs aligned cleanly in right-hand column (X=170) with >=33mm clearance to F1..F15 (X=118)
    outs = [
        ("J_OUT_LOGIC", "TO_LOGIC_1U", 170.0,  28.0, 118.0, "T1A", "T2A"),
        ("J_OUT_V1",    "TO_VOICE_1",  170.0,  56.0, 118.0, "T4A", "T2A"),
        ("J_OUT_V2",    "TO_VOICE_2",  170.0,  84.0, 118.0, "T4A", "T2A"),
        ("J_OUT_V3",    "TO_VOICE_3",  170.0, 112.0, 118.0, "T4A", "T2A"),
        ("J_OUT_V4",    "TO_VOICE_4",  170.0, 140.0, 118.0, "T4A", "T2A"),
    ]
    f_idx = 1
    for idx_o, (jref, jval, tx, ty, fx, f_ana, f_dig) in enumerate(outs):
        sy_o = 230 + idx_o * 65
        np_n = f"OUT{idx_o}_P18"
        nn_n = f"OUT{idx_o}_N18"
        n5_n = f"OUT{idx_o}_P5"
        b.place("FUSE_5x20", f"F{f_idx}", f"{f_ana}_+18V", 45, sy_o - 14, {"1":"+18V_RAW","2":np_n}, (fx, ty - 19.0, 0.0)); f_idx += 1
        b.place("FUSE_5x20", f"F{f_idx}", f"{f_ana}_-18V", 110, sy_o - 14, {"1":"-18V_RAW","2":nn_n}, (fx, ty - 10.5, 0.0)); f_idx += 1
        b.place("FUSE_5x20", f"F{f_idx}", f"{f_dig}_+5V", 175, sy_o - 14, {"1":"+5V_DIG","2":n5_n}, (fx, ty - 2.0, 0.0)); f_idx += 1
        b.place("TERM_5P", jref, jval, 260, sy_o, {"1":np_n,"2":"AGND","3":nn_n,"4":n5_n,"5":"DGND"}, (tx, ty, 90.0))

    b.custom_zones = [("AGND", pcbnew.B_Cu, 0.8, 0.8, 184.2, 99.0), ("DGND", pcbnew.B_Cu, 0.8, 101.0, 184.2, 154.2)]
    b.build("A1")


# ==============================================================================
# 5. JP8_Rack_1U_Front (95 x 36 mm, 2-Layer, Vertical Front Controls + Rear IDC)
# ==============================================================================
def build_1u_front():
    b = RackBoardProject(
        "JP8_Rack_1U_Front",
        "Roland Jupiter-8 Expander — 1U Front Panel Vol, Phones & Status LEDs Rev 3.0 (95 x 36 mm)",
        "Vertical Front (+Z) Phones TRS + RK097 10kA Master Vol + 4x 3mm LEDs; Rear (B.Cu -Z) IDC Ribbons",
        95.0, 36.0, layers=2
    )
    b.add_std_helpers()
    b.pwr_nets = {"+3V3_DIG", "AGND", "DGND"}

    write_custom_tht_fp(b.fp_dir, b.models_dir, "Pot_RK097_Dual_10KA", 14.4, 12.0, 14.0,
                        [("1", -2.5, -2.5, 1.8, 1.0), ("2", 0.0, -2.5, 1.8, 1.0), ("3", 2.5, -2.5, 1.8, 1.0),
                         ("4", -2.5,  2.5, 1.8, 1.0), ("5", 0.0,  2.5, 1.8, 1.0), ("6", 2.5,  2.5, 1.8, 1.0),
                         ("M1", -5.2, 0.0, 2.8, 1.8), ("M2", 5.2, 0.0, 2.8, 1.8)],
                        (0.18, 0.45, 0.25), "Alps RK097 Dual 10kA Vertical (+Z)", pin1_dot=(-4.80, -2.50))

    b.add_box("JACK_TRS", "J", "Connector_Audio:Jack_6.35mm_Neutrik_NJ3FD-V_Vertical", "Neutrik NJ3FD-V Vertical Stereo Phones Jack", [("T","TIP","passive"),("R","RING","passive"),("S","SLEEVE","passive")], [], 15.24)
    b.add_box("POT_DUAL", "RV", "JP8_Rack_1U_Front:Pot_RK097_Dual_10KA", "10kA Dual-Gang Master Volume",
              [("1","CCW_A","passive"),("2","W_A","passive"),("3","CW_A","passive"),("M1","MTG1","no_connect")],
              [("4","CCW_B","passive"),("5","W_B","passive"),("6","CW_B","passive"),("M2","MTG2","no_connect")], 15.24)
    b.add_box("LED_3MM", "D", "LED_THT:LED_D3.0mm", "3mm Panel Status LED", [("2","A","passive")], [("1","K","passive")], 10.16)
    b.add_box("HDR_2x05", "J", "Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical", "10-pin Shrouded IDC (B.Cu Rear)",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(5)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(5)], 12.7)

    for idx_p, pn in enumerate(["+3V3_DIG", "AGND", "DGND"]):
        b.place_pwr_flag(pn, 25 + idx_p * 38, 20)

    # All user-facing components exit +Z toward front 1U panel bezel
    b.place("JACK_TRS", "J_PHONES", "PHONES_OUT_TRS", 45, 70, {"T":"PHN_L_J","R":"PHN_R_J","S":"AGND"}, (15.0, 8.5, 0.0))
    b.place("POT_DUAL", "RV1", "10kA_MASTER_VOL", 45, 135, {
        "3":"UP_PRE","2":"UP_VOL_RET","1":"AGND",
        "6":"LO_PRE","5":"LO_VOL_RET","4":"AGND",
    }, (39.5, 14.0, 0.0), nc_pins=["M1","M2"])

    for k_d, (lnm, lnet, lx) in enumerate([("PWR","LED_PWR",55.0),("MIDI","LED_MIDI",63.0),("ACT","LED_VOICE_ACT",71.0),("TUNE","LED_TUNE",79.0)]):
        b.place("LED_3MM", f"D{k_d+1}", f"LED_{lnm}", 145 + k_d * 48, 75, {"2":lnet,"1":"DGND"}, (lx, 14.0, 0.0))

    # Rear-entry IDC headers mounted on B.Cu (-Z inside 1U chassis)
    b.place("HDR_2x05", "J_AUDIO", "TO_LOGIC_AUDIO_J_FRONT", 155, 160, {
        "1":"UP_PRE","2":"UP_VOL_RET","3":"LO_PRE","4":"LO_VOL_RET","5":"AGND",
        "6":"PHN_L_J","7":"PHN_R_J","8":"AGND","9":"AGND","10":"AGND",
    }, (24.0, 29.0, 90.0), flip=True)
    b.place("HDR_2x05", "J_LED", "TO_LOGIC_CPU_J_FRONT", 265, 160, {
        "1":"LED_PWR","2":"LED_MIDI","3":"LED_VOICE_ACT","4":"LED_TUNE",
        "5":"+3V3_DIG","6":"DGND","7":"+3V3_DIG","8":"DGND",
    }, (66.0, 27.5, 90.0), nc_pins=["9","10"], flip=True)

    b.custom_zones = [("AGND", pcbnew.B_Cu, 0.8, 0.8, 45.0, 35.2), ("DGND", pcbnew.B_Cu, 46.5, 0.8, 94.2, 35.2)]
    b.build("A1")


if __name__ == "__main__":
    import argparse as _ap
    _p = _ap.ArgumentParser()
    _p.add_argument("--with-psu-front", action="store_true")
    _args = _p.parse_args()
    build_logic_cpu()
    build_logic_io()
    build_logic_audio()
    if _args.with_psu_front:
        build_psu_dist()
        build_1u_front()
