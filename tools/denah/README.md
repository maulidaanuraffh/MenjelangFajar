# Denah rumah

Rumah Juragan Broto, gudang dan halaman dibangun dari denah ASCII, seperti
tugas Blender modul 1. Hasilnya berupa scene Godot, bukan model Blender.

| Berkas | Isi |
|---|---|
| `denah_rumah.txt` | Denah 48 × 40 karakter. Satu karakter = 0,5 m, baris pertama = utara. |
| `denah_config.json` | Arti setiap karakter, warna, tinggi dinding, ukuran pintu dan jendela, pembagian area. |
| `bangun_denah.py` | Membaca keduanya lalu menulis `scenes/environment/struktur/<Area>_Struktur.tscn`. |

## Cara menjalankan

Dari folder proyek (Propleyer):

```
python tools/denah/bangun_denah.py
```

Setelah itu buka Godot. Scene struktur akan dimuat ulang otomatis.

## Arti karakter

| Karakter | Arti |
|---|---|
| `#` | dinding setinggi 3,2 m |
| `+` | pintu (bukaan 2,1 m) |
| `K` | pintu terkunci (ruang tengah ke lorong, ruang kerja, pintu depan) |
| `_` | bukaan tanpa pintu (dapur ke ruang tengah) |
| `=` | jendela, ambang 0,9 sampai 2,0 m |
| `J` | jendela keluar ruang kerja untuk aset C-03, ambang 0,7 sampai 2,9 m |
| `d t s` | dapur, ruang tengah, serambi |
| `l j b` | lorong, kamar Juragan, kamar Bagas |
| `g` | gudang |
| `k` | ruang kerja |
| `.` `,` | tanah halaman, jalan setapak |
| `*` | semak setinggi 1 m |
| `~` | semak rendah setinggi 0,6 m |
| `1`–`6` | penanda: bangku Mang Dirman, radio, titik mulai Ucil, tiga posisi Pocong |

## Koordinat

Sudut barat laut lahan berada di (0, 0, 0). Sumbu +X mengarah ke timur dan +Z
ke selatan, jadi lahan 24 × 20 m membentang sampai (24, 0, 20). Kolom ke-c
dan baris ke-r berada di x = c × 0,5 dan z = r × 0,5.

## Aturan pakai

- Ubah rumah lewat `denah_rumah.txt` atau `denah_config.json`, lalu jalankan
  ulang skrip. Scene di `struktur/` selalu ditimpa, jadi jangan disunting di Godot.
- Perabot, pintu, lampu, pohon dan benda interaksi ditaruh di `scenes/environment/area/<Area>.tscn`.
  Skrip hanya membuat scene area dan `Rumah.tscn` jika belum ada, jadi isinya aman.
- Setiap pintu dan jendela punya `Marker3D` di simpul `Bukaan`, misalnya
  `PintuTerkunci_RuangTengah_Lorong`. Pasang scene pintu di posisi penanda itu.
- Pohon tidak ada di denah. Pohon adalah instance `scenes/props/Pohon.tscn` di simpul
  `Pohon` pada scene area, jadi bisa digeser, diduplikat (Ctrl+D) atau dihapus
  langsung di Godot. Untuk mengganti bentuknya dengan model E-09, ubah `Pohon.tscn`.
- Simpul `Atap` adalah plafon datar. Di editor sengaja disembunyikan supaya isi rumah mudah
  ditata, lalu dimunculkan bersama atap sirap oleh `AtapRumah.cs` saat permainan berjalan.
