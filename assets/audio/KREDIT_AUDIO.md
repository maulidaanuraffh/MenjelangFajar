# Daftar sumber audio

Semua efek di bawah berlisensi CC0 1.0 dari Freesound dan dikumpulkan oleh Maulida. Rekamannya
dipotong, disamakan kerasnya, dan diubah ke OGG dengan `tools/audio/siapkan_sfx.py`.

| Berkas di `assets/audio/sfx` | Nama karya | Pembuat | Tautan sumber | Dipakai untuk |
|---|---|---|---|---|
| `pintu_buka`, `pintu_terkunci` | Door_Lock_unlock.wav | Astounded | https://freesound.org/people/Astounded/sounds/477787/ | Pintu rumah, pintu lemari, pintu terkunci |
| `laci_buka` | Drawer Open and Close | alegemaate | https://freesound.org/people/alegemaate/sounds/667278/ | Laci nakas |
| `uang_sajen` | Item Pickup Chime | Irolan | https://freesound.org/people/Irolan/sounds/735168/ | Kantong uang dan makan sajen |
| `ketuk_lemari` | Knock on Door/Wood, Knocking 3 Times on Wood.mp3 | sukondi | https://freesound.org/people/sukondi/sounds/553297/ | Ketukan Pocong dari lemari, level 2 |
| `kait_jendela` | Latch - door - close - metal - wood - keys - handle - rattle.wav | ValentinPetiteau | https://freesound.org/people/ValentinPetiteau/sounds/564390/ | Kait jendela, level 3 |
| `kokok_ayam` | Rooster Crowing_27112016 [Processed] | cabled_mess | https://freesound.org/people/cabled_mess/sounds/391313/ | Waktu habis (Kesiangan) |
| `dengkuran` | Man snoring | dmsoler | https://freesound.org/people/dmsoler/sounds/739758/ | Juragan tidur |
| `jangkrik` | Bali night insects geckos frogs3.wav | plymrphx | https://freesound.org/people/plymrphx/sounds/244764/ | Suasana malam |
| `langkah_rumput_1` sampai `5` | Footsteps on grass | ChloePieterse | https://freesound.org/people/ChloePieterse/sounds/764531/ | Langkah Ucil dan penjaga di rumput |

## Mengubah suara di Godot

- **Keras pelan per kelompok:** panel Audio di bawah editor, geser bus Efek, Suasana, atau Musik.
- **Satu suara saja:** buka `scenes/audio/Suara.tscn`, pilih simpulnya, ubah Volume Db atau Stream.
- **Langkah kaki:** `scenes/audio/LangkahKaki.tscn`. **Jangkrik:** `scenes/audio/SuasanaMalam.tscn`.
- **Dengkuran:** simpul Dengkuran di `scenes/props/RanjangJuragan.tscn`.
