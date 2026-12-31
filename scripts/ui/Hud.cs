using Godot;

namespace MenjelangFajar;

/// <summary>
/// HUD selama bermain: waktu, tujuan, petunjuk interaksi, titik bidik, dan pesan Pocong.
/// Skrip ini hanya mengisi teks. Letak diatur di Hud.tscn, sedangkan warna, font, dan kotak
/// diatur di surat_utang.tres. Uang, akta, serta ikon kecurigaan menyusul bersama level 1 dan 2.
/// </summary>
public partial class Hud : CanvasLayer
{
    /// <summary>Mulai sisa detik ini, waktu memakai gaya kritis.</summary>
    [Export] public float BatasKritis = 30.0f;
    [Export] public float LebarPesanMaksimum = 860.0f;
    [Export] public float LamaTambahan = 2.0f;

    [ExportGroup("Gaya di tema")]
    [Export] public StringName GayaWaktu = "HudWaktu";
    [Export] public StringName GayaWaktuKritis = "HudWaktuKritis";

    private Label _waktu;
    private Label _tujuan;
    private Label _interaksi;
    private Label _pesan;
    private Label _tambahan;
    private Label _pegangan;
    private WaktuLevel _sumberWaktu;
    private double _sisaPesan;

    // UI indikator kecurigaan (bar tipis minimalis sesuai tema surat_utang + TERDETEKSI serif + vignette merah)
    private ProgressBar _barCuriga;
    private StyleBoxFlat _gayaBarCuriga;
    private Label _labelTerdeteksi;
    private TextureRect _vignetteMerah;
    private float _waktuKelip;

    // UI bar stamina tipis minimalis di kiri bawah (otomatis sembunyi saat penuh)
    private ProgressBar _barStamina;
    private StyleBoxFlat _gayaBarStamina;
    private float _alfaStamina;
    private float _waktuNgos;

    public override void _Ready()
    {
        _waktu = GetNode<Label>("%Waktu");
        _tujuan = GetNode<Label>("%Tujuan");
        _interaksi = GetNode<Label>("%Interaksi");
        _pesan = GetNode<Label>("%Pesan");
        _tambahan = GetNode<Label>("%Tambahan");
        _pegangan = GetNode<Label>("%Pegangan");

        // Teks di Hud.tscn hanya contoh untuk memudahkan penataan di editor.
        Isi(_waktu, ""); // tetap kosong di pembuka, karena tidak ada hitung mundurnya
        Isi(_tujuan, "");
        Isi(_interaksi, "");
        Isi(_pesan, "");
        Isi(_tambahan, "");
        Isi(_pegangan, "");

        BangunUiKecurigaan();
    }

    private void BangunUiKecurigaan()
    {
        // 0. Vignette hitam malam sinematik (gradasi gelap dari tepi luar ke terang di tengah layar)
        var gradHitam = new Gradient();
        gradHitam.Offsets = new[] { 0.0f, 0.34f, 0.62f, 0.85f, 1.0f };
        gradHitam.Colors = new[]
        {
            new Color(0.0f, 0.01f, 0.03f, 0.0f),
            new Color(0.0f, 0.01f, 0.03f, 0.0f),
            new Color(0.0f, 0.01f, 0.03f, 0.24f),
            new Color(0.0f, 0.01f, 0.02f, 0.56f),
            new Color(0.0f, 0.0f, 0.01f, 0.82f),
        };
        var teksturVignetteHitam = new GradientTexture2D
        {
            Gradient = gradHitam,
            Fill = GradientTexture2D.FillEnum.Radial,
            FillFrom = new Vector2(0.5f, 0.5f),
            FillTo = new Vector2(1.0f, 0.5f),
            Width = 256,
            Height = 256,
        };
        var vignetteHitam = new TextureRect
        {
            Name = "VignetteHitam",
            Texture = teksturVignetteHitam,
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.Scale,
            MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        vignetteHitam.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(vignetteHitam);
        MoveChild(vignetteHitam, 0); // di belakang semua teks HUD & vignette merah

        // 1. Vignette merah gelap sinematik di tepi layar (tengah tetap jernih)
        var grad = new Gradient();
        grad.Offsets = new[] { 0.0f, 0.44f, 0.78f, 1.0f };
        grad.Colors = new[]
        {
            new Color(0.55f, 0.02f, 0.02f, 0.0f),
            new Color(0.55f, 0.02f, 0.02f, 0.0f),
            new Color(0.52f, 0.02f, 0.02f, 0.45f),
            new Color(0.45f, 0.01f, 0.01f, 0.86f),
        };
        var teksturVignette = new GradientTexture2D
        {
            Gradient = grad,
            Fill = GradientTexture2D.FillEnum.Radial,
            FillFrom = new Vector2(0.5f, 0.5f),
            FillTo = new Vector2(1.0f, 0.5f),
            Width = 256,
            Height = 256,
        };
        _vignetteMerah = new TextureRect
        {
            Texture = teksturVignette,
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.Scale,
            MouseFilter = Control.MouseFilterEnum.Ignore,
            Visible = false,
        };
        _vignetteMerah.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(_vignetteMerah);

        // 2. Bar kecurigaan tipis minimalis (tanpa kotak/border plastik, selaras palet surat_utang)
        _barCuriga = new ProgressBar
        {
            MinValue = 0,
            MaxValue = 100,
            ShowPercentage = false,
            MouseFilter = Control.MouseFilterEnum.Ignore,
            Visible = false,
        };
        var gayaLatarBar = new StyleBoxFlat
        {
            BgColor = new Color(0.10f, 0.08f, 0.07f, 0.65f),
            BorderColor = new Color(0.28f, 0.22f, 0.16f, 0.55f),
            BorderWidthLeft = 1,
            BorderWidthRight = 1,
            BorderWidthTop = 1,
            BorderWidthBottom = 1,
            CornerRadiusTopLeft = 2,
            CornerRadiusTopRight = 2,
            CornerRadiusBottomLeft = 2,
            CornerRadiusBottomRight = 2,
        };
        _gayaBarCuriga = new StyleBoxFlat
        {
            BgColor = new Color(0.84f, 0.62f, 0.22f, 0.95f),
            CornerRadiusTopLeft = 2,
            CornerRadiusTopRight = 2,
            CornerRadiusBottomLeft = 2,
            CornerRadiusBottomRight = 2,
        };
        _barCuriga.AddThemeStyleboxOverride("background", gayaLatarBar);
        _barCuriga.AddThemeStyleboxOverride("fill", _gayaBarCuriga);
        _barCuriga.AnchorLeft = 0.5f;
        _barCuriga.AnchorRight = 0.5f;
        _barCuriga.AnchorTop = 0.0f;
        _barCuriga.AnchorBottom = 0.0f;
        _barCuriga.OffsetLeft = -95;
        _barCuriga.OffsetRight = 95;
        _barCuriga.OffsetTop = 76;
        _barCuriga.OffsetBottom = 84;
        AddChild(_barCuriga);

        // 3. Teks "TERDETEKSI" memakai font resmi game (InknutAntiqua-SemiBold.ttf)
        var fontJudul = GD.Load<FontFile>("res://assets/fonts/InknutAntiqua-SemiBold.ttf");
        _labelTerdeteksi = new Label
        {
            Text = "T E R D E T E K S I",
            HorizontalAlignment = HorizontalAlignment.Center,
            VerticalAlignment = VerticalAlignment.Center,
            MouseFilter = Control.MouseFilterEnum.Ignore,
            Visible = false,
        };
        if (fontJudul != null)
            _labelTerdeteksi.AddThemeFontOverride("font", fontJudul);
        _labelTerdeteksi.AddThemeFontSizeOverride("font_size", 36);
        _labelTerdeteksi.AddThemeColorOverride("font_color", new Color(0.88f, 0.15f, 0.12f, 1.0f));
        _labelTerdeteksi.AddThemeColorOverride("font_shadow_color", new Color(0.05f, 0.01f, 0.01f, 0.90f));
        _labelTerdeteksi.AddThemeConstantOverride("shadow_offset_x", 0);
        _labelTerdeteksi.AddThemeConstantOverride("shadow_offset_y", 3);
        _labelTerdeteksi.AddThemeConstantOverride("shadow_outline_size", 6);
        _labelTerdeteksi.AnchorLeft = 0.5f;
        _labelTerdeteksi.AnchorRight = 0.5f;
        _labelTerdeteksi.AnchorTop = 0.34f;
        _labelTerdeteksi.AnchorBottom = 0.34f;
        _labelTerdeteksi.OffsetLeft = -280;
        _labelTerdeteksi.OffsetRight = 280;
        _labelTerdeteksi.OffsetTop = -40;
        _labelTerdeteksi.OffsetBottom = 40;
        AddChild(_labelTerdeteksi);

        // 4. Bar stamina tipis minimalis di pojok kiri bawah (auto-hide saat penuh)
        _barStamina = new ProgressBar
        {
            MinValue = 0,
            MaxValue = 100,
            Value = 100,
            ShowPercentage = false,
            MouseFilter = Control.MouseFilterEnum.Ignore,
            Visible = false,
        };
        var gayaLatarStamina = new StyleBoxFlat
        {
            BgColor = new Color(0.08f, 0.09f, 0.12f, 0.65f),
            BorderColor = new Color(0.32f, 0.30f, 0.25f, 0.50f),
            BorderWidthLeft = 1,
            BorderWidthRight = 1,
            BorderWidthTop = 1,
            BorderWidthBottom = 1,
            CornerRadiusTopLeft = 2,
            CornerRadiusTopRight = 2,
            CornerRadiusBottomLeft = 2,
            CornerRadiusBottomRight = 2,
        };
        _gayaBarStamina = new StyleBoxFlat
        {
            BgColor = new Color(0.84f, 0.80f, 0.68f, 0.90f),
            CornerRadiusTopLeft = 2,
            CornerRadiusTopRight = 2,
            CornerRadiusBottomLeft = 2,
            CornerRadiusBottomRight = 2,
        };
        _barStamina.AddThemeStyleboxOverride("background", gayaLatarStamina);
        _barStamina.AddThemeStyleboxOverride("fill", _gayaBarStamina);
        _barStamina.AnchorLeft = 0.0f;
        _barStamina.AnchorRight = 0.0f;
        _barStamina.AnchorTop = 1.0f;
        _barStamina.AnchorBottom = 1.0f;
        _barStamina.OffsetLeft = 24;
        _barStamina.OffsetRight = 192;
        _barStamina.OffsetTop = -40;
        _barStamina.OffsetBottom = -33;
        AddChild(_barStamina);

        // 5. Minimap kotak ala GTA di kiri bawah + peta besar (tombol M)
        var petaMini = new PetaMini { Name = "PetaMini" };
        AddChild(petaMini);
    }

    public override void _ExitTree()
    {
        if (IsInstanceValid(_sumberWaktu))
            _sumberWaktu.Ditambah -= SaatDitambah;
        _sumberWaktu = null;
    }

    /// <summary>Muncul sebentar di bawah waktu, misalnya setelah makan sajen.</summary>
    private void SaatDitambah(float detik)
    {
        Isi(_tambahan, $"+{detik:0} detik");
        _tambahan.Modulate = Colors.White;
        Tween pudar = CreateTween();
        pudar.TweenInterval(LamaTambahan);
        pudar.TweenProperty(_tambahan, "modulate:a", 0.0f, 0.4f);
        pudar.TweenCallback(Callable.From(() => Isi(_tambahan, "")));
    }

    public void AturTujuan(string teks) => Isi(_tujuan, teks);

    public void Pesan(string teks, double detik)
    {
        // Kertasnya selebar teks. Teks yang terlalu panjang dilipat ke baris berikutnya.
        float lebar = _pesan.GetThemeFont("font").GetStringSize(teks, fontSize: _pesan.GetThemeFontSize("font_size")).X;
        float tepi = _pesan.GetThemeStylebox("normal").GetMinimumSize().X;
        _pesan.CustomMinimumSize = new Vector2(Mathf.Min(Mathf.Ceil(lebar) + 2, LebarPesanMaksimum) + tepi, 0);
        Isi(_pesan, teks);
        _sisaPesan = detik;
    }

    public override void _Process(double delta)
    {
        if (_sisaPesan > 0 && (_sisaPesan -= delta) <= 0)
            Isi(_pesan, "");

        if (GetTree().GetFirstNodeInGroup(WaktuLevel.Grup) is WaktuLevel waktu)
        {
            if (_sumberWaktu != waktu)
            {
                _sumberWaktu = waktu;
                waktu.Ditambah += SaatDitambah;
            }
            Isi(_waktu, WaktuLevel.Tulis(waktu.Sisa));
            _waktu.ThemeTypeVariation = waktu.Sisa <= BatasKritis ? GayaWaktuKritis : GayaWaktu;
        }

        var pemain = GetTree().GetFirstNodeInGroup("pemain") as PlayerController;
        Isi(_interaksi, pemain == null ? "" : TeksInteraksi(pemain));
        Isi(_pegangan, pemain != null && SapuLidi.YangDigenggam(pemain) != null ? "[Q] Lepas sapu" : "");

        PerbaruiUiKecurigaan((float)delta);
        PerbaruiUiStamina(pemain, (float)delta);
    }

    private void PerbaruiUiStamina(PlayerController pemain, float dt)
    {
        if (pemain == null)
        {
            _barStamina.Visible = false;
            return;
        }

        float rasio = Mathf.Clamp(pemain.RasioStamina, 0.0f, 1.0f);
        bool tampilkan = rasio < 0.995f || pemain.KehabisanNapas;
        float targetAlfa = tampilkan ? 1.0f : 0.0f;
        _alfaStamina = Mathf.MoveToward(_alfaStamina, targetAlfa, dt * (tampilkan ? 5.0f : 2.2f));

        if (_alfaStamina <= 0.01f)
        {
            _barStamina.Visible = false;
            return;
        }

        _barStamina.Visible = true;
        _barStamina.Value = rasio * 100.0f;
        _barStamina.Modulate = new Color(1.0f, 1.0f, 1.0f, _alfaStamina);

        if (pemain.KehabisanNapas)
        {
            _waktuNgos += dt;
            float kedip = 0.45f + 0.55f * Mathf.Abs(Mathf.Sin(_waktuNgos * 7.0f));
            _gayaBarStamina.BgColor = new Color(0.82f, 0.22f, 0.18f, 0.92f * kedip);
        }
        else
        {
            _waktuNgos = 0.0f;
            _gayaBarStamina.BgColor = rasio < 0.30f
                ? new Color(0.84f, 0.54f, 0.24f, 0.90f)
                : new Color(0.84f, 0.80f, 0.68f, 0.90f);
        }
    }

    private void PerbaruiUiKecurigaan(float dt)
    {
        float curigaMaks = 0.0f;
        bool sedangDikejar = false;

        foreach (Node node in GetTree().GetNodesInGroup(PatrolAI.Grup))
        {
            if (node is PatrolAI penjaga)
            {
                if (penjaga.Kecurigaan > curigaMaks)
                    curigaMaks = penjaga.Kecurigaan;
                if (penjaga.Status == PatrolAI.StatusAI.Chase || penjaga.Status == PatrolAI.StatusAI.WakingUp)
                    sedangDikejar = true;
            }
        }

        if (curigaMaks <= 0.01f && !sedangDikejar)
        {
            _barCuriga.Visible = false;
            _labelTerdeteksi.Visible = false;
            _vignetteMerah.Visible = false;
            _waktuKelip = 0.0f;
            return;
        }

        _waktuKelip += dt;
        float persen = sedangDikejar ? 100.0f : curigaMaks * 100.0f;

        if (sedangDikejar || persen >= 99.5f)
        {
            // Hilangkan bar, tampilkan TERDETEKSI serif klasik + vignette merah gelap kelap-kelip
            _barCuriga.Visible = false;

            float kedip = 0.5f + 0.5f * Mathf.Sin(_waktuKelip * 10.0f);
            _labelTerdeteksi.Visible = true;
            _labelTerdeteksi.Modulate = new Color(1.0f, 1.0f, 1.0f, 0.35f + 0.65f * kedip);

            _vignetteMerah.Visible = true;
            _vignetteMerah.Modulate = new Color(1.0f, 1.0f, 1.0f, 0.38f + 0.62f * kedip);
        }
        else
        {
            // Bar tipis minimalis (amber hangat -> merah stempel) saat 1-99%
            _labelTerdeteksi.Visible = false;
            _vignetteMerah.Visible = false;
            _barCuriga.Visible = true;
            _barCuriga.Value = persen;

            Color warnaBar = curigaMaks < 0.5f
                ? new Color(0.86f, 0.66f, 0.24f, 0.95f).Lerp(new Color(0.84f, 0.38f, 0.14f, 0.95f), curigaMaks * 2.0f)
                : new Color(0.84f, 0.38f, 0.14f, 0.95f).Lerp(new Color(0.78f, 0.14f, 0.11f, 1.0f), (curigaMaks - 0.5f) * 2.0f);

            _gayaBarCuriga.BgColor = warnaBar;
            float pulse = curigaMaks >= 0.5f ? (0.80f + 0.20f * Mathf.Sin(_waktuKelip * 8.0f)) : 1.0f;
            _barCuriga.Modulate = new Color(1, 1, 1, pulse);
        }
    }

    /// <summary>Label kosong disembunyikan supaya kotak dari tema tidak ikut tampil.</summary>
    private static void Isi(Label label, string teks)
    {
        label.Text = teks;
        label.Visible = teks != "";
    }

    private static string TeksInteraksi(PlayerController pemain)
    {
        if (Dingklik.SedangDibawa)
            return "[E] Taruh dingklik";
        Node3D target = pemain.TargetInteraksi;
        if (!IsInstanceValid(target) || target is not IBisaInteraksi benda || benda.Petunjuk == "")
            return "";
        if (target is AktaTanah)
            return "E - Ambil Akta Tanah";
        if (!benda.Siap)
            return benda.Petunjuk;
        string tombol = benda.PerluMerunduk && !pemain.SedangMerunduk ? "Ctrl + E" : "E";
        return $"[{tombol}] {benda.Petunjuk}";
    }
}