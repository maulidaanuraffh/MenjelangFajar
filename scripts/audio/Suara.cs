using Godot;

namespace MenjelangFajar;

/// <summary>
/// Efek suara sekali bunyi. Pemutarnya disusun di Suara.tscn dan dimuat oleh GameManager, jadi
/// suara tetap selesai walaupun bendanya sudah hilang, level berganti, atau permainan dijeda.
/// </summary>
public partial class Suara : Node
{
    private static Suara _instance;

    public override void _Ready()
    {
        _instance = this;
        ProcessMode = ProcessModeEnum.Always;
    }

    /// <param name="nama">Nama simpul di Suara.tscn, misalnya "PintuBuka".</param>
    /// <param name="sumber">Benda yang berbunyi. Kosongkan untuk suara yang tidak punya tempat.</param>
    public static void Bunyikan(string nama, Node3D sumber = null)
    {
        Node pemutar = IsInstanceValid(_instance) ? _instance.GetNodeOrNull(nama) : null;
        switch (pemutar)
        {
            case AudioStreamPlayer3D tiga:
                if (sumber != null)
                    tiga.GlobalPosition = sumber.GlobalPosition + Vector3.Up;
                tiga.Play();
                break;
            case AudioStreamPlayer dua:
                dua.Play();
                break;
            default:
                GD.PushWarning($"Suara \"{nama}\" tidak ada di Suara.tscn.");
                break;
        }
    }
}
