using Godot;

namespace MenjelangFajar;

/// <summary>
/// Latar cerita sebelum permainan dimulai. Setiap Label di dalam simpul Halaman adalah satu
/// halaman, jadi teks, urutan, dan jumlahnya diubah langsung di LayarCerita.tscn.
/// </summary>
public partial class LayarCerita : CanvasLayer
{
    /// <summary>Dipancarkan dengan nomor halaman mulai dari 0, untuk mengganti gambar di belakangnya.</summary>
    [Signal] public delegate void HalamanBergantiEventHandler(int nomor);
    [Signal] public delegate void SelesaiEventHandler();

    private Node _halaman;
    private Button _lanjut;
    private string _teksLanjut;
    private int _nomor;

    public override void _Ready()
    {
        Visible = false;
        _halaman = GetNode("%Halaman");
        _lanjut = GetNode<Button>("%TombolLanjut");
        _teksLanjut = _lanjut.Text;
        _lanjut.Pressed += Lanjut;
        GetNode<Button>("%TombolLewati").Pressed += Tutup;
    }

    public void Mulai()
    {
        Visible = true;
        Input.MouseMode = Input.MouseModeEnum.Visible;
        _lanjut.GrabFocus();
        Buka(0);
    }

    /// <summary>E juga membuka halaman berikutnya, sama seperti Spasi dan Enter pada tombol.</summary>
    public override void _UnhandledInput(InputEvent @event)
    {
        if (!Visible || !@event.IsActionPressed("interact"))
            return;
        GetViewport().SetInputAsHandled();
        Lanjut();
    }

    private void Lanjut()
    {
        if (_nomor + 1 < _halaman.GetChildCount())
            Buka(_nomor + 1);
        else
            Tutup();
    }

    private void Buka(int nomor)
    {
        _nomor = nomor;
        int jumlah = _halaman.GetChildCount();
        for (int i = 0; i < jumlah; i++)
            _halaman.GetChild<Control>(i).Visible = i == nomor;
        GetNode<Label>("%Nomor").Text = $"{nomor + 1}/{jumlah}";
        _lanjut.Text = nomor + 1 < jumlah ? _teksLanjut : "Mulai";
        EmitSignal(SignalName.HalamanBerganti, nomor);
    }

    private void Tutup()
    {
        if (!Visible)
            return;
        Visible = false;
        EmitSignal(SignalName.Selesai);
    }
}
