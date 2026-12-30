using System.Collections.Generic;
using Godot;

namespace MenjelangFajar;

/// <summary>
/// Alur level 3: ambil Buku Utang (panel, brankas) dan kantong uang terakhir di peti, dalam urutan
/// bebas, lalu pelarian dan epilog. Waktunya melanjutkan sisa
/// waktu level 2 dan terus berjalan selama pelarian. Epilognya ditentukan oleh Akta Tanah
/// Sitaan. Ucil bisa kabur lewat jendela timur, atau lewat pintu
/// ruang kerja lalu keluar dari pintu dapur, yaitu jalan masuknya di level 1. Bagas masih
/// berpatroli di lorong, dan Mang Dirman di halaman gudang.
/// </summary>
public partial class Level3 : Node3D
{
    private const string Perabot = "Rumah/RuangKerja/Perabot/";

    /// <summary>Hanya berlaku saat level3.tscn dijalankan langsung (F6), karena tidak ada sisa waktu level 2.</summary>
    [Export] public float UjiLamaDetik = 180.0f;

    /// <summary>Hanya berlaku saat level3.tscn dijalankan langsung (F6), untuk melihat epilog kedua.</summary>
    [Export] public bool UjiDenganAkta;

    private WaktuLevel _waktu;
    private Hud _hud;
    private LayarAkhir _layar;
    private CharacterBody3D _pemain;
    private KaitJendela _kait;
    private DaunJendela _daun;
    private PocongPemandu _pocong;
    private PatrolAI _bagas;
    private PatrolAI _dirman;
    private Transform3D _pocongDiJendela;
    private bool _kacangDisapu;
    private bool _panelTerbuka;
    private bool _bukuDiambil;
    private bool _melarikanDiri;

    public override void _Ready()
    {
        GameManager.Instance.TandaiLevel(2, UjiDenganAkta);

        _waktu = GetNode<WaktuLevel>("WaktuLevel");
        _hud = GetNode<Hud>("Hud");
        _layar = GetNode<LayarAkhir>("LayarAkhir");
        _pemain = GetNode<CharacterBody3D>("Player");
        _kait = GetNode<KaitJendela>(Perabot + "JendelaKeluar/Kait");
        _pocong = GetNode<PocongPemandu>("Pocong");
        _pocong.BeriPetunjuk(_hud, PetunjukTersisa);
        _daun = GetNode<DaunJendela>(Perabot + "JendelaKeluar/Daun");
        _daun.Pocong = _pocong;
        _pocongDiJendela = _pocong.GlobalTransform;
        _bagas = GetNode<PatrolAI>("Penjaga/Bagas");
        _dirman = GetNode<PatrolAI>("Penjaga/MangDirman");
        var panel = GetNode<PanelGeser>(Perabot + "LemariArsip/PanelGeser");
        var brankas = GetNode<PintuBrankas>(Perabot + "Brankas/Model/Brankas_Pintu_Engsel/BadanPintu");
        var buku = GetNode<BukuUtang>(Perabot + "BukuUtang");

        GetNode<Pintu>("Barang/PintuKerja").Terkunci = false; // sudah dibuka di akhir level 2

        // Keadaan rumah melanjutkan akhir level 2: pintu lorong, kamar, dan gudang terbuka,
        // dan kunci di laci nakas sudah diambil.
        GetNode<Pintu>("Barang/PintuLorong").BukaLangsung(-1.0f);
        PintuRumah.BukaSemua(this);
        GetNode("Barang/Nakas/Model/Nakas_Laci/Kunci").QueueFree();
        GetNode<Laci>("Barang/Nakas/Model/Nakas_Laci/Laci").Interaksi(_pemain);
        PatroliPenjaga.MulaiBagas(_bagas);
        PatroliPenjaga.MulaiMangDirman(_dirman);
        _bagas.Tertangkap += Tertangkap;
        _dirman.Tertangkap += Tertangkap;

        // Setelah dua kali menghitung, pemain diberi tahu cara menyingkirkan kacangnya.
        int hitungan = 0;
        var kacang = GetNode<TumpukanKacang>("Barang/TumpukanKacang");
        kacang.Disapu += () => _kacangDisapu = true;
        kacang.SelesaiMenghitung += () =>
        {
            if (++hitungan == 2)
                _hud.Pesan("Pocong: “Disapu dulu kacangnya, Cil! Nanti kamu menghitung terus.”", 5);
        };

        panel.Terbuka += () =>
        {
            _panelTerbuka = true;
            brankas.Terkunci = false;
        };
        brankas.Terbuka += () => buku.Terkunci = false;
        buku.Diambil += SaatBukuDiambil;

        // Selama di dalam peti, kantong hanya bisa diambil lewat peti yang sudah terbuka.
        var kantong = GetNode<KantongUang>("Barang/KantongPeti");
        kantong.CollisionLayer = 0;
        kantong.Diambil += _ => PeriksaKelengkapan();
        GetNode<Peti>(Perabot + "Dekorasi/PetiKayu/Peti").Isi = kantong;

        _kait.Dibuka += KaburLewatJendela;
        GetNode<Area3D>("Pemicu/MenujuDapur").BodyEntered += PocongPindahKeHalaman;
        GetNode<Area3D>("Pemicu/KeluarDapur").BodyEntered += KaburLewatPintu;
        _waktu.Habis += Kesiangan;
        float bawaan = GameManager.Instance.WaktuBawaan;
        _waktu.Mulai(bawaan > 0 ? bawaan : UjiLamaDetik);

        PerbaruiTujuan();
        _hud.Pesan("Pocong: “Kalau Juragan repot-repot menebar kacang di situ, apa yang dia lindungi?”", 6);
    }

    private string TeksUang => $"({GameManager.Instance.Uang}/{GameManager.Instance.TargetSekarang})";

    private void PerbaruiTujuan()
    {
        if (GameManager.Instance.UangCukup)
            _hud.AturTujuan("Cari Buku Utang");
        else if (_bukuDiambil)
            _hud.AturTujuan($"Cari kantong uang {TeksUang}");
        else
            _hud.AturTujuan($"Cari Buku Utang dan kantong uang {TeksUang}");
    }

    /// <summary>Ucapan Pocong di jendela, hanya untuk tujuan yang belum selesai.</summary>
    private IEnumerable<string> PetunjukTersisa()
    {
        if (!_bukuDiambil)
        {
            if (!_kacangDisapu)
                yield return SapuLidi.YangDigenggam(_pemain) == null
                    ? "Kacang itu bikin kamu berhitung terus. Cari sapu lidi di ruangan ini."
                    : "Nah, sapu kacangnya dari pinggir, Cil. Jangan diinjak.";
            yield return _panelTerbuka
                ? "Brankasnya tidak tertutup rapat. Merunduk, lalu buka."
                : "Ada celah di bagian bawah lemari arsip. Merunduk, lalu geser panelnya.";
        }
        if (!GameManager.Instance.UangCukup)
            yield return "Kantong uang terakhir ada di dalam peti kayu, Cil.";
    }

    private void SaatBukuDiambil()
    {
        _bukuDiambil = true;
        _kait.AlasanTerkunci = "Kantong uang belum lengkap";
        PeriksaKelengkapan();
        if (!_melarikanDiri)
            _hud.Pesan("Pocong: “Cil, uang warga masih kurang satu kantong!”", 4);
    }

    /// <summary>Ucil baru bisa kabur jika Buku Utang dan semua kantong uang sudah di tangan.</summary>
    private void PeriksaKelengkapan()
    {
        if (_bukuDiambil && GameManager.Instance.UangCukup)
            MulaiPelarian();
        else
            PerbaruiTujuan();
    }

    private void MulaiPelarian()
    {
        _melarikanDiri = true;
        _kait.Terkunci = false;
        _daun.Pocong = null; // saat kabur, E di jendela hanya untuk kait
        _pocong.CollisionLayer = 0;
        _hud.AturTujuan("Cari jalan keluar");
        _hud.Pesan("Pocong: “Cil, cepat keluar!”", 4);
    }

    private void KaburLewatJendela()
    {
        BerhentiBermain();
        _pocong.GlobalTransform = _pocongDiJendela;

        // Ucil melewati ambang 0,7 m, mendarat di luar, lalu menoleh ke Pocong.
        Node3D jendela = _kait.GetParent<Node3D>();
        Vector3 luar = jendela.ToGlobal(new Vector3(-0.9f, 0, 0.95f));
        Vector3 arah = _pocong.GlobalPosition - luar;

        Tween lompat = CreateTween();
        lompat.TweenInterval(0.3f);
        lompat.TweenProperty(_pemain, "global_position", jendela.ToGlobal(new Vector3(0, 0.75f, 0.2f)), 0.4f);
        lompat.TweenProperty(_pemain, "global_position", luar, 0.5f);
        MenolehKe(lompat.Parallel(), arah);
        lompat.TweenInterval(1.2f);
        lompat.TweenCallback(Callable.From(Epilog));
    }

    /// <summary>Terjadi di balik dinding, sehingga Pocong sudah menunggu saat Ucil sampai di dapur.</summary>
    private void PocongPindahKeHalaman(Node3D badan)
    {
        if (_melarikanDiri && badan == _pemain)
            _pocong.GlobalTransform = GetNode<Marker3D>("Pemicu/PocongHalaman").GlobalTransform;
    }

    private void KaburLewatPintu(Node3D badan)
    {
        if (!_melarikanDiri || badan != _pemain)
            return;
        BerhentiBermain();

        Tween keluar = CreateTween();
        MenolehKe(keluar, _pocong.GlobalPosition - _pemain.GlobalPosition);
        keluar.TweenInterval(1.2f);
        keluar.TweenCallback(Callable.From(Epilog));
    }

    private void BerhentiBermain()
    {
        _melarikanDiri = false;
        _waktu.Berjalan = false;
        _bagas.Aktif = false; // para penjaga tidak bisa menangkap Ucil selama adegan kabur
        _dirman.Aktif = false;
        _pemain.SetPhysicsProcess(false);
    }

    /// <summary>Ucil menatap Pocong, dan Pocong sendiri selalu menoleh ke Ucil.</summary>
    private void MenolehKe(Tween gerak, Vector3 arah)
    {
        float awal = _pemain.Rotation.Y;
        float hadap = Mathf.Atan2(-arah.X, -arah.Z);
        gerak.TweenProperty(_pemain, "rotation:y", awal + Mathf.AngleDifference(awal, hadap), 0.5f);
        gerak.Parallel().TweenProperty(_pemain.GetNode("Kepala"), "rotation:x", 0.0f, 0.5f);
    }

    private void Epilog()
    {
        bool akta = GameManager.Instance.PunyaAkta;
        string judul = akta ? "Juragan Bangkrut Total" : "Utang Lunas";
        string isi = akta
            ? "Uang warga kembali, dan Buku Utang membuktikan kecurangan Juragan Broto. Dengan Akta Tanah Sitaan sebagai bukti, warga juga mendapatkan tanah mereka lagi. Juragan kehilangan kekayaannya."
            : "Uang warga kembali, dan Buku Utang membuktikan kecurangan Juragan Broto. Warga bebas dari utang, tetapi tanpa akta, tanah mereka masih dikuasai Juragan.";
        _layar.Tampilkan(judul, isi, "Main Lagi", GameManager.Instance.MulaiBaru,
            $"SISA WAKTU {WaktuLevel.Tulis(_waktu.Sisa)}");
    }

    private void Tertangkap(string namaPenjaga)
    {
        BerhentiBermain();
        _layar.Tampilkan("Tertangkap", $"Ucil ketahuan oleh {namaPenjaga}!",
            "Ulangi Level", GameManager.Instance.UlangiLevel);
    }

    private void Kesiangan()
    {
        _layar.Tampilkan("Kesiangan", "Ayam sudah berkokok sebelum Ucil sempat kabur.",
            "Ulangi Level", GameManager.Instance.UlangiLevel);
    }
}
