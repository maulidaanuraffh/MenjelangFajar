using Godot;

namespace MenjelangFajar;

/// <summary>
/// Pintu kayu. Bawaannya selamanya terkunci, seperti pintu serambi. Pintu lain diatur oleh
/// skrip levelnya di _Ready:
/// - dibuka dengan kunci untuk naik level: BisaPakaiKunci dan NaikLevel (lihat Level2.cs);
/// - tidak terkunci: Terkunci = false (lihat Level3.cs).
/// Sengaja tidak memakai [Export], karena editor yang sedang terbuka saat skrip ini berubah
/// membuang nilainya dari scene ketika menyimpan.
/// </summary>
public partial class Pintu : StaticBody3D, IBisaInteraksi
{
    [Signal] public delegate void DibukaEventHandler();

    public bool Terkunci { get; set; } = true;

    /// <summary>Kuncinya diberikan lewat GameManager.AmbilKunci(), dan habis setelah dipakai.</summary>
    public bool BisaPakaiKunci { get; set; }

    /// <summary>Pindah ke level berikutnya setelah pintu terbuka. Uang harus mencapai target level.</summary>
    public bool NaikLevel { get; set; }

    [Export] public float SudutBuka = 88.0f;
    [Export] public float LamaBuka = 0.5f;

    /// <summary>Jika != 0, memaksa arah ayun pintu (+1 atau -1) agar tidak menghalangi lorong.</summary>
    public float ArahBukaPaksa { get; set; }

    /// <summary>Menampilkan pintu dalam keadaan sudah terbuka sejak awal level (tanpa animasi).</summary>
    public void BukaLangsung(float arah = 1.0f)
    {
        Terkunci = false;
        _dibuka = true;
        GetNode<CollisionShape3D>("Tabrak").SetDeferred(CollisionShape3D.PropertyName.Disabled, true);
        GetNode<Node3D>("Engsel").Rotation = new Vector3(0, arah * Mathf.DegToRad(SudutBuka), 0);
    }

    private bool _dibuka;
    private bool _dicoba;

    private bool AdaKunci => BisaPakaiKunci && GameManager.Instance.PunyaKunci;

    private bool KurangUang => NaikLevel && !GameManager.Instance.UangCukup;

    public bool Siap => !Terkunci || (AdaKunci ? !KurangUang : !_dicoba);

    public string Petunjuk
    {
        get
        {
            if (_dibuka)
                return "";
            if (Terkunci && AdaKunci)
                return KurangUang
                    ? $"Uang belum lengkap ({GameManager.Instance.Uang}/{GameManager.Instance.TargetSekarang})"
                    : "Buka dengan kunci";
            return Terkunci && _dicoba ? "Pintunya terkunci" : "Buka pintu";
        }
    }

    public void Interaksi(Node3D pemain)
    {
        if (_dibuka)
            return;
        if (Terkunci)
        {
            _dicoba = true; // pemain baru tahu pintunya terkunci setelah mencoba
            if (!AdaKunci || KurangUang)
            {
                Suara.Bunyikan("PintuTerkunci", this);
                return;
            }
            GameManager.Instance.PakaiKunci();
            Terkunci = false;
        }
        _dibuka = true;
        Suara.Bunyikan("PintuBuka", this);
        GetNode<CollisionShape3D>("Tabrak").SetDeferred(CollisionShape3D.PropertyName.Disabled, true);

        // Daun berayun sesuai ArahBukaPaksa (jika diatur), atau menjauhi Ucil.
        float arah = ArahBukaPaksa != 0.0f
            ? Mathf.Sign(ArahBukaPaksa)
            : (ToLocal(pemain.GlobalPosition).Z > 0 ? 1.0f : -1.0f);
        Tween buka = CreateTween();
        buka.TweenProperty(GetNode("Engsel"), "rotation:y", arah * Mathf.DegToRad(SudutBuka), LamaBuka)
            .SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.Out);
        if (NaikLevel)
            buka.TweenCallback(Callable.From(GameManager.Instance.LevelBerikutnya));
        EmitSignal(SignalName.Dibuka);
    }
}
