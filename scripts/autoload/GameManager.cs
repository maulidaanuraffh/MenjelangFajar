using System.Collections.Generic;
using Godot;

namespace MenjelangFajar;

/// <summary>
/// Autoload yang menyimpan progres antarlevel: uang yang sudah diambil, status akta,
/// dan kunci. Akses dari skrip lain lewat <c>GameManager.Instance</c>.
/// Sajen yang sudah dimakan juga dicatat supaya tidak muncul lagi di level berikutnya.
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
    public const string JalurPembuka = "res://scenes/levels/pembuka.tscn";
    public const string JalurJeda = "res://scenes/ui/MenuJeda.tscn";
    private const string JalurSuara = "res://scenes/audio/Suara.tscn";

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

    /// <summary>Indeks level yang sedang dimainkan; -1 berarti di menu atau di pembuka.</summary>
    public int LevelSekarang { get; private set; } = -1;
    public int Uang { get; private set; }
    public bool PunyaAkta { get; private set; }
    public bool PunyaKunci { get; private set; }
    public bool PunyaKunciPeti { get; private set; }

    /// <summary>
    /// Waktu untuk seluruh permainan dalam detik (6 menit). Hitungannya mulai di level 1 dan
    /// terus berjalan sampai level 3. Ubah angka ini saja untuk mengganti durasi permainan.
    /// </summary>
    public const float LamaPermainan = 360.0f;

    /// <summary>
    /// Sisa waktu dari level sebelumnya dalam detik, dilanjutkan oleh level 2 dan 3.
    /// 0 berarti tidak ada, misalnya di level 1 atau saat level dijalankan langsung (F6).
    /// </summary>
    public float WaktuBawaan { get; private set; }

    /// <summary>
    /// Ulangi Level memberi waktu paling sedikit sekian detik untuk tiap level. Tanpa ini, pemain yang
    /// masuk level 2 atau 3 dengan sisa beberapa detik akan selalu gagal walaupun mengulang. Level 2
    /// lebih panjang karena sisanya masih dipakai untuk level 3. Level 1 selalu mulai dari waktu penuh.
    /// </summary>
    private static readonly float[] WaktuUlangMinimum = { 0, 180, 90 };

    /// <summary>Latar cerita di pembuka hanya tampil sekali, tidak lagi saat pembuka diulang.</summary>
    public bool CeritaSelesai { get; set; }

    private int _uangAwalLevel;
    private bool _aktaAwalLevel;
    private HashSet<string> _sajenDimakan = new();
    private HashSet<string> _sajenAwalLevel = new();
    private ColorRect _tiraiFade;
    private bool _sedangTransisi;

    public override void _Ready()
    {
        Instance = this;
        ProcessMode = ProcessModeEnum.Always; // tetap jalan saat permainan dijeda
        AddChild(GD.Load<PackedScene>(JalurJeda).Instantiate());
        AddChild(GD.Load<PackedScene>(JalurSuara).Instantiate());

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

    /// <summary>Benar di pembuka dan level mana pun, termasuk yang dijalankan langsung dengan F6.</summary>
    public bool SedangDiLevel
    {
        get
        {
            string jalur = GetTree().CurrentScene?.SceneFilePath;
            if (jalur == JalurPembuka)
                return true;
            int indeks = System.Array.IndexOf(JalurLevel, jalur);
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

    /// <summary>Dari menu utama: latar cerita dan tutorial, lalu level 1.</summary>
    public void MulaiCerita()
    {
        LevelSekarang = -1;
        Uang = 0;
        PunyaAkta = false;
        PunyaKunci = false;
        PunyaKunciPeti = false;
        WaktuBawaan = 0;
        _sajenDimakan.Clear();
        CeritaSelesai = false;
        GetTree().Paused = false;
        GetTree().ChangeSceneToFile(JalurPembuka);
    }

    /// <summary>Main Lagi: langsung ke level 1 tanpa mengulang pembuka.</summary>
    public void MulaiBaru()
    {
        Uang = 0;
        PunyaAkta = false;
        WaktuBawaan = 0;
        _sajenDimakan.Clear();
        MasukLevel(0);
    }

    public void LevelBerikutnya()
    {
        if (LevelSekarang + 1 >= JalurLevel.Length || _sedangTransisi)
            return;
        WaktuBawaan = 0;
        if (GetTree().GetFirstNodeInGroup(WaktuLevel.Grup) is WaktuLevel waktu)
        {
            WaktuBawaan = waktu.Sisa;
            waktu.Berjalan = false; // supaya waktu tidak habis di tengah layar yang memudar
        }
        MasukLevelDenganFade(LevelSekarang + 1);
    }

    public void UlangiLevel()
    {
        if (LevelSekarang < 0) // di pembuka
        {
            GetTree().Paused = false;
            GetTree().ReloadCurrentScene();
            return;
        }
        Uang = _uangAwalLevel;
        PunyaAkta = _aktaAwalLevel;
        _sajenDimakan = new HashSet<string>(_sajenAwalLevel);
        if (WaktuBawaan > 0)
            WaktuBawaan = Mathf.Max(WaktuBawaan, WaktuUlangMinimum[LevelSekarang]);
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

    public IEnumerable<DataDokumen> DokumenDimiliki()
    {
        if (PunyaAkta) yield return DataDokumen.AktaTanah;
    }

    public void AmbilAkta()
    {
        if (PunyaAkta) return;
        PunyaAkta = true;
        EmitSignal(SignalName.AktaBerubah, true);
    }

    /// <summary>Sajen dikenali dari nama node-nya, sehingga piring yang sama dikenali di setiap level.</summary>
    public void MakanSajen(string nama) => _sajenDimakan.Add(nama);

    public bool SajenSudahDimakan(string nama) => _sajenDimakan.Contains(nama);

    public void AmbilKunciPeti() => PunyaKunciPeti = true;
    public void PakaiKunciPeti() => PunyaKunciPeti = false;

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
        PunyaKunciPeti = false;
        _uangAwalLevel = Uang;
        _aktaAwalLevel = PunyaAkta;
        _sajenAwalLevel = new HashSet<string>(_sajenDimakan);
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
