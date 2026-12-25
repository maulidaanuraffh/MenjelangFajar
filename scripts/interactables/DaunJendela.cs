using Godot;

namespace MenjelangFajar;

/// <summary>
/// Daun jendela timur. Hanya memberi pengamatan singkat. Jalan kabur lewat dingklik sengaja
/// tidak disebut supaya pemain menemukannya sendiri.
/// </summary>
public partial class DaunJendela : Area3D, IBisaInteraksi
{
    private KaitJendela _kait;

    public bool Siap => false;
    public string Petunjuk => _kait.SudahDibuka ? "" : "Kaitnya terlalu tinggi";

    public override void _Ready() => _kait = GetNode<KaitJendela>("../Kait");

    public void Interaksi(Node3D pemain) { }
}
