using Godot;

namespace MenjelangFajar;

/// <summary>Hitung mundur satu level. Ikut berhenti saat permainan dijeda.</summary>
public partial class WaktuLevel : Node
{
    public const string Grup = "waktu_level";

    [Signal] public delegate void HabisEventHandler();

    /// <summary>Batas awal: level 1 = 240, level 2 = 360, level 3 = 240 detik.</summary>
    [Export] public float LamaDetik = 240.0f;

    public float Sisa { get; set; }
    public bool Berjalan { get; set; } = true;

    public override void _Ready()
    {
        Sisa = LamaDetik;
        AddToGroup(Grup);
    }

    public override void _Process(double delta)
    {
        if (!Berjalan)
            return;
        Sisa = Mathf.Max(Sisa - (float)delta, 0);
        if (Sisa <= 0)
        {
            Berjalan = false;
            EmitSignal(SignalName.Habis);
        }
    }

    public void Tambah(float detik) => Sisa += detik;

    /// <summary>Memotong sisa waktu jika masih lebih lama daripada batas.</summary>
    public void Batasi(float detik) => Sisa = Mathf.Min(Sisa, detik);

    public static string Tulis(float detik)
    {
        int bulat = Mathf.CeilToInt(detik);
        return $"{bulat / 60}:{bulat % 60:00}";
    }
}
