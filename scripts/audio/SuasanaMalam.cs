using Godot;

namespace MenjelangFajar;

/// <summary>Serangga malam yang keras di halaman dan meredup saat Ucil di dalam bangunan.</summary>
public partial class SuasanaMalam : AudioStreamPlayer
{
    [Export] public float VolumeLuar = -8.0f;
    [Export] public float VolumeDalam = -20.0f;
    [Export] public float LajuBerubah = 2.5f;

    /// <summary>Tapak bangunan di denah (x, z, lebar, panjang).</summary>
    private static readonly Rect2[] Bangunan =
    {
        new(4.75f, 15.75f, 18.0f, 8.5f), // dapur, ruang tengah, lorong, ruang kerja
        new(7.75f, 13.25f, 15.0f, 2.5f), // lorong
        new(11.25f, 6.75f, 11.5f, 6.5f), // kamar Juragan dan kamar Bagas
        new(1.25f, -11.25f, 5.5f, 6.0f), // gudang
    };

    public override void _Ready() => VolumeDb = Tujuan();

    public override void _Process(double delta) =>
        VolumeDb = Mathf.Lerp(VolumeDb, Tujuan(), 1.0f - Mathf.Exp(-LajuBerubah * (float)delta));

    private float Tujuan()
    {
        if (GetViewport().GetCamera3D() is not Camera3D telinga)
            return VolumeLuar;
        var titik = new Vector2(telinga.GlobalPosition.X, telinga.GlobalPosition.Z);
        foreach (Rect2 tapak in Bangunan)
        {
            if (tapak.HasPoint(titik))
                return VolumeDalam;
        }
        return VolumeLuar;
    }
}
