using Godot;

namespace MenjelangFajar;

/// <summary>
/// Daun jendela timur, meneruskan semuanya ke kait. Dari lantai pemain hanya mendapat pengamatan
/// singkat, karena jalan kabur lewat dingklik sengaja tidak disebut.
/// </summary>
public partial class DaunJendela : Area3D, IBisaInteraksi
{
    private KaitJendela _kait;

    public bool Siap => _kait.Siap;
    public string Petunjuk => _kait.Petunjuk;

    public override void _Ready() => _kait = GetNode<KaitJendela>("../Kait");

    public void Interaksi(Node3D pemain) => _kait.Interaksi(pemain);
}
