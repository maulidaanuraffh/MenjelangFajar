using Godot;

namespace MenjelangFajar;

/// <summary>
/// Alur level 2: ambil kunci ruang kerja dan lengkapi uang 6/6, lalu buka pintu ruang kerja
/// untuk naik ke level 3.
/// </summary>
public partial class Level2 : Node3D
{
    /// <summary>Untuk level 2 dan 3 sekaligus, karena sisanya dibawa ke level 3.</summary>
    [Export] public float LamaDetik = 360.0f;

    /// <summary>
    /// Uang di awal level jika level2.tscn dijalankan langsung (F6). Isi 6 selama kantong
    /// uang belum dipasang, dan 3 untuk menguji syarat uang di pintu.
    /// </summary>
    [Export] public int UjiUang = 6;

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
            pintuLorong.BukaLangsung(1.0f);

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
}
