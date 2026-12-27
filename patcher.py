import os
import re
import shutil
import subprocess
import zipfile
import difflib
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(BASE, "work")

PATTERNS = {
    "boolean":    "Pola 1: Method boolean cek mock -> selalu return true",
    "security":   "Pola 2: Hapus lemparan SecurityException",
    "appops":     "Pola 3: AppOps OP_MOCK_LOCATION -> MODE_ALLOWED (Android 10+)",
    "field":      "Pola 4: Field mMockLocationApp -> selalu true (Android 12+)",
    "a14_method": "Pola 5: Method khusus Android 14+",
    "a14_class":  "Pola 6: Helper class Android 14+",
}


def run(cmd):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or "command gagal: " + cmd)
    return p.stdout


def _force_true(header):
    return f"{header}\n    .locals 1\n    const/4 v0, 0x1\n    return v0\n.end method"


def patch_smali_file(path, selected):
    name = os.path.basename(path)
    with open(path, "r", encoding="utf-8") as f:
        orig = f.read()

    src = orig
    changes = []

    if "boolean" in selected:
        def p1(m):
            header, body = m.group(1), m.group(2)
            if "const/4 v0, 0x1" in body and "return v0" in body:
                return m.group(0)
            changes.append(f"[Pola1 Boolean] {header.strip()}")
            return _force_true(header)
        src = re.sub(
            r"(\.method[^\n]*(?:mock|Mock|caller|Caller|allow|Allow)[^\n]*\)Z\n)"
            r"(?P<body>.*?)\.end method",
            p1, src, flags=re.S)

    if "security" in selected:
        def p2(m):
            if any(k in m.group(0).lower() for k in ["mock", "caller", "allow"]):
                changes.append(f"[Pola2 Security] {m.group(1).strip()}")
                return _force_true(m.group(1))
            return m.group(0)
        src = re.sub(
            r"(\.method[^\n]*\n)"
            r"(?P<body>.*?new-instance.*?SecurityException.*?)\.end method",
            p2, src, flags=re.S)

    if "appops" in selected:
        def p3(m):
            if "OP_MOCK_LOCATION" in m.group(0) or "mock_location" in m.group(0).lower():
                fixed = re.sub(r"const(/16|/10)? v(\d+), (?!0x0)(\d+)",
                               r"const\1 v\2, 0x0", m.group(0))
                changes.append("[Pola3 AppOps] OP_MOCK_LOCATION -> MODE_ALLOWED (0)")
                return fixed
            return m.group(0)
        src = re.sub(r"\.method[^\n]*\n.*?(?:AppOps|appops).*?\.end method",
                     p3, src, flags=re.S)

    if "field" in selected:
        def p4(m):
            if "mMockLocationApp" in m.group(0):
                changes.append(f"[Pola4 Field] {m.group(1).strip()}")
                return _force_true(m.group(1))
            return m.group(0)
        src = re.sub(
            r"(\.method[^\n]*\n)(?P<body>.*?mMockLocationApp.*?)\.end method",
            p4, src, flags=re.S)

    if "a14_method" in selected:
        a14_names = ["isMockLocationProvider", "canMockLocation",
                     "validateMockLocation", "checkMockLocationPermission",
                     "isMockLocationApp", "shouldAllowMockLocation"]

        def p5(m):
            for n in a14_names:
                if n in m.group(0):
                    changes.append(f"[Pola5 A14+ Method] {m.group(1).strip()}")
                    return _force_true(m.group(1))
            return m.group(0)
        src = re.sub(
            r"(\.method[^\n]*\n)"
            r"(?P<body>.*?(?:MockLocation|mockLocation).*?)\.end method",
            p5, src, flags=re.S)

    if "a14_class" in selected:
        def p6(m):
            if any(k in m.group(0) for k in ["MockLocationProvider",
                                             "LocationMockManager",
                                             "MockLocationHelper"]):
                changes.append(f"[Pola6 A14+ Class] {m.group(1).strip()}")
                return _force_true(m.group(1))
            return m.group(0)
        src = re.sub(
            r"(\.method[^\n]*\n)"
            r"(?P<body>.*?(?:Provider|Manager|Helper).*?[Mm]ock.*?)\.end method",
            p6, src, flags=re.S)

    if src != orig:
        with open(path, "w", encoding="utf-8") as f:
            f.write(src)
        diff = "\n".join(difflib.unified_diff(
            orig.splitlines(), src.splitlines(),
            fromfile=f"a/{name}", tofile=f"b/{name}", lineterm=""))
        return True, diff, changes
    return False, "", changes


def patch_services_jar(src_jar, selected):
    if not selected:
        raise RuntimeError("Belum ada pola patch yang dipilih")

    uid = os.path.basename(src_jar).replace(".jar", "")
    wd = os.path.join(TMP, uid)
    shutil.rmtree(wd, ignore_errors=True)
    os.makedirs(wd, exist_ok=True)

    with zipfile.ZipFile(src_jar) as z:
        z.extractall(wd)

    smali_out = os.path.join(wd, "smali")
    dex_files = [f for f in os.listdir(wd) if f.endswith(".dex")]
    run(f'java -jar "{BASE}/baksmali.jar" d ' +
        " ".join(f'"{os.path.join(wd, d)}"' for d in dex_files) +
        f' -o "{smali_out}"')

    targets = [
        (os.path.join(smali_out, "com", "android", "server", "location"), "A12+"),
        (os.path.join(smali_out, "com", "android", "server"), "A8-11"),
    ]
    keyword = ["location", "mock", "provider", "geofenc"]

    processed = set()
    logs = []
    total = 0

    for tdir, label in targets:
        if not os.path.isdir(tdir):
            continue
        for root, _, files in os.walk(tdir):
            for fn in files:
                if not fn.endswith(".smali"):
                    continue
                path = os.path.join(root, fn)
                if path in processed:
                    continue
                processed.add(path)
                rel = os.path.relpath(path, smali_out).lower()
                if tdir.endswith("server") and not tdir.endswith("location") \
                        and not any(k in fn.lower() or k in rel for k in keyword):
                    continue
                changed, diff, changes = patch_smali_file(path, selected)
                if changed:
                    logs.append({"file": fn, "diff": diff,
                                 "changes": changes, "versi": label})
                    total += len(changes)

    if not logs:
        for root, _, files in os.walk(smali_out):
            for fn in files:
                if fn.endswith(".smali") and "location" in fn.lower():
                    path = os.path.join(root, fn)
                    if path in processed:
                        continue
                    processed.add(path)
                    changed, diff, changes = patch_smali_file(path, selected)
                    if changed:
                        logs.append({"file": fn, "diff": diff,
                                     "changes": changes, "versi": "Fallback"})
                        total += len(changes)

    if not logs:
        raise RuntimeError("File smali location tidak ditemukan di jar ini")

    dex_out = os.path.join(wd, "dex")
    os.makedirs(dex_out, exist_ok=True)
    run(f'java -jar "{BASE}/smali.jar" a "{smali_out}" -o "{dex_out}"')

    out_jar = os.path.join(wd, "services_patched.jar")
    with zipfile.ZipFile(out_jar, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(wd):
            for fn in files:
                fp = os.path.join(root, fn)
                rel = os.path.relpath(fp, wd)
                if rel.startswith(("smali" + os.sep, "dex" + os.sep)) \
                        or fn == "services_patched.jar" or fn.endswith(".dex"):
                    continue
                z.write(fp, rel)
        for fn in os.listdir(dex_out):
            if fn.endswith(".dex"):
                z.write(os.path.join(dex_out, fn), fn)

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = ["=== LOG PATCH SIMULASI GPS ===",
             f"Waktu : {now}",
             f"File  : {os.path.basename(src_jar)}",
             "Pola aktif:"]
    for key in selected:
        lines.append(f"  [x] {PATTERNS.get(key, key)}")
    lines += ["", f"File dipatch : {len(logs)}",
              f"Total perubahan : {total}", ""]
    for log in logs:
        lines.append(f"[FILE] {log['file']} ({log['versi']})")
        for c in log["changes"]:
            lines.append(f"  - {c}")
        lines.append("")

    return out_jar, logs, "\n".join(lines)
