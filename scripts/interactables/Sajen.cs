using Godot;

namespace MenjelangFajar;

/// <summary>Sajen (A-04). Menambah waktu level sekali.</summary>
public partial class Sajen : Area3D, IBisaInteraksi
{
    [Export] public float TambahanDetik = 20.0f;

    public string Petunjuk => $"Makan sajen (+{TambahanDetik:0} detik)";

    public void Interaksi(Node3D pemain)
    {
        if (GetTree().GetFirstNodeInGroup(WaktuLevel.Grup) is not WaktuLevel waktu)
            return;
        waktu.Tambah(TambahanDetik);
        QueueFree();
    }
}
