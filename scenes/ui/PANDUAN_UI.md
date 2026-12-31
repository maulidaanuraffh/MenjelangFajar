# Panduan mengubah menu dan HUD

Tampilan dan kode dipisah. Untuk mengganti gaya atau tata letak, skrip C# tidak perlu dibuka.

| Yang ingin diubah | Tempatnya |
|---|---|
| Warna, font, ukuran huruf, kotak tombol dan panel | `assets/themes/surat_utang.tres` (klik dua kali) |
| Letak, urutan, dan ukuran elemen, serta teks tombol | Scene di `scenes/ui/` |
| Gambar kertas, kayu, dan cap | `assets/textures/ui/` |
| Detik mulai waktu kritis dan lebar pesan | Inspector simpul `Hud` |
| Isi pesan, tujuan, dan epilog | `scripts/levels/` |
| Latar cerita di awal | Label di dalam `Halaman` pada `LayarCerita.tscn` |
| Nama tim dan sumber aset di Kredit | Label di dalam `Daftar` pada `Kredit.tscn` |
| Gambar di belakang latar cerita | Kamera di dalam `KameraCerita` pada `scenes/levels/pembuka.tscn` |

Tema dipasang untuk seluruh proyek di *Project Settings > GUI > Theme > Custom*, jadi satu
perubahan berlaku di semua layar. Untuk mencoba tema lain, buat berkas Theme baru dengan nama
gaya yang sama, lalu ganti berkas di pengaturan itu.

## Scene

| Scene | Isi |
|---|---|
| `MainMenu.tscn` | Menu utama |
| `Kredit.tscn` | Kredit yang bergulir, dibuka dari menu utama |
| `LayarCerita.tscn` | Latar cerita sebelum bermain. Satu Label adalah satu halaman |
| `Hud.tscn` | Waktu, tujuan, petunjuk, titik bidik, pesan |
| `MenuJeda.tscn` | Menu Esc, dipasang otomatis di semua level |
| `LayarAkhir.tscn` | Kedua epilog dan layar gagal |
| `PratinjauTema.tscn` | Contoh semua gaya. F6, lalu panah kiri atau kanan. Tidak dipakai di permainan |

Teks di `Hud.tscn` dan `LayarAkhir.tscn` hanya contoh supaya mudah ditata. Skrip menggantinya
saat bermain.

## Nama gaya di tema

Pasang lewat Inspector: *Theme > Type Variation*.

| Gaya | Dipakai untuk |
|---|---|
| `JudulGame` | Nama permainan di menu utama |
| `Judul`, `Subjudul`, `TeksKertas` | Tulisan di atas panel kertas |
| `CapMerah` | Sisa waktu di layar akhir |
| `HudWaktu`, `HudWaktuKritis` | Hitung mundur biasa dan 30 detik terakhir |
| `HudTujuan`, `HudInteraksi`, `HudPesan` | Tujuan, petunjuk E, dan pesan |
| `PanelContainer`, `PanelKertas` | Panel berbingkai kayu dan panel kertas polos |

## Yang jangan diganti

Simpul bertanda `%` dicari oleh skrip lewat namanya, misalnya `%Waktu` dan `%TombolMulai`.
Simpul itu boleh dipindah, digeser, atau diganti gayanya, asalkan nama dan jenisnya tetap.
