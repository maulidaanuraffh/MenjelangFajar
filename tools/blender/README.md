# Skrip aset Blender

Folder ini berisi skrip Python pembuat aset. Godot tidak memindai folder `tools/`
karena ada berkas `.gdignore`.

## Cara menjalankan

1. Buka Blender 3.6 atau lebih baru.
2. Pindah ke tab **Scripting**, pilih **Text › Open**, lalu buka skripnya dari folder ini.
3. Tekan **Run Script**. Adegan dikosongkan, model dibuat, lalu GLB tersimpan di
   `assets/models`.
4. Jika skrip diubah di luar Blender, muat ulang dengan **Text › Reload** (Alt + R)
   sebelum menjalankannya lagi.

## Aturan model

- Satuan meter. Ukuran mengikuti GDD.
- Titik asal di tengah alas model supaya model langsung berdiri di lantai saat
  diletakkan di Godot.
- Sisi depan model menghadap +Y di Blender, yang menjadi -Z di Godot.
- Bagian yang bisa bergerak (pintu, laci, engsel) dibuat sebagai objek terpisah dan
  diberi nama yang jelas.
- Tulis kode aset, nama pembuat, dan cara pakai di komentar bagian atas skrip.

## Folder hasil ekspor

Saat dijalankan dari Text Editor, `__file__` hanya berisi nama teks, jadi folder skrip
diambil dari teks yang sedang dibuka. Salin dua fungsi ini ke skrip baru:

```python
def folder_skrip():
    try:
        f = os.path.abspath(__file__)
        if os.path.isfile(f):
            return os.path.dirname(f)
    except NameError:
        pass
    sd = getattr(bpy.context, "space_data", None)
    teks = getattr(sd, "text", None)
    if teks is not None and teks.filepath:
        return os.path.dirname(bpy.path.abspath(teks.filepath))
    for t in bpy.data.texts:
        if t.filepath:
            return os.path.dirname(bpy.path.abspath(t.filepath))
    return os.path.expanduser("~")


def ekspor(nama_berkas):
    keluar = os.path.normpath(os.path.join(folder_skrip(), "..", "..", "assets", "models"))
    os.makedirs(keluar, exist_ok=True)
    jalur = os.path.join(keluar, nama_berkas)
    bpy.ops.export_scene.gltf(filepath=jalur, export_format='GLB')
    print("Diekspor:", jalur)
```

## Daftar aset

Setiap pembuat mencatat asetnya di [DAFTAR_ASET.md](DAFTAR_ASET.md): kode, nama aset,
pembuat, skrip, berkas hasil ekspor, dan level tempat aset dipakai.
