using Godot;

namespace MenjelangFajar;

/// <summary>Rute patroli yang dipakai level 2 dan level 3 supaya selalu sama.</summary>
public static class PatroliPenjaga
{
    /// <summary>Bagas menyusuri lorong L di dalam rumah.</summary>
    public static void MulaiBagas(PatrolAI bagas)
    {
        bagas.ModeTidur = false;
        bagas.BatasXMin = 5.1f; // Bagas tidak keluar rumah lewat pintu barat dapur
        bagas.RutePatroli = new[]
        {
            new Vector3(21.0f, 0.05f, 14.5f), // ujung timur lorong (dekat kamar Bagas)
            new Vector3(16.5f, 0.05f, 14.5f), // simpang lorong L
            new Vector3(16.5f, 0.05f, 20.5f), // depan pintu ruang kerja
            new Vector3(16.5f, 0.05f, 14.5f), // kembali ke simpang
            new Vector3(9.5f, 0.05f, 14.5f),  // ujung barat lorong
        };
    }

    /// <summary>Mang Dirman berjaga di bangku gudang (Z = -7) lalu menyusuri jalan batu panjang berliku.</summary>
    public static void MulaiMangDirman(PatrolAI dirman)
    {
        dirman.ModeTidur = false;
        dirman.PekaRadio = true;
        dirman.BatasXMax = 10.2f; // Batas timur halaman gudang
        dirman.BolehMasukRumah = false; // Mang Dirman hanya di halaman luar & gudang, dilarang masuk rumah/dapur
        var bangku = new Vector3(8.25f, 0.05f, -7.0f);
        dirman.RutePatroli = new[]
        {
            bangku, bangku, bangku, bangku,   // titik yang diulang membuatnya diam lebih lama di bangku
            new Vector3(7.7f, 0.05f, -5.05f), // sudut timur gudang
            new Vector3(6.9f, 0.05f, -4.5f),
            new Vector3(5.0f, 0.05f, -4.25f), // depan pintu gudang
            new Vector3(4.0f, 0.05f, -3.2f),
            new Vector3(3.0f, 0.05f, -1.75f), // kelokan barat atas
            new Vector3(4.5f, 0.05f, -0.25f),
            new Vector3(6.0f, 0.05f, 1.25f),  // kelokan timur tengah
            new Vector3(4.0f, 0.05f, 3.75f),  // kelokan barat tengah
            new Vector3(5.0f, 0.05f, 6.5f),
            new Vector3(4.0f, 0.05f, 8.8f),
            new Vector3(3.0f, 0.05f, 10.5f),  // jalan batu selatan
            new Vector3(4.0f, 0.05f, 12.8f),  // ujung selatan dekat dapur, lalu pulang lewat jalur yang sama
            new Vector3(3.0f, 0.05f, 10.5f),
            new Vector3(4.0f, 0.05f, 8.8f),
            new Vector3(5.0f, 0.05f, 6.5f),
            new Vector3(4.0f, 0.05f, 3.75f),
            new Vector3(6.0f, 0.05f, 1.25f),
            new Vector3(4.5f, 0.05f, -0.25f),
            new Vector3(3.0f, 0.05f, -1.75f),
            new Vector3(4.0f, 0.05f, -3.2f),
            new Vector3(5.0f, 0.05f, -4.25f),
            new Vector3(6.9f, 0.05f, -4.5f),
            new Vector3(7.7f, 0.05f, -5.05f),
        };
    }
}
