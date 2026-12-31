using System;
using Godot;

namespace MenjelangFajar;

/// <summary>
/// Langit yang perlahan menjadi fajar sesuai sisa waktu. Bulan makin turun sepanjang permainan,
/// lalu mulai <see cref="MulaiDetik"/> sebelum waktu habis ufuk timur memerah dan cahayanya masuk
/// lewat jendela. Malamnya tetap memakai WorldEnvironment dan CahayaBulan milik scene level, yang
/// hanya diubah selama permainan berjalan. Warna dan cahayanya diatur di LangitFajar.tscn.
/// </summary>
public partial class LangitFajar : Node3D
{
    public const string Grup = "langit_fajar";

    /// <summary>Tahap langit tepat saat waktu habis. Sisanya, sampai 1, adalah matahari terbit.</summary>
    private const float TahapWaktuHabis = 0.72f;

    [Export] public float MulaiDetik = 150.0f;
    [Export] public float LamaTerbit = 3.5f;

    [ExportGroup("Warna dari malam (0) sampai terbit (1)")]
    [Export] public Gradient WarnaPuncak;
    [Export] public Gradient WarnaUfuk;
    [Export] public Gradient WarnaKabut;
    [Export] public Gradient WarnaSekitar;
    [Export] public float TerangSekitar = 0.95f;

    [ExportGroup("Bulan dan matahari")]
    [Export] public float TinggiBulanAkhir = 16.0f;
    [Export] public float TerangMatahari = 1.3f;

    private Godot.Environment _env;
    private ProceduralSkyMaterial _langit;
    private DirectionalLight3D _bulan;
    private DirectionalLight3D _matahari;
    private Node3D _jendela;

    private Color _malamLatar;
    private Color _malamKabut;
    private Color _malamSekitar;
    private float _malamTerang;
    private float _terangBulan;
    private float _tinggiBulan;
    private float _arahBulan;

    private WaktuLevel _waktu;
    private float _tahap;
    private float _terpasang = -1;
    private float _bulanTerpasang = -1;
    private float _terbit;

    public override void _Ready()
    {
        AddToGroup(Grup);
        Visible = true;
        _matahari = GetNode<DirectionalLight3D>("Matahari");
        _jendela = GetNode<Node3D>("CahayaJendela");
        foreach (Node cahaya in _jendela.GetChildren())
            cahaya.SetMeta("terang", ((Light3D)cahaya).LightEnergy);
        _matahari.Visible = _jendela.Visible = false;
    }

    public override void _Process(double delta)
    {
        if (_env == null && !Siapkan())
        {
            SetProcess(false); // pembuka tidak memakai waktu, jadi langitnya tetap malam
            return;
        }

        float tujuan = _terbit > 0
            ? _terbit
            : Mathf.Clamp(1 - _waktu.Sisa / MulaiDetik, 0, 1) * TahapWaktuHabis;
        // Sajen menambah waktu, jadi langit bisa mundur sedikit. Dihaluskan supaya tidak melompat.
        _tahap = _terpasang < 0 || _terbit > 0 ? tujuan : Mathf.MoveToward(_tahap, tujuan, (float)delta * 0.05f);
        if (Mathf.Abs(_tahap - _terpasang) > 0.004f || (_tahap != _terpasang && (_terbit > 0 || _tahap == tujuan)))
            PasangLangit();

        float malam = Mathf.Clamp(1 - _waktu.Sisa / GameManager.LamaPermainan, 0, 1);
        if (Mathf.Abs(malam - _bulanTerpasang) > 0.004f)
            PasangBulan(malam);
    }

    /// <summary>Matahari terbit setelah waktu habis, lalu memanggil <paramref name="selesai"/>.</summary>
    public void Terbit(Action selesai)
    {
        _terbit = Mathf.Max(_tahap, 0.001f);
        Tween terbit = CreateTween();
        terbit.TweenMethod(Callable.From<float>(t => _terbit = t), _terbit, 1.0f, LamaTerbit)
            .SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.InOut);
        terbit.TweenCallback(Callable.From(selesai));
    }

    private bool Siapkan()
    {
        Node level = GetParent().GetParent();
        _waktu = GetTree().GetFirstNodeInGroup(WaktuLevel.Grup) as WaktuLevel;
        var dunia = level?.GetNodeOrNull<WorldEnvironment>("WorldEnvironment");
        _bulan = level?.GetNodeOrNull<DirectionalLight3D>("CahayaBulan");
        if (_waktu == null || dunia == null || _bulan == null)
            return false;

        // Disalin supaya Ulangi Level kembali ke malam yang asli.
        _env = (Godot.Environment)dunia.Environment.Duplicate();
        dunia.Environment = _env;
        _malamLatar = _env.BackgroundColor;
        _malamKabut = _env.FogLightColor;
        _malamSekitar = _env.AmbientLightColor;
        _malamTerang = _env.AmbientLightEnergy;
        _langit = new ProceduralSkyMaterial { SkyCurve = 0.22f, GroundCurve = 0.1f, SunAngleMax = 35.0f, SunCurve = 0.12f };
        _env.Sky = new Sky { SkyMaterial = _langit, RadianceSize = Sky.RadianceSizeEnum.Size32 };

        Vector3 arah = -_bulan.GlobalBasis.Z;
        _terangBulan = _bulan.LightEnergy;
        _tinggiBulan = Mathf.Asin(-arah.Y);
        _arahBulan = Mathf.Atan2(arah.X, arah.Z);
        _bulan.SkyMode = DirectionalLight3D.SkyModeEnum.LightOnly;
        return true;
    }

    private void PasangLangit()
    {
        _terpasang = _tahap;
        bool fajar = _tahap > 0.001f;
        float campur = Mathf.SmoothStep(0.0f, 0.3f, _tahap); // dari warna malam milik level ke warna fajar

        _env.BackgroundMode = fajar ? Godot.Environment.BGMode.Sky : Godot.Environment.BGMode.Color;
        _env.FogSkyAffect = fajar ? 0 : 1;
        _env.FogLightColor = _malamKabut.Lerp(WarnaKabut.Sample(_tahap), campur);
        _env.AmbientLightColor = _malamSekitar.Lerp(WarnaSekitar.Sample(_tahap), campur);
        _env.AmbientLightEnergy = Mathf.Lerp(_malamTerang, TerangSekitar, Mathf.Pow(_tahap, 1.8f));
        _langit.SkyTopColor = _malamLatar.Lerp(WarnaPuncak.Sample(_tahap), campur);
        _langit.SkyHorizonColor = _malamLatar.Lerp(WarnaUfuk.Sample(_tahap), campur);
        _langit.GroundHorizonColor = _langit.SkyHorizonColor;
        _langit.GroundBottomColor = _env.FogLightColor;

        float cahaya = Mathf.SmoothStep(0.25f, 1.0f, _tahap);
        _matahari.Visible = _jendela.Visible = cahaya > 0.001f;
        _matahari.LightEnergy = TerangMatahari * cahaya;
        foreach (Node simpul in _jendela.GetChildren())
            ((Light3D)simpul).LightEnergy = simpul.GetMeta("terang").AsSingle() * cahaya;
        _bulan.LightEnergy = _terangBulan * (1 - 0.85f * _tahap);
    }

    /// <summary>Bulan terbenam perlahan dengan arah mata angin yang sama.</summary>
    private void PasangBulan(float malam)
    {
        _bulanTerpasang = malam;
        float tinggi = Mathf.Lerp(_tinggiBulan, Mathf.DegToRad(TinggiBulanAkhir), malam);
        var arah = new Vector3(
            Mathf.Sin(_arahBulan) * Mathf.Cos(tinggi), -Mathf.Sin(tinggi), Mathf.Cos(_arahBulan) * Mathf.Cos(tinggi));
        _bulan.GlobalBasis = Basis.LookingAt(arah);
    }
}
