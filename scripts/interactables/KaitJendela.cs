using Godot;

namespace MenjelangFajar;

/// <summary>
/// Kait jendela timur (C-03), hanya terjangkau dengan melompat dari dingklik. Yang dihitung adalah
/// ketinggian kaki Ucil, sehingga membidik bagian jendela mana pun sudah cukup.
/// </summary>
public partial class KaitJendela : Area3D, IBisaInteraksi
{
    [Signal] public delegate void DibukaEventHandler();

    [Export] public float SudutBuka = 100.0f;
    [Export] public float LamaBuka = 0.35f;

    /// <summary>Harus di atas puncak lompatan dari lantai (0,48 m), supaya dingklik tetap diperlukan.</summary>
    [Export] public float TinggiKakiMinimum = 0.52f;
    [Export] public float TinggiPijakan = 0.3f;

    /// <summary>Dibuka kuncinya oleh level setelah Buku Utang dan semua kantong uang diambil.</summary>
    public bool Terkunci { get; set; } = true;

    /// <summary>Teks yang tampil selama kait masih terkunci.</summary>
    public string AlasanTerkunci { get; set; } = "Buku Utang belum diambil";

    public bool SudahDibuka => _dibuka;

    private bool _dibuka;

    public string Petunjuk
    {
        get
        {
            if (_dibuka)
                return "";
            float kaki = TinggiKaki();
            if (kaki < TinggiPijakan)
                return "Kaitnya terlalu tinggi";
            if (kaki < TinggiKakiMinimum)
                return "Kaitnya hampir terjangkau";
            return Terkunci ? AlasanTerkunci : "Buka kait jendela";
        }
    }

    public bool Siap => !Terkunci && TinggiKaki() >= TinggiKakiMinimum;

    /// <summary>E boleh ditahan sejak sebelum melompat, tidak harus ditekan tepat saat melayang.</summary>
    public override void _PhysicsProcess(double delta)
    {
        if (!Terkunci && !_dibuka && Input.IsActionPressed("interact")
            && GetTree().GetFirstNodeInGroup("pemain") is PlayerController { TargetInteraksi: KaitJendela or DaunJendela } pemain)
            Interaksi(pemain);
    }

    private float TinggiKaki() => GetTree().GetFirstNodeInGroup("pemain") is Node3D pemain
        ? pemain.GlobalPosition.Y - GetParent<Node3D>().GlobalPosition.Y
        : 0;

    public void Interaksi(Node3D pemain)
    {
        if (_dibuka || !Siap)
            return;
        _dibuka = true;
        Suara.Bunyikan("KaitJendela", this);

        GetNode<CollisionShape3D>("../TabrakDaun").SetDeferred(CollisionShape3D.PropertyName.Disabled, true);
        float sudut = Mathf.DegToRad(SudutBuka);
        Tween buka = CreateTween();
        buka.TweenProperty(GetNode("../Model/Jendela_Kait_Poros"), "rotation:z", Mathf.DegToRad(90), 0.1f);
        buka.TweenProperty(GetNode("../Model/Jendela_Engsel_Kiri"), "rotation:y", -sudut, LamaBuka);
        buka.Parallel().TweenProperty(GetNode("../Model/Jendela_Engsel_Kanan"), "rotation:y", sudut, LamaBuka);
        EmitSignal(SignalName.Dibuka);
    }
}
