using Godot;

namespace MenjelangFajar;

/// <summary>Sajen (A-04). Menambah waktu level sekali, dan tidak bisa dimakan setelah buku diambil.</summary>
public partial class Sajen : Area3D, IBisaInteraksi
{
    [Export] public float TambahanDetik = 20.0f;

    public bool Terkunci { get; set; }

    public string Petunjuk => Terkunci ? "" : "Makan sajen";

    public void Interaksi(Node3D pemain)
    {
        if (Terkunci || GetTree().GetFirstNodeInGroup(WaktuLevel.Grup) is not WaktuLevel waktu)
            return;
        waktu.Tambah(TambahanDetik);
        QueueFree();
    }
}
