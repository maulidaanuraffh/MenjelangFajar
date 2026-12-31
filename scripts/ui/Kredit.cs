using Godot;

namespace MenjelangFajar;

/// <summary>
/// Layar Kredit yang bergulir perlahan. Semua tulisannya ada di Label dalam simpul Daftar di
/// Kredit.tscn, jadi menambah nama atau sumber aset tidak perlu membuka skrip ini.
/// </summary>
public partial class Kredit : CanvasLayer
{
    [Signal] public delegate void DitutupEventHandler();

    /// <summary>Kecepatan bergulir sendiri dalam piksel per detik. 0 berarti hanya digulir pemain.</summary>
    [Export] public float KecepatanGulir = 45.0f;

    /// <summary>Jeda dalam detik sebelum mulai bergulir sendiri.</summary>
    [Export] public float JedaAwal = 2.0f;

    /// <summary>Kecepatan bergulir dengan panah atas dan bawah, dalam piksel per detik.</summary>
    [Export] public float KecepatanPanah = 500.0f;

    private ScrollContainer _gulungan;
    private float _posisi;
    private float _jeda;
    private bool _otomatis;

    public override void _Ready()
    {
        Visible = false;
        SetProcess(false);
        _gulungan = GetNode<ScrollContainer>("%Gulungan");
        GetNode<Button>("%TombolKembali").Pressed += Tutup;
    }

    public void Buka()
    {
        Visible = true;
        _gulungan.ScrollVertical = 0;
        _posisi = 0;
        _jeda = JedaAwal;
        _otomatis = true;
        SetProcess(true);
        GetNode<Button>("%TombolKembali").GrabFocus();
    }

    public override void _Process(double delta)
    {
        // Letaknya tidak sama dengan yang terakhir diatur berarti pemain memakai roda tetikus.
        if (_gulungan.ScrollVertical != (int)_posisi)
            Ambil();

        float panah = Input.GetAxis("ui_up", "ui_down");
        if (panah != 0)
        {
            Ambil();
            Geser(panah * KecepatanPanah * (float)delta);
        }
        else if (_otomatis && (_jeda -= (float)delta) <= 0)
        {
            Geser(KecepatanGulir * (float)delta);
        }
    }

    /// <summary>Pemain menggulir sendiri, jadi gulir otomatis berhenti.</summary>
    private void Ambil()
    {
        _otomatis = false;
        _posisi = _gulungan.ScrollVertical + (_posisi - (int)_posisi);
    }

    private void Geser(float jarak)
    {
        VScrollBar batang = _gulungan.GetVScrollBar();
        _posisi = Mathf.Clamp(_posisi + jarak, 0, (float)Mathf.Max(batang.MaxValue - batang.Page, 0));
        _gulungan.ScrollVertical = (int)_posisi;
    }

    /// <summary>Esc sama dengan Kembali.</summary>
    public override void _UnhandledInput(InputEvent @event)
    {
        if (!Visible || !@event.IsActionPressed("pause"))
            return;
        GetViewport().SetInputAsHandled();
        Tutup();
    }

    private void Tutup()
    {
        Visible = false;
        SetProcess(false);
        EmitSignal(SignalName.Ditutup);
    }
}
