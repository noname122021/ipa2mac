import os
import struct

LC_DYLD_CHAINED_FIXUPS = 0x80000034
TARGET_SYMBOLS = {b"_OBJC_CLASS_$_AVPictureInPicturePrerollAttributes"}


def _weak_link_chained_imports(bin_path):
    with open(bin_path, "r+b") as f:
        data = bytearray(f.read())

    magic, _, _, _, ncmds, _, _, _ = struct.unpack_from("<IIIIIIII", data, 0)
    if magic != 0xFEEDFACF:  # MH_MAGIC_64
        return

    off = 32
    fixups_off = fixups_size = 0
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", data, off)
        if cmd == LC_DYLD_CHAINED_FIXUPS:
            fixups_off, fixups_size = struct.unpack_from("<II", data, off + 8)
            break
        off += cmdsize

    if not fixups_off:
        return

    _, _, imports_off, symbols_off, imports_count, imports_format, _ = struct.unpack_from(
        "<7I", data, fixups_off
    )
    imp_base = fixups_off + imports_off
    sym_base = fixups_off + symbols_off

    for i in range(imports_count):
        if imports_format == 1:  # DYLD_CHAINED_IMPORT
            entry_off = imp_base + i * 4
            val, = struct.unpack_from("<I", data, entry_off)
            name_off = (val >> 9) & 0x7FFFFF
            weak_bit = 1 << 8
        elif imports_format == 2:  # DYLD_CHAINED_IMPORT_ADDEND
            entry_off = imp_base + i * 8
            val, = struct.unpack_from("<I", data, entry_off)
            name_off = (val >> 9) & 0x7FFFFF
            weak_bit = 1 << 8
        elif imports_format == 3:  # DYLD_CHAINED_IMPORT_ADDEND64
            entry_off = imp_base + i * 16
            val, = struct.unpack_from("<Q", data, entry_off)
            name_off = (val >> 32) & 0xFFFFFFFF
            weak_bit = 1 << 16
        else:
            return

        s_start = sym_base + name_off
        s_end = data.find(b"\x00", s_start)
        if s_end != -1 and bytes(data[s_start:s_end]) in TARGET_SYMBOLS:
            fmt = "<Q" if imports_format == 3 else "<I"
            struct.pack_into(fmt, data, entry_off, val | weak_bit)

    with open(bin_path, "wb") as f:
        f.write(data)


def apply(app_bundle, params):
    """Weak-links AVPictureInPicturePrerollAttributes so macOS 14 dyld doesn't abort."""
    exe = os.path.join(app_bundle, os.path.splitext(os.path.basename(app_bundle))[0])
    if os.path.isfile(exe):
        _weak_link_chained_imports(exe)
