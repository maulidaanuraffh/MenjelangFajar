using Godot;

namespace MenjelangFajar;

/// <summary>
/// Menu jeda (Esc): Lanjutkan, Ulangi Level, dan Keluar ke Menu. Dipasang oleh GameManager,
/// jadi berlaku di semua level tanpa perlu ditambahkan ke scene level.
/// </summary>
public partial class MenuJeda : CanvasLayer
{
    private Input.MouseModeEnum _mouseSebelumnya;

    public override void _Ready()
    {
        Visible = false;
        GetNode<Button>("%TombolLanjutkan").Pressed += Lanjutkan;
        GetNode<Button>("%TombolUlangi").Pressed += () =>
        {
            Visible = false;
            GameManager.Instance.UlangiLevel();
        };
        GetNode<Button>("%TombolMenu").Pressed += () =>
        {
            Visible = false;
            GameManager.Instance.KeMenu();
        };
    }

    public override void _UnhandledInput(InputEvent @event)
    {
        if (!@event.IsActionPressed("pause"))
            return;
        if (Visible)
            Lanjutkan();
        else if (GameManager.Instance.SedangDiLevel && !GetTree().Paused) // layar akhir juga menjeda permainan
            Jeda();
    }

    private void Jeda()
    {
        _mouseSebelumnya = Input.MouseMode;
        Input.MouseMode = Input.MouseModeEnum.Visible;
        GetTree().Paused = true;
        Visible = true;
        GetNode<Button>("%TombolLanjutkan").GrabFocus();
    }

    private void Lanjutkan()
    {
        Visible = false;
        GetTree().Paused = false;
        Input.MouseMode = _mouseSebelumnya;
    }
}
