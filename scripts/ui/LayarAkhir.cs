using System;
using Godot;

namespace MenjelangFajar;

/// <summary>Layar penutup untuk epilog dan kegagalan. Permainan dijeda selama layar tampil.</summary>
public partial class LayarAkhir : CanvasLayer
{
    private Action _aksi;

    public override void _Ready()
    {
        Visible = false;
        GetNode<Button>("%TombolUtama").Pressed += () => _aksi?.Invoke();
        GetNode<Button>("%TombolMenu").Pressed += () => GameManager.Instance.KeMenu();
    }

    /// <summary>Esc sama dengan Keluar ke Menu.</summary>
    public override void _UnhandledInput(InputEvent @event)
    {
        if (!Visible || !@event.IsActionPressed("pause"))
            return;
        GetViewport().SetInputAsHandled(); // supaya menu jeda tidak ikut terbuka
        GameManager.Instance.KeMenu();
    }

    /// <param name="cap">Tulisan di dalam cap merah, misalnya sisa waktu. Kosong berarti tanpa cap.</param>
    public void Tampilkan(string judul, string isi, string tombol, Action aksi, string cap = "")
    {
        GetNode<Label>("%Judul").Text = judul;
        GetNode<Label>("%Isi").Text = isi;
        var labelCap = GetNode<Label>("%Cap");
        labelCap.Text = cap;
        labelCap.Visible = cap != "";
        var utama = GetNode<Button>("%TombolUtama");
        utama.Text = tombol;
        _aksi = aksi;

        Visible = true;
        GetTree().Paused = true;
        Input.MouseMode = Input.MouseModeEnum.Visible;
        utama.GrabFocus();
    }
}
