using Godot;

namespace MenjelangFajar;

/// <summary>Hitung mundur satu level. Ikut berhenti saat permainan dijeda.</summary>
public partial class WaktuLevel : Node
{
    public const string Grup = "waktu_level";

    [Signal] public delegate void HabisEventHandler();
    [Signal] public delegate void DitambahEventHandler(float detik);

    /// <summary>
    /// Batas awal, ditentukan skrip level lewat <see cref="Mulai"/>: level 1 = 240, level 2 = 360
    /// detik, dan level 3 melanjutkan sisa waktu level 2.
    /// </summary>
    public float LamaDetik { get; private set; } = 240.0f;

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

    public void Mulai(float detik)
    {
        LamaDetik = Sisa = detik;
        Berjalan = true;
    }

    public void Tambah(float detik)
    {
        Sisa += detik;
        EmitSignal(SignalName.Ditambah, detik);
    }

    public static string Tulis(float detik)
    {
        int bulat = Mathf.CeilToInt(detik);
        return $"{bulat / 60}:{bulat % 60:00}";
    }
}
