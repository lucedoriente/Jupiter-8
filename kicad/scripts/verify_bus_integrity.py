"""
Verify pin-to-pin Bus Integrity across ALL Jupiter-8 Expander Rev 2.1 interfaces:
  1.  JP8_VoiceCard (J1, 64-pin Card-Edge) <-> JP8_Backplane (J1..J8, 8 slots = 512 checks)
  2.  JP8_Backplane (J19_IN, 40-pin IDC)    <-> JP8_Backplane (J19_THRU, 40-pin IDC cascade)
  3.  JP8_Backplane (J19_IN, 40-pin IDC)    <-> JP8_Motherboard (J1, 40-pin IDC)
  4.  JP8_Backplane (J20, 16-pin IDC)       <-> JP8_Motherboard (J2A, 16-pin IDC Bank A Gates+Pwr)
  5.  JP8_Backplane (J20, 16-pin IDC)       <-> JP8_Motherboard (J2B, 16-pin IDC Bank B Gates, Pwr NC)
  6.  JP8_Backplane (J21, 16-pin IDC)       <-> JP8_AudioIO (J14A, 16-pin IDC Bank A Audio 0..7)
  7.  JP8_Backplane (J21, 16-pin IDC)       <-> JP8_AudioIO (J14B, 16-pin IDC Bank B Audio 8..15)
  8.  JP8_Motherboard (J3, 16-pin IDC)      <-> JP8_AudioIO (J15, 16-pin IDC)
  9.  JP8_Motherboard (J4, 16-pin IDC)      <-> JP8_Panel_Left (J1, 16-pin IDC)
  10. JP8_Motherboard (J5, 16-pin IDC)      <-> JP8_Panel_Center (J1, 16-pin IDC)
  11. JP8_Motherboard (J6, 16-pin IDC)      <-> JP8_Panel_Right (J1, 16-pin IDC)
  12. JP8_PSU (J3/J5/J4, 8 power pins)      <-> JP8_Backplane (J17/J17_BankB/J18, 8 power pins)

Run with: C:\\Program Files\\KiCad\\9.0\\bin\\python.exe
"""
import os
import re
import sys

ROOT_KICAD = r"c:\Users\aless\OneDrive\temp\Manutenzione\Kicad_Project\Jupiter8\kicad"


def get_conn_pinmap(net_path, ref):
    with open(net_path, "r", encoding="utf-8") as f:
        txt = f.read()
    idx = txt.find("(nets")
    ns = txt[idx:]
    pm = {}
    p = 0
    while True:
        m = re.search(r'\(net \(code "\d+"\) \(name "([^"]+)"\)', ns[p:])
        if not m:
            break
        st = p + m.start()
        nm = m.group(1)
        d, en = 0, st
        for k in range(st, len(ns)):
            if ns[k] == "(":
                d += 1
            elif ns[k] == ")":
                d -= 1
                if d == 0:
                    en = k + 1
                    break
        for r, pin in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', ns[st:en]):
            if r == ref:
                pm[int(pin) if pin.isdigit() else pin] = nm
        p = en
    return pm


total_errors = 0
total_checks = 0


def check_pair(label, net_a, ref_a, net_b, ref_b, pins, allow=None):
    global total_errors, total_checks
    pm_a = get_conn_pinmap(os.path.join(ROOT_KICAD, net_a), ref_a)
    pm_b = get_conn_pinmap(os.path.join(ROOT_KICAD, net_b), ref_b)
    mm = []
    for p in pins:
        va = pm_a.get(p, "NC")
        vb = pm_b.get(p, "NC")
        ok = (va == vb) or (allow and allow(p, va, vb))
        if not ok:
            mm.append((p, va, vb))
    total_checks += len(pins)
    total_errors += len(mm)
    status = "PASS" if not mm else "FAIL"
    print(f"[{status}] {label} ({len(pins)} pins): {len(pins) - len(mm)}/{len(pins)} MATCH")
    for p, va, vb in mm:
        print(f"  MISMATCH pin {p}: {ref_a}={va} vs {ref_b}={vb}")


# 1. VoiceCard J1 <-> Backplane Slots 1..8 (all 64 pins)
vc = get_conn_pinmap(os.path.join(ROOT_KICAD, "JP8_VoiceCard", "JP8_VoiceCard.net"), "J1")
mm_vc = 0
for s in range(8):
    bp_s = get_conn_pinmap(os.path.join(ROOT_KICAD, "JP8_Backplane", "JP8_Backplane.net"), f"J{s+1}")
    for pin in range(1, 65):
        v = vc.get(pin, "NC")
        b = bp_s.get(pin, "NC")
        ok = (
            (v == b)
            or (v == "+3V3_DIG_IN" and b == "+3V3_DIG")
            or (v == "SPI_SCK_IN" and b == "SPI_SCK")
            or (v == "SPI_MOSI_IN" and b == "SPI_MOSI")
            or (v.startswith("+15V") and b == "+15V_A")
            or (v.startswith("-15V") and b == "-15V_A")
            or (v == "VOICE_DAC_CS_N" and b == f"VOICE_DAC_CS_{s}_N")
            or (v == "VOICE_SR_CS_N" and b == f"VOICE_SR_CS_{s}_N")
            or (pin in (9, 10, 11) and v.startswith("SLOT_ID") and b in ("+3V3_DIG", "DGND"))
            or (pin == 12 and v == "SLOT_ID3" and b == "BANK_ID3")
            or (v == "VOICE_GATE" and b == f"VOICE_GATE_{s}")
            or (v == "AUDIO_OUT" and b == f"AUDIO_VOICE_{s}")
        )
        if not ok:
            print(f"  MISMATCH Slot {s+1} pin {pin}: VoiceCard={v} vs Backplane={b}")
            mm_vc += 1
total_checks += 8 * 64
total_errors += mm_vc
print(f"[{'PASS' if mm_vc == 0 else 'FAIL'}] VoiceCard J1 <-> Backplane J1..J8 (8 x 64 = 512 pins): {512 - mm_vc}/512 MATCH")

# 2. Backplane J19_IN <-> Backplane J19_THRU (40-pin 1:1 expansion pass-through)
check_pair(
    "Backplane J19_IN <-> Backplane J19_THRU (Expansion)",
    os.path.join("JP8_Backplane", "JP8_Backplane.net"), "J19_IN",
    os.path.join("JP8_Backplane", "JP8_Backplane.net"), "J19_THRU",
    range(1, 41),
)

# 3. Backplane J19_IN <-> Motherboard J1 (40-pin IDC)
check_pair(
    "Backplane J19_IN <-> Motherboard J1",
    os.path.join("JP8_Backplane", "JP8_Backplane.net"), "J19_IN",
    os.path.join("JP8_Motherboard", "JP8_Motherboard.net"), "J1",
    range(1, 41),
)

# 4. Backplane J20 <-> Motherboard J2A (Bank A Gates + Power; pin 15 is +3V3_DIG vs +3V3_BP_SENSE)
check_pair(
    "Backplane J20 <-> Motherboard J2A (Bank A)",
    os.path.join("JP8_Backplane", "JP8_Backplane.net"), "J20",
    os.path.join("JP8_Motherboard", "JP8_Motherboard.net"), "J2A",
    range(1, 17),
    allow=lambda p, va, vb: (p == 15 and va == "+3V3_DIG" and vb == "+3V3_BP_SENSE"),
)

# 5. Backplane J20 <-> Motherboard J2B (Bank B Gates 0..7 <-> 8..15; power pins 9,11,12,15 strictly NC!)
check_pair(
    "Backplane J20 <-> Motherboard J2B (Bank B, Pwr NC)",
    os.path.join("JP8_Backplane", "JP8_Backplane.net"), "J20",
    os.path.join("JP8_Motherboard", "JP8_Motherboard.net"), "J2B",
    range(1, 17),
    allow=lambda p, va, vb: (
        (1 <= p <= 8 and va == f"VOICE_GATE_{p-1}" and vb == f"VOICE_GATE_{p+7}")
        or (p in (9, 11, 12, 15) and (vb == "NC" or vb.startswith("unconnected-")))
    ),
)

# 6. Backplane J21 <-> AudioIO J14A (Bank A Audio 0..7)
check_pair(
    "Backplane J21 <-> AudioIO J14A (Voices 0..7)",
    os.path.join("JP8_Backplane", "JP8_Backplane.net"), "J21",
    os.path.join("JP8_AudioIO", "JP8_AudioIO.net"), "J14A",
    range(1, 17),
)

# 7. Backplane J21 <-> AudioIO J14B (Bank B Audio 8..15)
check_pair(
    "Backplane J21 <-> AudioIO J14B (Voices 8..15)",
    os.path.join("JP8_Backplane", "JP8_Backplane.net"), "J21",
    os.path.join("JP8_AudioIO", "JP8_AudioIO.net"), "J14B",
    range(1, 17),
    allow=lambda p, va, vb: (p % 2 == 1 and va == f"AUDIO_VOICE_{(p-1)//2}" and vb == f"AUDIO_VOICE_{8 + (p-1)//2}"),
)

# 8. Motherboard J3 <-> AudioIO J15 (16 pins)
check_pair(
    "Motherboard J3 <-> AudioIO J15",
    os.path.join("JP8_Motherboard", "JP8_Motherboard.net"), "J3",
    os.path.join("JP8_AudioIO", "JP8_AudioIO.net"), "J15",
    range(1, 17),
)

# 9-11. Motherboard J4/J5/J6 <-> Panel_Left/Center/Right J1 (16 pins each)
for jref, pproj in [("J4", "JP8_Panel_Left"), ("J5", "JP8_Panel_Center"), ("J6", "JP8_Panel_Right")]:
    check_pair(
        f"Motherboard {jref} <-> {pproj} J1",
        os.path.join("JP8_Motherboard", "JP8_Motherboard.net"), jref,
        os.path.join(pproj, f"{pproj}.net"), "J1",
        range(1, 17),
    )

# 12. PSU J3/J5/J4 <-> Backplane J17/J17(Bank B)/J18 (8 power pins)
check_pair(
    "PSU J3 <-> Backplane J17 (Bank A +/-15V)",
    os.path.join("JP8_PSU", "JP8_PSU.net"), "J3",
    os.path.join("JP8_Backplane", "JP8_Backplane.net"), "J17",
    range(1, 4),
)
check_pair(
    "PSU J5 <-> Backplane J17 (Bank B +/-15V pin order)",
    os.path.join("JP8_PSU", "JP8_PSU.net"), "J5",
    os.path.join("JP8_Backplane", "JP8_Backplane.net"), "J17",
    range(1, 4),
    allow=lambda p, va, vb: (p == 1 and va == "+15V_B" and vb == "+15V_A") or (p == 3 and va == "-15V_B" and vb == "-15V_A"),
)
check_pair(
    "PSU J4 <-> Backplane J18 (Digital +5V)",
    os.path.join("JP8_PSU", "JP8_PSU.net"), "J4",
    os.path.join("JP8_Backplane", "JP8_Backplane.net"), "J18",
    range(1, 3),
)

print(f"\nSUMMARY: {total_checks - total_errors}/{total_checks} pin checks matched across all Rev 2.1 interfaces (errors={total_errors})")
sys.exit(1 if total_errors else 0)
