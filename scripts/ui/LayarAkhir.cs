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

    public void Tampilkan(string judul, string isi, string tombol, Action aksi)
    {
        GetNode<Label>("%Judul").Text = judul;
        GetNode<Label>("%Isi").Text = isi;
        var utama = GetNode<Button>("%TombolUtama");
        utama.Text = tombol;
        _aksi = aksi;

        Visible = true;
        GetTree().Paused = true;
        Input.MouseMode = Input.MouseModeEnum.Visible;
        utama.GrabFocus();
    }
}
