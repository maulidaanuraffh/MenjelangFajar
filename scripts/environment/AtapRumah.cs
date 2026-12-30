using Godot;

namespace MenjelangFajar;

/// <summary>
/// Memunculkan atap sirap dan plafon saat permainan berjalan. Di editor keduanya disembunyikan
/// supaya isi rumah mudah ditata dari atas. Plafonnya adalah simpul Atap buatan bangun_denah.py.
/// </summary>
public partial class AtapRumah : Node3D
{
    /// <summary>
    /// Selama false, cahaya bulan tetap menembus atap, karena kamar, gudang, dan ruang kerja belum
    /// punya lampu sendiri dan akan terlalu gelap. Ubah ke true setelah lampunya dipasang.
    /// </summary>
    private const bool MenahanCahayaBulan = false;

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
