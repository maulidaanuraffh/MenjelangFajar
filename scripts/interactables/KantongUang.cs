using Godot;

namespace MenjelangFajar;

/// <summary>
/// Kantong uang warga yang dikumpulkan Ucil dengan tombol E.
/// </summary>
public partial class KantongUang : Area3D, IBisaInteraksi
{
    [Export] public string Kode = "L1-1";

    [Signal] public delegate void DiambilEventHandler(string kode);

    public string Petunjuk => "Ambil uang warga";

    public void Interaksi(Node3D pemain)
    {
        GameManager.Instance?.AmbilUang();
        Suara.Bunyikan("UangSajen");
        EmitSignal(SignalName.Diambil, Kode);
        QueueFree();
    }
}
