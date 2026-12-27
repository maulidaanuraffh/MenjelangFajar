using Godot;

namespace MenjelangFajar;

/// <summary>
/// Pembuka di halaman belakang, tanpa batas waktu. Urutannya: latar cerita, menemui Pocong
/// (berjalan dan E), merunduk di balik semak, mengintip Mang Dirman, listrik padam, lalu masuk
/// lewat pintu dapur ke level 1.
/// </summary>
public partial class Pembuka : Node3D
{
    private enum Tahap { Cerita, Temui, Bicara, Merunduk, Mengintip, Masuk, Selesai }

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
    private const string PesanMasuk = "Pocong: “Ayo buka pintu dan masuk ke dapur, Cil. Kalau bingung, cari aku di jendela dapur.”";
    private const string PesanBatas = "Pocong: “Jangan ke sana, Cil. Nanti ketahuan.”";
    private const double Selamanya = 86400; // pesan tetap tampil sampai diganti
    private const float LamaTahanMerunduk = 0.75f; // jeda setelah merunduk supaya animasi jongkok selesai dulu

    private Hud _hud;
    private PlayerController _pemain;
    private PocongPemandu _pocong;
    private Pintu _pintu;
    private Area3D _balikSemak;
    private Camera3D _kamera;
    private Node3D _listrik;
    private Tahap _tahap = Tahap.Cerita;
    private int _baris;
    private float _waktuMerunduk;

    public override void _Ready()
    {
        _hud = GetNode<Hud>("Hud");
        _pemain = GetNode<PlayerController>("Player");
        _pocong = GetNode<PocongPemandu>("Pocong");
        _pintu = GetNode<Pintu>("Barang/PintuDapur");
        _balikSemak = GetNode<Area3D>("Pemicu/BalikSemak");
        _kamera = GetNode<Camera3D>("KameraPeristiwa");
        _listrik = GetNode<Node3D>("Listrik");

        // Pintu dapur belum bisa dipakai sebelum listrik padam; saat dibuka Ucil jalan masuk sendiri ke dalam dapur.
        _pintu.CollisionLayer = 0;
        _pintu.Terkunci = false;
        _pintu.NaikLevel = false;
        _pintu.ArahBukaPaksa = -1.0f;

        GetNode<AnimasiPenjaga>("Penjaga/MangDirman/Model").DudukTerjaga();
        _pocong.Disapa += SaatPocongDisapa;
        GetNode<Area3D>("Pemicu/BatasTutorial").BodyEntered += _ => PesanSebentar(PesanBatas);
        GetNode<Area3D>("Pemicu/MasukDapur").BodyEntered += SaatMasukDapur;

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
        if (_tahap != Tahap.Merunduk)
            return;
        if (_pemain.SedangMerunduk && _balikSemak.OverlapsBody(_pemain))
        {
            _waktuMerunduk += (float)delta;
            if (_waktuMerunduk >= LamaTahanMerunduk)
                Mengintip();
        }
        else
        {
            _waktuMerunduk = 0f;
        }
    }

    /// <summary>Kamera naik dari mata Ucil ke atas semak, lalu menyorot Mang Dirman dan rumah yang padam.</summary>
    private void Mengintip()
    {
        _tahap = Tahap.Mengintip;
        _waktuMerunduk = 0f;
        KunciPemain(true);
        _hud.AturTujuan("");
        _hud.Pesan("", 0);
        _kamera.GlobalTransform = KameraPemain.GlobalTransform;
        _kamera.Fov = KameraPemain.Fov;
        _kamera.MakeCurrent();

        Tween adegan = CreateTween();
        adegan.TweenInterval(0.15f);
        GerakkanKamera(adegan, "Pemicu/LihatSemak", 55, 1.4f);
        adegan.TweenInterval(0.45f);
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
        adegan.TweenInterval(1.25f);
        // Kembalikan kamera secara halus ke posisi mata pemain sebelum melepas kontrol.
        adegan.TweenProperty(_kamera, "global_transform", KameraPemain.GlobalTransform, 1.85f)
            .SetTrans(Tween.TransitionType.Cubic).SetEase(Tween.EaseType.InOut);
        adegan.Parallel().TweenProperty(_kamera, "fov", KameraPemain.Fov, 1.85f)
            .SetTrans(Tween.TransitionType.Cubic).SetEase(Tween.EaseType.InOut);
        adegan.TweenCallback(Callable.From(BolehMasuk));
    }

    /// <summary>Menggeser kamera ke posisi dan arah sebuah penanda, sambil mengubah sudut pandangnya.</summary>
    private void GerakkanKamera(Tween adegan, string penanda, float fov, float lama)
    {
        Transform3D tujuan = GetNode<Node3D>(penanda).GlobalTransform;
        adegan.TweenProperty(_kamera, "global_transform", tujuan, lama)
            .SetTrans(Tween.TransitionType.Cubic).SetEase(Tween.EaseType.InOut);
        adegan.Parallel().TweenProperty(_kamera, "fov", fov, lama)
            .SetTrans(Tween.TransitionType.Cubic).SetEase(Tween.EaseType.InOut);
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

    private void SaatMasukDapur(Node3D badan)
    {
        if (_tahap != Tahap.Masuk || badan != _pemain)
            return;
        _tahap = Tahap.Selesai;
        _hud.AturTujuan("");
        _hud.Pesan("", 0);
        // Biarkan Ucil melangkah masuk 0,5 detik agar transisi fade ke Level 1 terasa alami.
        Tween jeda = CreateTween();
        jeda.TweenInterval(0.5f);
        jeda.TweenCallback(Callable.From(() =>
        {
            KunciPemain(true);
            GameManager.Instance.LevelBerikutnya();
        }));
    }
}
