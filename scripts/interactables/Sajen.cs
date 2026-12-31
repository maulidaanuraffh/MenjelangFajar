using Godot;

namespace MenjelangFajar;

/// <summary>
/// Sajen (A-04). Menambah waktu sekali per piring. Piring yang belum dimakan tetap ada di level
/// berikutnya: pasang sajen dengan nama node dan letak yang sama di setiap level itu.
/// </summary>
public partial class Sajen : Area3D, IBisaInteraksi
{
    [Export] public float TambahanDetik = 20.0f;

    public string Petunjuk => $"Makan sajen (+{TambahanDetik:0} detik)";

    public override void _Ready()
    {
        if (GameManager.Instance.SajenSudahDimakan(Name))
            QueueFree();
    }

    public void Interaksi(Node3D pemain)
    {
        if (GetTree().GetFirstNodeInGroup(WaktuLevel.Grup) is not WaktuLevel waktu)
            return;
        waktu.Tambah(TambahanDetik);
        Suara.Bunyikan("UangSajen");
        GameManager.Instance.MakanSajen(Name);
        QueueFree();
    }
}
