using Godot;

namespace MenjelangFajar;

/// <summary>
/// Alur level 2: ambil kunci ruang kerja dan lengkapi uang 5/5, lalu buka pintu ruang kerja
/// untuk naik ke level 3.
/// </summary>
public partial class Level2 : Node3D
{
    /// <summary>Untuk level 2 dan 3 sekaligus, karena sisanya dibawa ke level 3.</summary>
    [Export] public float LamaDetik = 360.0f;

    /// <summary>
    /// Uang di awal level jika level2.tscn dijalankan langsung (F6). Isi 3 seperti sisa dari
    /// level 1, atau 5 untuk langsung menguji pintu ruang kerja tanpa mengambil kantong.
    /// </summary>
    [Export] public int UjiUang = 3;

    private Hud _hud;

    public override void _Ready()
    {
        GameManager gm = GameManager.Instance;
        gm.TandaiLevel(1, uang: UjiUang);
        gm.KunciBerubah += SaatKunciBerubah;
        gm.UangBerubah += SaatUangBerubah;

        var pintu = GetNode<Pintu>("Barang/PintuKerja");
        pintu.BisaPakaiKunci = true;
        pintu.NaikLevel = true;

        if (GetNodeOrNull<Pintu>("Barang/PintuLorong") is Pintu pintuLorong)
            pintuLorong.BukaLangsung(-1.0f); // terbuka ke dalam Ruang Tengah agar lorong bebas patroli Bagas

        if (GetNodeOrNull<PatrolAI>("Penjaga/Bagas") is PatrolAI bagas)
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
            bagas.Tertangkap += Tertangkap;
        }

        _hud = GetNode<Hud>("Hud");
        var waktu = GetNode<WaktuLevel>("WaktuLevel");
        waktu.Habis += Kesiangan;
        waktu.Mulai(LamaDetik);
        PerbaruiTujuan();
    }

    public override void _ExitTree()
    {
        GameManager.Instance.KunciBerubah -= SaatKunciBerubah;
        GameManager.Instance.UangBerubah -= SaatUangBerubah;
    }

    private void SaatKunciBerubah(bool punyaKunci) => PerbaruiTujuan();

    private void SaatUangBerubah(int jumlah, int target) => PerbaruiTujuan();

    private void PerbaruiTujuan()
    {
        GameManager gm = GameManager.Instance;
        if (!gm.PunyaKunci)
            _hud.AturTujuan("Cari kunci ruang kerja");
        else if (!gm.UangCukup)
            _hud.AturTujuan($"Cari kantong uang ({gm.Uang}/{gm.TargetSekarang})");
        else
            _hud.AturTujuan("Buka ruang kerja");
    }

    private void Kesiangan()
    {
        GetNode<LayarAkhir>("LayarAkhir").Tampilkan("Kesiangan",
            "Ayam sudah berkokok sebelum Ucil menemukan jalan ke ruang kerja.",
            "Ulangi Level", GameManager.Instance.UlangiLevel);
    }

    private void Tertangkap(string namaPenjaga)
    {
        if (GetNodeOrNull<WaktuLevel>("WaktuLevel") is WaktuLevel waktu)
            waktu.Berjalan = false;
        if (GetNodeOrNull<Node3D>("Player") is Node3D pemain)
            pemain.SetPhysicsProcess(false);

        GetNode<LayarAkhir>("LayarAkhir").Tampilkan("Tertangkap",
            $"Ucil ketahuan oleh {namaPenjaga}!",
            "Ulangi Level", GameManager.Instance.UlangiLevel);
    }
}
