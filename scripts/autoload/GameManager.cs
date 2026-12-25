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

    /// <summary>Target uang yang tampil di HUD untuk tiap level (3/3, lalu 6/6).</summary>
    public static readonly int[] TargetUang = { 3, 6, 6 };

    /// <summary>Indeks level yang sedang dimainkan; -1 berarti sedang di menu.</summary>
    public int LevelSekarang { get; private set; } = -1;
    public int Uang { get; private set; }
    public bool PunyaAkta { get; private set; }
    public bool PunyaKunci { get; private set; }

    private int _uangAwalLevel;
    private bool _aktaAwalLevel;

    public override void _Ready()
    {
        Instance = this;
        ProcessMode = ProcessModeEnum.Always; // tetap jalan saat permainan dijeda
        AddChild(GD.Load<PackedScene>(JalurJeda).Instantiate());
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
    /// dari editor (F6), supaya Ulangi Level tetap berfungsi.
    /// </summary>
    public void TandaiLevel(int indeks, bool akta = false)
    {
        if (LevelSekarang >= 0)
            return;
        LevelSekarang = indeks;
        PunyaAkta = _aktaAwalLevel = akta;
        Uang = _uangAwalLevel = indeks > 0 ? TargetUang[indeks - 1] : 0;
    }

    public void MulaiBaru()
    {
        Uang = 0;
        PunyaAkta = false;
        MasukLevel(0);
    }

    public void LevelBerikutnya()
    {
        if (LevelSekarang + 1 < JalurLevel.Length)
            MasukLevel(LevelSekarang + 1);
    }

    public void UlangiLevel()
    {
        Uang = _uangAwalLevel;
        PunyaAkta = _aktaAwalLevel;
        MasukLevel(LevelSekarang);
    }

    public void KeMenu()
    {
        LevelSekarang = -1;
        GetTree().Paused = false;
        GetTree().ChangeSceneToFile(JalurMenu);
    }

    public void AmbilUang()
    {
        Uang++;
        EmitSignal(SignalName.UangBerubah, Uang, TargetUang[Mathf.Max(LevelSekarang, 0)]);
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
}
