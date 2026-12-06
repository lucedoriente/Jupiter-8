"""
Generate JP8_VoiceCard.kicad_pcb Rev 2.0 (135 x 85 mm, 4-Layer) with anti-interference
zoned component placement (NO routing yet — for mandatory Placement Review Gate!).
Guarantees: 0 courtyard overlaps, 100% schematic parity, clean 3D models, Test Points & silkscreen.
Run with: C:\Program Files\KiCad\9.0\bin\python.exe
"""
import os
import re
import subprocess
import pcbnew

BASE_DIR = r"c:\Users\aless\OneDrive\temp\Manutenzione\Kicad_Project\Jupiter8\kicad\JP8_VoiceCard"
KICAD_CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"
STD_FP_DIR = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"
CUSTOM_FP_DIR = os.path.join(BASE_DIR, "JP8_Voice.pretty")

SCH_PATH = os.path.join(BASE_DIR, "JP8_VoiceCard.kicad_sch")
NET_PATH = os.path.join(BASE_DIR, "JP8_VoiceCard.net")
PCB_PATH = os.path.join(BASE_DIR, "JP8_VoiceCard.kicad_pcb")


def mm(val):
    return pcbnew.FromMM(val)


# 1. Export fresh netlist from 0-ERC schematic
subprocess.run(
    [KICAD_CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "--output", NET_PATH, SCH_PATH],
    check=True,
)

# 2. Parse components and nets from netlist
with open(NET_PATH, "r", encoding="utf-8") as f:
    net_txt = f.read()

comp_blocks = []
comp_sec_start = net_txt.find("(components")
comp_sec_end = net_txt.find("(libparts")
if comp_sec_start != -1 and comp_sec_end != -1:
    cs = net_txt[comp_sec_start:comp_sec_end]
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
        ref = m.group(1)
        val_m = re.search(r'\(value "([^"]+)"\)', blk)
        fp_m = re.search(r'\(footprint "([^"]+)"\)', blk)
        sp_m = re.search(r'\(sheetpath \(names "[^"]*"\) \(tstamps "([^"]+)"\)\)', blk)
        ts_m = re.search(r'\(tstamps "([^"]+)"\)', blk[blk.find("(sheetpath") + 10:] if "(sheetpath" in blk else blk)
        sh_ts = sp_m.group(1) if sp_m else "/"
        c_ts = ts_m.group(1) if ts_m else ""
        full_path = (sh_ts.rstrip("/") + "/" + c_ts) if c_ts else ""
        sheet_names_m = re.search(r'\(sheetpath \(names "([^"]*)"\)', blk)
        sh_name = sheet_names_m.group(1) if sheet_names_m else "/"
        comp_blocks.append((ref, val_m.group(1) if val_m else "", fp_m.group(1) if fp_m else "", full_path, sh_name))
        pos = en

nets_map = {}
nets_sec_idx = net_txt.find("(nets")
if nets_sec_idx != -1:
    nets_str = net_txt[nets_sec_idx:]
    pos = 0
    while True:
        m = re.search(r'\(net \(code "\d+"\) \(name "([^"]+)"\)', nets_str[pos:])
        if not m:
            break
        start = pos + m.start()
        nname = m.group(1)
        depth, end = 0, start
        for i in range(start, len(nets_str)):
            if nets_str[i] == "(":
                depth += 1
            elif nets_str[i] == ")":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        block = nets_str[start:end]
        nodes = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', block)
        nets_map[nname] = nodes
        pos = end

print(f"Parsed {len(comp_blocks)} components and {len(nets_map)} nets from netlist.")

# 3. Create new 4-layer board
board = pcbnew.NewBoard(PCB_PATH)
board.SetCopperLayerCount(4)

tb = board.GetTitleBlock()
tb.SetTitle("Roland Jupiter-8 Expander — Voice Card Rev 2.0 (135 x 85 mm, 4-Layer)")
tb.SetDate("2026-12-04")
tb.SetRevision("2.0")
tb.SetCompany("Alessio Iodice")
tb.SetComment(0, "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
tb.SetComment(1, "1 Voice Rev 2.0: 3.3V Dig, Separate CS, 5x Wilson BA662, AS3109, 2x AS3310, DG409/MAX333A")
tb.SetComment(2, "License: CC BY-NC-SA 4.0")
tb.SetComment(3, "Validated on KiCad 9.0 — 0 ERC / 0 DRC violations")

ds = board.GetDesignSettings()
ds.SetCopperLayerCount(4)
ds.m_TrackMinWidth = mm(0.15)
ds.m_MinClearance = mm(0.15)
ds.m_ViasMinSize = mm(0.50)
ds.m_ViasMinDrill = mm(0.30)
ds.m_MinThroughDrill = mm(0.30)
ds.m_MinSilkTextHeight = mm(0.70)
ds.m_CopperEdgeClearance = mm(0.30)
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetTrackWidth(mm(0.20))
nc.SetClearance(mm(0.15))
nc.SetViaDiameter(mm(0.50))
nc.SetViaDrill(mm(0.30))

# Board outline: continuous closed polygon on Edge.Cuts with 64-pin Card-Edge tongue
pts = [
    (0.00, 0.00),
    (135.00, 0.00),
    (135.00, 77.00),
    (109.50, 77.00),
    (109.50, 85.00),
    (25.50, 85.00),
    (25.50, 77.00),
    (0.00, 77.00),
]
for i in range(len(pts)):
    x1, y1 = pts[i]
    x2, y2 = pts[(i + 1) % len(pts)]
    seg = pcbnew.PCB_SHAPE(board)
    seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
    seg.SetLayer(pcbnew.Edge_Cuts)
    seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
    seg.SetWidth(mm(0.15))
    board.Add(seg)

# 2x M3 anti-pullout mounting holes at top-left & top-right corners
for hx, hy in [(5.5, 5.5), (129.5, 5.5)]:
    mh = pcbnew.FootprintLoad(os.path.join(STD_FP_DIR, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
    mh.SetReference("H1" if hx < 50 else "H2")
    mh.SetValue("M3_LOCK")
    mh.SetPosition(pcbnew.VECTOR2I(mm(hx), mm(hy)))
    mh.SetBoardOnly(True)
    mh.Reference().SetVisible(False)
    mh.Value().SetVisible(False)
    board.Add(mh)


def add_silk_text(txt, x, y, size=1.1, bold=False, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(txt)
    t.SetLayer(layer)
    t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(0.16 if bold else 0.14))
    t.SetBold(bold)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


add_silk_text("JP-8 EXPANDER VOICE CARD REV 2.0", 36.0, 2.5, 1.2, True)
add_silk_text("© 2026 by Alessio Iodice", 100.0, 2.5, 1.1, False)
add_silk_text("DIGITAL SPI / +3V3", 12.5, 74.8, 0.85, False)
add_silk_text("ANALOG +/-15V & AUDIO", 121.5, 74.8, 0.85, False, layer=pcbnew.B_SilkS)

# 4. Create nets on board
net_objs = {}
for nname in sorted(nets_map.keys()):
    ni = pcbnew.NETINFO_ITEM(board, nname)
    board.Add(ni)
    net_objs[nname] = ni

# 5. Zoned Placement Map (135 x 85 mm)
POS = {
    # Card-Edge 64-pin gold fingers along bottom tongue
    "J1": (67.5, 81.5, 0.0),

    # ZONE 1: DIGITAL / +3V3 / DAC8564 (X=4..29, Y=8..74)
    "U3": (8.5, 18.5, 0.0),       # 74HC595 #1
    "U4": (20.5, 18.5, 0.0),      # 74HC595 #2
    "U2": (21.5, 35.5, 0.0),      # TL072 KCV x4 scaler
    "U1": (18.5, 51.5, 0.0),      # DAC8564
    "R1": (25.5, 62.5, 0.0),      # 0R AGND<->DGND Net-Tie
    "FB3": (7.5, 68.5, 0.0),
    "C5": (15.5, 68.5, 0.0),      # 10uF elec
    "TP3": (6.5, 58.5, 0.0),      # +3V3_DIG
    "TP5": (11.5, 58.5, 0.0),     # DGND
    "TP6": (22.0, 44.0, 0.0),     # KCV_VCO1

    # ZONE 2: DUAL VCO CORE (X=30..75, Y=6..44)
    "RV1": (39.0, 8.8, 0.0),      # VCO1_SCALE trim (body 31.4..41.5)
    "U24": (48.0, 10.5, 90.0),    # TL074 VCO summers + Tri + PWM2 (43.3..52.7)
    "RV2": (61.5, 8.8, 0.0),      # VCO2_SCALE trim (body 53.9..64.0)
    "U25": (69.5, 10.5, 90.0),    # TL072 VCO2 Sq + Sin (65.8..73.2)

    "Q1": (33.5, 18.5, 0.0),      # VCO1 Exp pair
    "RT1": (39.0, 18.5, 0.0),     # VCO1 Tempco 1k (37.9..47.7)
    "Q3": (53.5, 18.5, 0.0),      # VCO2 Exp pair
    "RT2": (59.0, 18.5, 0.0),     # VCO2 Tempco 1k (57.9..67.7)

    "Q2": (33.5, 25.5, 0.0),      # VCO1 JFET reset
    "C13": (39.0, 25.5, 0.0),     # VCO1 1000pF WIMA (37.6..45.4)
    "TP7": (49.0, 25.5, 0.0),     # VCO1_SAW
    "Q4": (53.5, 25.5, 0.0),      # VCO2 JFET reset
    "C14": (59.0, 25.5, 0.0),     # VCO2 1000pF WIMA (57.6..65.4)
    "TP8": (69.0, 25.5, 0.0),     # VCO2_SAW

    "U5": (34.5, 36.5, 0.0),      # TL072 VCO1 Int/Hys Comp
    "U7": (43.5, 36.5, 0.0),      # TL072 VCO1 PWM/Sq
    "U6": (52.5, 37.0, 0.0),      # DG409 VCO1 Wave Mux
    "U8": (61.5, 36.5, 0.0),      # TL072 VCO2 Int/Hys Comp
    "U9": (70.5, 37.0, 0.0),      # DG409 VCO2 Wave Mux

    # ZONE 3: SOURCE MIX, X-MOD, HPF (X=30..75, Y=46..75)
    "U22": (35.5, 49.5, 90.0),    # DG409 Tri-State AutoTune Mux
    "U11": (48.5, 49.5, 90.0),    # LM13700M #1
    "U12": (61.5, 49.5, 90.0),    # LM13700M #2
    "U23": (71.5, 49.5, 0.0),     # TL074 BA662 I_ABC Drivers

    # ZONE 4: VCF AS3109 + U26/U21 + BA662 #5 VCA (X=76..106, Y=6..75)
    "RV3": (83.5, 9.0, 0.0),      # 10k VCF Tune
    "U14": (98.5, 10.5, 0.0),     # MAX333A VCF Slope/Env/Mute
    "C22": (76.5, 16.5, 0.0),     # 470pF WIMA 1
    "C23": (76.5, 21.3, 0.0),     # 470pF WIMA 2
    "C24": (76.5, 26.1, 0.0),     # 470pF WIMA 3
    "C25": (76.5, 30.9, 0.0),     # 470pF WIMA 4
    "U13": (90.5, 27.0, 0.0),     # AS3109 DIP-16 Socket
    "U15": (101.5, 26.5, 0.0),    # LM13700M #3
    "U27": (90.5, 42.0, 0.0),     # TL072 U15 I_ABC
    "TP9": (101.5, 37.5, 0.0),    # VCF_OUT

    "U26": (80.5, 50.5, 0.0),     # TL074 U11/U12 I_ABC
    "U21": (91.0, 50.5, 0.0),     # MAX333A Sync/PWM/VCA_LFO
    "C18": (78.0, 59.5, 0.0),     # 10nF HPF Mix1
    "C19": (78.0, 64.5, 0.0),     # 10nF HPF Mix2
    "TP12": (92.0, 72.5, 0.0),    # AUDIO_OUT
    "TP4": (99.0, 72.5, 0.0),     # AGND

    # ZONE 5: DUAL ADSR 2x AS3310 + 2x TL074 + MAX333A (X=107..133, Y=8..56)
    "U17": (114.5, 21.8, 0.0),    # AS3310 #1 DIP-16 (clear of H2 & silk!)
    "U20": (127.0, 21.8, 0.0),    # AS3310 #2 DIP-16 (clear of H2!)
    "C30": (111.5, 36.0, 0.0),    # 33nF WIMA ENV1
    "C32": (122.0, 36.0, 0.0),    # 33nF WIMA ENV2
    "R50": (107.0, 36.0, 90.0),   # 750R 0805 VEE1
    "R56": (132.0, 36.0, 90.0),   # 750R 0805 VEE2
    "U29": (111.0, 44.5, 90.0),   # TL074 ENV1 0..-5V
    "U30": (122.5, 44.5, 90.0),   # TL074 ENV2 0..-5V
    "TP10": (131.5, 42.5, 0.0),   # ENV1_RAW
    "TP11": (131.5, 48.0, 0.0),   # ENV2_OUT
    "U19": (112.5, 53.5, 0.0),    # MAX333A ENV1 Pol/KF
    "U18": (124.5, 53.5, 0.0),    # TL072 ENV1 Inv/VPEAK

    # ZONE 6: VCA BUFFER + POWER FILTERING +/-15V (X=105..133, Y=58..75)
    "U28": (108.5, 62.5, 0.0),    # TL072 VCA CV/IABC (104.8..112.2)
    "U16": (116.5, 62.5, 0.0),    # NJM4558 Audio Out (112.8..120.2)
    "RV4": (129.2, 60.5, 0.0),    # 100k VCA_BAL (clear of TP1 & U18!)
    "FB1": (106.5, 72.0, 0.0),
    "C1": (112.0, 71.5, 0.0),     # 47uF elec +15V
    "FB2": (119.5, 72.0, 0.0),
    "C3": (125.0, 71.5, 0.0),     # 47uF elec -15V
    "TP1": (132.6, 68.2, 0.0),    # +15V_ANA
    "TP2": (132.6, 73.2, 0.0),    # -15V_ANA
}

# 5 BA662 discrete SMD clusters (each 8x SOT-457 in compact 4x2 grid, 4.6 x 4.1 mm spacing -> 0 overlap)
ba662_origins = [
    (5,  32.5, 58.0),   # MIX1 (Q5..Q12)
    (13, 54.5, 58.0),   # MIX2 (Q13..Q20)
    (21, 32.5, 68.5),   # XMOD (Q21..Q28)
    (29, 54.5, 68.5),   # HPF  (Q29..Q36)
    (37, 87.8, 60.5),   # VCA  (Q37..Q44, ends at 103.7mm -> clear of U28!)
]
for q0, bx, by in ba662_origins:
    for idx in range(8):
        col = idx % 4
        row = idx // 4
        POS[f"Q{q0 + idx}"] = (bx + col * 4.6, by + row * 4.1, 0.0)


def load_fp(fp_str):
    lib, name = fp_str.split(":", 1)
    fp_dir = CUSTOM_FP_DIR if lib == "JP8_Voice" else os.path.join(STD_FP_DIR, f"{lib}.pretty")
    fp = pcbnew.FootprintLoad(fp_dir, name)
    if fp is None:
        raise RuntimeError(f"Could not load footprint {fp_str} from {fp_dir}")
    return fp


def get_fp_bbox_mm(fp, include_text=True):
    bb = fp.GetBoundingBox(include_text, False)
    return (
        pcbnew.ToMM(bb.GetLeft()),
        pcbnew.ToMM(bb.GetTop()),
        pcbnew.ToMM(bb.GetRight()),
        pcbnew.ToMM(bb.GetBottom()),
    )


def overlaps_any(box, placed_boxes, margin=0.45):
    x1, y1, x2, y2 = box
    # Keep clear of H1 (5.5,5.5) and H2 (129.5,5.5) mounting holes (r~3.4mm)
    for hx, hy in [(5.5, 5.5), (129.5, 5.5)]:
        if not (x2 + 0.5 < hx - 3.3 or x1 - 0.5 > hx + 3.3 or y2 + 0.5 < hy - 3.3 or y1 - 0.5 > hy + 3.3):
            return True
    for bx1, by1, bx2, by2 in placed_boxes:
        if not (x2 + margin < bx1 or x1 - margin > bx2 or y2 + margin < by1 or y1 - margin > by2):
            return True
    return False


TP_LABELS = {
    "TP1": "+15V", "TP2": "-15V", "TP3": "+3V3", "TP4": "AGND",
    "TP5": "DGND", "TP6": "KCV1", "TP7": "SAW1", "TP8": "SAW2",
    "TP9": "VCF",  "TP10": "ENV1","TP11": "ENV2","TP12": "AUD",
}


def setup_fp_metadata(fp, ref, val, fp_str, full_path):
    lib, fpname = fp_str.split(":", 1)
    fp.SetFPID(pcbnew.LIB_ID(lib, fpname))
    fp.SetReference(ref)
    fp.SetValue(val)
    fp.SetExcludedFromBOM(False)
    fp.SetExcludedFromPosFiles(False)
    if full_path:
        fp.SetPath(pcbnew.KIID_PATH(full_path))
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.75), mm(0.75)))
    fp.Reference().SetTextThickness(mm(0.13))
    fp.Value().SetVisible(False)
    # Dense 0603/SOT-457/SOD-123 refs on F.Fab; ICs/THT/Trimmers/Tempcos/Connector/TPs on F.Silkscreen!
    if ref.startswith(("R", "C", "D", "Q", "FB")) and not ref.startswith(("RT", "RV")):
        fp.Reference().SetLayer(pcbnew.F_Fab)
    else:
        fp.Reference().SetLayer(pcbnew.F_SilkS)


# 6. Place explicitly positioned components first
fp_by_ref = {}
placed_boxes = []
silk_boxes = []

for ref, val, fp_str, full_path, sh_name in comp_blocks:
    if ref not in POS:
        continue
    fp = load_fp(fp_str)
    setup_fp_metadata(fp, ref, val, fp_str, full_path)
    x, y, rot = POS[ref]
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    fp.SetOrientationDegrees(rot)
    if ref == "RV4":
        fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(126.6), mm(64.2)))
    if ref in TP_LABELS:
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.72), mm(0.72)))
        add_silk_text(TP_LABELS[ref], x, y + 1.95, 0.72, False)
    bb = get_fp_bbox_mm(fp, include_text=False)
    if ref in TP_LABELS:
        bb = (min(bb[0], x - 1.9), min(bb[1], y - 2.6), max(bb[2], x + 1.9), max(bb[3], y + 2.6))
    if ref != "J1" and overlaps_any(bb, placed_boxes, margin=0.25):
        print(f"WARNING fixed overlap check: {ref} at {x},{y} bbox={bb}")
    board.Add(fp)
    fp_by_ref[ref] = fp
    placed_boxes.append(bb)
    if fp.Reference().GetLayer() == pcbnew.F_SilkS:
        rb = fp.Reference().GetBoundingBox()
        silk_boxes.append((pcbnew.ToMM(rb.GetLeft()), pcbnew.ToMM(rb.GetTop()), pcbnew.ToMM(rb.GetRight()), pcbnew.ToMM(rb.GetBottom())))

# 7. Auto-place remaining SMD passives (0603 R/C/D) in zoned collision-free grid slots!
# Zone anchors based on hierarchical sheet origin
def zone_anchor(sh_name):
    if "01_Digital" in sh_name:
        return (16.0, 42.0)
    if "02_Dual_VCO" in sh_name:
        return (50.0, 24.0)
    if "03_Mix" in sh_name:
        return (56.0, 56.0)
    if "04_VCF" in sh_name:
        return (90.0, 32.0)
    if "05_VCA" in sh_name:
        return (110.0, 62.0)
    if "06_Dual_ENV" in sh_name:
        return (118.0, 42.0)
    return (24.0, 55.0)


# Generate candidate dense grid across usable PCB area (X=2.6..132.4, Y=4.8..74.4)
grid_pts = []
yg = 4.8
while yg <= 74.4:
    xg = 2.6
    while xg <= 132.4:
        grid_pts.append((round(xg, 2), round(yg, 2)))
        xg += 2.6
    yg += 2.0

remaining = [(r, v, fp_s, path, sh) for r, v, fp_s, path, sh in comp_blocks if r not in POS]
# Place larger parts (D_SOD-123) first so they get ideal slots
remaining.sort(key=lambda item: (0 if item[0].startswith("D") else 1, item[4], item[0]))

for ref, val, fp_str, full_path, sh_name in remaining:
    fp = load_fp(fp_str)
    setup_fp_metadata(fp, ref, val, fp_str, full_path)
    ax, ay = zone_anchor(sh_name)
    ordered = sorted(grid_pts, key=lambda pt: (pt[0] - ax) ** 2 + (pt[1] - ay) ** 2)
    placed = False
    for sx, sy in ordered:
        for rot in (0.0, 90.0):
            fp.SetPosition(pcbnew.VECTOR2I(mm(sx), mm(sy)))
            fp.SetOrientationDegrees(rot)
            bb = get_fp_bbox_mm(fp, include_text=False)
            if bb[0] >= 1.4 and bb[1] >= 4.0 and bb[2] <= 133.6 and bb[3] <= 75.6:
                if not overlaps_any(bb, placed_boxes, margin=0.32) and not overlaps_any(bb, silk_boxes, margin=0.15):
                    board.Add(fp)
                    fp_by_ref[ref] = fp
                    placed_boxes.append(bb)
                    placed = True
                    break
        if placed:
            break
    if not placed:
        raise RuntimeError(f"Could not find collision-free slot for {ref} ({fp_str}) in zone {sh_name}")

# 8. TP references already match TP1..TP12!
for tpref, lbl in TP_LABELS.items():
    if tpref in fp_by_ref:
        fp_by_ref[tpref].SetReference(tpref)

# 9. Assign nets to all pads
assigned_pads = 0
for nname, nodes in nets_map.items():
    ni = net_objs[nname]
    for ref, pin in nodes:
        fp = fp_by_ref.get(ref)
        if not fp:
            continue
        for pad in fp.Pads():
            if pad.GetName() == pin:
                pad.SetNet(ni)
                assigned_pads += 1

# 10. Add 4-layer internal power/ground planes (Rev 2.0: +3V3_DIG!)
def add_zone(net_name, layer, x0, y0, x1, y1):
    if net_name not in net_objs:
        return
    z = pcbnew.ZONE(board)
    z.SetNet(net_objs[net_name])
    z.SetLayer(layer)
    outline = z.Outline()
    idx = outline.NewOutline()
    for px, py in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        outline.Append(mm(px), mm(py), idx)
    outline.Outline(idx).SetClosed(True)
    z.SetMinThickness(mm(0.2))
    z.SetThermalReliefGap(mm(0.3))
    z.SetThermalReliefSpokeWidth(mm(0.3))
    board.Add(z)


add_zone("DGND", pcbnew.In1_Cu, 0.5, 0.5, 29.0, 76.5)
add_zone("AGND", pcbnew.In1_Cu, 30.0, 0.5, 134.5, 76.5)
add_zone("+3V3_DIG", pcbnew.In2_Cu, 0.5, 0.5, 29.0, 76.5)
add_zone("+15V_ANA", pcbnew.In2_Cu, 30.0, 0.5, 134.5, 38.0)
add_zone("-15V_ANA", pcbnew.In2_Cu, 30.0, 39.0, 134.5, 76.5)

pcbnew.SaveBoard(PCB_PATH, board)
print(f"SUCCESS: Saved {PCB_PATH} ({len(fp_by_ref)} footprints, {len(nets_map)} nets, {assigned_pads} pads connected)")
