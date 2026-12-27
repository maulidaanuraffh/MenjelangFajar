using System.Collections.Generic;
using Godot;

namespace MenjelangFajar;

/// <summary>
/// Pengatur Level 1 (Dapur dan Ruang Tengah):
/// 3 kantong uang, kunci lorong di paku 2,7 m, dingklik, sajen (+20 dtk), dan pintu lorong.
/// </summary>
public partial class Level1 : Node3D
{
    private static bool _pernahNontonIntro;

    private Hud _hud;
    private LayarAkhir _layar;
    private WaktuLevel _waktu;
    private PlayerController _pemain;
    private Tween _tweenIntro;
    private CanvasLayer _lapisanIntro;
    private bool _sedangIntro;
    private bool _bolehLewatiIntro;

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

        // Pintu dapur dibiarkan terbuka sejak awal Level 1 (konsisten dengan Pembuka).
        if (GetNodeOrNull<Pintu>("Barang/PintuDapur") is Pintu pintuDapur)
            pintuDapur.BukaLangsung(-1.0f);

        if (GetNodeOrNull<Kunci>("Barang/KunciLorong") is Kunci kunciLorong)
            kunciLorong.TinggiMinimalPemain = 0.55f;

        _hud = GetNode<Hud>("Hud");
        _layar = GetNode<LayarAkhir>("LayarAkhir");
        _pemain = GetNode<PlayerController>("Player");

        _waktu = GetNode<WaktuLevel>("WaktuLevel");
        _waktu.Habis += Kesiangan;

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

        if (GetNodeOrNull<Area3D>("Pemicu/BatasGudang") is Area3D batasGudang)
        {
            batasGudang.BodyEntered += _ =>
                _hud.Pesan("Pocong: “Jangan ke gudang dulu, Cil. Ambil uang dan kunci di dalam dulu.”", 3.5);
        }

        GetNode<PocongPemandu>("Pocong").BeriPetunjuk(_hud, PetunjukTersisa);

        if (GetNodeOrNull<Camera3D>("KameraIntro") is Camera3D kameraIntro)
        {
            bool bolehLewati = _pernahNontonIntro;
            _pernahNontonIntro = true;
            MainkanIntroBagas(kameraIntro, bolehLewati);
        }
        else
        {
            MulaiGameplay();
        }
    }

    public override void _UnhandledInput(InputEvent @event)
    {
        if (!_sedangIntro || !_bolehLewatiIntro)
            return;
        if (@event.IsActionPressed("ui_accept") || (@event is InputEventKey k && k.Pressed && !k.Echo && k.Keycode == Key.Space))
        {
            GetViewport().SetInputAsHandled();
            AkhiriIntroDenganFade();
        }
    }

    private void MulaiGameplay()
    {
        Input.MouseMode = Input.MouseModeEnum.Captured;
        _pemain.SetPhysicsProcess(true);
        _pemain.SetProcessUnhandledInput(true);
        _waktu.Mulai(GameManager.LamaPermainan);
        PerbaruiTujuan();
        _hud.Pesan("Ambil 3 kantong uang warga dan kunci lorong di paku tinggi.", 5.5);
    }

    /// <summary>
    /// Langsung aktif sejak frame pertama (fade-in masuk langsung ke cutscene Bagas tidur)
    /// sambil Pocong mengingatkan Ucil untuk merunduk (Ctrl).
    /// Tombol Lewati hanya muncul saat pemain mengulang level.
    /// </summary>
    private void MainkanIntroBagas(Camera3D kameraIntro, bool bolehLewati)
    {
        _sedangIntro = true;
        _bolehLewatiIntro = bolehLewati;

        _pemain.Velocity = Vector3.Zero;
        _pemain.SetPhysicsProcess(false);
        _pemain.SetProcessUnhandledInput(false);
        _hud.AturTujuan("");

        Vector3 targetBagas = new(10.42f, 0.65f, 18.0f);
        Vector3 posAwal = new(13.35f, 1.42f, 19.75f);
        Vector3 posAkhir = new(12.75f, 1.20f, 19.05f);

        kameraIntro.GlobalPosition = posAwal;
        kameraIntro.LookAt(targetBagas, Vector3.Up);
        kameraIntro.Fov = 58f;
        kameraIntro.MakeCurrent();

        _hud.Pesan("Pocong: “Ssst… ada Bagas tidur di ruang tengah. Tahan Ctrl buat merunduk kalau dekat dia, Cil!”", 6.2);

        // Siapkan tirai fade lokal + tombol Lewati (khusus saat mengulang level).
        _lapisanIntro = new CanvasLayer { Layer = 20 };
        var tirai = new ColorRect
        {
            Name = "Tirai",
            Color = new Color(0, 0, 0, 0),
            MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        tirai.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        _lapisanIntro.AddChild(tirai);

        if (bolehLewati)
        {
            Input.MouseMode = Input.MouseModeEnum.Visible;
            var tombolLewati = new Button
            {
                Text = "Lewati [Spasi]",
                FocusMode = Control.FocusModeEnum.None,
            };
            tombolLewati.SetAnchorsPreset(Control.LayoutPreset.TopRight);
            tombolLewati.OffsetLeft = -190;
            tombolLewati.OffsetRight = -24;
            tombolLewati.OffsetTop = 24;
            tombolLewati.OffsetBottom = 64;
            tombolLewati.Pressed += AkhiriIntroDenganFade;
            _lapisanIntro.AddChild(tombolLewati);
        }

        AddChild(_lapisanIntro);

        _tweenIntro = CreateTween();
        _tweenIntro.TweenMethod(Callable.From<float>(t =>
        {
            kameraIntro.GlobalPosition = posAwal.Lerp(posAkhir, t);
            kameraIntro.LookAt(targetBagas, Vector3.Up);
            kameraIntro.Fov = Mathf.Lerp(58f, 47f, t);
        }), 0f, 1f, 5.2f).SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.InOut);
        _tweenIntro.TweenInterval(0.45f);
        _tweenIntro.TweenCallback(Callable.From(AkhiriIntroDenganFade));
    }

    private void AkhiriIntroDenganFade()
    {
        if (!_sedangIntro)
            return;
        _sedangIntro = false;
        _bolehLewatiIntro = false;

        if (_tweenIntro != null && _tweenIntro.IsValid())
            _tweenIntro.Kill();

        Camera3D kameraPemain = _pemain.GetNode<Camera3D>("Kepala/Kamera");
        ColorRect tirai = _lapisanIntro?.GetNodeOrNull<ColorRect>("Tirai");

        // Sembunyikan tombol Lewati saat transisi balik ke pemain.
        if (_lapisanIntro != null)
        {
            foreach (Node anak in _lapisanIntro.GetChildren())
            {
                if (anak is Button b)
                    b.Visible = false;
            }
        }

        if (tirai == null)
        {
            kameraPemain.MakeCurrent();
            _lapisanIntro?.QueueFree();
            _lapisanIntro = null;
            MulaiGameplay();
            return;
        }

        Tween transisi = CreateTween();
        transisi.TweenProperty(tirai, "color:a", 1.0f, 0.28f);
        transisi.TweenCallback(Callable.From(() =>
        {
            kameraPemain.MakeCurrent();
            MulaiGameplay();
        }));
        transisi.TweenProperty(tirai, "color:a", 0.0f, 0.32f);
        transisi.TweenCallback(Callable.From(() =>
        {
            _lapisanIntro?.QueueFree();
            _lapisanIntro = null;
        }));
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
