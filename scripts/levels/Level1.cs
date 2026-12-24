using Godot;

namespace MenjelangFajar;

/// <summary>
/// Pengatur Level 1 (Pembuka halaman belakang, dapur, dan ruang tengah).
/// Menandai indeks level ke GameManager agar Esc (kembali ke menu) dan Ulangi Level
/// tetap berfungsi saat level1.tscn dijalankan langsung dari editor (F6).
/// </summary>
public partial class Level1 : Node3D
{
    public override void _Ready()
    {
        GameManager.Instance?.TandaiLevel(0);
    }
}
