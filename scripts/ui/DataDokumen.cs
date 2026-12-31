namespace MenjelangFajar;

/// <summary>Data baca yang dapat dipakai ulang oleh jendela dokumen.</summary>
public sealed record DataDokumen(string Id, string Nama, string Deskripsi, string Gambar = null)
{
    public static readonly DataDokumen AktaTanah = new(
        "akta_tanah",
        "Akta Tanah",
        "Dokumen kepemilikan tanah atas nama Broto Sudirman. Kondisi dokumen sudah usang dan terdapat beberapa bagian yang sulit dibaca.",
        "res://assets/models/akta_tanah_Akta_Kertas_Tua.png");
}
