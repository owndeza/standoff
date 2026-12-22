import argparse
import hashlib
from ipaddress import IPv4Address
import struct
from pathlib import Path
from zipfile import ZipFile

parser = argparse.ArgumentParser()
parser.add_argument("--host", type=IPv4Address, default="192.168.0.103")
parser.add_argument("--source", type=Path, default=Path("[GP] Standoff 2 (0.12.0).apk"))
args = parser.parse_args()
src = args.source
if hashlib.sha256(src.read_bytes()).hexdigest() != "2f49f618f3aadbd1d3328b8274739989b3de7201dd2e34752f16e620d3a30d10":
    raise SystemExit("Unexpected APK SHA-256")

path = "assets/bin/Data/Managed/Metadata/global-metadata.dat"
old, new = b"msk.standoff2.com", str(args.host).encode("ascii")
with ZipFile(src) as apk:
    data = bytearray(apk.read(path))
    _, version, table, size, base = struct.unpack_from("<5I", data)
    matches = []
    for entry in range(table, table + size, 8):
        length, offset = struct.unpack_from("<II", data, entry)
        start = base + offset
        if data[start:start + length] == old:
            matches.append((entry, start))
    if version != 24 or len(matches) != 1:
        raise SystemExit("Unexpected metadata")
    entry, start = matches[0]
    struct.pack_into("<I", data, entry, len(new))
    data[start:start + len(new)] = new
    with ZipFile("local-unsigned.apk", "w") as out:
        for item in apk.infolist():
            name = item.filename
            if name.upper().startswith("META-INF/") and name.upper().endswith((".RSA", ".DSA", ".EC", ".SF", ".MF")):
                continue
            content = data if name == path else apk.read(item)
            out.writestr(item, content)

with ZipFile("local-unsigned.apk") as check:
    if check.testzip() or check.read(path) != data:
        raise SystemExit("APK verification failed")
print(f"Created local-unsigned.apk for {args.host}")
