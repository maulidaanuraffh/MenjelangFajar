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

    /// <summary>Mang Dirman berjaga di bangku gudang lalu menyusuri jalan batu.</summary>
    public static void MulaiMangDirman(PatrolAI dirman)
    {
        dirman.ModeTidur = false;
        dirman.PekaRadio = true;
        dirman.BatasXMax = 10.2f; // Mang Dirman hanya di halaman luar, tidak masuk rumah
        var bangku = new Vector3(8.25f, 0.05f, 5.0f);
        dirman.RutePatroli = new[]
        {
            bangku, bangku, bangku, bangku,  // titik yang diulang membuatnya diam lebih lama di bangku
            new Vector3(7.7f, 0.05f, 6.95f), // sudut timur gudang
            new Vector3(6.9f, 0.05f, 7.5f),
            new Vector3(5.0f, 0.05f, 7.75f), // depan pintu gudang
            new Vector3(4.0f, 0.05f, 8.8f),
            new Vector3(3.0f, 0.05f, 10.5f), // tengah jalan batu
            new Vector3(4.0f, 0.05f, 12.8f), // ujung selatan, lalu pulang lewat jalan yang sama
            new Vector3(3.0f, 0.05f, 10.5f),
            new Vector3(4.0f, 0.05f, 8.8f),
            new Vector3(5.0f, 0.05f, 7.75f),
            new Vector3(6.9f, 0.05f, 7.5f),
            new Vector3(7.7f, 0.05f, 6.95f),
        };
    }
}
