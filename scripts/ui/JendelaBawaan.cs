using Godot;

namespace MenjelangFajar;

/// <summary>Inventaris bawaan dan pembaca dokumen. Kepemilikan tetap dikelola GameManager.</summary>

public partial class JendelaBawaan : Control

{

    private PanelContainer _panel;

    private bool _membaca;

    private Input.MouseModeEnum _mouseSebelumnya;

    public override void _Ready()

    {

        ZIndex = 100;

        ProcessMode = ProcessModeEnum.Always;

        SetAnchorsAndOffsetsPreset(LayoutPreset.FullRect);

        MouseFilter = MouseFilterEnum.Stop;

        Visible = false;

    }

    public void Buka()

    {

        _mouseSebelumnya = Input.MouseMode;

        _membaca = false;

        Visible = true;

        GetTree().Paused = true;

        Input.MouseMode = Input.MouseModeEnum.Visible;

        TampilkanDaftar();

    }

    public override void _Input(InputEvent e)

    {

        if (!Visible) return;

        if (e is InputEventKey { Pressed: true, Echo: false } key &&

            (key.Keycode == Key.Tab || key.Keycode == Key.Escape))

        {

            GetViewport().SetInputAsHandled();

            if (_membaca) TampilkanDaftar();

            else Tutup();

        }

    }

    private void Tutup()

    {

        Visible = false;

        GetTree().Paused = false;

        Input.MouseMode = _mouseSebelumnya;

    }

    private VBoxContainer SiapkanPanel(string judul)

    {

        if (IsInstanceValid(_panel))

        {

            RemoveChild(_panel);

            _panel.QueueFree();

        }

        _panel = new PanelContainer();

        _panel.AddThemeStyleboxOverride("panel", new StyleBoxFlat

        {

            BgColor = new Color(0.10f, 0.08f, 0.06f, 1),

            BorderColor = new Color(0.55f, 0.39f, 0.24f),

            BorderWidthLeft = 2, BorderWidthRight = 2, BorderWidthTop = 2, BorderWidthBottom = 2,

            ContentMarginLeft = 24, ContentMarginRight = 24, ContentMarginTop = 20, ContentMarginBottom = 20

        });

        AddChild(_panel);

        _panel.SetAnchorsAndOffsetsPreset(LayoutPreset.Center);

        _panel.OffsetLeft = -300;

        _panel.OffsetRight = 300;

        _panel.OffsetTop = -230;

        _panel.OffsetBottom = 230;

        var isi = new VBoxContainer();

        isi.AddThemeConstantOverride("separation", 14);

        _panel.AddChild(isi);

        var label = new Label { Text = judul };

        label.AddThemeFontSizeOverride("font_size", 26);

        isi.AddChild(label);

        return isi;

    }

    private void TampilkanDaftar()

    {

        _membaca = false;

        var isi = SiapkanPanel("Bawaan");

        var gm = GameManager.Instance;

        isi.AddChild(new Label { Text = $"Uang warga  Â|  {gm.Uang}    |    Kunci  Â|  {(gm.PunyaKunci ? "Ada" : "Belum ada")}" });

        if (gm.PunyaKunciPeti) isi.AddChild(new Label { Text = "Kunci peti  |  Ada" });

        Button pertama = null;

        foreach (var dokumen in gm.DokumenDimiliki())

        {

            var buka = new Button { Text = $"{dokumen.Nama}  Â|  Baca dokumen", TooltipText = dokumen.Deskripsi };

            isi.AddChild(buka);

            buka.Pressed += () => TampilkanDokumen(dokumen);

            pertama ??= buka;

        }

        var tutup = new Button { Text = "Kembali ke permainan" };

        isi.AddChild(tutup);

        tutup.Pressed += Tutup;

        (pertama ?? tutup).GrabFocus();

    }

    private void TampilkanDokumen(DataDokumen dokumen)

    {

        _membaca = true;

        var isi = SiapkanPanel(dokumen.Nama);

        var gambar = new TextureRect

        {

            Texture = string.IsNullOrEmpty(dokumen.Gambar) ? null : GD.Load<Texture2D>(dokumen.Gambar),

            CustomMinimumSize = new Vector2(0, 220),

            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,

            StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered,

            MouseFilter = MouseFilterEnum.Ignore

        };

        isi.AddChild(gambar);

        isi.AddChild(new Label { Text = dokumen.Deskripsi, AutowrapMode = TextServer.AutowrapMode.WordSmart });

        var tutup = new Button { Text = "Tutup dokumen" };

        isi.AddChild(tutup);

        tutup.Pressed += TampilkanDaftar;

        tutup.GrabFocus();

    }

    public override void _Draw()

    {

        DrawRect(new Rect2(Vector2.Zero, Size), new Color(0, 0, 0, 0.68f));

    }

}
