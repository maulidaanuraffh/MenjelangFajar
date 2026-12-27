using System.Collections.Generic;
using Godot;

namespace MenjelangFajar;

/// <summary>
/// Pengatur Level 1 (Dapur dan Ruang Tengah):
/// 3 kantong uang, kunci lorong di paku 2,7 m, dingklik, sajen (+20 dtk), dan pintu lorong.
/// </summary>
public partial class Level1 : Node3D
{
    private Hud _hud;
    private LayarAkhir _layar;

    public override void _Ready()
    {
        GameManager gm = GameManager.Instance;
        gm.TandaiLevel(0);
        gm.UangBerubah += PadaUangBerubah;
        gm.KunciBerubah += PadaKunciBerubah;

        var pintu = GetNode<Pintu>("Barang/PintuLorong");
        pintu.BisaPakaiKunci = true;
        pintu.NaikLevel = true;
        pintu.ArahBukaPaksa = -1.0f; // buka ke dalam Ruang Tengah agar lorong bebas patroli Bagas

        if (GetNodeOrNull<Kunci>("Barang/KunciLorong") is Kunci kunciLorong)
            kunciLorong.TinggiMinimalPemain = 0.55f;

        _hud = GetNode<Hud>("Hud");
        _layar = GetNode<LayarAkhir>("LayarAkhir");

        var waktu = GetNode<WaktuLevel>("WaktuLevel");
        waktu.Habis += Kesiangan;
        waktu.Mulai(GameManager.LamaPermainan);

        if (GetNodeOrNull<PatrolAI>("Penjaga/Bagas") is PatrolAI bagas)
        {
            bagas.AturTidur(true);
            bagas.BatasXMin = 5.1f; // Bagas tidak keluar rumah lewat pintu barat dapur
            bagas.Tertangkap += Tertangkap;
        }

        if (GetNodeOrNull<KantongUang>("Barang/KantongL1_1") is KantongUang l1)
        {
            l1.Diambil += _ => _hud.Pesan("Ucil: “Satu… dua… tiga…” — Pocong: “Cil, fokus dulu!”", 4.5);
        }

        GetNode<PocongPemandu>("Pocong").BeriPetunjuk(_hud, PetunjukTersisa);

        PerbaruiTujuan();
        _hud.Pesan("Ambil 3 kantong uang warga dan kunci lorong di paku tinggi.", 5.5);
    }

    public override void _ExitTree()
    {
        if (GameManager.Instance != null)
        {
            GameManager.Instance.UangBerubah -= PadaUangBerubah;
            GameManager.Instance.KunciBerubah -= PadaKunciBerubah;
        }
    }

    private void PadaUangBerubah(int jumlah, int target) => PerbaruiTujuan();

    private void PadaKunciBerubah(bool punyaKunci)
    {
        if (punyaKunci)
            _hud.Pesan("Kunci lorong didapat!", 3.0);
        PerbaruiTujuan();
    }

    private void PerbaruiTujuan()
    {
        GameManager gm = GameManager.Instance;
        if (gm == null || _hud == null || !IsInstanceValid(_hud))
            return;

        if (!gm.PunyaKunci)
            _hud.AturTujuan($"Cari kunci lorong ({gm.Uang}/{gm.TargetSekarang})");
        else if (!gm.UangCukup)
            _hud.AturTujuan($"Cari kantong uang ({gm.Uang}/{gm.TargetSekarang})");
        else
            _hud.AturTujuan("Buka pintu lorong");
    }

    /// <summary>Ucapan Pocong di jendela dapur, hanya untuk tujuan yang belum selesai.</summary>
    private IEnumerable<string> PetunjukTersisa()
    {
        GameManager gm = GameManager.Instance;
        if (gm.PunyaKunci && gm.UangCukup)
        {
            yield return "Uang dan kunci sudah lengkap. Buka pintu lorong di ruang tengah, Cil.";
            yield break;
        }

        if (!gm.PunyaKunci)
            yield return "Kunci lorong ada di paku tinggi itu. Bawa dingklik ke bawahnya, lalu lompat.";
        if (HasNode("Barang/KantongL1_1"))
            yield return "Di lantai dekat meja kendi ada kantong uang, Cil.";
        if (HasNode("Barang/KantongL1_2"))
            yield return "Coba lihat di samping celengan ayam, di ruang tengah.";
        if (HasNode("Barang/KantongL1_3"))
            yield return "Di atas meja kecil di ruang tengah juga ada kantong uang.";
        yield return "Bagas tidur di ruang tengah. Merunduk kalau lewat di dekatnya, dia gampang bangun.";
    }

    private void Kesiangan()
    {
        _layar.Tampilkan(
            "Kesiangan",
            "Ayam sudah berkokok sebelum Ucil membuka pintu lorong.",
            "Ulangi Level",
            GameManager.Instance.UlangiLevel
        );
    }

    private void Tertangkap(string namaPenjaga)
    {
        if (GetNodeOrNull<WaktuLevel>("WaktuLevel") is WaktuLevel waktu)
            waktu.Berjalan = false;
        if (GetNodeOrNull<Node3D>("Player") is Node3D pemain)
            pemain.SetPhysicsProcess(false);

        _layar.Tampilkan(
            "Tertangkap",
            $"{namaPenjaga} terbangun mendengar langkah lari Ucil!",
            "Ulangi Level",
            GameManager.Instance.UlangiLevel
        );
    }
}
