using Godot;

namespace MenjelangFajar;

/// <summary>Kait jendela timur (C-03), hanya terjangkau dengan melompat dari dingklik.</summary>
public partial class KaitJendela : Area3D, IBisaInteraksi
{
    [Signal] public delegate void DibukaEventHandler();

    [Export] public float SudutBuka = 100.0f;
    [Export] public float LamaBuka = 0.35f;

    /// <summary>Dibuka kuncinya oleh level setelah Buku Utang diambil.</summary>
    public bool Terkunci { get; set; } = true;

    public bool SudahDibuka => _dibuka;

    private bool _dibuka;

    public string Petunjuk => _dibuka ? "" : Terkunci ? "Buku Utang belum diambil" : "Buka kait jendela";
    public bool Siap => !Terkunci;

    /// <summary>E boleh ditahan sejak sebelum melompat, tidak harus ditekan tepat saat melayang.</summary>
    public override void _PhysicsProcess(double delta)
    {
        if (!Terkunci && !_dibuka && Input.IsActionPressed("interact")
            && GetTree().GetFirstNodeInGroup("pemain") is PlayerController pemain && pemain.TargetInteraksi == this)
            Interaksi(pemain);
    }

    public void Interaksi(Node3D pemain)
    {
        if (Terkunci || _dibuka)
            return;
        _dibuka = true;

        GetNode<CollisionShape3D>("../TabrakDaun").SetDeferred(CollisionShape3D.PropertyName.Disabled, true);
        float sudut = Mathf.DegToRad(SudutBuka);
        Tween buka = CreateTween();
        buka.TweenProperty(GetNode("../Model/Jendela_Kait_Poros"), "rotation:z", Mathf.DegToRad(90), 0.1f);
        buka.TweenProperty(GetNode("../Model/Jendela_Engsel_Kiri"), "rotation:y", -sudut, LamaBuka);
        buka.Parallel().TweenProperty(GetNode("../Model/Jendela_Engsel_Kanan"), "rotation:y", sudut, LamaBuka);
        EmitSignal(SignalName.Dibuka);
    }
}
