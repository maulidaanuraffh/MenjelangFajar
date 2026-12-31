using Godot;

namespace MenjelangFajar;

/// <summary>Tampilan bawaan dari status GameManager. Tidak menyimpan item sendiri.</summary>
public partial class HudBawaan : Control
{
    private static readonly Color Tinta = new(0.88f, 0.83f, 0.72f);
    private static readonly Color Redup = new(0.72f, 0.63f, 0.51f);
    private GameManager _gm;
    private PlayerController _pemain;
    private Label _langkah;
    private readonly ColorRect[] _segmen = new ColorRect[3];
    private Label _ringkas;
    private Label _rincian;
    private PanelContainer _panelRinci;
    private JendelaBawaan _jendela;

    public override void _Ready()
    {
        MouseFilter = MouseFilterEnum.Ignore;
        var suara = BuatPanel("Langkah", new Rect2(24, 20, 214, 82), out var isiSuara, 0);
        AddChild(suara);
        isiSuara.AddChild(Judul("LANGKAH"));
        _langkah = Teks("", 17);
        isiSuara.AddChild(_langkah);
        var jalur = new HBoxContainer { MouseFilter = MouseFilterEnum.Ignore };
        isiSuara.AddChild(jalur);
        for (int i = 0; i < _segmen.Length; i++)
        {
            _segmen[i] = new ColorRect
            {
                CustomMinimumSize = new Vector2(0, 4),
                SizeFlagsHorizontal = SizeFlags.ExpandFill,
                MouseFilter = MouseFilterEnum.Ignore,
            };
            jalur.AddChild(_segmen[i]);
        }
        TampilkanLangkah(0);
        Callable.From(IkatPemain).CallDeferred();

        var panel = BuatPanel("Barang", new Rect2(208, -90, 270, 66), out var isi);
        AddChild(panel);
        isi.AddChild(Judul("BAWAAN  ·  TAB"));
        _ringkas = Teks("", 16);
        isi.AddChild(_ringkas);

        _panelRinci = BuatPanel("Rincian", new Rect2(24, -376, 270, 148), out var rinci);
        AddChild(_panelRinci);
        rinci.AddChild(Judul("RINCIAN BAWAAN"));
        _rincian = Teks("", 16);
        rinci.AddChild(_rincian);
        _panelRinci.Visible = false;
        _jendela = new JendelaBawaan();
        AddChild(_jendela);

        _gm = GameManager.Instance;
        if (_gm == null) return;
        _gm.UangBerubah += SaatUang;
        _gm.KunciBerubah += SaatKunci;
        _gm.AktaBerubah += SaatAkta;
        Perbarui();
        // Level dapat menandai status awal setelah anak HUD siap.
        Callable.From(Perbarui).CallDeferred();
    }

    public override void _ExitTree()
    {
        if (IsInstanceValid(_pemain)) _pemain.LangkahBerubah -= TampilkanLangkah;
        if (!IsInstanceValid(_gm)) return;
        _gm.UangBerubah -= SaatUang;
        _gm.KunciBerubah -= SaatKunci;
        _gm.AktaBerubah -= SaatAkta;
    }

    public override void _Input(InputEvent @event)
    {
        if (_jendela != null && !GetTree().Paused && @event is InputEventKey { Keycode: Key.Tab, Pressed: true, Echo: false })
        {
            _jendela.Buka();
            GetViewport().SetInputAsHandled();
        }
    }

    private void IkatPemain()
    {
        if (!IsInsideTree()) return;
        _pemain = GetTree().GetFirstNodeInGroup("pemain") as PlayerController;
        if (_pemain == null) return;
        _pemain.LangkahBerubah += TampilkanLangkah;
        TampilkanLangkah(_pemain.TingkatLangkah);
    }

    private void TampilkanLangkah(int tingkat)
    {
        int n = Mathf.Clamp(tingkat, 0, 2);
        _langkah.Text = new[] { "Senyap", "Berjalan", "Berlari" }[n];
        Color warna = n == 2 ? new Color(0.70f, 0.27f, 0.22f)
            : n == 1 ? new Color(0.83f, 0.61f, 0.30f) : Redup;
        for (int i = 0; i < _segmen.Length; i++)
            _segmen[i].Color = i <= n ? warna : new Color(0.24f, 0.21f, 0.18f);
    }

    private void SaatUang(int jumlah, int target) => Perbarui();
    private void SaatKunci(bool punya) => Perbarui();
    private void SaatAkta(bool punya) => Perbarui();

    private void Perbarui()
    {
        if (!IsInsideTree() || !IsInstanceValid(_gm)) return;
        int target = GameManager.TargetUang[Mathf.Clamp(_gm.LevelSekarang, 0, GameManager.TargetUang.Length - 1)];
        _ringkas.Text = $"Uang {_gm.Uang}/{target}  ·  Kunci {(_gm.PunyaKunci ? "ada" : "—")}";
        _rincian.Text = $"Uang      {_gm.Uang}/{target}\nKunci     {(_gm.PunyaKunci ? "Ada" : "Belum ada")}\nAkta       {(_gm.PunyaAkta ? "Ada" : "Belum ada")}";
    }

    private static PanelContainer BuatPanel(string nama, Rect2 rect, out VBoxContainer isi, float y = 1)
    {
        var panel = new PanelContainer
        {
            Name = nama,
            MouseFilter = MouseFilterEnum.Ignore,
            GrowVertical = y == 1 ? GrowDirection.Begin : GrowDirection.End,
        };
        panel.AnchorTop = panel.AnchorBottom = y;
        panel.OffsetLeft = rect.Position.X;
        panel.OffsetTop = rect.Position.Y;
        panel.OffsetRight = rect.End.X;
        panel.OffsetBottom = rect.End.Y;
        var gaya = new StyleBoxFlat
        {
            BgColor = new Color(0.09f, 0.075f, 0.065f, 0.83f),
            BorderColor = new Color(0.40f, 0.30f, 0.22f, 0.85f),
            BorderWidthLeft = 2,
            ContentMarginLeft = 12,
            ContentMarginRight = 12,
            ContentMarginTop = 6,
            ContentMarginBottom = 6,
        };
        panel.AddThemeStyleboxOverride("panel", gaya);
        isi = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore };
        isi.AddThemeConstantOverride("separation", 2);
        panel.AddChild(isi);
        return panel;
    }

    private static Label Judul(string teks)
    {
        var label = Teks(teks, 12);
        var font = new SystemFont { FontNames = new[] { "Georgia", "Noto Serif", "serif" } };
        label.AddThemeFontOverride("font", font);
        label.AddThemeColorOverride("font_color", Redup);
        return label;
    }

    private static Label Teks(string teks, int ukuran)
    {
        var label = new Label { Text = teks, MouseFilter = MouseFilterEnum.Ignore };
        label.AddThemeFontSizeOverride("font_size", ukuran);
        label.AddThemeColorOverride("font_color", Tinta);
        return label;
    }
}
