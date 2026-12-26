using Godot;

namespace MenjelangFajar;

/// <summary>
/// Alur level 2: ambil kunci ruang kerja dan lengkapi uang 5/5, lalu buka pintu ruang kerja
/// untuk naik ke level 3. Waktunya melanjutkan sisa waktu level 1.
/// </summary>
public partial class Level2 : Node3D
{
    /// <summary>Hanya berlaku saat level2.tscn dijalankan langsung (F6), karena tidak ada sisa waktu level 1.</summary>
    [Export] public float UjiLamaDetik = GameManager.LamaPermainan;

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
            PatroliPenjaga.MulaiBagas(bagas);
            bagas.Tertangkap += Tertangkap;
        }

        if (GetNodeOrNull<PatrolAI>("Penjaga/MangDirman") is PatrolAI dirman)
        {
            PatroliPenjaga.MulaiMangDirman(dirman);
            dirman.Tertangkap += Tertangkap;
        }

        _hud = GetNode<Hud>("Hud");
        var waktu = GetNode<WaktuLevel>("WaktuLevel");
        waktu.Habis += Kesiangan;
        waktu.Mulai(gm.WaktuBawaan > 0 ? gm.WaktuBawaan : UjiLamaDetik);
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
