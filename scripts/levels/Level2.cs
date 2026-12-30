using System.Collections.Generic;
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

    private const string JalurLemari = "Rumah/LorongKamar/Perabot/LemariJuragan/Model";

    private Hud _hud;
    /// <summary>Jeda paling singkat antarketukan dari lemari, dalam detik.</summary>
    private const double JedaKetukan = 20;

    private PocongPemandu _pocong;
    private PintuLemari _pintuLemari;
    private double _sejakKetukan = JedaKetukan;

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

        PintuRumah.BukaKunci(this);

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
        SiapkanPocong();
        PerbaruiTujuan();
    }

    /// <summary>
    /// Pocong bersembunyi di separuh lemari Juragan dan baru terlihat setelah Ucil membukanya.
    /// Papan raknya disembunyikan karena setinggi badan Pocong.
    /// </summary>
    private void SiapkanPocong()
    {
        Node lemari = GetNode(JalurLemari);
        ((Node3D)lemari.FindChild("Lemari_Shelf", true, false)).Visible = false;

        _pocong = GetNode<PocongPemandu>("Pocong");
        _pocong.GetNode<Node3D>("Bentuk").Position += new Vector3(0, 0, -0.1f); // supaya terjangkau di depan badan lemari
        _pocong.BeriPetunjuk(_hud, PetunjukTersisa);
        _pocong.Visible = false;
        _pocong.CollisionLayer = 0;

        _pintuLemari = GetNode<PintuLemari>("Barang/PintuLemari");
        _pintuLemari.Daun = (Node3D)lemari.FindChild("Lemari_Door_Left", true, false);
        _pintuLemari.Dibuka += PocongMengejutkan;
        GetNode<Area3D>("Pemicu/DekatLemari").BodyEntered += MengetukDariLemari;
    }

    public override void _Process(double delta) => _sejakKetukan += delta;

    /// <summary>Memancing Ucil membuka lemari, tanpa menyebut siapa yang ada di dalamnya.</summary>
    private void MengetukDariLemari(Node3D badan)
    {
        if (badan is not PlayerController || _pintuLemari.SudahDibuka || _sejakKetukan < JedaKetukan)
            return;
        _sejakKetukan = 0;
        _pintuLemari.Bergetar();
        _hud.Pesan("Duk… duk… Ada suara dari dalam lemari.", 4);
    }

    private void PocongMengejutkan()
    {
        _pocong.Visible = true;
        _pocong.CollisionLayer = 8;
        _pocong.Bilang(HasNode("Barang/KantongL2_1")
            ? "Cilukba! Ini aku, Cil. Radio Mang Dirman masih pakai baterai, lho."
            : "Cilukba! Ini aku, Cil. Kalau bingung, tanya aku.");
    }

    /// <summary>Ucapan Pocong di lemari, hanya untuk tujuan yang belum selesai.</summary>
    private IEnumerable<string> PetunjukTersisa()
    {
        GameManager gm = GameManager.Instance;
        if (gm.PunyaKunci && gm.UangCukup)
            yield return "Sudah lengkap, Cil. Ruang kerja ada di ujung lorong.";

        if (!gm.PunyaKunci)
            yield return "Kunci ruang kerja ada di laci samping ranjang Juragan.";
        if (HasNode("Barang/KantongL2_3"))
            yield return "Ada kantong uang di lantai, di sisi lain ranjang Juragan.";
        if (HasNode("Barang/KantongL2_1"))
        {
            yield return "Di gudang masih ada uang warga. Keluarnya lewat pintu dapur.";
            yield return "Radio Mang Dirman masih pakai baterai, Cil. Nyalakan, lalu menyelinap ke gudang.";
        }
        yield return "Bagas bolak-balik di lorong. Kamarnya kosong, tunggu di sana sampai dia lewat.";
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
