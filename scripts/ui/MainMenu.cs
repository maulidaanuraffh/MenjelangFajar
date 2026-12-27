using Godot;

namespace MenjelangFajar;

/// <summary>Menu utama: Mulai, Kredit dan Keluar (GDD bagian antarmuka).</summary>
public partial class MainMenu : Control
{
    public override void _Ready()
    {
        Input.MouseMode = Input.MouseModeEnum.Visible;
        GetNode<Button>("%TombolMulai").Pressed += () => GameManager.Instance.MulaiCerita();
        GetNode<Button>("%TombolKeluar").Pressed += () => GetTree().Quit();
        GetNode<Button>("%TombolMulai").GrabFocus();
    }
}
