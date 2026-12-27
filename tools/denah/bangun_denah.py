"""Membangun struktur rumah Juragan Broto dari denah ASCII.

Masukan : denah_rumah.txt dan denah_config.json (satu folder dengan skrip ini).
Keluaran: scenes/environment/struktur/<Area>_Struktur.tscn untuk setiap area.
          scenes/environment/area/<Area>.tscn dan Rumah.tscn hanya dibuat
          jika belum ada, supaya isi yang ditata anggota tim tidak tertimpa.

Jalankan dari folder mana saja:
    python tools/denah/bangun_denah.py

Aturan koordinat: satu karakter = satu sel (ukuran_sel meter). Baris pertama
adalah sisi utara. Sudut barat laut lahan berada di (0, 0, 0) Godot, +X ke
timur dan +Z ke selatan, sehingga -Z (arah depan Godot) menghadap utara.
"""

import json
import math
import os
import sys
from collections import Counter, deque

FOLDER = os.path.dirname(os.path.abspath(__file__))
PROYEK = os.path.normpath(os.path.join(FOLDER, "..", ".."))
KELUAR_STRUKTUR = os.path.join(PROYEK, "scenes", "environment", "struktur")
KELUAR_AREA = os.path.join(PROYEK, "scenes", "environment", "area")
JALUR_RUMAH = os.path.join(PROYEK, "scenes", "environment", "Rumah.tscn")

ARAH4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
ARAH8 = ARAH4 + [(1, 1), (1, -1), (-1, 1), (-1, -1)]


# ---------------------------------------------------------------------------
# Membaca denah
# ---------------------------------------------------------------------------

def baca_masukan():
    with open(os.path.join(FOLDER, "denah_config.json"), encoding="utf8") as f:
        cfg = json.load(f)
    with open(os.path.join(FOLDER, "denah_rumah.txt"), encoding="utf8") as f:
        baris = [b.rstrip("\n") for b in f if b.strip()]
    lebar = len(baris[0])
    for i, b in enumerate(baris):
        if len(b) != lebar:
            sys.exit(f"Baris {i} panjangnya {len(b)}, seharusnya {lebar}.")
    dikenal = (set(cfg["ruang"]) | set(cfg["luar"]) | set(cfg["dinding"])
               | set(cfg["bukaan"]) | set(cfg["penanda"]))
    for r, b in enumerate(baris):
        for c, ch in enumerate(b):
            if ch not in dikenal:
                sys.exit(f"Karakter '{ch}' di kolom {c}, baris {r} belum ada di denah_config.json.")
    return cfg, baris


class Denah:
    def __init__(self, cfg, baris):
        self.cfg = cfg
        self.g = baris
        self.H = len(baris)
        self.W = len(baris[0])
        self.s = cfg["ukuran_sel"]
        self.tinggi = cfg["tinggi_dinding"]
        self.baris_asal = cfg.get("baris_asal", 0)

    def ch(self, c, r):
        if 0 <= c < self.W and 0 <= r < self.H:
            return self.g[r][c]
        return None

    def sel(self):
        for r in range(self.H):
            for c in range(self.W):
                yield c, r, self.g[r][c]

    def ruang(self, ch):
        return ch in self.cfg["ruang"]

    def berdinding(self, ch):
        return ch in self.cfg["dinding"] or ch in self.cfg["bukaan"]

    def area_luar(self, c, r):
        for w in self.cfg["area_luar"]:
            if w["kolom"][0] <= c <= w["kolom"][1] and w["baris"][0] <= r <= w["baris"][1]:
                return w["area"]
        return self.cfg["area_luar_bawaan"]

    def tetangga_ruang(self, c, r, arah):
        hasil = []
        for dc, dr in arah:
            t = self.ch(c + dc, r + dr)
            if t is not None and self.ruang(t):
                hasil.append(t)
        return hasil

    def lantai_penanda(self, c, r):
        """Penanda berdiri di atas lantai tetangganya yang paling banyak."""
        calon = [self.ch(c + dc, r + dr) for dc, dr in ARAH8]
        calon = [t for t in calon if t and (self.ruang(t) or t in self.cfg["luar"])]
        return Counter(calon).most_common(1)[0][0] if calon else "."

    def area_sel(self, c, r):
        ch = self.g[r][c]
        if self.ruang(ch):
            return self.cfg["ruang"][ch]["area"]
        if ch in self.cfg["penanda"]:
            dasar = self.lantai_penanda(c, r)
            return self.cfg["ruang"][dasar]["area"] if self.ruang(dasar) else self.area_luar(c, r)
        if self.berdinding(ch):
            return self.area_dinding(c, r)
        return self.area_luar(c, r)

    def area_dinding(self, c, r):
        for arah in (ARAH4, ARAH8):
            ruang = self.tetangga_ruang(c, r, arah)
            if ruang:
                hitung = Counter(self.cfg["ruang"][t]["area"] for t in ruang)
                terbanyak = max(hitung.values())
                return sorted(a for a, n in hitung.items() if n == terbanyak)[0]
        # dinding tanpa ruang di sekitarnya: cari ruang terdekat lewat dinding
        antre, lihat = deque([(c, r)]), {(c, r)}
        while antre:
            x, y = antre.popleft()
            for dc, dr in ARAH8:
                nx, ny = x + dc, y + dr
                t = self.ch(nx, ny)
                if t is None or (nx, ny) in lihat:
                    continue
                if self.ruang(t):
                    return self.cfg["ruang"][t]["area"]
                if self.berdinding(t):
                    lihat.add((nx, ny))
                    antre.append((nx, ny))
        return self.area_luar(c, r)

    def pusat(self, c0, c1, r0, r1):
        return ((c0 + c1 + 1) / 2 * self.s, ((r0 + r1 + 1) / 2 - self.baris_asal) * self.s)

    def ukuran(self, c0, c1, r0, r1):
        return ((c1 - c0 + 1) * self.s, (r1 - r0 + 1) * self.s)


def gabung_persegi(sel):
    """Menggabung sel (c, r) menjadi persegi panjang sesedikit mungkin."""
    sisa = set(sel)
    hasil = []
    while sisa:
        r0 = min(r for _, r in sisa)
        c0 = min(c for c, r in sisa if r == r0)
        c1 = c0
        while (c1 + 1, r0) in sisa:
            c1 += 1
        r1 = r0
        while all((c, r1 + 1) in sisa for c in range(c0, c1 + 1)):
            r1 += 1
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                sisa.discard((c, r))
        hasil.append((c0, c1, r0, r1))
    return hasil


def komponen(sel):
    """Kelompok sel yang bersambung (empat arah)."""
    sisa = set(sel)
    hasil = []
    while sisa:
        awal = sisa.pop()
        kelompok, antre = [awal], deque([awal])
        while antre:
            c, r = antre.popleft()
            for dc, dr in ARAH4:
                n = (c + dc, r + dr)
                if n in sisa:
                    sisa.discard(n)
                    kelompok.append(n)
                    antre.append(n)
        hasil.append(kelompok)
    return hasil


# ---------------------------------------------------------------------------
# Penulis berkas .tscn
# ---------------------------------------------------------------------------

def angka(v):
    t = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if t in ("-0", "") else t


def vec(*v):
    return "Vector3(" + ", ".join(angka(x) for x in v) + ")"


def transform(x, y, z):
    return f"Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {angka(x)}, {angka(y)}, {angka(z)})"


def warna(rgb):
    return "Color(" + ", ".join(angka(x) for x in rgb) + ", 1)"


class Scene:
    def __init__(self, nama_akar):
        self.ext = []
        self.sub = []
        self.node = []
        self.kunci = {}
        self.nama_dipakai = {}
        self.akar = nama_akar

    def _sub(self, kunci, tipe, isi):
        if kunci not in self.kunci:
            rid = f"{tipe}_{len(self.sub)}"
            self.kunci[kunci] = rid
            self.sub.append((tipe, rid, isi))
        return self.kunci[kunci]

    def scene_luar(self, jalur):
        kunci = ("ext", jalur)
        if kunci not in self.kunci:
            rid = f"{len(self.ext) + 1}_scene"
            self.kunci[kunci] = rid
            self.ext.append((jalur, rid))
        return self.kunci[kunci]

    def pasang_skala(self, induk, nama, jalur_scene, posisi, rot_y=0.0, skala=(1.0, 1.0, 1.0)):
        rid = self.scene_luar(jalur_scene)
        nama = self.nama_unik(induk, nama)
        c, s = math.cos(rot_y), math.sin(rot_y)
        sx, sy, sz = skala
        x, y, z = posisi
        tf = (
            f"Transform3D({angka(c * sx)}, 0, {angka(s * sz)}, "
            f"0, {angka(sy)}, 0, "
            f"{angka(-s * sx)}, 0, {angka(c * sz)}, "
            f"{angka(x)}, {angka(y)}, {angka(z)})"
        )
        self.node.append((nama, None, induk, [f"transform = {tf}"], rid))

    def pasang(self, induk, nama, jalur_scene, posisi):
        rid = self.scene_luar(jalur_scene)
        nama = self.nama_unik(induk, nama)
        self.node.append((nama, None, induk, [f"transform = {transform(*posisi)}"], rid))

    def material(self, rgb):
        return self._sub(("mat", tuple(rgb)), "StandardMaterial3D",
                         [f"albedo_color = {warna(rgb)}", "roughness = 0.9"])

    def box_mesh(self, ukuran, rgb):
        m = self.material(rgb)
        return self._sub(("mesh", tuple(round(u, 4) for u in ukuran), tuple(rgb)), "BoxMesh",
                         [f'material = SubResource("{m}")', f"size = {vec(*ukuran)}"])

    def box_shape(self, ukuran):
        return self._sub(("shape", tuple(round(u, 4) for u in ukuran)), "BoxShape3D",
                         [f"size = {vec(*ukuran)}"])

    def nama_unik(self, induk, nama):
        kunci = (induk, nama)
        n = self.nama_dipakai.get(kunci, 0)
        self.nama_dipakai[kunci] = n + 1
        return nama if n == 0 else f"{nama}{n + 1}"

    def tambah(self, nama, tipe, induk, isi=()):
        nama = self.nama_unik(induk, nama)
        self.node.append((nama, tipe, induk, list(isi), None))
        return nama if induk == "." else f"{induk}/{nama}"

    def balok(self, induk, nama, pusat, ukuran, rgb, tabrak=True):
        mesh = self.box_mesh(ukuran, rgb)
        jalur = self.tambah(nama, "MeshInstance3D", induk,
                            [f"transform = {transform(*pusat)}", f'mesh = SubResource("{mesh}")'])
        if tabrak:
            shape = self.box_shape(ukuran)
            nama_m = jalur.split("/")[-1]
            self.tambah(nama_m + "_Tabrak", "CollisionShape3D", induk,
                        [f"transform = {transform(*pusat)}", f'shape = SubResource("{shape}")'])

    def tulis(self, jalur, meta=None):
        baris = [f"[gd_scene load_steps={len(self.ext) + len(self.sub) + 1} format=3]", ""]
        for jalur_scene, rid in self.ext:
            baris.append(f'[ext_resource type="PackedScene" path="{jalur_scene}" id="{rid}"]')
        if self.ext:
            baris.append("")
        for tipe, rid, isi in self.sub:
            baris.append(f'[sub_resource type="{tipe}" id="{rid}"]')
            baris += isi
            baris.append("")
        for i, (nama, tipe, induk, isi, ext) in enumerate(self.node):
            if i == 0:
                baris.append(f'[node name="{nama}" type="{tipe}"]')
            elif ext:
                baris.append(f'[node name="{nama}" parent="{induk}" instance=ExtResource("{ext}")]')
            else:
                baris.append(f'[node name="{nama}" type="{tipe}" parent="{induk}"]')
            baris += isi
            baris.append("")
        os.makedirs(os.path.dirname(jalur), exist_ok=True)
        with open(jalur, "w", encoding="utf8", newline="\n") as f:
            f.write("\n".join(baris).rstrip("\n") + "\n")


# ---------------------------------------------------------------------------
# Membangun satu area
# ---------------------------------------------------------------------------

def nama_sisi(d, c, r):
    t = d.ch(c, r)
    if t is not None and d.ruang(t):
        return d.cfg["ruang"][t]["nama"].replace(" ", "")
    return "Luar"


def bangun_area(d, area, sel_area):
    cfg = d.cfg
    s, H = d.s, d.tinggi
    sc = Scene(area)
    sc.tambah(area + "Struktur", "Node3D", ".",
              ['metadata/dibuat_oleh = "tools/denah/bangun_denah.py, jangan disunting manual"'])
    for grup in ("Lantai", "Dinding", "Luar"):
        sc.tambah(grup, "StaticBody3D", ".")
    sc.tambah("Atap", "StaticBody3D", ".", [] if cfg["atap_terlihat"] else ["visible = false"])
    for grup in ("Bukaan", "Penanda"):
        sc.tambah(grup, "Node3D", ".")

    # --- lantai ruang dan tanah luar ---------------------------------------
    lantai = {}
    for c, r in sel_area:
        ch = d.g[r][c]
        if ch in cfg["penanda"]:
            ch = d.lantai_penanda(c, r)
        if d.ruang(ch):
            lantai.setdefault(ch, []).append((c, r))
        elif ch in cfg["luar"]:
            jenis = cfg["luar"][ch]["jenis"]
            lantai.setdefault("," if jenis == "jalan" else ".", []).append((c, r))
        elif ch in cfg["bukaan"] and cfg["bukaan"][ch]["bawah"] == 0:
            ruang = d.tetangga_ruang(c, r, ARAH4)
            dasar = Counter(ruang).most_common(1)[0][0] if ruang else "."
            lantai.setdefault(dasar, []).append((c, r))
    for ch, kumpulan in sorted(lantai.items()):
        if d.ruang(ch):
            rgb, atas, nama = cfg["ruang"][ch]["warna"], 0.0, "Lantai" + cfg["ruang"][ch]["nama"].replace(" ", "")
        else:
            rgb = cfg["luar"][ch]["warna"]
            atas = -0.01 if ch == "," else -0.02
            nama = "Jalan" if ch == "," else "Tanah"
        for c0, c1, r0, r1 in gabung_persegi(kumpulan):
            x, z = d.pusat(c0, c1, r0, r1)
            ux, uz = d.ukuran(c0, c1, r0, r1)
            sc.balok("Lantai", nama, (x, atas - 0.05, z), (ux, 0.1, uz), rgb)

    # --- dinding utuh --------------------------------------------------------
    warna_dinding = cfg["dinding"]["#"]["warna"]
    dinding = [(c, r) for c, r in sel_area if d.g[r][c] in cfg["dinding"]]
    for c0, c1, r0, r1 in gabung_persegi(dinding):
        x, z = d.pusat(c0, c1, r0, r1)
        ux, uz = d.ukuran(c0, c1, r0, r1)
        sc.balok("Dinding", "Dinding", (x, H / 2, z), (ux, H, uz), warna_dinding)

    # --- pintu, jendela dan bukaan ------------------------------------------
    for ch, info in cfg["bukaan"].items():
        sel_ch = [(c, r) for c, r in sel_area if d.g[r][c] == ch]
        for kel in sorted(komponen(sel_ch)):
            c0, c1 = min(c for c, _ in kel), max(c for c, _ in kel)
            r0, r1 = min(r for _, r in kel), max(r for _, r in kel)
            x, z = d.pusat(c0, c1, r0, r1)
            ux, uz = d.ukuran(c0, c1, r0, r1)
            bawah, atas = info["bawah"], info["atas"]
            if bawah > 0:
                sc.balok("Dinding", info["jenis"] + "_Bawah", (x, bawah / 2, z), (ux, bawah, uz), warna_dinding)
            if atas < H:
                sc.balok("Dinding", info["jenis"] + "_Atas", (x, (atas + H) / 2, z), (ux, H - atas, uz), warna_dinding)
            mendatar = (c1 - c0) >= (r1 - r0)
            if mendatar:
                sisi = (nama_sisi(d, (c0 + c1) // 2, r0 - 1), nama_sisi(d, (c0 + c1) // 2, r1 + 1))
                putar = 0
            else:
                sisi = (nama_sisi(d, c0 - 1, (r0 + r1) // 2), nama_sisi(d, c1 + 1, (r0 + r1) // 2))
                putar = 90
            nama = f"{info['jenis']}_{sisi[0]}_{sisi[1]}"
            isi = [f"transform = {transform(x, bawah, z)}" if putar == 0 else
                   "transform = Transform3D(0, 0, -1, 0, 1, 0, 1, 0, 0, "
                   f"{angka(x)}, {angka(bawah)}, {angka(z)})",
                   "gizmo_extents = 0.5",
                   f"metadata/lebar = {angka(max(ux, uz))}",
                   f"metadata/tinggi = {angka(atas - bawah)}"]
            sc.tambah(nama, "Marker3D", "Bukaan", isi)

    # --- semak (kolider balok tetap utuh, visual memakai model 3D semak.glb) ---
    for ch, info in cfg["luar"].items():
        if info["jenis"] != "semak":
            continue
        sel_ch = [(c, r) for c, r in sel_area if d.g[r][c] == ch]
        for c0, c1, r0, r1 in gabung_persegi(sel_ch):
            x, z = d.pusat(c0, c1, r0, r1)
            ux, uz = d.ukuran(c0, c1, r0, r1)
            shape = sc.box_shape((ux, info["tinggi"], uz))
            sc.tambah("Semak_Tabrak", "CollisionShape3D", "Luar",
                      [f"transform = {transform(x, info['tinggi'] / 2, z)}",
                       f'shape = SubResource("{shape}")'])
        for c, r in sorted(sel_ch, key=lambda p: (p[1], p[0])):
            x, z = d.pusat(c, c, r, r)
            # Rotasi, geseran kecil, & variasi skala acak deterministik supaya rumpun semak terlihat liar & organik
            h = (c * 73856093 ^ r * 19349663) & 0xFFFFFF
            rot_y = (h % 360) * math.pi / 180.0
            jx = (((h >> 9) % 25) - 12) * 0.01   # -0.12..+0.12 m
            jz = (((h >> 14) % 25) - 12) * 0.01  # -0.12..+0.12 m
            var_x = 0.78 + ((h >> 4) % 27) * 0.01   # 0.78..1.04
            var_y = 0.85 + ((h >> 19) % 21) * 0.01  # 0.85..1.05
            sc.pasang_skala("Luar", "Semak", "res://assets/models/semak.glb",
                            (x + jx, -0.03, z + jz), rot_y=rot_y,
                            skala=(var_x, info["tinggi"] * var_y, var_x))

    # --- atap ---------------------------------------------------------------
    beratap = []
    for c, r in sel_area:
        ch = d.g[r][c]
        if d.berdinding(ch) or (d.ruang(ch) and cfg["ruang"][ch].get("atap", True)):
            beratap.append((c, r))
    for c0, c1, r0, r1 in gabung_persegi(beratap):
        x, z = d.pusat(c0, c1, r0, r1)
        ux, uz = d.ukuran(c0, c1, r0, r1)
        t = cfg["tebal_atap"]
        sc.balok("Atap", "Atap", (x, H + t / 2, z), (ux, t, uz), [0.45, 0.30, 0.22])

    # --- penanda ------------------------------------------------------------
    for c, r in sorted(sel_area, key=lambda p: (p[1], p[0])):
        ch = d.g[r][c]
        if ch in cfg["penanda"]:
            x, z = d.pusat(c, c, r, r)
            sc.tambah(cfg["penanda"][ch], "Marker3D", "Penanda",
                      [f"transform = {transform(x, 0, z)}", "gizmo_extents = 0.4"])

    jalur = os.path.join(KELUAR_STRUKTUR, f"{area}_Struktur.tscn")
    sc.tulis(jalur)
    return jalur


# ---------------------------------------------------------------------------
# Scene area dan Rumah (dibuat sekali saja)
# ---------------------------------------------------------------------------

def buat_scene_area(area):
    jalur = os.path.join(KELUAR_AREA, f"{area}.tscn")
    if os.path.exists(jalur):
        return False
    isi = (
        "[gd_scene load_steps=2 format=3]\n\n"
        f'[ext_resource type="PackedScene" path="res://scenes/environment/struktur/{area}_Struktur.tscn" id="1_struktur"]\n\n'
        f'[node name="{area}" type="Node3D"]\n\n'
        f'[node name="{area}Struktur" parent="." instance=ExtResource("1_struktur")]\n\n'
        '[node name="Perabot" type="Node3D" parent="."]\n\n'
        '[node name="Pintu" type="Node3D" parent="."]\n\n'
        '[node name="Lampu" type="Node3D" parent="."]\n\n'
        '[node name="Pohon" type="Node3D" parent="."]\n'
    )
    os.makedirs(KELUAR_AREA, exist_ok=True)
    with open(jalur, "w", encoding="utf8", newline="\n") as f:
        f.write(isi)
    return True


def buat_rumah(d, daftar_area):
    if os.path.exists(JALUR_RUMAH):
        return False
    lebar = d.W * d.s
    z_utara = -d.baris_asal * d.s
    z_selatan = (d.H - d.baris_asal) * d.s
    baris = [f"[gd_scene load_steps={len(daftar_area) + 1} format=3]", ""]
    for i, a in enumerate(daftar_area):
        baris.append(f'[ext_resource type="PackedScene" path="res://scenes/environment/area/{a}.tscn" id="{i + 1}_{a.lower()}"]')
    baris += ["", '[node name="Rumah" type="Node3D"]', "",
              '[node name="SudutBaratLaut" type="Marker3D" parent="."]',
              f"transform = {transform(0, 0, z_utara)}", "gizmo_extents = 1.0", "",
              '[node name="SudutTenggara" type="Marker3D" parent="."]',
              f"transform = {transform(lebar, 0, z_selatan)}", "gizmo_extents = 1.0", ""]
    for i, a in enumerate(daftar_area):
        baris += [f'[node name="{a}" parent="." instance=ExtResource("{i + 1}_{a.lower()}")]', ""]
    with open(JALUR_RUMAH, "w", encoding="utf8", newline="\n") as f:
        f.write("\n".join(baris).rstrip("\n") + "\n")
    return True


def main():
    cfg, baris = baca_masukan()
    d = Denah(cfg, baris)
    per_area = {}
    for c, r, _ in d.sel():
        per_area.setdefault(d.area_sel(c, r), []).append((c, r))
    urutan = ["HalamanBelakang", "DapurRuangTengah", "LorongKamar", "HalamanGudang", "RuangKerja"]
    daftar = [a for a in urutan if a in per_area] + sorted(a for a in per_area if a not in urutan)
    print(f"Denah {d.W} x {d.H} sel = {d.W * d.s:g} x {d.H * d.s:g} m, dinding {d.tinggi:g} m")
    for area in daftar:
        jalur = bangun_area(d, area, per_area[area])
        print(f"  {area:<17} {len(per_area[area]):4d} sel -> {os.path.relpath(jalur, PROYEK)}")
        if buat_scene_area(area):
            print(f"  {'':<17} scene area baru: scenes/environment/area/{area}.tscn")
    if buat_rumah(d, daftar):
        print("  Rumah.tscn dibuat")


if __name__ == "__main__":
    main()
