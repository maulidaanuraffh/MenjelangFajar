using Godot;

namespace MenjelangFajar;

/// <summary>
/// Alur level 3: panel, brankas, Buku Utang, pelarian paling lama 30 detik, lalu epilog
/// yang ditentukan oleh Akta Tanah Sitaan.
/// </summary>
public partial class Level3 : Node3D
{
    private const string Perabot = "Rumah/RuangKerja/Perabot/";

    [Export] public float BatasPelarian = 30.0f;

    /// <summary>Hanya berlaku saat level3.tscn dijalankan langsung (F6), untuk melihat epilog kedua.</summary>
    [Export] public bool UjiDenganAkta;

    private WaktuLevel _waktu;
    private Hud _hud;
    private LayarAkhir _layar;
    private CharacterBody3D _pemain;
    private Sajen _sajen;
    private KaitJendela _kait;

    public override void _Ready()
    {
        GameManager.Instance.TandaiLevel(2, UjiDenganAkta);

        _waktu = GetNode<WaktuLevel>("WaktuLevel");
        _hud = GetNode<Hud>("Hud");
        _layar = GetNode<LayarAkhir>("LayarAkhir");
        _pemain = GetNode<CharacterBody3D>("Player");
        _sajen = GetNode<Sajen>("Barang/Sajen");
        _kait = GetNode<KaitJendela>(Perabot + "JendelaKeluar/Kait");
        var panel = GetNode<PanelGeser>(Perabot + "LemariArsip/PanelGeser");
        var brankas = GetNode<PintuBrankas>(Perabot + "Brankas/Model/Brankas_Pintu_Engsel/BadanPintu");
        var buku = GetNode<BukuUtang>(Perabot + "BukuUtang");

        panel.Terbuka += () => brankas.Terkunci = false;
        brankas.Terbuka += () => buku.Terkunci = false;
        buku.Diambil += MulaiPelarian;
        _kait.Dibuka += Kabur;
        _waktu.Habis += Kesiangan;

        _hud.AturTujuan("Cari Buku Utang");
        _hud.Pesan("Pocong: “Kalau Juragan repot-repot menebar kacang di situ, apa yang dia lindungi?”", 6);
    }

    private void MulaiPelarian()
    {
        _waktu.Batasi(BatasPelarian);
        _kait.Terkunci = false;
        if (IsInstanceValid(_sajen))
            _sajen.Terkunci = true;
        _hud.AturTujuan("Kabur lewat jendela");
        _hud.Pesan("Pocong: “Cil, cepat keluar!”", 4);
    }

    private void Kabur()
    {
        _waktu.Berjalan = false;
        _pemain.SetPhysicsProcess(false);

        // Ucil melewati ambang 0,7 m, mendarat di luar, lalu menoleh ke Pocong.
        Node3D jendela = _kait.GetParent<Node3D>();
        Vector3 luar = jendela.ToGlobal(new Vector3(-0.9f, 0, 0.95f));
        Vector3 arah = GetNode<Node3D>("Pocong").GlobalPosition - luar;
        float hadap = Mathf.Atan2(-arah.X, -arah.Z);
        float awal = _pemain.Rotation.Y;

        Tween lompat = CreateTween();
        lompat.TweenInterval(0.3f);
        lompat.TweenProperty(_pemain, "global_position", jendela.ToGlobal(new Vector3(0, 0.75f, 0.2f)), 0.4f);
        lompat.TweenProperty(_pemain, "global_position", luar, 0.5f);
        lompat.Parallel().TweenProperty(_pemain, "rotation:y", awal + Mathf.AngleDifference(awal, hadap), 0.5f);
        lompat.Parallel().TweenProperty(_pemain.GetNode("Kepala"), "rotation:x", 0.0f, 0.5f);
        lompat.TweenInterval(1.2f);
        lompat.TweenCallback(Callable.From(Epilog));
    }

    private void Epilog()
    {
        bool akta = GameManager.Instance.PunyaAkta;
        string judul = akta ? "Juragan Bangkrut Total" : "Utang Lunas";
        string isi = akta
            ? "Uang warga kembali, dan Buku Utang membuktikan kecurangan Juragan Broto. Dengan Akta Tanah Sitaan sebagai bukti, warga juga mendapatkan tanah mereka lagi. Juragan kehilangan kekayaannya."
            : "Uang warga kembali, dan Buku Utang membuktikan kecurangan Juragan Broto. Warga bebas dari utang, tetapi tanpa akta, tanah mereka masih dikuasai Juragan.";
        _layar.Tampilkan(judul, $"{isi}\n\nSisa waktu {WaktuLevel.Tulis(_waktu.Sisa)}",
            "Main Lagi", GameManager.Instance.MulaiBaru);
    }

    private void Kesiangan()
    {
        _layar.Tampilkan("Kesiangan", "Ayam sudah berkokok sebelum Ucil sempat kabur.",
            "Ulangi Level", GameManager.Instance.UlangiLevel);
    }
}
