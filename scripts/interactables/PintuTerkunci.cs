using Godot;

namespace MenjelangFajar;

/// <summary>Pintu yang tidak bisa dibuka. Pemain baru mengetahuinya setelah mencoba.</summary>
public partial class PintuTerkunci : Area3D, IBisaInteraksi
{
    private bool _dicoba;

    public bool Siap => !_dicoba;
    public string Petunjuk => _dicoba ? "Pintunya terkunci" : "Buka pintu";

    public void Interaksi(Node3D pemain) => _dicoba = true;
}
