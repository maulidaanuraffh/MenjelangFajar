using Godot;

namespace MenjelangFajar;

/// <summary>
/// Dingklik (A-01): tahan E lalu gerakkan Ucil untuk menggeser, lepas E untuk berhenti.
/// SEMENTARA sampai Alvin membuat versi interaksinya sendiri.
/// </summary>
public partial class Dingklik : CharacterBody3D, IBisaInteraksi
{
    [Export] public float JarakLepas = 0.12f;

    private CharacterBody3D _penggeser;
    private Vector3 _selisih;

    public string Petunjuk => _penggeser == null ? "Geser dingklik (tahan)" : "";

    public override void _Ready() => MotionMode = MotionModeEnum.Floating;

    public void Interaksi(Node3D pemain)
    {
        // Tidak bisa digeser sambil berdiri di atasnya.
        if (pemain is not CharacterBody3D badan || badan.GlobalPosition.Y > GlobalPosition.Y + 0.1f)
            return;
        _penggeser = badan;
        _selisih = GlobalPosition - badan.GlobalPosition;
        _penggeser.AddCollisionExceptionWith(this);
    }

    public override void _PhysicsProcess(double delta)
    {
        if (_penggeser == null)
            return;

        Vector3 kurang = _penggeser.GlobalPosition + _selisih - GlobalPosition;
        kurang.Y = 0;
        Velocity = kurang / (float)delta;
        MoveAndSlide();

        // Dilepas juga jika dingklik tertahan dinding atau perabot.
        Vector3 sisa = _penggeser.GlobalPosition + _selisih - GlobalPosition;
        sisa.Y = 0;
        if (!Input.IsActionPressed("interact") || sisa.Length() > JarakLepas)
            Lepas();
    }

    private void Lepas()
    {
        Velocity = Vector3.Zero;
        _penggeser.RemoveCollisionExceptionWith(this);
        _penggeser = null;
    }
}
