import gzip
import hashlib
import io
import os
import shutil
import struct
import tarfile
import zipfile
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
APP_DIR = os.path.join(ROOT, "app")

APP_NAME = "20-turkish-ui"
SWU_PASSWORD = b"U2FsdGVkX1+lG6cHmshPLI/LaQr9cZCjA8HZt6Y8qmbB7riY"

STOCK_K3SYSUI_MD5 = "1bd84d3856b09a13a634143bb42378e5"
PATCHED_K3SYSUI_MD5 = "43fe2095d285b314b2b5397d5d874cb0"
LABEL_OFFSETS = "3856968 3995000 4119912"

CRC_TABLE = []
for _i in range(256):
    _c = _i
    for _ in range(8):
        _c = (0xEDB88320 ^ (_c >> 1)) if (_c & 1) else (_c >> 1)
    CRC_TABLE.append(_c)


def zipcrypto_encrypt(data: bytes, crc32_val: int, password: bytes) -> bytes:
    key0 = 0x12345678
    key1 = 0x23456789
    key2 = 0x34567890

    def update_keys(b: int) -> None:
        nonlocal key0, key1, key2
        key0 = ((key0 >> 8) ^ CRC_TABLE[(key0 ^ b) & 0xFF]) & 0xFFFFFFFF
        key1 = (key1 + (key0 & 0xFF)) & 0xFFFFFFFF
        key1 = (key1 * 134775813 + 1) & 0xFFFFFFFF
        key2 = ((key2 >> 8) ^ CRC_TABLE[(key2 ^ ((key1 >> 24) & 0xFF)) & 0xFF]) & 0xFFFFFFFF

    def decrypt_byte() -> int:
        temp = (key2 | 2) & 0xFFFF
        return ((temp * (temp ^ 1)) >> 8) & 0xFF

    for pb in password:
        update_keys(pb)

    header = os.urandom(11) + bytes([(crc32_val >> 24) & 0xFF])
    out = bytearray()
    for b in header + data:
        t = decrypt_byte()
        update_keys(b)
        out.append(b ^ t)
    return bytes(out)


def write_swu_zip(out_path: str, files: dict, password: bytes) -> None:
    mod_time = 0x0000
    mod_date = 0x5421
    buf = io.BytesIO()
    cd = io.BytesIO()
    entry_count = 0

    dir_name = b"update_swu/"
    dir_offset = buf.tell()
    buf.write(struct.pack("<4sHHHHHIIIHH", b"PK\x03\x04", 20, 0, 0, mod_time, mod_date, 0, 0, 0, len(dir_name), 0))
    buf.write(dir_name)
    cd.write(struct.pack(
        "<4sHHHHHHIIIHHHHHII",
        b"PK\x01\x02", 0x031E, 20, 0, 0, mod_time, mod_date,
        0, 0, 0, len(dir_name), 0, 0, 0, 0, (0o040755 << 16) | 0x10, dir_offset
    ))
    cd.write(dir_name)
    entry_count += 1

    for name, raw in files.items():
        fname = f"update_swu/{name}".encode("ascii")
        crc = zlib.crc32(raw) & 0xFFFFFFFF
        enc = zipcrypto_encrypt(raw, crc, password)
        offset = buf.tell()
        buf.write(struct.pack(
            "<4sHHHHHIIIHH",
            b"PK\x03\x04", 20, 0x0001, 0, mod_time, mod_date,
            crc, len(enc), len(raw), len(fname), 0
        ))
        buf.write(fname)
        buf.write(enc)
        cd.write(struct.pack(
            "<4sHHHHHHIIIHHHHHII",
            b"PK\x01\x02", 0x031E, 20, 0x0001, 0, mod_time, mod_date,
            crc, len(enc), len(raw), len(fname), 0, 0, 0, 0, (0o100644 << 16), offset
        ))
        cd.write(fname)
        entry_count += 1

    cd_bytes = cd.getvalue()
    cd_offset = buf.tell()
    buf.write(cd_bytes)
    buf.write(struct.pack("<4sHHHHIIH", b"PK\x05\x06", 0, 0, entry_count, entry_count, len(cd_bytes), cd_offset, 0))

    with open(out_path, "wb") as f:
        f.write(buf.getvalue())


def build_tar_gz(entries: list) -> bytes:
    tar_buf = io.BytesIO()
    with tarfile.open(fileobj=tar_buf, mode="w", format=tarfile.USTAR_FORMAT) as tf:
        root_info = tarfile.TarInfo(name=".")
        root_info.type = tarfile.DIRTYPE
        root_info.mode = 0o755
        root_info.uid = root_info.gid = 0
        root_info.uname = root_info.gname = "root"
        tf.addfile(root_info)

        for arcname, data, mode in entries:
            ti = tarfile.TarInfo(name=arcname)
            ti.mode = mode
            ti.uid = ti.gid = 0
            ti.uname = ti.gname = "root"
            if data is None:
                ti.type = tarfile.DIRTYPE
                tf.addfile(ti)
            else:
                ti.size = len(data)
                tf.addfile(ti, io.BytesIO(data))
    return gzip.compress(tar_buf.getvalue(), mtime=0)


def pack(entries: list, out_path: str) -> None:
    gz_bytes = build_tar_gz(entries)
    md5_hex = hashlib.md5(gz_bytes).hexdigest()
    md5_bytes = f"{md5_hex}\n".encode("ascii")

    if os.path.exists(out_path):
        os.remove(out_path)
    write_swu_zip(out_path, {
        "setup.tar.gz": gz_bytes,
        "setup.tar.gz.md5": md5_bytes,
    }, SWU_PASSWORD)

    with zipfile.ZipFile(out_path, "r") as zf:
        check_gz = zf.read("update_swu/setup.tar.gz", pwd=SWU_PASSWORD)
        check_md5 = zf.read("update_swu/setup.tar.gz.md5", pwd=SWU_PASSWORD).decode("ascii").strip()
        assert hashlib.md5(check_gz).hexdigest() == check_md5, "MD5 uyusmazligi!"
        with tarfile.open(fileobj=io.BytesIO(gzip.decompress(check_gz)), mode="r:") as tf:
            assert "./update.sh" in tf.getnames(), "update.sh eksik!"
    print(f"OK -> {out_path} ({os.path.getsize(out_path)} bayt)")


def main() -> None:
    qm_dist = os.path.join(DIST, "LanguageItaly.qm")
    if not os.path.isfile(qm_dist):
        raise FileNotFoundError(f"Bulunamadi: {qm_dist} (Once python tools/build_qm.py calistir)")

    os.makedirs(DIST, exist_ok=True)
    qm_app = os.path.join(APP_DIR, "LanguageItaly.qm")
    shutil.copyfile(qm_dist, qm_app)

    with open(qm_app, "rb") as f:
        qm_bytes = f.read()

    # 1. Rinkhals app package
    app_entries = [(f"./{APP_NAME}", None, 0o755)]
    for dirpath, dirnames, filenames in os.walk(APP_DIR):
        dirnames[:] = sorted(d for d in dirnames if d != "backup")
        rel_dir = os.path.relpath(dirpath, APP_DIR).replace("\\", "/")
        if rel_dir != ".":
            app_entries.append((f"./{APP_NAME}/{rel_dir}", None, 0o755))
        for fn in sorted(filenames):
            if fn == ".DS_Store":
                continue
            full = os.path.join(dirpath, fn)
            rel_file = os.path.relpath(full, APP_DIR).replace("\\", "/")
            with open(full, "rb") as f:
                raw = f.read()
            if fn.endswith(".sh"):
                raw = raw.replace(b"\r\n", b"\n")
            mode = 0o755 if fn == "app.sh" else 0o644
            app_entries.append((f"./{APP_NAME}/{rel_file}", raw, mode))

    app_update_sh = """#!/bin/sh
# Installs the Türkçe Arayüz app into Rinkhals and reboots
SOURCE_PATH=/useremain/update_swu
USB_PATH=/mnt/udisk/aGVscF9zb3Nf
APP_NAME=20-turkish-ui
USER_APPS=/useremain/home/rinkhals/apps

log() {
    echo "$(date): ${*}" >> /useremain/rinkhals/install.log
    [ -e $USB_PATH ] && echo "$(date): ${*}" >> $USB_PATH/install-turkish-ui.log
}

if [ ! -e /useremain/rinkhals/.current ]; then
    log "Rinkhals is not installed, aborting (use turkish-ui-stock-ks1.swu instead)"
    exit 1
fi

STATE_DIR=/useremain/home/rinkhals/turkish-ui
mkdir -p $STATE_DIR
if [ -f $USER_APPS/$APP_NAME/backup/LanguageItaly.qm ] && [ ! -f $STATE_DIR/LanguageItaly.original.qm ]; then
    cp -f $USER_APPS/$APP_NAME/backup/LanguageItaly.qm $STATE_DIR/LanguageItaly.original.qm
    log "Migrated the original translation backup to $STATE_DIR"
fi

mkdir -p $USER_APPS/$APP_NAME
rm -rf $USER_APPS/$APP_NAME/*
cp -r $SOURCE_PATH/$APP_NAME/* $USER_APPS/$APP_NAME/
chmod +x $USER_APPS/$APP_NAME/app.sh
touch $USER_APPS/$APP_NAME/.enabled
log "Installed and enabled $APP_NAME"

rm -rf $SOURCE_PATH
rm -f /useremain/update.swu
rm -f $USB_PATH/update.swu
sync
log "Rebooting"
reboot
""".replace("\r\n", "\n").encode("utf-8")
    app_entries.append(("./update.sh", app_update_sh, 0o755))
    pack(app_entries, os.path.join(DIST, "app-turkish-ui-ks1.swu"))

    # 2. Stock firmware package (no Rinkhals)
    label_bin = b"T\xc3\xbcrk\xc3\xa7e\x00\x00\x00\x00"
    stock_update_sh = ("""#!/bin/sh
# Türkçe Arayüz for stock Kobra S1 firmware: replaces the Italian translation file with
# Turkish and renames the "Italiano" menu entry to "Türkçe" in K3SysUi (backups kept).
SOURCE_PATH=/useremain/update_swu
USB_PATH=/mnt/udisk/aGVscF9zb3Nf
GK=/userdata/app/gk
LOG=/useremain/turkish-ui-install.log

STOCK_MD5=__STOCK_MD5__
PATCHED_MD5=__PATCHED_MD5__
OFFSETS="__LABEL_OFFSETS__"

log() {
    echo "$(date): ${*}" >> $LOG
    [ -e $USB_PATH ] && echo "$(date): ${*}" >> $USB_PATH/install-turkish-ui.log
}
finish() {
    rm -rf $SOURCE_PATH
    rm -f /useremain/update.swu
    rm -f $USB_PATH/update.swu
    sync
    log "Rebooting"
    reboot
}

log "Starting Türkçe Arayüz (stock) installation"

if [ -e /useremain/rinkhals/.current ]; then
    log "Rinkhals is installed, aborting: use app-turkish-ui-ks1.swu instead"
    finish
fi
if [ ! -d $GK/Translate ] || [ ! -f $GK/K3SysUi ]; then
    log "$GK/Translate or K3SysUi not found, aborting"
    finish
fi

[ -f $GK/Translate/LanguageItaly.qm.stock ] || cp -f $GK/Translate/LanguageItaly.qm $GK/Translate/LanguageItaly.qm.stock
cp -f $SOURCE_PATH/LanguageItaly.qm $GK/Translate/LanguageItaly.qm.new
chmod 644 $GK/Translate/LanguageItaly.qm.new
mv -f $GK/Translate/LanguageItaly.qm.new $GK/Translate/LanguageItaly.qm
log "Installed Turkish translation as LanguageItaly.qm"

MD5=$(md5sum $GK/K3SysUi | awk '{print $1}')
if [ "$MD5" = "$PATCHED_MD5" ]; then
    log "K3SysUi label already patched"
elif [ "$MD5" = "$STOCK_MD5" ]; then
    [ -f $GK/K3SysUi.stock ] || cp -f $GK/K3SysUi $GK/K3SysUi.stock
    cp -f $GK/K3SysUi $GK/K3SysUi.new
    for OFF in $OFFSETS; do
        dd if=$SOURCE_PATH/label.bin of=$GK/K3SysUi.new bs=1 seek=$OFF count=12 conv=notrunc 2> /dev/null
    done
    NEW_MD5=$(md5sum $GK/K3SysUi.new | awk '{print $1}')
    if [ "$NEW_MD5" = "$PATCHED_MD5" ]; then
        chmod +x $GK/K3SysUi.new
        mv -f $GK/K3SysUi.new $GK/K3SysUi
        log "K3SysUi label patched (Italiano -> Türkçe)"
    else
        rm -f $GK/K3SysUi.new
        log "Patched K3SysUi md5 mismatch ($NEW_MD5), label left unchanged"
    fi
else
    log "K3SysUi md5 $MD5 is not the 2.7.2.7 build, label left unchanged (translation still installed)"
fi

log "Done: select Settings > Language > Türkçe after reboot"
finish
"""
        .replace("__STOCK_MD5__", STOCK_K3SYSUI_MD5)
        .replace("__PATCHED_MD5__", PATCHED_K3SYSUI_MD5)
        .replace("__LABEL_OFFSETS__", LABEL_OFFSETS)
        .replace("\r\n", "\n")
        .encode("utf-8")
    )
    pack([
        ("./LanguageItaly.qm", qm_bytes, 0o644),
        ("./label.bin", label_bin, 0o644),
        ("./update.sh", stock_update_sh, 0o755),
    ], os.path.join(DIST, "turkish-ui-stock-ks1.swu"))

    # 3. Stock revert package
    revert_update_sh = """#!/bin/sh
# Reverts update-stock.swu: restores the Italian translation and the stock K3SysUi from the backups
SOURCE_PATH=/useremain/update_swu
USB_PATH=/mnt/udisk/aGVscF9zb3Nf
GK=/userdata/app/gk
LOG=/useremain/turkish-ui-install.log

log() {
    echo "$(date): ${*}" >> $LOG
    [ -e $USB_PATH ] && echo "$(date): ${*}" >> $USB_PATH/install-turkish-ui.log
}

log "Reverting Türkçe Arayüz (stock)"
if [ -f $GK/Translate/LanguageItaly.qm.stock ]; then
    mv -f $GK/Translate/LanguageItaly.qm.stock $GK/Translate/LanguageItaly.qm
    log "Restored Italian translation"
else
    log "No LanguageItaly.qm.stock backup found"
fi
if [ -f $GK/K3SysUi.stock ]; then
    chmod +x $GK/K3SysUi.stock
    mv -f $GK/K3SysUi.stock $GK/K3SysUi
    log "Restored stock K3SysUi"
else
    log "No K3SysUi.stock backup found"
fi

rm -rf $SOURCE_PATH
rm -f /useremain/update.swu
rm -f $USB_PATH/update.swu
sync
log "Rebooting"
reboot
""".replace("\r\n", "\n").encode("utf-8")
    pack([("./update.sh", revert_update_sh, 0o755)], os.path.join(DIST, "turkish-ui-stock-revert-ks1.swu"))


if __name__ == "__main__":
    main()