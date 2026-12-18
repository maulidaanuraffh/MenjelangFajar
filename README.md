# Menjelang Fajar

Tugas besar Komputer Grafik 3D. Ucil si tuyul menyusup ke rumah Juragan Broto untuk
mengambil kembali uang warga Desa Kalisunyi sebelum ayam berkokok. Rancangan lengkapnya
ada di GDD tim.

## Kebutuhan

- Godot **4.3 .NET** (versi mono). Semua anggota memakai versi yang sama.
- .NET SDK 8.
- Blender 3.6 atau lebih baru, hanya untuk menjalankan skrip aset di `tools/blender`.

## Cara membuka

1. Clone repositori ini.
2. Buka Godot 4.3 .NET, pilih **Import**, lalu pilih `project.godot`.
3. Tekan tombol **Build** (ikon palu) di kanan atas sebelum menekan Play. Build perlu
   diulang setiap kali ada perubahan berkas `.cs`.

Folder `.godot/`, `bin/`, dan `obj/` dibuat ulang oleh Godot di setiap laptop, jadi
ketiganya tidak ikut di-commit.

## Struktur folder

```
assets/
  models/       GLB hasil skrip Python (tools/blender), jangan disunting manual
  eksternal/    aset dari luar; catat sumbernya di KREDIT.md
  audio/  
  textures/  
  fonts/
scenes/
  environment/  Rumah.tscn = rumah dan halaman utuh, dipasang di setiap level
    area/       satu scene per area, tempat pemiliknya menata perabot dan pintu
    struktur/   dinding, lantai dan atap hasil tools/denah, jangan disunting manual
  levels/       level1.tscn, level2.tscn, level3.tscn
  characters/   pemain (Ucil), BaseEnemy.tscn, Bagas.tscn, MangDirman.tscn
  props/        scene perabot yang bisa dipakai ulang (model + collision)
  ui/           menu utama, HUD, menu jeda, dialog, epilog
scripts/
  autoload/     GameManager.cs (progres antarlevel)
  player/  
  enemies/  
  interactables/  
  ui/
tools/
  blender/      skrip Python pembuat aset; hasil ekspor langsung ke assets/models
  denah/        denah ASCII + bangun_denah.py pembuat scenes/environment/struktur
```

Folder `tools/` berisi berkas `.gdignore` supaya Godot tidak memindainya.

## Pembagian kerja (dari GDD)

| Anggota | Berkas utama |
|---|---|
| Alvin | `level1.tscn`, skrip pemain, `PatrolAI.cs`, `BaseEnemy.tscn`, aset A-01 sampai A-05 |
| Callista | lingkungan level 2, tata suara, daftar sumber aset, catatan uji, aset B-01 sampai B-05 |
| Maulida | `level2.tscn`, `level3.tscn`, `GameManager.cs`, antarmuka, varian E-02, aset C-01 sampai C-05 |

## Pengaturan proyek

Input Map yang sudah tersedia:

| Aksi | Tombol |
|---|---|
| `move_forward`, `move_back`, `move_left`, `move_right` | W, S, A, D |
| `sprint` | Shift |
| `crouch` | Ctrl (tahan) |
| `jump` | Spasi |
| `interact` | E |
| `pause` | Esc |

Renderer memakai **Compatibility** supaya ringan di laptop anggota. Jika semua laptop
kuat, renderer dapat diganti di Project Settings › Rendering › Renderer.

`GameManager` sudah terpasang sebagai autoload. Panggil dari skrip lain, misalnya
`GameManager.Instance.AmbilUang();`. Selama menu jeda belum dibuat, tombol Esc di dalam
level kembali ke menu utama.

## Aset Python

Setiap anggota membuat minimal lima aset dengan skrip Python di Blender. Skrip disimpan di
`tools/blender`, sedangkan hasil ekspornya (GLB) masuk ke `assets/models`. Cara
menjalankan skrip dan aturan modelnya ada di [tools/blender/README.md](tools/blender/README.md).
