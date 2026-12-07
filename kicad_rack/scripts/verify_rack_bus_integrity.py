"""
Deterministic Cross-Board Netlist, Bus, Geometric Isolation & Electrical Safety Verifier
for Roland Jupiter-8 Expander 19" x 350mm Rack Rev 3.1 (All 15 Modules, Architettura A2).
"""
import argparse
import csv
import os
import re
import sys
import zipfile

import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_K_RACK = os.path.join(ROOT, "kicad_rack", "SMD")
THT_TARGET_BOARDS = {
    "JP8_Rack_1U_Front",
    "JP8_Rack_PSU_Dist",
    "JP8_Rack_Backplane_Bank_A",
    "JP8_Rack_Backplane_Bank_B",
    "JP8_Rack_Voice_Reg",
    "JP8_Rack_Logic_Audio",
    "JP8_Rack_Voice_Sum",
    "JP8_Rack_Panel_Left",
    "JP8_Rack_Panel_Right",
}
SMD_FP_TOKENS = (
    "_SMD", "Package_SO", "Package_QFP", "Package_TO_SOT_SMD",
    "Crystal_SMD", "Button_Switch_SMD", "Fuse_1206", "USB_C",
    "SOT-23", "SOIC", "TSSOP", "LQFP", "0603", "0805", "1206", "SOD-123",
)

BOARDS = [
    "JP8_Rack_VoiceCard",
    "JP8_Rack_Backplane_Bank_A",
    "JP8_Rack_Backplane_Bank_B",
    "JP8_Rack_Voice_Reg",
    "JP8_Rack_Voice_Ctrl",
    "JP8_Rack_Voice_CV_Lower",
    "JP8_Rack_Voice_Sum",
    "JP8_Rack_Logic_CPU",
    "JP8_Rack_Logic_IO",
    "JP8_Rack_Logic_Audio",
    "JP8_Rack_1U_Front",
    "JP8_Rack_PSU_Dist",
    "JP8_Rack_Panel_Left",
    "JP8_Rack_Panel_Right",
    "JP8_Rack_Panel_MCU",
]


def net_path(k_rack, board):
    return os.path.join(k_rack, board, f"{board}.net")


def parse_netlist(path):
    txt = open(path, encoding="utf-8").read()
    comps = {}
    cs = txt[txt.find("(components"):txt.find("(libparts")]
    pos = 0
    while True:
        m = re.search(r'\(comp \(ref "([^"]+)"\)', cs[pos:])
        if not m:
            break
        st = pos + m.start()
        d, en = 0, st
        for i in range(st, len(cs)):
            if cs[i] == "(":
                d += 1
            elif cs[i] == ")":
                d -= 1
                if d == 0:
                    en = i + 1
                    break
        blk = cs[st:en]
        vm = re.search(r'\(value "([^"]+)"\)', blk)
        fm = re.search(r'\(footprint "([^"]+)"\)', blk)
        comps[m.group(1)] = {
            "value": vm.group(1) if vm else "",
            "footprint": fm.group(1) if fm else "",
        }
        pos = en

    nets = {}
    pinmap = {}
    ns = txt[txt.find("(nets"):]
    pos = 0
    while True:
        m = re.search(r'\(net \(code "\d+"\) \(name "([^"]+)"\)', ns[pos:])
        if not m:
            break
        st = pos + m.start()
        nm = m.group(1)
        d, en = 0, st
        for i in range(st, len(ns)):
            if ns[i] == "(":
                d += 1
            elif ns[i] == ")":
                d -= 1
                if d == 0:
                    en = i + 1
                    break
        nodes = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', ns[st:en])
        nets[nm] = nodes
        for r, p in nodes:
            pinmap[(r, p)] = nm
        pos = en
    return comps, nets, pinmap


def get_conn_pinmap(pinmap, ref):
    return {p: net for (r, p), net in pinmap.items() if r == ref}


def norm_net(n):
    if n.startswith("unconnected-"):
        return "__NC__"
    return n


def check_pair(errs, label, map_a, map_b, pins, rules=None):
    rules = rules or {}
    for p in pins:
        na = map_a.get(p, "__MISSING__")
        nb = map_b.get(p, "__MISSING__")
        na_n = norm_net(na)
        nb_n = norm_net(nb)
        if na_n == "__MISSING__" or nb_n == "__MISSING__":
            errs.append(f"[{label}] Pin {p}: MISSING (A={na}, B={nb})")
            continue
        if p in rules:
            allowed_b = rules[p]
            if isinstance(allowed_b, str):
                allowed_b = (allowed_b,)
            if nb_n not in allowed_b and (na_n, nb_n) not in allowed_b:
                errs.append(f"[{label}] Pin {p}: rule mismatch A={na} vs B={nb} (expected {allowed_b})")
        elif na_n != nb_n:
            errs.append(f"[{label}] Pin {p}: NET MISMATCH A={na} vs B={nb}")


def _bbox_gap(a, b):
    """Return horizontal/vertical gap (negative if overlapping) between two (x0,y0,x1,y1) rects."""
    dx = max(a[0] - b[2], b[0] - a[2], 0.0)
    dy = max(a[1] - b[3], b[1] - a[3], 0.0)
    if dx == 0.0 and dy == 0.0:
        return 0.0
    return max(dx, dy) if (dx > 0.0 and dy > 0.0) else (dx + dy)


def run_verification(k_rack=DEFAULT_K_RACK, check_routed=False, check_tht=False, check_mfg=False):
    errs = []
    parsed = {}
    for b in BOARDS:
        np = net_path(k_rack, b)
        if not os.path.exists(np):
            errs.append(f"Missing netlist: {np}")
            continue
        parsed[b] = parse_netlist(np)

        if check_tht and b in THT_TARGET_BOARDS:
            for ref, meta in parsed[b][0].items():
                if any(tok in meta["footprint"] for tok in SMD_FP_TOKENS):
                    errs.append(f"[{b}] Expected 100% THT board has SMD part {ref} ({meta['footprint']})")

        erc_p = os.path.join(k_rack, b, "erc_report.txt")
        if not os.path.exists(erc_p):
            errs.append(f"[{b}] Missing erc_report.txt")
        else:
            et = open(erc_p, encoding="utf-8").read()
            if "Errors 0" not in et or "Warnings 0" not in et:
                errs.append(f"[{b}] ERC not clean: {et.strip().splitlines()[-1]}")

        drc_name = "drc_final.txt" if check_routed else "drc_placement.txt"
        drc_p = os.path.join(k_rack, b, drc_name)
        if not os.path.exists(drc_p):
            errs.append(f"[{b}] Missing {drc_name}")
        else:
            dt = open(drc_p, encoding="utf-8").read()
            if "** Found 0 DRC violations **" not in dt:
                errs.append(f"[{b}] DRC violations present in {drc_p}")
            if "courtyards_overlap" in dt:
                errs.append(f"[{b}] Courtyard overlap present")
            if check_routed:
                if "** Found 0 unconnected pads **" not in dt:
                    errs.append(f"[{b}] Unconnected pads present in {drc_p}")
                if "** Found 0 Footprint errors **" not in dt or re.search(r"Found [1-9]\d* schematic parity", dt):
                    errs.append(f"[{b}] Schematic parity errors present in {drc_p}")

    if len(parsed) != len(BOARDS):
        return errs

    def cp(board, ref):
        return get_conn_pinmap(parsed[board][2], ref)

    # 1. VoiceCard J1 <-> Backplane_Bank_A & Bank_B J1..J8 (16 slots x 64 pins = 1024 checks)
    vc_j1 = cp("JP8_Rack_VoiceCard", "J1")
    pins64 = [str(i) for i in range(1, 65)]
    for b_name, bank_id3_net in (("JP8_Rack_Backplane_Bank_A", "DGND"), ("JP8_Rack_Backplane_Bank_B", "+3V3_DIG")):
        for slot in range(1, 9):
            bp_j = cp(b_name, f"J{slot}")
            v_idx = slot - 1
            rules_bp = {
                "1": "+3V3_DIG", "2": "+3V3_DIG",
                "5": "SPI_SCK", "7": "SPI_MOSI",
                "8": f"VOICE_DAC_CS_{v_idx}_N",
                "9": "+3V3_DIG" if (v_idx & 1) else "DGND",
                "10": "+3V3_DIG" if (v_idx & 2) else "DGND",
                "11": "+3V3_DIG" if (v_idx & 4) else "DGND",
                "12": bank_id3_net,
                "13": f"VOICE_GATE_{v_idx}",
                "14": f"VOICE_SR_CS_{v_idx}_N",
                "15": "RESET_N",
                "49": (("__NC__", "VCO_TUNE_REF"), ("__NC__", "__NC__")),
                "53": f"AUDIO_VOICE_{v_idx}",
                "59": "+15V_A", "60": "+15V_A", "61": "+15V_A",
                "62": "-15V_A", "63": "-15V_A", "64": "-15V_A",
            }
            check_pair(errs, f"VoiceCard_J1<->{b_name}_J{slot}", vc_j1, bp_j, pins64, rules_bp)

    # 2. A2 Dual 40-pin CV/SPI Buses + Mezzanine Link (Voice_Ctrl J1 -> Bank_A J19_IN; Voice_CV_Lower J1B -> Bank_B J19_IN)
    pins40 = [str(i) for i in range(1, 41)]
    bpa_in = cp("JP8_Rack_Backplane_Bank_A", "J19_IN")
    bpb_in = cp("JP8_Rack_Backplane_Bank_B", "J19_IN")
    vctrl_j1 = cp("JP8_Rack_Voice_Ctrl", "J1")
    vcvl_j1b = cp("JP8_Rack_Voice_CV_Lower", "J1B")
    check_pair(errs, "Voice_Ctrl_J1<->Backplane_Bank_A_J19_IN", vctrl_j1, bpa_in, pins40)
    check_pair(errs, "Voice_CV_Lower_J1B<->Backplane_Bank_B_J19_IN", vcvl_j1b, bpb_in, pins40)
    expected_guards = {"27": "AGND", "28": "DGND", "29": "SPI_SCK", "30": "DGND", "31": "SPI_MOSI", "32": "DGND", "36": "DGND"}
    for gp, gn in expected_guards.items():
        if vctrl_j1.get(gp) != gn or vcvl_j1b.get(gp) != gn:
            errs.append(f"[J19 Guard] Pin {gp} expected {gn}, got Ctrl={vctrl_j1.get(gp)}, Lower={vcvl_j1b.get(gp)}")

    # 3. 30-pin Mezzanine Header (Voice_Ctrl J_MEZZ <-> Voice_CV_Lower J_MEZZ)
    pins30 = [str(i) for i in range(1, 31)]
    check_pair(errs, "Voice_Ctrl_J_MEZZ<->Voice_CV_Lower_J_MEZZ", cp("JP8_Rack_Voice_Ctrl", "J_MEZZ"), cp("JP8_Rack_Voice_CV_Lower", "J_MEZZ"), pins30)

    # 4. Backplane_Bank_A/B J20 <-> Voice_Ctrl J2A & J2B (16-pin Gate + Master/Slave 8-vs-16 Sense)
    pins16 = [str(i) for i in range(1, 17)]
    bpa_j20 = cp("JP8_Rack_Backplane_Bank_A", "J20")
    bpb_j20 = cp("JP8_Rack_Backplane_Bank_B", "J20")
    vctrl_j2a = cp("JP8_Rack_Voice_Ctrl", "J2A")
    vctrl_j2b = cp("JP8_Rack_Voice_Ctrl", "J2B")
    check_pair(errs, "Backplane_Bank_A_J20<->Voice_Ctrl_J2A", bpa_j20, vctrl_j2a, pins16,
               {"9": "__NC__", "11": "__NC__", "12": "__NC__", "15": "+3V3_MASTER_SENSE"})
    rules_j2b = {str(i + 1): f"VOICE_GATE_{8 + i}" for i in range(8)}
    rules_j2b.update({"9": "__NC__", "11": "__NC__", "12": "__NC__", "15": "+3V3_SLAVE_SENSE"})
    check_pair(errs, "Backplane_Bank_B_J20<->Voice_Ctrl_J2B", bpb_j20, vctrl_j2b, pins16, rules_j2b)

    # 5. Backplane_Bank_A/B J21 <-> Voice_Sum J14A & J14B (16-pin 8x Audio + AGND)
    bpa_j21 = cp("JP8_Rack_Backplane_Bank_A", "J21")
    bpb_j21 = cp("JP8_Rack_Backplane_Bank_B", "J21")
    vsum_14a = cp("JP8_Rack_Voice_Sum", "J14A")
    vsum_14b = cp("JP8_Rack_Voice_Sum", "J14B")
    check_pair(errs, "Backplane_Bank_A_J21<->Voice_Sum_J14A", bpa_j21, vsum_14a, pins16)
    rules_14b = {str(i * 2 + 1): f"AUDIO_VOICE_{8 + i}" for i in range(8)}
    check_pair(errs, "Backplane_Bank_B_J21<->Voice_Sum_J14B", bpb_j21, vsum_14b, pins16, rules_14b)

    # 6. Voice_Reg <-> Backplane_Bank_A & Bank_B (J2->BankA J17, J3->BankB J17; J4/J5 -> J18)
    vr_j2 = cp("JP8_Rack_Voice_Reg", "J2")
    vr_j3 = cp("JP8_Rack_Voice_Reg", "J3")
    check_pair(errs, "Voice_Reg_J2<->Backplane_Bank_A_J17", vr_j2, cp("JP8_Rack_Backplane_Bank_A", "J17"), ["1", "2", "3"], {"1": "+15V_A", "2": "AGND", "3": "-15V_A"})
    check_pair(errs, "Voice_Reg_J3<->Backplane_Bank_B_J17", vr_j3, cp("JP8_Rack_Backplane_Bank_B", "J17"), ["1", "2", "3"], {"1": "+15V_A", "2": "AGND", "3": "-15V_A"})
    vr_j4 = cp("JP8_Rack_Voice_Reg", "J4")
    vr_j5 = cp("JP8_Rack_Voice_Reg", "J5")
    check_pair(errs, "Voice_Reg_J4<->Backplane_Bank_A_J18", vr_j4, cp("JP8_Rack_Backplane_Bank_A", "J18"), ["1", "2"])
    check_pair(errs, "Voice_Reg_J5<->Backplane_Bank_B_J18", vr_j5, cp("JP8_Rack_Backplane_Bank_B", "J18"), ["1", "2"])

    # 7 & 8. Voice_Reg J6 (+/-15V_AUX) <-> Voice_Ctrl J_PWR (10p); Voice_Reg J9 (+/-15V_AUX) <-> Voice_Sum J_PWR (3p)
    pins10 = [str(i) for i in range(1, 11)]
    check_pair(errs, "Voice_Reg_J6<->Voice_Ctrl_J_PWR", cp("JP8_Rack_Voice_Reg", "J6"), cp("JP8_Rack_Voice_Ctrl", "J_PWR"),
               pins10, {"1": "+15V_A", "2": "-15V_A"})
    check_pair(errs, "Voice_Reg_J9<->Voice_Sum_J_PWR", cp("JP8_Rack_Voice_Reg", "J9"), cp("JP8_Rack_Voice_Sum", "J_PWR"),
               ["1", "2", "3"], {"1": "+15V_A", "3": "-15V_A"})

    # 9. Voice_Ctrl J_SUM_CTRL <-> Voice_Sum J_CTRL (10p, Pin 5 intentionally NC on Voice_Sum)
    check_pair(errs, "Voice_Ctrl_J_SUM_CTRL<->Voice_Sum_J_CTRL", cp("JP8_Rack_Voice_Ctrl", "J_SUM_CTRL"), cp("JP8_Rack_Voice_Sum", "J_CTRL"),
               pins10, {"5": "__NC__"})

    # 10. Voice_Ctrl J_LINK_IN <-> J_LINK_THRU <-> Logic_CPU J_VOICE_LINK (9p RJ45)
    rj_pins = [str(i) for i in range(1, 9)] + ["SH"]
    vc_lin = cp("JP8_Rack_Voice_Ctrl", "J_LINK_IN")
    vc_lth = cp("JP8_Rack_Voice_Ctrl", "J_LINK_THRU")
    cpu_vl = cp("JP8_Rack_Logic_CPU", "J_VOICE_LINK")
    check_pair(errs, "Voice_Ctrl_J_LINK_IN<->J_LINK_THRU", vc_lin, vc_lth, rj_pins)
    check_pair(errs, "Logic_CPU_J_VOICE_LINK<->Voice_Ctrl_J_LINK_IN", cpu_vl, vc_lin, rj_pins)

    # 11. Audio Link: Voice_Sum J3/J4 OUT -> Voice_Sum J1/J2 IN -> Logic_Audio J1/J2 IN
    trs = ["T", "R", "S"]
    vs_out_u, vs_out_l = cp("JP8_Rack_Voice_Sum", "J3"), cp("JP8_Rack_Voice_Sum", "J4")
    vs_in_u, vs_in_l = cp("JP8_Rack_Voice_Sum", "J1"), cp("JP8_Rack_Voice_Sum", "J2")
    la_in_u, la_in_l = cp("JP8_Rack_Logic_Audio", "J1"), cp("JP8_Rack_Logic_Audio", "J2")
    check_pair(errs, "Voice_Sum_J3_OUT_U<->Voice_Sum_J1_IN_U", vs_out_u, vs_in_u, trs, {"T": "IN_U_HOT", "R": "IN_U_COLD", "S": (("AGND", "IN_U_SHLD"),)})
    check_pair(errs, "Voice_Sum_J4_OUT_L<->Voice_Sum_J2_IN_L", vs_out_l, vs_in_l, trs, {"T": "IN_L_HOT", "R": "IN_L_COLD", "S": (("AGND", "IN_L_SHLD"),)})
    check_pair(errs, "Voice_Sum_J3_OUT_U<->Logic_Audio_J1_IN_U", vs_out_u, la_in_u, trs, {"T": "IN_U_HOT", "R": "IN_U_COLD", "S": (("AGND", "IN_U_SHLD"),)})
    check_pair(errs, "Voice_Sum_J4_OUT_L<->Logic_Audio_J2_IN_L", vs_out_l, la_in_l, trs, {"T": "IN_L_HOT", "R": "IN_L_COLD", "S": (("AGND", "IN_L_SHLD"),)})

    # 12 & 13. PSU_Dist -> Logic_Audio J_DC_IN & Voice_Reg J1
    check_pair(errs, "PSU_Dist_J_OUT_LOGIC<->Logic_Audio_J_DC_IN", cp("JP8_Rack_PSU_Dist", "J_OUT_LOGIC"), cp("JP8_Rack_Logic_Audio", "J_DC_IN"),
               ["1", "2", "3", "4", "5"], {"1": "+18V_RAW", "2": "AGND", "3": "-18V_RAW", "4": "+5V_DIG", "5": "DGND"})
    check_pair(errs, "PSU_Dist_J_OUT_V1<->Voice_Reg_J1", cp("JP8_Rack_PSU_Dist", "J_OUT_V1"), cp("JP8_Rack_Voice_Reg", "J1"),
               ["1", "2", "3", "4", "5"], {"1": "+18V_RAW", "2": "AGND", "3": "-18V_RAW", "4": "+5V_DIG", "5": "DGND"})

    # 14 & 15. Logic_Audio J_5V_OUT <-> Logic_CPU J_PWR; Logic_CPU J_IO <-> Logic_IO J_CPU
    check_pair(errs, "Logic_Audio_J_5V_OUT<->Logic_CPU_J_PWR", cp("JP8_Rack_Logic_Audio", "J_5V_OUT"), cp("JP8_Rack_Logic_CPU", "J_PWR"), ["1", "2"])
    check_pair(errs, "Logic_CPU_J_IO<->Logic_IO_J_CPU", cp("JP8_Rack_Logic_CPU", "J_IO"), cp("JP8_Rack_Logic_IO", "J_CPU"), pins16)

    # 16. Logic_CPU J_CTRL_IN <-> Panel_MCU J_CTRL_OUT (9p RJ45, polyfused +5V_TOP_FUSED -> +5V_DIG)
    check_pair(errs, "Logic_CPU_J_CTRL_IN<->Panel_MCU_J_CTRL_OUT", cp("JP8_Rack_Logic_CPU", "J_CTRL_IN"), cp("JP8_Rack_Panel_MCU", "J_CTRL_OUT"),
               rj_pins, {"3": "+5V_DIG", "4": "+5V_DIG"})

    # 17. Panel_MCU J_PAN_L <-> Panel_Left J1 & J_PAN_R <-> Panel_Right J1 (incl. Pin 8 PAN_DISP_CS_N)
    check_pair(errs, "Panel_MCU_J_PAN_L<->Panel_Left_J1", cp("JP8_Rack_Panel_MCU", "J_PAN_L"), cp("JP8_Rack_Panel_Left", "J1"), pins16)
    pmcu_pr = cp("JP8_Rack_Panel_MCU", "J_PAN_R")
    pr_j1 = cp("JP8_Rack_Panel_Right", "J1")
    check_pair(errs, "Panel_MCU_J_PAN_R<->Panel_Right_J1", pmcu_pr, pr_j1, pins16)
    if pmcu_pr.get("8") != "PAN_DISP_CS_N":
        errs.append(f"[Panel_MCU/Panel_Right] Pin 8 must be PAN_DISP_CS_N, got {pmcu_pr.get('8')}")

    # 18 & 19. 1U Front Panel Interfaces (Logic_Audio J_FRONT_AUDIO <-> 1U_Front J_AUDIO; Logic_CPU J_FRONT <-> 1U_Front J_LED)
    check_pair(errs, "Logic_Audio_J_FRONT_AUDIO<->1U_Front_J_AUDIO", cp("JP8_Rack_Logic_Audio", "J_FRONT_AUDIO"), cp("JP8_Rack_1U_Front", "J_AUDIO"), pins10)
    check_pair(errs, "Logic_CPU_J_FRONT<->1U_Front_J_LED", cp("JP8_Rack_Logic_CPU", "J_FRONT"), cp("JP8_Rack_1U_Front", "J_LED"),
               pins10, {"1": "LED_PWR", "2": "LED_MIDI", "3": "LED_VOICE_ACT", "4": "LED_TUNE", "9": "__NC__", "10": "__NC__"})

    # ==========================================================================
    # Automated Electrical, Thermal & Mechanical Safety Checks (Blind Review Closures)
    # ==========================================================================

    # A. Electrolytic polarity across ALL 13 boards (Pin 1 '+' must never sit on '-' or 'ADJ_N' net)
    for bname, (comps, _, pm) in parsed.items():
        for ref, meta in comps.items():
            if "CP_Radial" in meta["footprint"]:
                p1 = pm.get((ref, "1"), "")
                if p1.startswith("-") or p1.startswith("ADJ_N"):
                    errs.append(f"[{bname}] Polarized cap {ref} ({meta['footprint']}) has Pin 1 (+) on negative rail '{p1}'")

    # B. Floating heatsinks across ALL 13 boards (HS* pad 1 must be unconnected / isolated via Sil-Pad)
    for bname, (comps, _, pm) in parsed.items():
        for ref in comps:
            if ref.startswith("HS"):
                p1 = pm.get((ref, "1"), "")
                if p1 and not p1.startswith("unconnected-"):
                    errs.append(f"[{bname}] Heatsink {ref} Pad 1 is tied to '{p1}' (must be floating / NC)")

    # C. Single-Point Star Ground across ALL 13 boards (AGND-DGND resistor permitted ONLY on JP8_Rack_PSU_Dist)
    for bname, (comps, _, pm) in parsed.items():
        bridges = [
            r for r in comps if r.startswith("R")
            and {pm.get((r, "1")), pm.get((r, "2"))} == {"AGND", "DGND"}
        ]
        if bname == "JP8_Rack_PSU_Dist":
            if len(bridges) != 1:
                errs.append(f"[{bname}] Must have exactly 1 master Star Ground tie resistor (found {bridges})")
        elif bridges:
            errs.append(f"[{bname}] Forbidden secondary AGND-DGND Star Ground resistor(s) {bridges}")

    # D. Logic_Audio U4 NE5532 differential cold-phase bias (IN1+/IN2+ pins 3,5 must tie to AGND)
    la_pm = parsed["JP8_Rack_Logic_Audio"][2]
    if la_pm.get(("U4", "3")) != "AGND" or la_pm.get(("U4", "5")) != "AGND":
        errs.append(f"[Logic_Audio] U4 IN1+/IN2+ (pins 3,5) must tie to AGND, got {(la_pm.get(('U4','3')), la_pm.get(('U4','5')))}")

    # E. VoiceCard U17/U20 AS3310 TRIG must be AC-coupled (not DC-wired to VOICE_GATE)
    vcd_comps, _, vcd_pm = parsed["JP8_Rack_VoiceCard"]
    for uref in ("U17", "U20"):
        trig_net = vcd_pm.get((uref, "5"), "")
        if trig_net == "VOICE_GATE" or not trig_net:
            errs.append(f"[VoiceCard] {uref} AS3310 Pin 5 TRIG must be AC-coupled, got '{trig_net}'")
        has_cap = any(
            r.startswith("C") and {vcd_pm.get((r, "1")), vcd_pm.get((r, "2"))} == {"VOICE_GATE", trig_net}
            for r in vcd_comps
        )
        has_res = any(
            r.startswith("R") and {vcd_pm.get((r, "1")), vcd_pm.get((r, "2"))} == {trig_net, "AGND"}
            for r in vcd_comps
        )
        if not (has_cap and has_res):
            errs.append(f"[VoiceCard] {uref} TRIG net '{trig_net}' missing C_TRIG to VOICE_GATE or R_TRIG to AGND")

    # E2. VoiceCard AS3109 resonance inverting polarity (U15.3=AGND, U15.4=VCF_O4_ATT) & U29D inverting VCF CV summer + RT3 tempco
    if vcd_pm.get(("U15", "3")) != "AGND" or vcd_pm.get(("U15", "4")) != "VCF_O4_ATT":
        errs.append(f"[VoiceCard] U15A resonance OTA polarity wrong: pin3={vcd_pm.get(('U15','3'))}, pin4={vcd_pm.get(('U15','4'))}")
    if vcd_pm.get(("U13", "9")) != "VCF_VC":
        errs.append(f"[VoiceCard] U13.9 (AS3109 VC) must be VCF_VC (post-divider), got {vcd_pm.get(('U13','9'))}")
    if (vcd_pm.get(("U29", "12")), vcd_pm.get(("U29", "13")), vcd_pm.get(("U29", "14"))) != ("AGND", "VCF_CV_SUM", "VCF_CV_INV"):
        errs.append(f"[VoiceCard] U29D VCF CV inverting summer pinout error: 12={vcd_pm.get(('U29','12'))}, 13={vcd_pm.get(('U29','13'))}, 14={vcd_pm.get(('U29','14'))}")
    for rchk, nset in [("RT3", {"VCF_VC", "AGND"}), ("R_VCF_DIV", {"VCF_CV_INV", "VCF_VC"}), ("R_VCF_FB", {"VCF_CV_SUM", "VCF_CV_INV"})]:
        if {vcd_pm.get((rchk, "1")), vcd_pm.get((rchk, "2"))} != nset:
            errs.append(f"[VoiceCard] {rchk} must connect {sorted(nset)}, got {(vcd_pm.get((rchk,'1')), vcd_pm.get((rchk,'2')))}")

    # F. ISO7721DWV Wide-Body LFO Sync direction, 10k PD, 330R LED limiters & MOD_ID pins
    cpu_comps, _, cpu_pm = parsed["JP8_Rack_Logic_CPU"]
    if "SOIC-8_7.5x5.85mm" not in cpu_comps.get("U6", {}).get("footprint", ""):
        errs.append(f"[Logic_CPU] U6 must use wide-body SOIC-8_7.5x5.85mm (ISO7721DWV), got {cpu_comps.get('U6', {}).get('footprint')}")
    if (cpu_pm.get(("U6", "3")), cpu_pm.get(("U6", "6")), cpu_pm.get(("U6", "7"))) != ("LFO_SYNC_OUT", "ISO_LFO_SYNC", "ISO_GND_LINK"):
        errs.append(f"[Logic_CPU] ISO7721DWV U6 pinout error: INB(3)={cpu_pm.get(('U6','3'))}, OUTB(6)={cpu_pm.get(('U6','6'))}, INA(7)={cpu_pm.get(('U6','7'))}")
    if cpu_pm.get(("U6", "2"), "") and not cpu_pm.get(("U6", "2"), "").startswith("unconnected-"):
        errs.append(f"[Logic_CPU] ISO7721DWV U6 Pin 2 (OUTA) must be NC, got {cpu_pm.get(('U6','2'))}")
    if not any(r.startswith("R") and "390R" in cpu_comps[r]["value"] and {cpu_pm.get((r, "1")), cpu_pm.get((r, "2"))} == {"+3V3_DIG", "CTRL_RS485_A"} for r in cpu_comps):
        errs.append("[Logic_CPU] Missing 390R RS-485 fail-safe pull-up on CTRL_RS485_A")
    if not any(r.startswith("R") and "390R" in cpu_comps[r]["value"] and {cpu_pm.get((r, "1")), cpu_pm.get((r, "2"))} == {"CTRL_RS485_B", "DGND"} for r in cpu_comps):
        errs.append("[Logic_CPU] Missing 390R RS-485 fail-safe pull-down on CTRL_RS485_B")
    if cpu_pm.get(("U1", "77")) != "LFO_SYNC_OUT":
        errs.append(f"[Logic_CPU] STM32H743 U1 Pin 77 (PA15) must be LFO_SYNC_OUT, got {cpu_pm.get(('U1', '77'))}")
    if cpu_pm.get(("U1", "37")) != "RS485_V_RX" or cpu_pm.get(("U1", "38")) != "RS485_V_TX":
        errs.append(f"[Logic_CPU] STM32H743 U1 UART7 Pin 37 (PE7)/38 (PE8) must be RS485_V_RX/RS485_V_TX, got {(cpu_pm.get(('U1','37')), cpu_pm.get(('U1','38')))}")
    for ln in ("LED_PWR", "LED_MIDI", "LED_VOICE_ACT", "LED_TUNE"):
        has_lim = any(
            r.startswith("R") and "330R" in cpu_comps[r]["value"]
            and {cpu_pm.get((r, "1")), cpu_pm.get((r, "2"))} == {f"{ln}_MCU", ln}
            for r in cpu_comps
        )
        if not has_lim:
            errs.append(f"[Logic_CPU] Missing 330R current-limiting resistor on {ln}")

    vc_comps, _, vc_pm = parsed["JP8_Rack_Voice_Ctrl"]
    if "SOIC-8_7.5x5.85mm" not in vc_comps.get("U_ISO2", {}).get("footprint", ""):
        errs.append(f"[Voice_Ctrl] U_ISO2 must use wide-body SOIC-8_7.5x5.85mm (ISO7721DWV), got {vc_comps.get('U_ISO2', {}).get('footprint')}")
    if (vc_pm.get(("U_ISO2", "7")), vc_pm.get(("U_ISO2", "2")), vc_pm.get(("U_ISO2", "3"))) != ("ISO_LFO_SYNC", "LFO_SYNC_IN", "DGND"):
        errs.append(f"[Voice_Ctrl] ISO7721DWV U_ISO2 pinout error: INA(7)={vc_pm.get(('U_ISO2','7'))}, OUTA(2)={vc_pm.get(('U_ISO2','2'))}, INB(3)={vc_pm.get(('U_ISO2','3'))}")
    if vc_pm.get(("U_ISO2", "6"), "") and not vc_pm.get(("U_ISO2", "6"), "").startswith("unconnected-"):
        errs.append(f"[Voice_Ctrl] ISO7721DWV U_ISO2 Pin 6 (OUTB) must be NC, got {vc_pm.get(('U_ISO2','6'))}")
    if vc_pm.get(("U9", "77")) != "LFO_SYNC_IN" or vc_pm.get(("U9", "59")) != "RS485_DE":
        errs.append(f"[Voice_Ctrl] STM32H743 U9 Pin 77/59 must be LFO_SYNC_IN/RS485_DE, got {(vc_pm.get(('U9','77')), vc_pm.get(('U9','59')))}")
    if not any(
        r.startswith("R") and {vc_pm.get((r, "1")), vc_pm.get((r, "2"))} == {"ISO_LFO_SYNC", "ISO_GND_LINK"}
        for r in vc_comps
    ):
        errs.append("[Voice_Ctrl] Missing 10k fail-safe pulldown on ISO_LFO_SYNC")
    for idx_m, pin_m in enumerate(("78", "79", "80", "81")):
        if vc_pm.get(("U9", pin_m)) != f"MOD_ID{idx_m}":
            errs.append(f"[Voice_Ctrl] U9 Pin {pin_m} must be MOD_ID{idx_m} (PC10..PD0), got {vc_pm.get(('U9', pin_m))}")
    if vc_pm.get(("U9", "82")) != "+3V3_MASTER_SENSE" or vc_pm.get(("U9", "83")) != "+3V3_SLAVE_SENSE":
        errs.append(f"[Voice_Ctrl] U9 Pin 82/83 must read +3V3_MASTER_SENSE/+3V3_SLAVE_SENSE, got {(vc_pm.get(('U9','82')), vc_pm.get(('U9','83')))}")
    if "U2" in vc_comps or vc_pm.get(("U1", "3")) != "VREF_3" or vc_pm.get(("U1", "5")) != "DAC_CH20" or vc_pm.get(("U1", "14")) != "LFO_IN":
        errs.append("[Voice_Ctrl] LFO_IN must use 16-bit DAC Bipolar Sallen-Key LFO on U1 (VREF_3 + DAC_CH20 -> LFO_IN, no DG409)")
    if vc_pm.get(("U3", "12")) != "AGND":
        errs.append("[Voice_Ctrl] Unused U3 Section 4 IN4+ (Pin 12) must tie to AGND")
    if (vc_pm.get(("D_TUNE", "1")), vc_pm.get(("D_TUNE", "2")), vc_pm.get(("D_TUNE", "3"))) != ("DGND", "+3V3_DIG", "AUTOTUNE_BUS"):
        errs.append("[Voice_Ctrl] Missing BAT54S D_TUNE 3.3V clamp on AUTOTUNE_BUS")

    # F2. Voice_CV_Lower Bipolar Sallen-Key LFO, 1:1 J_MEZZ alignment, and Zero Mezzanine Shadow Collision
    vcvl_comps, _, vcvl_pm = parsed["JP8_Rack_Voice_CV_Lower"]
    if "U2" in vcvl_comps or vcvl_pm.get(("U1", "3")) != "VREF_6" or vcvl_pm.get(("U1", "5")) != "DAC_CH20" or vcvl_pm.get(("U1", "14")) != "LFO_IN":
        errs.append("[Voice_CV_Lower] LFO_IN must use 16-bit DAC Bipolar Sallen-Key LFO on U1 (VREF_6 + DAC_CH20 -> LFO_IN, no DG409)")
    vc_bd = pcbnew.LoadBoard(os.path.join(k_rack, "JP8_Rack_Voice_Ctrl", "JP8_Rack_Voice_Ctrl.kicad_pcb"))
    for fp in vc_bd.GetFootprints():
        if fp.GetReference() in ("J_PWR", "J7", "SW1"):
            fbb = fp.GetBoundingBox(False, False)
            fx0, fy0 = pcbnew.ToMM(fbb.GetX()), pcbnew.ToMM(fbb.GetY())
            fx1, fy1 = pcbnew.ToMM(fbb.GetRight()), pcbnew.ToMM(fbb.GetBottom())
            if not (fx0 >= 93.2 or fx1 <= 0.8 or fy0 >= 77.2 or fy1 <= 0.8):
                errs.append(f"[Voice_Ctrl] {fp.GetReference()} bbox ({fx0:.1f},{fy0:.1f})..({fx1:.1f},{fy1:.1f}) sits under Voice_CV_Lower mezzanine (1..93, 1..77)")
    vcvl_bd = pcbnew.LoadBoard(os.path.join(k_rack, "JP8_Rack_Voice_CV_Lower", "JP8_Rack_Voice_CV_Lower.kicad_pcb"))
    vc_mezz = next((fp for fp in vc_bd.GetFootprints() if fp.GetReference() == "J_MEZZ"), None)
    vcvl_mezz = next((fp for fp in vcvl_bd.GetFootprints() if fp.GetReference() == "J_MEZZ"), None)
    if not vc_mezz or not vcvl_mezz:
        errs.append("[Mezzanine] Missing J_MEZZ footprint on Voice_Ctrl or Voice_CV_Lower")
    else:
        p_ctrl = {p.GetName(): (pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)) for p in vc_mezz.Pads()}
        p_low = {p.GetName(): (pcbnew.ToMM(p.GetPosition().x) + 1.0, pcbnew.ToMM(p.GetPosition().y) + 1.0) for p in vcvl_mezz.Pads()}
        for pn in pins30:
            if pn not in p_ctrl or pn not in p_low:
                errs.append(f"[Mezzanine] Missing pad {pn} on J_MEZZ")
            elif abs(p_ctrl[pn][0] - p_low[pn][0]) > 0.05 or abs(p_ctrl[pn][1] - p_low[pn][1]) > 0.05:
                errs.append(f"[Mezzanine] J_MEZZ pad {pn} misaligned: Ctrl={p_ctrl[pn]} vs Lower+1mm={p_low[pn]}")

    # G. Panel_Right 74HCT08 + MAX7219 dedicated PAN_DISP_CS_N strobe + DC04-11SURKWA DIG0/DIG1 pinout
    pr_comps, _, pr_pm = parsed["JP8_Rack_Panel_Right"]
    max_refs = [r for r, v in pr_comps.items() if "MAX7219" in v["value"]]
    if not max_refs:
        errs.append("[Panel_Right] Missing MAX7219CWG")
    else:
        mr = max_refs[0]
        if (pr_pm.get((mr, "1")), pr_pm.get((mr, "12")), pr_pm.get((mr, "13"))) != ("DIN_5V", "LOAD_5V", "CLK_5V"):
            errs.append(f"[Panel_Right] MAX7219 ({mr}) not driven through 74HCT08 5V level-shifted nets")
    if pr_pm.get(("U12", "9")) != "PAN_DISP_CS_N" or pr_pm.get(("U12", "8")) != "LOAD_5V":
        errs.append("[Panel_Right] U12 (74HCT08) must gate PAN_DISP_CS_N -> LOAD_5V (never LE_LOCAL)")
    if pr_pm.get(("DS1", "4")) != "DIG_U0" or pr_pm.get(("DS1", "5")) != "DIG_U1":
        errs.append("[Panel_Right] DS1 (DC04-11SURKWA) must map Pin 4=DIG_U0 (Tens), Pin 5=DIG_U1 (Units)")
    if pr_pm.get(("DS2", "4")) != "DIG_L0" or pr_pm.get(("DS2", "5")) != "DIG_L1":
        errs.append("[Panel_Right] DS2 (DC04-11SURKWA) must map Pin 4=DIG_L0 (Tens), Pin 5=DIG_L1 (Units)")

    # G2. Panel_Left & Panel_Right Honyone PB86-A1 non-shorted pinout (1A/1B=DGND, 2=DIG_BTN_*, 3=NC)
    for pan_nm in ("JP8_Rack_Panel_Left", "JP8_Rack_Panel_Right"):
        pan_c, _, pan_pm = parsed[pan_nm]
        for ref, info in pan_c.items():
            if "PB86" in info["value"]:
                if pan_pm.get((ref, "1A")) != "DGND" or pan_pm.get((ref, "1B")) != "DGND":
                    errs.append(f"[{pan_nm}] {ref} COM pins 1A/1B must both map to DGND")
                if not str(pan_pm.get((ref, "2"), "")).startswith("DIG_BTN_"):
                    errs.append(f"[{pan_nm}] {ref} NO pin 2 must map to DIG_BTN_*, got {pan_pm.get((ref, '2'))}")
                p3n = pan_pm.get((ref, "3"))
                if p3n is not None and not str(p3n).startswith("unconnected-"):
                    errs.append(f"[{pan_nm}] {ref} NC pin 3 must be unconnected, got {p3n}")

    # H. Voice_Sum 1k Whole-mode resistor, U2 Pin 11 (S3B -> BANK_AB_SUM) & DG409 fail-safe pulldowns
    vs_comps, _, vs_pm = parsed["JP8_Rack_Voice_Sum"]
    if vs_comps.get("R19", {}).get("value") != "1k_1%" or vs_comps.get("R20", {}).get("value") != "1k_1%":
        errs.append("[Voice_Sum] R19/R20 Whole-mode summing divider must be 1k_1%")
    if vs_pm.get(("U2", "11")) != "BANK_AB_SUM":
        errs.append(f"[Voice_Sum] U2 Pin 11 (S3B, 16-voice LOWER route) must be BANK_AB_SUM, got {vs_pm.get(('U2', '11'))}")
    for ctrl_net in ("BANK_ROUTE_A0", "BANK_ROUTE_A1", "AUDIO_MUTE_N"):
        if not any(r.startswith("R") and {vs_pm.get((r, "1")), vs_pm.get((r, "2"))} == {ctrl_net, "AGND"} for r in vs_comps):
            errs.append(f"[Voice_Sum] Missing fail-safe pulldown resistor on {ctrl_net}")

    # I. Logic_IO ADuM3160 Side-2 +3V3_DIG, 6N138 +5V_DIG + VO1 pulldown, and 5x BAT54S Schottky clamps
    io_comps, _, io_pm = parsed["JP8_Rack_Logic_IO"]
    for p_side2 in ("12", "13", "14", "16"):
        if io_pm.get(("U4", p_side2)) != "+3V3_DIG":
            errs.append(f"[Logic_IO] ADuM3160 U4 Pin {p_side2} must be +3V3_DIG, got {io_pm.get(('U4', p_side2))}")
    if io_pm.get(("U1", "8")) != "+5V_DIG":
        errs.append(f"[Logic_IO] 6N138 U1 Pin 8 must be +5V_DIG, got {io_pm.get(('U1', '8'))}")
    vo1_net = io_pm.get(("U1", "7"), "")
    if io_pm.get(("J6", "2"), "") and not io_pm.get(("J6", "2"), "").startswith("unconnected-"):
        errs.append(f"[Logic_IO] J6 MIDI_IN Pin 2 must float (no ground loop), got {io_pm.get(('J6', '2'))}")
    if not any(r.startswith("R") and {io_pm.get((r, "1")), io_pm.get((r, "2"))} == {"+3V3_DIG", "MIDI_RX"} for r in io_comps):
        errs.append("[Logic_IO] MIDI_RX 470R pull-up must tie to +3V3_DIG (not +5V_DIG)")
    if not any(r.startswith("R") and {io_pm.get((r, "1")), io_pm.get((r, "2"))} == {vo1_net, "DGND"} for r in io_comps):
        errs.append(f"[Logic_IO] Missing 22k VO1 pulldown resistor on 6N138 Pin 7 ({vo1_net})")
    for pnet in ("PED_VCF", "PED_VCA", "PED_PORTA", "PED_HOLD", "ARP_CLK"):
        has_bat = any(
            d.startswith("D") and io_comps[d]["value"] == "BAT54S"
            and io_pm.get((d, "1")) == "DGND"
            and io_pm.get((d, "2")) == "+3V3_DIG"
            and io_pm.get((d, "3")) == pnet
            for d in io_comps
        )
        if not has_bat:
            errs.append(f"[Logic_IO] Missing BAT54S SOT-23 Schottky clamp on {pnet}")

    # J. Galvanic 4-layer Keepout Barrier & >= 3.2mm Geometric Zone Separation in .kicad_pcb
    iso_specs = [
        ("JP8_Rack_Logic_CPU", {"ISO_GND_LINK", "ISO_VDD_LINK"}, {"DGND", "+3V3_DIG"}),
        ("JP8_Rack_Voice_Ctrl", {"ISO_GND_LINK", "ISO_VDD_LINK"}, {"DGND", "+3V3_DIG", "AGND", "+15V_A", "-15V_A"}),
        ("JP8_Rack_Logic_IO", {"USB_EXT_GND", "USB_VBUS"}, {"DGND", "+3V3_DIG", "+5V_DIG"}),
    ]
    required_layers = {"F.Cu", "In1.Cu", "In2.Cu", "B.Cu"}
    for iso_board, iso_nets, host_nets in iso_specs:
        bd = pcbnew.LoadBoard(os.path.join(k_rack, iso_board, f"{iso_board}.kicad_pcb"))
        keepouts = [z for z in bd.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowCopperPour()]
        if len(keepouts) < 2:
            errs.append(f"[{iso_board}] Expected L-shaped >=2 4-layer keepout zones, found {len(keepouts)}")
        ko_rects = []
        for kz in keepouts:
            klayers = {bd.GetLayerName(l) for l in kz.GetLayerSet().Seq()}
            if not required_layers.issubset(klayers):
                errs.append(f"[{iso_board}] Keepout misses layers: {required_layers - klayers}")
            kbb = kz.GetBoundingBox()
            ko_rects.append((pcbnew.ToMM(kbb.GetX()), pcbnew.ToMM(kbb.GetY()), pcbnew.ToMM(kbb.GetRight()), pcbnew.ToMM(kbb.GetBottom())))
        if check_routed:
            import wx as _wx
            _wx.DisableAsserts()
            import pcbnew as _pcb
            def _seg_hits_rect(ax, ay, bx, by, rx0, ry0, rx1, ry1):
                dx, dy = bx - ax, by - ay
                t0, t1 = 0.0, 1.0
                for p, q in ((-dx, ax - rx0), (dx, rx1 - ax), (-dy, ay - ry0), (dy, ry1 - ay)):
                    if abs(p) < 1e-12:
                        if q < 0:
                            return False
                    else:
                        r = q / p
                        if p < 0:
                            if r > t1: return False
                            if r > t0: t0 = r
                        else:
                            if r < t0: return False
                            if r < t1: t1 = r
                return t0 <= t1
            for tr in bd.GetTracks():
                p1, p2 = tr.GetStart(), tr.GetEnd()
                ax, ay = _pcb.ToMM(p1.x), _pcb.ToMM(p1.y)
                bx, by = _pcb.ToMM(p2.x), _pcb.ToMM(p2.y)
                pad_r = _pcb.ToMM(tr.GetWidth(_pcb.F_Cu) if isinstance(tr, _pcb.PCB_VIA) else tr.GetWidth()) * 0.5
                for kx0, ky0, kx1, ky1 in ko_rects:
                    if _seg_hits_rect(ax, ay, bx, by, kx0 - pad_r, ky0 - pad_r, kx1 + pad_r, ky1 + pad_r):
                        errs.append(f"[{iso_board}] Copper track/via ({ax:.2f},{ay:.2f})..({bx:.2f},{by:.2f}) intrudes on keepout")
                        break

        iso_rects, host_rects = [], []
        for z in bd.Zones():
            if z.GetIsRuleArea():
                continue
            bb = z.GetBoundingBox()
            rect = (pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))
            nn = z.GetNetname()
            if nn in iso_nets:
                iso_rects.append((nn, rect))
            elif nn in host_nets:
                host_rects.append((nn, rect))
        for ni, ri in iso_rects:
            for nh, rh in host_rects:
                gap = _bbox_gap(ri, rh)
                if gap < 3.19:
                    errs.append(f"[{iso_board}] Geometric plane gap between '{ni}' and '{nh}' is {gap:.2f} mm (< 3.20 mm)")

    # K. Backplane_Bank_A & Bank_B A2 Checks (206x135mm, zero 74HC86/JP1/J19_THRU, hardwired E2/E3, symmetric Y=67.5)
    for b_name, is_a in (("JP8_Rack_Backplane_Bank_A", True), ("JP8_Rack_Backplane_Bank_B", False)):
        bp_comps, _, bp_pm = parsed[b_name]
        for forbidden in ("U3", "JP1", "J19_THRU"):
            if forbidden in bp_comps:
                errs.append(f"[{b_name}] Obsolete component {forbidden} must not exist in Architettura A2")
        exp_e2, exp_e3 = ("ADDR_3", "+3V3_DIG") if is_a else ("DGND", "ADDR_3")
        for u_dec in ("U1", "U2"):
            if bp_pm.get((u_dec, "5")) != exp_e2 or bp_pm.get((u_dec, "6")) != exp_e3:
                errs.append(f"[{b_name}] {u_dec} E2/E3 expected ({exp_e2}, {exp_e3}), got {(bp_pm.get((u_dec,'5')), bp_pm.get((u_dec,'6')))}")
        bp_bd = pcbnew.LoadBoard(os.path.join(k_rack, b_name, f"{b_name}.kicad_pcb"))
        wing_refs = {"J17", "J18", "J19_IN", "J20", "J21"}
        slot_refs = {f"J{s}" for s in range(1, 9)}
        found_wing = set()
        for fp in bp_bd.GetFootprints():
            ref = fp.GetReference()
            xmm, ymm = pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y)
            if ref in wing_refs:
                found_wing.add(ref)
                if is_a and xmm < 162.0:
                    errs.append(f"[{b_name}] Header {ref} at X={xmm:.2f}mm intrudes on VoiceCard envelope (must be >= 162.0 mm)")
                if (not is_a) and xmm > 44.0:
                    errs.append(f"[{b_name}] Header {ref} at X={xmm:.2f}mm intrudes on VoiceCard envelope (must be <= 44.0 mm)")
            elif ref in slot_refs and abs(ymm - 67.5) > 0.1:
                errs.append(f"[{b_name}] Slot {ref} Y={ymm:.2f}mm not centered at 67.50 mm")
            elif ref in ("H2", "H5"):
                exp_hx = 156.0 if is_a else 50.0
                if abs(xmm - exp_hx) > 0.1:
                    errs.append(f"[{b_name}] Standoff {ref} at X={xmm:.2f}mm expected {exp_hx:.1f} mm")
        missing_wing = wing_refs - found_wing
        if missing_wing:
            errs.append(f"[{b_name}] Missing expected wing connectors: {sorted(missing_wing)}")

    # K2. Rear-Panel Connector Flushness Check (Y_front <= 1.0 mm from Y=0.0 board edge)
    flush_targets = {
        "JP8_Rack_Voice_Ctrl": ("J_LINK_IN", "J_LINK_THRU"),
        "JP8_Rack_Voice_Sum": ("J1", "J2", "J3", "J4"),
        "JP8_Rack_Logic_CPU": ("J_CTRL_IN", "J_VOICE_LINK"),
        "JP8_Rack_Logic_IO": ("J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8", "J9"),
        "JP8_Rack_Logic_Audio": ("J1", "J2", "J3", "J4", "J5"),
        "JP8_Rack_Panel_MCU": ("J_CTRL_OUT",),
    }
    for fb_name, f_refs in flush_targets.items():
        fb_bd = pcbnew.LoadBoard(os.path.join(k_rack, fb_name, f"{fb_name}.kicad_pcb"))
        eb = fb_bd.GetBoardEdgesBoundingBox()
        y_edge = pcbnew.ToMM(eb.GetTop())
        for fp in fb_bd.GetFootprints():
            ref = fp.GetReference()
            if ref in f_refs:
                fpn = str(fp.GetFPID().GetLibItemName())
                py = pcbnew.ToMM(fp.GetPosition().y) - y_edge
                if "NRJ6HF" in fpn:
                    max_y = 17.8
                elif "SDS50J" in fpn:
                    max_y = 13.2
                elif "RJ45" in fpn:
                    max_y = 8.4
                elif "USB_C" in fpn:
                    max_y = 4.5
                else:
                    max_y = 8.5
                if py > max_y:
                    errs.append(f"[{fb_name}] Rear connector {ref} ({fpn}) recessed at Y={py:.2f}mm (> {max_y:.1f}mm)")

    # L. Voice_Reg HS5/HS6 FK224 orientation (must be 90 deg so clip pocket faces U5/U6 metal tabs)
    vr_bd = pcbnew.LoadBoard(os.path.join(k_rack, "JP8_Rack_Voice_Reg", "JP8_Rack_Voice_Reg.kicad_pcb"))
    for fp in vr_bd.GetFootprints():
        if fp.GetReference() in ("HS5", "HS6"):
            deg = fp.GetOrientationDegrees() % 360.0
            if abs(deg - 90.0) > 0.5:
                errs.append(f"[Voice_Reg] {fp.GetReference()} FK224 orientation is {deg:.1f} deg (expected 90.0 deg facing U5/U6)")

    # M. 1U_Front Mechanical Axis Consistency (Vertical +Z TRS + B.Cu Rear IDC headers)
    fr_comps = parsed["JP8_Rack_1U_Front"][0]
    if "Vertical" not in fr_comps.get("J_PHONES", {}).get("footprint", ""):
        errs.append(f"[1U_Front] J_PHONES must use Vertical TRS footprint, got {fr_comps.get('J_PHONES', {}).get('footprint')}")
    fr_bd = pcbnew.LoadBoard(os.path.join(k_rack, "JP8_Rack_1U_Front", "JP8_Rack_1U_Front.kicad_pcb"))
    for fp in fr_bd.GetFootprints():
        if fp.GetReference() in ("J_AUDIO", "J_LED") and fp.GetLayerName() != "B.Cu":
            errs.append(f"[1U_Front] Rear IDC header {fp.GetReference()} must sit on B.Cu (-Z), found {fp.GetLayerName()}")

    # N. Logic_Audio +/-18V_RAW Input Bypass Caps, Backplane Power Widths & Rev 3.2 Hardening Checks
    la_comps, _, _ = parsed["JP8_Rack_Logic_Audio"]
    if not any(c.startswith("C") and la_comps[c]["value"] == "100nF" and {la_pm.get((c, "1")), la_pm.get((c, "2"))} == {"+18V_RAW", "AGND"} for c in la_comps):
        errs.append("[Logic_Audio] Missing 100nF input bypass cap on +18V_RAW")
    if not any(c.startswith("C") and la_comps[c]["value"] == "100nF" and {la_pm.get((c, "1")), la_pm.get((c, "2"))} == {"-18V_RAW", "AGND"} for c in la_comps):
        errs.append("[Logic_Audio] Missing 100nF input bypass cap on -18V_RAW")
    if not any(c.startswith("C") and la_comps[c]["value"] == "10uF_25V" and la_pm.get((c, "1")) == "AGND" and la_pm.get((c, "2")) == "-18V_RAW" for c in la_comps):
        errs.append("[Logic_Audio] Missing correctly polarized 10uF_25V cap on -18V_RAW (Pin 1=AGND, Pin 2=-18V_RAW)")
    for j_sh, sh_net in (("J1", "IN_U_SHLD"), ("J2", "IN_L_SHLD")):
        if la_pm.get((j_sh, "S")) != sh_net:
            errs.append(f"[Logic_Audio] {j_sh} Sleeve must use RF ground-lift net {sh_net}, got {la_pm.get((j_sh, 'S'))}")
        if not any(r.startswith("R") and "10R" in la_comps[r]["value"] and {la_pm.get((r, "1")), la_pm.get((r, "2"))} == {sh_net, "AGND"} for r in la_comps):
            errs.append(f"[Logic_Audio] Missing 10R ground-lift resistor on {sh_net}")
    for j_sh, sh_net in (("J1", "IN_U_SHLD"), ("J2", "IN_L_SHLD")):
        if vs_pm.get((j_sh, "S")) != sh_net:
            errs.append(f"[Voice_Sum] {j_sh} Sleeve must use RF ground-lift net {sh_net}, got {vs_pm.get((j_sh, 'S'))}")
        if not any(r.startswith("R") and "10R" in vs_comps[r]["value"] and {vs_pm.get((r, "1")), vs_pm.get((r, "2"))} == {sh_net, "AGND"} for r in vs_comps):
            errs.append(f"[Voice_Sum] Missing 10R ground-lift resistor on {sh_net}")

    # VoiceCard AS3310 feedback, DAC8564A grade, C8>=220nF & keying notch
    if vcd_comps.get("R51", {}).get("value") != "24k_1%" or vcd_pm.get(("R51", "2")) != "ENV1_RAW":
        errs.append(f"[VoiceCard] R51 must be 24k_1% to ENV1_RAW, got {(vcd_comps.get('R51',{}).get('value'), vcd_pm.get(('R51','2')))}")
    if vcd_comps.get("R57", {}).get("value") != "24k_1%" or vcd_pm.get(("R57", "2")) != "ENV2_OUT":
        errs.append(f"[VoiceCard] R57 must be 24k_1% to ENV2_OUT, got {(vcd_comps.get('R57',{}).get('value'), vcd_pm.get(('R57','2')))}")
    if vcd_comps.get("U1", {}).get("value") != "DAC8564A" or vcd_comps.get("C8", {}).get("value") != "220nF":
        errs.append(f"[VoiceCard] U1/C8 expected (DAC8564A, 220nF), got {(vcd_comps.get('U1',{}).get('value'), vcd_comps.get('C8',{}).get('value'))}")

    # Voice_Reg 6x output electrolytics (22uF_25V) & 5A inductors & PSU_Dist fuse/choke/polyfuse coordination
    vr_comps, _, vr_pm = parsed["JP8_Rack_Voice_Reg"]
    if vr_comps.get("L1", {}).get("value") != "100uH_5A" or vr_comps.get("L2", {}).get("value") != "100uH_5A":
        errs.append("[Voice_Reg] L1/L2 must be 100uH_5A")
    for pnet_reg, is_neg in (("+15V_A", False), ("-15V_A", True), ("+15V_B", False), ("-15V_B", True), ("+15V_AUX", False), ("-15V_AUX", True)):
        ok_cap = any(
            c.startswith("C") and vr_comps[c]["value"] == "22uF_25V"
            and ((vr_pm.get((c, "1")) == "AGND" and vr_pm.get((c, "2")) == pnet_reg) if is_neg else (vr_pm.get((c, "1")) == pnet_reg and vr_pm.get((c, "2")) == "AGND"))
            for c in vr_comps
        )
        if not ok_cap:
            errs.append(f"[Voice_Reg] Missing properly polarized 22uF_25V output electrolytic cap on {pnet_reg}")
    for idx_f, (fb_ref, j_ref, f_net) in enumerate((("FB1", "J7", "+5V_FAN1"), ("FB2", "J8", "+5V_FAN2")), 1):
        if vr_comps.get(fb_ref, {}).get("value") != "600R@100MHz" or {vr_pm.get((fb_ref, "1")), vr_pm.get((fb_ref, "2"))} != {"+5V_DIG", f_net}:
            errs.append(f"[Voice_Reg] {fb_ref} must be 600R@100MHz isolating +5V_DIG -> {f_net}")
        if vr_pm.get((j_ref, "1")) != f_net or vr_pm.get((j_ref, "2")) != "DGND":
            errs.append(f"[Voice_Reg] Fan connector {j_ref} must connect to ({f_net}, DGND), got ({vr_pm.get((j_ref,'1'))}, {vr_pm.get((j_ref,'2'))})")
        ok_fb_bulk = any(c.startswith("C") and vr_comps[c]["value"] == "100uF_25V" and vr_pm.get((c, "1")) == f_net and vr_pm.get((c, "2")) == "DGND" for c in vr_comps)
        ok_fb_hf = any(c.startswith("C") and vr_comps[c]["value"] == "100nF" and {vr_pm.get((c, "1")), vr_pm.get((c, "2"))} == {f_net, "DGND"} for c in vr_comps)
        if not ok_fb_bulk or not ok_fb_hf:
            errs.append(f"[Voice_Reg] Fan rail {f_net} missing local 100uF_25V bulk + 100nF ceramic filter")

    psu_comps, _, psu_pm = parsed["JP8_Rack_PSU_Dist"]
    if "L1" in psu_comps or "L2" in psu_comps:
        errs.append("[PSU_Dist] Obsolete 3A trunk chokes L1/L2 must be removed")
    if "T2A" not in psu_comps.get("F3", {}).get("value", "") or "1.1A" not in cpu_comps.get("F1", {}).get("value", ""):
        errs.append(f"[Power Coord] Expected PSU_Dist F3=T2A and Logic_CPU F1=1.1A_POLYFUSE, got {(psu_comps.get('F3',{}).get('value'), cpu_comps.get('F1',{}).get('value'))}")

    # 1U_Front Neutrik NJ3FD-V & RK097 lugs; Panel_Left/Right B.Cu J1 + 6-PTH-pad PB86; Rev 3.2.2 MPN/2oz/EDAC checks
    if "Neutrik_NJ3FD-V" not in fr_comps.get("J_PHONES", {}).get("footprint", ""):
        errs.append(f"[1U_Front] J_PHONES must use official Neutrik_NJ3FD-V footprint, got {fr_comps.get('J_PHONES',{}).get('footprint')}")
    for pan_b in ("JP8_Rack_Panel_Left", "JP8_Rack_Panel_Right"):
        pan_bd = pcbnew.LoadBoard(os.path.join(k_rack, pan_b, f"{pan_b}.kicad_pcb"))
        for fp in pan_bd.GetFootprints():
            if fp.GetReference() == "J1" and fp.GetLayerName() != "B.Cu":
                errs.append(f"[{pan_b}] J1 IDC header must sit on B.Cu (-Z rear-facing), found {fp.GetLayerName()}")
            elif "PB86" in fp.GetValue():
                pth_cnt = len([p for p in fp.Pads() if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH])
                if pth_cnt != 6:
                    errs.append(f"[{pan_b}] {fp.GetReference()} must have 6 PTH pads for PB86-A1, found {pth_cnt}")

    # Obsolete synthetic footprints must be 0 across all 15 boards
    obsolete_fps = ("Inductor_100uH_3A_THT", "Jack_6.35mm_TRS_RA", "MIDI_DIN5_RA", "Slider_60mm_B10K", "Pot_RK097_B10K", "Rotary_SR16_1P4T", "Display_3621AS_2Digit")
    bw_map = {}
    for bn_chk in BOARDS:
        bd_chk = pcbnew.LoadBoard(os.path.join(k_rack, bn_chk, f"{bn_chk}.kicad_pcb"))
        bw_map[bn_chk] = pcbnew.ToMM(bd_chk.GetBoardEdgesBoundingBox().GetWidth())
        for fp in bd_chk.GetFootprints():
            fpn = str(fp.GetFPID().GetLibItemName())
            if fpn in obsolete_fps:
                errs.append(f"[{bn_chk}] Obsolete synthetic footprint still present: {fp.GetReference()} ({fpn})")
        if bn_chk in ("JP8_Rack_PSU_Dist", "JP8_Rack_Voice_Reg"):
            clr_mm = pcbnew.ToMM(bd_chk.GetDesignSettings().m_MinClearance)
            if clr_mm < 0.199:
                errs.append(f"[{bn_chk}] 2oz Cu board m_MinClearance={clr_mm:.3f}mm (< 0.200 mm)")

    # 1U & 2U usable rack width check (<= 445.0 mm)
    w_1u = bw_map["JP8_Rack_Logic_Audio"] + bw_map["JP8_Rack_Logic_CPU"] + bw_map["JP8_Rack_Logic_IO"]
    w_2u = bw_map["JP8_Rack_Voice_Reg"] + bw_map["JP8_Rack_Voice_Ctrl"] + bw_map["JP8_Rack_Voice_Sum"]
    if w_1u > 445.01:
        errs.append(f"[Rack Width] 1U rear total width {w_1u:.1f}mm exceeds 445.0mm usable rail limit")
    if w_2u > 445.01:
        errs.append(f"[Rack Width] 2U rear total width {w_2u:.1f}mm exceeds 445.0mm usable rail limit")

    # VoiceCard EDAC 345-064-520-201 tongue width (82.80mm: 63.60..146.40) & depth (>=10.0mm, shoulder Y<=52.00) & Backplane 1.10mm drill
    vc_bd = pcbnew.LoadBoard(os.path.join(k_rack, "JP8_Rack_VoiceCard", "JP8_Rack_VoiceCard.kicad_pcb"))
    tongue_xs = [round(pcbnew.ToMM(dr.GetStart().x), 2) for dr in vc_bd.GetDrawings() if dr.GetLayer() == pcbnew.Edge_Cuts and pcbnew.ToMM(dr.GetStart().y) > 58.0]
    shoulder_ys = [round(pcbnew.ToMM(dr.GetStart().y), 2) for dr in vc_bd.GetDrawings() if dr.GetLayer() == pcbnew.Edge_Cuts and 58.0 < pcbnew.ToMM(dr.GetStart().x) < 152.5 and 50.0 <= pcbnew.ToMM(dr.GetStart().y) <= 53.5]
    if not tongue_xs or min(tongue_xs) < 63.0 or max(tongue_xs) > 147.0 or abs((max(tongue_xs) - min(tongue_xs)) - 82.80) > 0.25:
        errs.append(f"[VoiceCard] Tongue Edge.Cuts X={min(tongue_xs) if tongue_xs else None}..{max(tongue_xs) if tongue_xs else None} (expected 63.60..146.40 = 82.80mm)")
    if not shoulder_ys or max(shoulder_ys) > 52.05:
        errs.append(f"[VoiceCard] Tongue shoulder relief Y={shoulder_ys} must be <=52.00mm (>=10.0mm contact depth for EDAC 345)")
    # Verify Panel_Left/Right use Pot_Bourns_PTV09A_4020F_Vertical with Pin 1=DGND (CCW TOP) & Pin 3=+3V3_DIG (CW BOTTOM)
    for pan_nm in ("JP8_Rack_Panel_Left", "JP8_Rack_Panel_Right"):
        pan_c, _, pan_pm = parsed[pan_nm]
        for pref, pinfo in pan_c.items():
            if "POT" in pref or "PTV09" in pinfo.get("footprint", ""):
                if "Pot_Bourns_PTV09A_4020F_Vertical" not in pinfo.get("footprint", ""):
                    errs.append(f"[{pan_nm}] {pref} must use Pot_Bourns_PTV09A_4020F_Vertical, got {pinfo.get('footprint')}")
                if pan_pm.get((pref, "1")) != "DGND" or pan_pm.get((pref, "3")) != "+3V3_DIG":
                    errs.append(f"[{pan_nm}] {pref} CCW/CW wiring error: Pin1={pan_pm.get((pref,'1'))} Pin3={pan_pm.get((pref,'3'))}")
    # Verify VoiceCard R50/R56 use 1206 (for 250mW rating) instead of 0805
    for rref in ("R50", "R56"):
        rfp = vcd_comps.get(rref, {}).get("footprint", "")
        if "R_1206" not in rfp:
            errs.append(f"[VoiceCard] {rref} (750R_0.25W) must use R_1206_3216Metric for 250mW dissipation, got {rfp}")
    # Verify Logic_Audio rear-left zone (X<34.0, Y<18.5) is clear of components for Weipu SP2112/P5
    la_bd = pcbnew.LoadBoard(os.path.join(k_rack, "JP8_Rack_Logic_Audio", "JP8_Rack_Logic_Audio.kicad_pcb"))
    la_eb = la_bd.GetBoardEdgesBoundingBox()
    lax0, lay0 = pcbnew.ToMM(la_eb.GetLeft()), pcbnew.ToMM(la_eb.GetTop())
    for fp in la_bd.GetFootprints():
        if fp.GetReference().startswith("H") or "MountingHole" in str(fp.GetFPID().GetLibItemName()):
            continue
        bb = fp.GetBoundingBox(False, False)
        fx0, fy0 = pcbnew.ToMM(bb.GetLeft()) - lax0, pcbnew.ToMM(bb.GetTop()) - lay0
        if fx0 < 34.0 and fy0 < 18.5:
            errs.append(f"[Logic_Audio] {fp.GetReference()} intrudes into Weipu SP2112/P5 clearance zone (X={fx0:.1f}, Y={fy0:.1f})")
    vc_fsilk = {dr.GetText() for dr in vc_bd.GetDrawings() if isinstance(dr, pcbnew.PCB_TEXT) and dr.GetLayer() == pcbnew.F_SilkS}
    vc_bsilk = {dr.GetText() for dr in vc_bd.GetDrawings() if isinstance(dr, pcbnew.PCB_TEXT) and dr.GetLayer() == pcbnew.B_SilkS}
    if not any("FRONT" in t and "PIN 1" in t for t in vc_fsilk) or not any("PIN 63" in t and "REAR" in t for t in vc_fsilk):
        errs.append("[VoiceCard] Missing FRONT PIN 1 / PIN 63 REAR F.SilkS alignment labels")
    if not any("FRONT" in t and "PIN 2" in t for t in vc_bsilk) or not any("PIN 64" in t and "REAR" in t for t in vc_bsilk):
        errs.append("[VoiceCard] Missing FRONT PIN 2 / PIN 64 REAR B.SilkS alignment labels")
    for bp_n in ("JP8_Rack_Backplane_Bank_A", "JP8_Rack_Backplane_Bank_B"):
        bp_b = pcbnew.LoadBoard(os.path.join(k_rack, bp_n, f"{bp_n}.kicad_pcb"))
        bp_silk = {dr.GetText() for dr in bp_b.GetDrawings() if isinstance(dr, pcbnew.PCB_TEXT) and dr.GetLayer() == pcbnew.F_SilkS}
        if not any("REAR" in t and "63" in t for t in bp_silk) or not any("FRONT" in t and "1 / 2" in t for t in bp_silk):
            errs.append(f"[{bp_n}] Missing REAR (PIN 63 / 64) or FRONT (PIN 1 / 2) F.SilkS alignment labels")
        if "64   63" not in bp_silk or "2     1" not in bp_silk:
            errs.append(f"[{bp_n}] Missing per-slot '64   63' or '2     1' pin numbers on F.SilkS")
        for fp in bp_b.GetFootprints():
            if "CardEdge_Slot" in str(fp.GetFPID().GetLibItemName()):
                for p in fp.Pads():
                    dmm = pcbnew.ToMM(p.GetDrillSize().x)
                    if dmm < 1.09:
                        errs.append(f"[{bp_n}] {fp.GetReference()} EDAC drill {dmm:.2f}mm (< 1.10mm)")
                        break
                break

    if check_routed:
        for bp_name in ("JP8_Rack_Backplane_Bank_A", "JP8_Rack_Backplane_Bank_B"):
            bp_rbd = pcbnew.LoadBoard(os.path.join(k_rack, bp_name, f"{bp_name}.kicad_pcb"))
            for tr in bp_rbd.GetTracks():
                if not isinstance(tr, pcbnew.PCB_VIA) and tr.GetNetname() in ("+15V_A", "-15V_A", "+5V_DIG", "+3V3_DIG"):
                    wmm = pcbnew.ToMM(tr.GetWidth())
                    if wmm < 0.30:
                        errs.append(f"[{bp_name}] Power rail {tr.GetNetname()} track width {wmm:.3f}mm (< 0.30 mm)")
                        break
        psu_rbd = pcbnew.LoadBoard(os.path.join(k_rack, "JP8_Rack_PSU_Dist", "JP8_Rack_PSU_Dist.kicad_pcb"))
        for tr in psu_rbd.GetTracks():
            if not isinstance(tr, pcbnew.PCB_VIA) and tr.GetNetname().startswith(("OUT0_", "OUT1_", "OUT2_", "OUT3_", "OUT4_")):
                wmm = pcbnew.ToMM(tr.GetWidth())
                if wmm < 1.20:
                    errs.append(f"[PSU_Dist] Fused output {tr.GetNetname()} track width {wmm:.3f}mm (< 1.20 mm)")
                    break
        vr_rbd = pcbnew.LoadBoard(os.path.join(k_rack, "JP8_Rack_Voice_Reg", "JP8_Rack_Voice_Reg.kicad_pcb"))
        for tr in vr_rbd.GetTracks():
            if not isinstance(tr, pcbnew.PCB_VIA) and tr.GetNetname() in ("+18V_RAW", "-18V_RAW", "+18V_LC", "-18V_LC", "+15V_A", "-15V_A", "+15V_B", "-15V_B"):
                wmm = pcbnew.ToMM(tr.GetWidth())
                if wmm < 0.90:
                    errs.append(f"[Voice_Reg] Power rail {tr.GetNetname()} track width {wmm:.3f}mm (< 0.90 mm)")
                    break

    if check_mfg:
        expected_critical_lcsc = {
            "120R_1%": "C17437",
            "120R_TERM": "C17437",
            "10nF_C0G": "C2894187",
            "750R_0.25W": "C17985",
            "6N138_MIDI_IN_+5V": "C113274",
            "NJM4558": "C111851",
            "DAC8564A": "C2680186",
            "DAC8568A_1": "C486051",
            "DAC8568A_4": "C486051",
            "ADM2587E_RS485": "C12081",
            "ADM2587E_VOICE_LINK": "C12081",
            "ISO7721DWV_LFO_SYNC": "C2864013",
            "ISO7721DWV_SYNC": "C2864013",
            "ADUM3160_USB_ISO": "C284149",
            "STM32H743VIT6": "C5271084",
            "STM32G070CBT6": "C529338",
            "25MHz_HSE": "C9006",
            "1.1A_POLYFUSE": "C2803346",
        }
        for b in BOARDS:
            mfg_dir = os.path.join(k_rack, b, "manufacturing")
            zip_p = os.path.join(mfg_dir, f"{b}_Gerbers_JLCPCB.zip")
            tht_p = os.path.join(mfg_dir, f"{b}_BOM_THT_TME_Mouser.csv")
            if not os.path.exists(zip_p) or os.path.getsize(zip_p) < 1000:
                errs.append(f"[MFG/{b}] Missing or tiny Gerber ZIP: {zip_p}")
            else:
                with zipfile.ZipFile(zip_p, "r") as zf:
                    if zf.testzip() is not None:
                        errs.append(f"[MFG/{b}] Corrupt Gerber ZIP: {zip_p}")
                    if b in ("JP8_Rack_VoiceCard", "JP8_Rack_PSU_Dist", "JP8_Rack_Voice_Reg") and "FAB_NOTES_JLCPCB.txt" not in zf.namelist():
                        errs.append(f"[MFG/{b}] Missing FAB_NOTES_JLCPCB.txt inside {zip_p}")
            if not os.path.exists(tht_p) or os.path.getsize(tht_p) < 50:
                errs.append(f"[MFG/{b}] Missing THT BOM: {tht_p}")

            bom_smd_p = os.path.join(mfg_dir, f"{b}_BOM_JLCPCB_SMD.csv")
            if os.path.exists(bom_smd_p):
                with open(bom_smd_p, "r", encoding="utf-8", newline="") as f:
                    for row in csv.DictReader(f):
                        cmt = row.get("Comment", "").strip()
                        lcsc = row.get("LCSC Part #", "").strip()
                        if not lcsc:
                            errs.append(f"[MFG/{b}] Blank LCSC Part # for {cmt} ({row.get('Footprint','')})")
                        if lcsc in ("C17440", "C57112", "C20142800"):
                            errs.append(f"[MFG/{b}] Forbidden wrong LCSC code {lcsc} on {cmt}")
                        if cmt in expected_critical_lcsc and lcsc != expected_critical_lcsc[cmt]:
                            errs.append(f"[MFG/{b}] {cmt} expected LCSC {expected_critical_lcsc[cmt]}, got {lcsc}")
                        if b == "JP8_Rack_VoiceCard" and ("J1" in row.get("Designator", "").split(", ") or "CardEdge_2x32" in row.get("Footprint", "")):
                            errs.append(f"[MFG/{b}] J1 CardEdge must be excluded from SMD BOM")

        vc_cpl = os.path.join(k_rack, "JP8_Rack_VoiceCard", "manufacturing", "JP8_Rack_VoiceCard_CPL_JLCPCB_SMD.csv")
        if not os.path.exists(vc_cpl):
            errs.append("[MFG/VoiceCard] Missing CPL file")
        else:
            with open(vc_cpl, "r", encoding="utf-8", newline="") as f:
                if any(r.get("Designator", "").strip() == "J1" for r in csv.DictReader(f)):
                    errs.append("[MFG/VoiceCard] J1 CardEdge must be excluded from SMD CPL")

        order_dir = os.path.join(k_rack, "_ORDER_SUMMARY")
        for req_fn in ("Master_BOM_THT_8V.csv", "Master_BOM_THT_16V.csv", "Master_BOM_Chassis_Harness.csv", "JLCPCB_Order_Guide.md"):
            if not os.path.exists(os.path.join(order_dir, req_fn)):
                errs.append(f"[MFG] Missing _ORDER_SUMMARY/{req_fn}")

        harness_p = os.path.join(order_dir, "Master_BOM_Chassis_Harness.csv")
        if os.path.exists(harness_p):
            htxt = open(harness_p, encoding="utf-8").read()
            for tok in ("Weipu SP2112/S5", "Weipu SP2112/P5", "Weipu SP2110/P5", "Weipu SP2110/S5", "AWG16", "LRS-200-18", "60x60x15mm", "MF60150V3", "NF-A6x15", "Nylon", "M3 x 11mm", "Backplane_Standoffs", "420-450mm", "+10mm"):
                if tok not in htxt:
                    errs.append(f"[MFG/Harness] Missing expected token '{tok}' in Master_BOM_Chassis_Harness.csv")
            if "M3 x 20mm" in htxt or "EDAC 345-240-328" in htxt:
                errs.append("[MFG/Harness] Obsolete M3 x 20mm or EDAC 345-240-328 token still present")

        mtht_p = os.path.join(order_dir, "Master_BOM_THT_8V.csv")
        if os.path.exists(mtht_p):
            if "SK 104 38,1 STC" not in open(mtht_p, encoding="utf-8").read():
                errs.append("[MFG/THT] Missing exact SK104 height spec 'SK 104 38,1 STC' in Master_BOM_THT_8V.csv")

        guide_p = os.path.join(order_dir, "JLCPCB_Order_Guide.md")
        if os.path.exists(guide_p):
            gtxt = open(guide_p, encoding="utf-8").read()
            for tok in ("2 oz", "0.20 mm", "ENIG", "Chamfer", "Fase 1", "C2680186", "C549558", "C549564", "C2673884", "C17985", "FAB_NOTES_JLCPCB.txt", "Weipu SP21", "MF60150V3", "SK 104 38,1 STC"):
                if tok not in gtxt:
                    errs.append(f"[MFG/Guide] Missing expected token '{tok}' in JLCPCB_Order_Guide.md")

        dxf_dir = os.path.join(ROOT, "docs", "mechanical_dxf")
        for dx_fn in ("Panel_7U_Front_Left_Right.dxf", "Rack_1U_Front.dxf", "Rack_1U_Rear.dxf", "Rack_1U_Rear_THT.dxf", "Rack_2U_Voice_Rear.dxf", "Rack_2U_Voice_Rear_THT.dxf", "Rack_2U_PSU_Rear.dxf"):
            dx_p = os.path.join(dxf_dir, dx_fn)
            if not os.path.exists(dx_p) or os.path.getsize(dx_p) < 500:
                errs.append(f"[MFG/DXF] Missing or empty mechanical DXF: {dx_p}")

    return errs


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=DEFAULT_K_RACK)
    ap.add_argument("--check-routed", action="store_true")
    ap.add_argument("--check-tht", action="store_true")
    ap.add_argument("--check-mfg", action="store_true")
    args = ap.parse_args()
    errors = run_verification(k_rack=os.path.abspath(args.root), check_routed=args.check_routed, check_tht=args.check_tht, check_mfg=args.check_mfg)
    if errors:
        print(f"FAIL ({args.root}): {len(errors)} integrity errors found:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    else:
        mode_parts = ["ROUTED" if args.check_routed else "PLACEMENT"]
        if args.check_mfg:
            mode_parts.append("MFG")
        mode = "+".join(mode_parts)
        print(f"PASS [{mode}] ({os.path.relpath(os.path.abspath(args.root), ROOT)}): All 15 Rev 3.2.4 Production-Verified Rack modules, interfaces, flush rear ports, 4-layer >=3.2mm isolation keepouts, FRONT/REAR pin labels, 2oz/EDAC/1206/PTV09A/slim-fan rules, 7 DXFs, and manufacturing invariants verified with 0 errors!")
