using Godot;

namespace MenjelangFajar;

/// <summary>
/// Pocong yang bisa diajak bicara dengan E dari jarak sampai 3 m. Isi percakapannya diatur oleh
/// skrip level lewat sinyal <see cref="Disapa"/>. Ia mengambang pelan dan menoleh ke arah Ucil.
/// </summary>
public partial class PocongPemandu : Area3D, IBisaInteraksi
{
    [Signal] public delegate void DisapaEventHandler();

    [Export] public float TinggiAyun = 0.03f;
    [Export] public float KecepatanToleh = 3.0f;

    private Node3D _model;
    private double _waktu;

    public string Petunjuk { get; set; } = "Bicara dengan Pocong";

    public override void _Ready() => _model = GetNode<Node3D>("Model");

    public override void _Process(double delta)
    {
        _waktu += delta;
        _model.Position = new Vector3(0, TinggiAyun * (1 + Mathf.Sin((float)_waktu * 1.8f)), 0);

        if (GetTree().GetFirstNodeInGroup("pemain") is not Node3D pemain)
            return;
        Vector3 arah = pemain.GlobalPosition - GlobalPosition;
        float sudut = Mathf.Atan2(-arah.X, -arah.Z); // wajah Pocong menghadap -Z
        float putar = Mathf.LerpAngle(GlobalRotation.Y, sudut, Mathf.Min((float)delta * KecepatanToleh, 1));
        GlobalRotation = new Vector3(0, putar, 0);
    }

    public void Interaksi(Node3D pemain) => EmitSignal(SignalName.Disapa);
}
