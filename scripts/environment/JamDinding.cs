using Godot;

namespace MenjelangFajar;

/// <summary>
/// Jam dinding yang ikut hitung mundur level: saat waktu habis, jarumnya tepat di jam fajar.
/// Bandulnya berayun terus supaya ruangan terasa hidup.
/// </summary>
public partial class JamDinding : Node3D
{
    [Export] public float JamFajar = 5.0f;
    [Export] public float AyunanDerajat = 9.0f;

    private Node3D _pendek;
    private Node3D _panjang;
    private Node3D _bandul;
    private double _detik;

    public override void _Ready()
    {
        _pendek = GetNode<Node3D>("Model/Jam/Jam_Jarum_Pendek");
        _panjang = GetNode<Node3D>("Model/Jam/Jam_Jarum_Panjang");
        _bandul = GetNode<Node3D>("Model/Jam/Jam_Bandul");
    }

    public override void _Process(double delta)
    {
        _detik += delta;
        Putar(_bandul, Mathf.DegToRad(AyunanDerajat) * Mathf.Sin((float)_detik * Mathf.Pi));

        float sisa = GetTree().GetFirstNodeInGroup(WaktuLevel.Grup) is WaktuLevel waktu ? waktu.Sisa : 0;
        float jam = JamFajar - sisa / 3600;
        Putar(_pendek, jam / 12 * Mathf.Tau);
        Putar(_panjang, jam * Mathf.Tau);
    }

    // Muka jam menghadap -Z, jadi sudut positif terlihat searah jarum jam.
    private static void Putar(Node3D simpul, float sudut) => simpul.Rotation = new Vector3(0, 0, sudut % Mathf.Tau);
}
