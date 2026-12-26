using Godot;

namespace MenjelangFajar;

/// <summary>
/// Autoload yang menyimpan progres antarlevel: uang yang sudah diambil, status akta,
/// dan kunci. Akses dari skrip lain lewat <c>GameManager.Instance</c>.
/// Aturan dari GDD: uang dan akta dibawa ke level berikutnya, kunci habis terpakai,
/// dan Ulangi Level mengembalikan keadaan seperti saat level itu dimulai.
/// </summary>
public partial class GameManager : Node
{
    public static GameManager Instance { get; private set; }

    [Signal] public delegate void UangBerubahEventHandler(int jumlah, int target);
    [Signal] public delegate void AktaBerubahEventHandler(bool punyaAkta);
    [Signal] public delegate void KunciBerubahEventHandler(bool punyaKunci);

    public const string JalurMenu = "res://scenes/ui/MainMenu.tscn";
    public const string JalurJeda = "res://scenes/ui/MenuJeda.tscn";

    public static readonly string[] JalurLevel =
    {
        "res://scenes/levels/level1.tscn",
        "res://scenes/levels/level2.tscn",
        "res://scenes/levels/level3.tscn",
    };

    /// <summary>
    /// Target uang tiap level (3/3, 5/5, lalu 6/6). Kantong keenam ada di peti ruang kerja,
    /// jadi pintu ruang kerja di level 2 cukup dengan 5.
    /// </summary>
    public static readonly int[] TargetUang = { 3, 5, 6 };

    public int TargetSekarang => TargetUang[Mathf.Max(LevelSekarang, 0)];
    public bool UangCukup => Uang >= TargetSekarang;

    /// <summary>Indeks level yang sedang dimainkan; -1 berarti sedang di menu.</summary>
    public int LevelSekarang { get; private set; } = -1;
    public int Uang { get; private set; }
    public bool PunyaAkta { get; private set; }
    public bool PunyaKunci { get; private set; }

    /// <summary>
    /// Sisa waktu dari level sebelumnya dalam detik, dipakai level 3 untuk melanjutkan waktu level 2.
    /// 0 berarti tidak ada, misalnya saat level dijalankan langsung (F6).
    /// </summary>
    public float WaktuBawaan { get; private set; }

    /// <summary>
    /// Ulangi Level memberi waktu paling sedikit sekian detik. Tanpa ini, pemain yang masuk level 3
    /// dengan sisa beberapa detik akan selalu gagal walaupun mengulang.
    /// </summary>
    private const float WaktuUlangMinimum = 90.0f;

    private int _uangAwalLevel;
    private bool _aktaAwalLevel;
    private ColorRect _tiraiFade;
    private bool _sedangTransisi;

    public override void _Ready()
    {
        Instance = this;
        ProcessMode = ProcessModeEnum.Always; // tetap jalan saat permainan dijeda
        AddChild(GD.Load<PackedScene>(JalurJeda).Instantiate());

        // Layar hitam tipis untuk transisi memudar (fade out -> fade in) antarlevel.
        var lapisan = new CanvasLayer { Layer = 100 };
        _tiraiFade = new ColorRect
        {
            Color = new Color(0, 0, 0, 0),
            MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        _tiraiFade.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        lapisan.AddChild(_tiraiFade);
        AddChild(lapisan);
    }

    /// <summary>Benar di level mana pun, termasuk level yang dijalankan langsung dengan F6.</summary>
    public bool SedangDiLevel
    {
        get
        {
            int indeks = System.Array.IndexOf(JalurLevel, GetTree().CurrentScene?.SceneFilePath);
            if (indeks >= 0)
                TandaiLevel(indeks);
            return indeks >= 0;
        }
    }

    /// <summary>
    /// Dipanggil level saat siap. Hanya berpengaruh jika scene level dijalankan langsung
    /// dari editor (F6), supaya Ulangi Level tetap berfungsi. Tanpa <paramref name="uang"/>,
    /// uangnya dianggap sudah memenuhi target level sebelumnya.
    /// </summary>
    public void TandaiLevel(int indeks, bool akta = false, int? uang = null)
    {
        if (LevelSekarang >= 0)
            return;
        LevelSekarang = indeks;
        PunyaAkta = _aktaAwalLevel = akta;
        Uang = _uangAwalLevel = uang ?? (indeks > 0 ? TargetUang[indeks - 1] : 0);
    }

    public void MulaiBaru()
    {
        Uang = 0;
        PunyaAkta = false;
        WaktuBawaan = 0;
        MasukLevel(0);
    }

    public void LevelBerikutnya()
    {
        if (LevelSekarang + 1 >= JalurLevel.Length || _sedangTransisi)
            return;
        WaktuBawaan = GetTree().GetFirstNodeInGroup(WaktuLevel.Grup) is WaktuLevel waktu ? waktu.Sisa : 0;
        MasukLevelDenganFade(LevelSekarang + 1);
    }

    public void UlangiLevel()
    {
        Uang = _uangAwalLevel;
        PunyaAkta = _aktaAwalLevel;
        if (WaktuBawaan > 0)
            WaktuBawaan = Mathf.Max(WaktuBawaan, WaktuUlangMinimum);
        MasukLevel(LevelSekarang);
    }

    public void KeMenu()
    {
        LevelSekarang = -1;
        WaktuBawaan = 0;
        GetTree().Paused = false;
        GetTree().ChangeSceneToFile(JalurMenu);
    }

    public void AmbilUang()
    {
        Uang++;
        EmitSignal(SignalName.UangBerubah, Uang, TargetSekarang);
    }

    public void AmbilAkta()
    {
        PunyaAkta = true;
        EmitSignal(SignalName.AktaBerubah, true);
    }

    public void AmbilKunci()
    {
        PunyaKunci = true;
        EmitSignal(SignalName.KunciBerubah, true);
    }

    public void PakaiKunci()
    {
        PunyaKunci = false;
        EmitSignal(SignalName.KunciBerubah, false);
    }

    private void MasukLevel(int indeks)
    {
        LevelSekarang = indeks;
        PunyaKunci = false;
        _uangAwalLevel = Uang;
        _aktaAwalLevel = PunyaAkta;
        GetTree().Paused = false;
        GetTree().ChangeSceneToFile(JalurLevel[indeks]);
    }

    private void MasukLevelDenganFade(int indeks)
    {
        _sedangTransisi = true;
        Tween fade = CreateTween();
        fade.TweenProperty(_tiraiFade, "color:a", 1.0f, 0.55f)
            .SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.InOut);
        fade.TweenCallback(Callable.From(() => MasukLevel(indeks)));
        fade.TweenInterval(0.15f);
        fade.TweenProperty(_tiraiFade, "color:a", 0.0f, 0.55f)
            .SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.InOut);
        fade.TweenCallback(Callable.From(() => _sedangTransisi = false));
    }
}
