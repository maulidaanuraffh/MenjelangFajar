using Godot;

namespace MenjelangFajar;

public partial class AktaTanah : Area3D, IBisaInteraksi
{
    private bool _diambil;

    public string Petunjuk => "Ambil Akta Tanah";

    public override void _Ready()
    {
        if (GameManager.Instance?.PunyaAkta == true)
            QueueFree();
    }

    public void AturDiPeti(bool terlihat)
    {
        CollisionLayer = 0;
        Visible = terlihat;
    }

    public void Interaksi(Node3D pemain)
    {
        var gm = GameManager.Instance;
        if (_diambil || gm == null || gm.PunyaAkta)
            return;

        _diambil = true;
        CollisionLayer = 0;
        Hide();
        gm.AmbilAkta();
        GetTree().CurrentScene?.GetNodeOrNull<Hud>("Hud")?.Pesan("Akta Tanah berhasil diambil.", 3);
        QueueFree();
    }
}
