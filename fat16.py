#!/usr/bin/env python3
"""Minimal FAT16 reader/writer for the whyred payload volume (mtools is not
installed on this machine).

Only the geometry mformat produced for a 24 MiB payload is supported:
512-byte sectors, one sector per cluster, two FATs, a 512-entry root directory.
Writing keeps the size, so the cluster chain does not change.

用法:
  fat16.py list   <volume.img>
  fat16.py get    <volume.img> <EFI/UniXNU/Payloads/kernel.macho> <out>
  fat16.py put    <volume.img> <EFI/.../kernel.macho> <file>   # 大小必须一致
"""
import struct
import sys

SECTOR = 512
ATTR_DIR = 0x10
ATTR_LFN = 0x0F


class Fat16:
    def __init__(self, path):
        self.path = path
        self.d = bytearray(open(path, "rb").read())
        self.bps = struct.unpack("<H", self.d[11:13])[0]
        self.spc = self.d[13]
        self.resv = struct.unpack("<H", self.d[14:16])[0]
        self.nfat = self.d[16]
        self.rootent = struct.unpack("<H", self.d[17:19])[0]
        self.fatsz = struct.unpack("<H", self.d[22:24])[0]
        assert self.bps == 512 and self.spc == 1 and self.fatsz, "unsupported geometry"
        self.fat_off = self.resv * self.bps
        self.root_off = (self.resv + self.nfat * self.fatsz) * self.bps
        self.data_off = self.root_off + self.rootent * 32
        assert self.data_off % self.bps == 0

    # --- FAT ---
    def entry(self, cluster):
        o = self.fat_off + cluster * 2
        return struct.unpack("<H", self.d[o:o + 2])[0]

    def chain(self, cluster):
        out = []
        while 2 <= cluster < 0xFFF8:
            out.append(cluster)
            cluster = self.entry(cluster)
            if len(out) > 200000:
                raise RuntimeError("runaway cluster chain")
        return out

    def cluster_off(self, cluster):
        return self.data_off + (cluster - 2) * self.bps * self.spc

    # --- 目录 ---
    def dir_bytes(self, cluster):
        if cluster == 0:
            return bytes(self.d[self.root_off:self.root_off + self.rootent * 32])
        return b"".join(bytes(self.d[self.cluster_off(c):self.cluster_off(c) + self.bps]) for c in self.chain(cluster))

    @staticmethod
    def short_name(entry):
        name = entry[0:8].decode("ascii", "replace").rstrip()
        ext = entry[8:11].decode("ascii", "replace").rstrip()
        return name + ("." + ext if ext else "")

    def entries(self, cluster=0):
        raw = self.dir_bytes(cluster)
        lfn = ""
        for i in range(0, len(raw), 32):
            e = raw[i:i + 32]
            if e[0] == 0:
                break
            if e[0] == 0xE5:
                lfn = ""
                continue
            if e[11] == ATTR_LFN:
                part = (e[1:11] + e[14:26] + e[28:32]).decode("utf-16-le", "ignore")
                lfn = part.rstrip("\x00\uffff") + lfn
                continue
            name = lfn or self.short_name(e)
            lfn = ""
            yield name, e

    def find(self, path, cluster=0):
        parts = [p for p in path.split("/") if p]
        cur = cluster
        ent = None
        for part in parts:
            ent = None
            for name, e in self.entries(cur):
                if name.upper() == part.upper() or self.short_name(e).upper() == part.upper():
                    ent = e
                    break
            if ent is None:
                raise KeyError(path)
            cur = struct.unpack("<H", ent[26:28])[0]
        return ent

    def read_file(self, path):
        ent = self.find(path)
        size = struct.unpack("<I", ent[28:32])[0]
        data = b"".join(bytes(self.d[self.cluster_off(c):self.cluster_off(c) + self.bps]) for c in self.chain(struct.unpack("<H", ent[26:28])[0]))
        return data[:size]

    def write_file(self, path, payload):
        ent = self.find(path)
        old = struct.unpack("<I", ent[28:32])[0]
        if len(payload) != old:
            raise SystemExit(f"size changed ({len(payload)} != {old}); this helper only rewrites in place")
        clusters = self.chain(struct.unpack("<H", ent[26:28])[0])
        if len(clusters) * self.bps < len(payload):
            raise SystemExit("chain too short")
        off = 0
        for c in clusters:
            n = min(self.bps, len(payload) - off)
            self.d[self.cluster_off(c):self.cluster_off(c) + n] = payload[off:off + n]
            off += n
        open(self.path, "wb").write(self.d)

    def listing(self, cluster=0, prefix=""):
        for name, e in self.entries(cluster):
            isdir = bool(e[11] & ATTR_DIR)
            size = struct.unpack("<I", e[28:32])[0]
            print(f"{prefix}{'DIR ' if isdir else 'FILE'} {name} {size}")
            if isdir and name not in (".", ".."):
                self.listing(struct.unpack("<H", e[26:28])[0], prefix + "  ")


def main():
    cmd = sys.argv[1]
    fs = Fat16(sys.argv[2])
    if cmd == "list":
        fs.listing()
    elif cmd == "get":
        open(sys.argv[4], "wb").write(fs.read_file(sys.argv[3]))
        print(f"{sys.argv[3]} -> {sys.argv[4]}")
    elif cmd == "put":
        data = open(sys.argv[4], "rb").read()
        fs.write_file(sys.argv[3], data)
        print(f"{sys.argv[4]} ({len(data)} B) -> {sys.argv[3]}")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
