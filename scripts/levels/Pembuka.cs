using Godot;

namespace MenjelangFajar;

/// <summary>
/// Pembuka di halaman belakang, tanpa batas waktu. Urutannya: latar cerita, menemui Pocong
/// (berjalan dan E), merunduk di balik semak, mengintip Mang Dirman, listrik padam, lalu masuk
/// lewat pintu dapur ke level 1.
/// </summary>
public partial class Pembuka : Node3D
{
    private enum Tahap { Cerita, Temui, Bicara, Merunduk, Mengintip, Masuk }

    /// <summary>Satu baris per tekanan E.</summary>
    private static readonly string[] Percakapan =
    {
        "Pocong: “Akhirnya datang juga, Cil. Itu rumah Juragan Broto.”",
        "Pocong: “Uang warga ada di dalam. Tanganku terikat begini, jadi kamu yang masuk, aku yang kasih petunjuk.”",
        "Pocong: “Begitu kamu di dalam, waktunya jalan. Sebelum ayam berkokok kita harus sudah pulang.”",
        "Pocong: “Rumah ini ada penjaganya. Merunduk di balik semak itu, kita intip dulu.”",
    };

    private const string PesanJalan = "WASD untuk berjalan, tetikus untuk melihat. Dekati Pocong, lalu tekan E.";
    private const string PesanMerunduk = "Dekati semak, lalu tahan Ctrl untuk merunduk.";
    private const string PesanIntip = "Pocong: “Yang di bangku itu masih melek, Cil. Masuk lewat dapur.”";
    private const string PesanListrik = "Pocong: “Listriknya kupadamkan dulu.”";
    private const string PesanMasuk = "Pocong: “Merunduk kalau dekat orang tidur, Cil. Kalau bingung, cari aku di jendela dapur.”";
    private const string PesanBatas = "Pocong: “Jangan ke sana, Cil. Nanti ketahuan.”";
    private const double Selamanya = 86400; // pesan tetap tampil sampai diganti

    private Hud _hud;
    private PlayerController _pemain;
    private PocongPemandu _pocong;
    private Pintu _pintu;
    private Area3D _balikSemak;
    private Camera3D _kamera;
    private Node3D _listrik;
    private Tahap _tahap = Tahap.Cerita;
    private int _baris;

    public override void _Ready()
    {
        _hud = GetNode<Hud>("Hud");
        _pemain = GetNode<PlayerController>("Player");
        _pocong = GetNode<PocongPemandu>("Pocong");
        _pintu = GetNode<Pintu>("Barang/PintuDapur");
        _balikSemak = GetNode<Area3D>("Pemicu/BalikSemak");
        _kamera = GetNode<Camera3D>("KameraPeristiwa");
        _listrik = GetNode<Node3D>("Listrik");

        // Pintu dapur belum bisa dipakai sebelum listrik padam.
        _pintu.CollisionLayer = 0;
        _pintu.Terkunci = false;
        _pintu.NaikLevel = true;

        GetNode<AnimasiPenjaga>("Penjaga/MangDirman/Model").DudukTerjaga();
        _pocong.Disapa += SaatPocongDisapa;
        GetNode<Area3D>("Pemicu/BatasTutorial").BodyEntered += _ => PesanSebentar(PesanBatas);

        var cerita = GetNode<LayarCerita>("LayarCerita");
        cerita.HalamanBerganti += GantiKameraCerita;
        cerita.Selesai += MulaiBermain;
        if (GameManager.Instance.CeritaSelesai)
        {
            MulaiBermain();
            return;
        }
        KunciPemain(true);
        _hud.Visible = false;
        cerita.Mulai();
    }

    /// <summary>Kamera ke-n di KameraCerita menjadi gambar untuk halaman ke-n.</summary>
    private void GantiKameraCerita(int nomor)
    {
        Node kamera = GetNode("KameraCerita");
        if (nomor < kamera.GetChildCount())
            kamera.GetChild<Camera3D>(nomor).MakeCurrent();
    }

    private void MulaiBermain()
    {
        GameManager.Instance.CeritaSelesai = true;
        _tahap = Tahap.Temui;
        _hud.Visible = true;
        KameraPemain.MakeCurrent();
        GetNode<Node3D>("KameraCerita").Visible = false; // mematikan cahaya khusus latar cerita
        Input.MouseMode = Input.MouseModeEnum.Captured;
        KunciPemain(false);
        _hud.AturTujuan("Temui Pocong");
        _hud.Pesan(PesanJalan, Selamanya);
    }

    private Camera3D KameraPemain => _pemain.GetNode<Camera3D>("Kepala/Kamera");

    private void KunciPemain(bool kunci)
    {
        _pemain.Velocity = Vector3.Zero;
        _pemain.SetPhysicsProcess(!kunci);
        _pemain.SetProcessUnhandledInput(!kunci);
    }

    private void SaatPocongDisapa()
    {
        switch (_tahap)
        {
            case Tahap.Temui:
                _tahap = Tahap.Bicara;
                _baris = 0;
                KunciPemain(true);
                _pocong.Petunjuk = "Lanjut";
                _hud.Pesan(Percakapan[0], Selamanya);
                break;
            case Tahap.Merunduk:
                _hud.Pesan(PesanMerunduk, Selamanya);
                break;
            case Tahap.Masuk:
                _hud.Pesan(PesanMasuk, 5);
                break;
        }
    }

    public override void _UnhandledInput(InputEvent @event)
    {
        if (_tahap != Tahap.Bicara || !@event.IsActionPressed("interact"))
            return;
        GetViewport().SetInputAsHandled();
        if (++_baris < Percakapan.Length)
        {
            _hud.Pesan(Percakapan[_baris], Selamanya);
            return;
        }
        _tahap = Tahap.Merunduk;
        _pocong.Petunjuk = "Minta petunjuk";
        KunciPemain(false);
        _hud.AturTujuan("Merunduk di balik semak");
        _hud.Pesan(PesanMerunduk, Selamanya);
    }

    public override void _PhysicsProcess(double delta)
    {
        if (_tahap == Tahap.Merunduk && _pemain.SedangMerunduk && _balikSemak.OverlapsBody(_pemain))
            Mengintip();
    }

    /// <summary>Kamera naik dari mata Ucil ke atas semak, lalu menyorot Mang Dirman dan rumah yang padam.</summary>
    private void Mengintip()
    {
        _tahap = Tahap.Mengintip;
        KunciPemain(true);
        _hud.AturTujuan("");
        _hud.Pesan("", 0);
        _kamera.GlobalTransform = KameraPemain.GlobalTransform;
        _kamera.Fov = KameraPemain.Fov;
        _kamera.MakeCurrent();

        Tween adegan = CreateTween();
        GerakkanKamera(adegan, "Pemicu/LihatSemak", 55, 1.2f);
        adegan.TweenInterval(0.4f);
        adegan.TweenCallback(Callable.From(() =>
        {
            LompatkanKamera("Pemicu/LihatPenjaga", 42);
            _hud.Pesan(PesanIntip, Selamanya);
        }));
        adegan.TweenInterval(4.0f);
        adegan.TweenCallback(Callable.From(() =>
        {
            _pocong.GlobalPosition = GetNode<Node3D>("Pemicu/PocongDekatDapur").GlobalPosition;
            LompatkanKamera("Pemicu/LihatRumah", 75);
            _hud.Pesan(PesanListrik, Selamanya);
        }));
        adegan.TweenInterval(1.8f);
        // Lampu berkedip sebelum padam.
        foreach (float jeda in new[] { 0.08f, 0.12f, 0.07f, 0.35f, 0.06f })
        {
            adegan.TweenCallback(Callable.From(() => _listrik.Visible = !_listrik.Visible));
            adegan.TweenInterval(jeda);
        }
        adegan.TweenCallback(Callable.From(() => _listrik.Visible = false));
        adegan.TweenInterval(1.4f);
        adegan.TweenCallback(Callable.From(BolehMasuk));
    }

    /// <summary>Menggeser kamera ke posisi dan arah sebuah penanda, sambil mengubah sudut pandangnya.</summary>
    private void GerakkanKamera(Tween adegan, string penanda, float fov, float lama)
    {
        Transform3D tujuan = GetNode<Node3D>(penanda).GlobalTransform;
        adegan.TweenProperty(_kamera, "global_transform", tujuan, lama)
            .SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.InOut);
        adegan.Parallel().TweenProperty(_kamera, "fov", fov, lama)
            .SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.InOut);
    }

    private void LompatkanKamera(string penanda, float fov)
    {
        _kamera.GlobalTransform = GetNode<Node3D>(penanda).GlobalTransform;
        _kamera.Fov = fov;
    }

    private void BolehMasuk()
    {
        _tahap = Tahap.Masuk;
        _pintu.CollisionLayer = 8; // lapisan Interaksi
        KameraPemain.MakeCurrent();
        KunciPemain(false);
        _hud.AturTujuan("Masuk lewat pintu dapur");
        _hud.Pesan(PesanMasuk, 6);
    }

    private void PesanSebentar(string teks)
    {
        if (_tahap is Tahap.Temui or Tahap.Merunduk or Tahap.Masuk)
            _hud.Pesan(teks, 3);
    }
}
