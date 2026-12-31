using Godot;

namespace MenjelangFajar;

/// <summary>
/// Memunculkan atap sirap dan plafon saat permainan berjalan. Di editor keduanya disembunyikan
/// supaya isi rumah mudah ditata dari atas. Plafonnya adalah simpul Atap buatan bangun_denah.py.
/// </summary>
public partial class AtapRumah : Node3D
{
    /// <summary>
    /// Atap menahan cahaya bulan, jadi di dalam rumah hanya ada cahaya lampu dan jendela. Ubah ke
    /// false hanya untuk menguji, karena bulan akan menembus atap dan membuat petak terang di dinding.
    /// </summary>
    private const bool MenahanCahayaBulan = true;

    public override void _Ready()
    {
        Visible = true;
        AturBayangan(this);

        foreach (Node area in GetParent().GetChildren())
        {
            if (area.GetNodeOrNull<Node3D>($"{area.Name}Struktur/Atap") is not Node3D plafon)
                continue;
            plafon.Visible = true;
            AturBayangan(plafon);
        }
    }

    private static void AturBayangan(Node akar)
    {
        foreach (Node simpul in akar.FindChildren("*", "MeshInstance3D", true, false))
        {
            bool khususBayangan = simpul.Name.ToString().EndsWith("Bayangan");
            ((MeshInstance3D)simpul).CastShadow = khususBayangan
                ? GeometryInstance3D.ShadowCastingSetting.ShadowsOnly // bayangan teritis di dinding luar
                : MenahanCahayaBulan
                    ? GeometryInstance3D.ShadowCastingSetting.On
                    : GeometryInstance3D.ShadowCastingSetting.Off;
        }
    }
}
