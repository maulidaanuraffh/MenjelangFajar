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

        var isi = GetNode<Control>("Isi");
        var tombolKredit = GetNode<Button>("%TombolKredit");
        var kredit = GetNode<Kredit>("Kredit");
        tombolKredit.Pressed += () =>
        {
            isi.Visible = false; // supaya tombol menu tidak ikut terpilih dengan papan ketik
            kredit.Buka();
        };
        kredit.Ditutup += () =>
        {
            isi.Visible = true;
            tombolKredit.GrabFocus();
        };
    }
}
