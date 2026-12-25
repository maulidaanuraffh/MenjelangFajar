using Godot;

namespace MenjelangFajar;

/// <summary>Contoh pemakaian tema surat_utang.tres. Panah kiri dan kanan mengganti halaman.</summary>
public partial class PratinjauTema : Control
{
    private static readonly string[] Halaman = { "Menu", "Hud", "HudKritis", "Jeda", "LayarAkhir" };
    private int _aktif;

    public override void _Ready() => Tampilkan(0);

    public override void _Input(InputEvent @event)
    {
        if (@event.IsActionPressed("ui_right"))
            Tampilkan(_aktif + 1);
        else if (@event.IsActionPressed("ui_left"))
            Tampilkan(_aktif - 1);
    }

    public void Tampilkan(int nomor)
    {
        _aktif = Mathf.PosMod(nomor, Halaman.Length);
        foreach (string nama in Halaman)
            GetNode<Control>(nama).Visible = nama == Halaman[_aktif];
    }
}
