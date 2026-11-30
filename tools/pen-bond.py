#!/usr/bin/env python3
"""pen-bond: turn a HarmonyOS bluedroid bt_config.conf into a BlueZ device
info file, so the M-Pencil arrives on Linux already bonded.

Why this exists: the pen is paired with HarmonyOS on the same controller
(MAC XX:XX:XX:XX:XX:XX, shared by both systems because it is the same chip).
BlueZ on the Linux side starts with an empty key store, so it opens the LE
link, the pen asks for encryption with a key we do not have, and the pairing
that follows fails. Handing BlueZ the key that HarmonyOS already agreed on
skips the whole dance.

Every HarmonyOS re-pair mints a new LTK (observed: MetricsId 55 -> LTK
56866a5d..., MetricsId 57 -> LTK 50008286...), so this is not a one-off
dump -- re-run it whenever the pen was paired again on the HarmonyOS side.

BlueZ stores the raw byte order (src/adapter.c store_ltk_group: key[0]
first, and get_ltk reads it back the same way), which is exactly the order
bluedroid keeps in LE_KEY_PENC. No byte swapping.

Usage:
    pen-bond.py bt_config.conf                 # print the info file
    pen-bond.py --out /path/info bt_config.conf
    pen-bond.py --pull --out /path/info        # adb pull from the device
"""
import argparse
import os
import subprocess
import sys
import tempfile

DEFAULT_MAC = "XX:XX:XX:XX:XX:XX"
HID_UUID = "00001812-0000-1000-8000-00805f9b34fb"
CONF_ON_DEVICE = "/data/misc/bluedroid/bt_config.conf"


def log(msg):
    print(f"pen-bond: {msg}", file=sys.stderr)


def parse_conf(path, mac):
    """Return the key/value dict of one device section."""
    want = f"[{mac.lower()}]"
    out = {}
    inside = False
    with open(path, "r", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if line.startswith("["):
                inside = line.lower() == want
                continue
            if inside and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def hexbytes(field, sec):
    """'50 00 82 ...' -> bytes, with the field name in the error message."""
    try:
        return bytes.fromhex(sec)
    except ValueError:
        raise SystemExit(f"pen-bond: {field} is not hex: {sec!r}")


def build_info(sec, mac):
    penc = sec.get("LE_KEY_PENC")
    if not penc:
        raise SystemExit(
            f"pen-bond: no LE_KEY_PENC for {mac}; is the pen paired in HarmonyOS?")

    blob = hexbytes("LE_KEY_PENC", penc)
    if len(blob) < 26:
        raise SystemExit(f"pen-bond: LE_KEY_PENC too short ({len(blob)} bytes)")

    ltk = blob[0:16]
    rand = blob[16:24]
    ediv = blob[24:26]
    # the two trailing bytes: sec_level then key size (both small)
    tail = blob[26:28]
    enc_size = 16
    for b in tail:
        if b in (7, 16):
            enc_size = b
    if not all(b == 0 for b in rand) or not all(b == 0 for b in ediv):
        log(f"warning: rand/ediv are not zero ({rand.hex()}/{ediv.hex()}); "
            "this is a legacy bond, BlueZ needs Rand/EDiv as little-endian ints")

    rand_le = int.from_bytes(rand, "little")
    ediv_le = int.from_bytes(ediv, "little")

    name = sec.get("Name") or "M-Pencil"
    vendor = sec.get("VendorId", "4817")
    product = sec.get("ProductId", "4261")

    return (
        "[General]\n"
        f"Name={name}\n"
        "AddressType=public\n"
        "SupportedTechnologies=LE;\n"
        "Trusted=true\n"
        "Blocked=false\n"
        "WakeAllowed=true\n"
        f"Services={HID_UUID};\n"
        "\n"
        "[DeviceID]\n"
        "Source=1\n"
        f"Vendor={vendor}\n"
        f"Product={product}\n"
        "Version=0\n"
        "\n"
        "[LongTermKey]\n"
        f"Key={ltk.hex()}\n"
        "Authenticated=0\n"
        f"EncSize={enc_size}\n"
        f"EDiv={ediv_le}\n"
        f"Rand={rand_le}\n"
    )


def pull(dest):
    """adb pull as root, through /sdcard (a direct pull of a root-only path
    is refused even with adb root)."""
    subprocess.run(["adb", "root"], check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    remote = "/sdcard/pen-bt_config.conf"
    subprocess.run(["adb", "shell", "su", "-c",
                    f"cp {CONF_ON_DEVICE} {remote} && chmod 644 {remote}"],
                   check=True)
    subprocess.run(["adb", "pull", remote, dest], check=True,
                   stdout=subprocess.DEVNULL)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", nargs="?", help="bt_config.conf to read")
    ap.add_argument("--pull", action="store_true",
                    help=f"grab {CONF_ON_DEVICE} over adb first")
    ap.add_argument("--mac", default=DEFAULT_MAC)
    ap.add_argument("--out", help="write the info file here (default: stdout)")
    args = ap.parse_args(argv)

    tmp = None
    path = args.config
    if args.pull or not path:
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".conf").name
        log("pulling the config from the device")
        pull(tmp)
        path = tmp

    try:
        sec = parse_conf(path, args.mac)
        if not sec:
            raise SystemExit(f"pen-bond: no [{args.mac.lower()}] section in {path}")
        info = build_info(sec, args.mac)
    finally:
        if tmp:
            os.unlink(tmp)

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w") as fh:
            fh.write(info)
        os.chmod(args.out, 0o600)
        log(f"wrote {args.out}")
        print(f"matepad-pen-pair expects this at "
              f"/var/lib/bluetooth/<adapter>/{args.mac.upper()}/info")
    else:
        sys.stdout.write(info)
    return 0


if __name__ == "__main__":
    sys.exit(main())
