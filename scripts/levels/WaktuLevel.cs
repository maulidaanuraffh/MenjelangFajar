using Godot;

namespace MenjelangFajar;

/// <summary>Hitung mundur permainan. Ikut berhenti saat permainan dijeda.</summary>
public partial class WaktuLevel : Node
{
    public const string Grup = "waktu_level";

    [Signal] public delegate void HabisEventHandler();
    [Signal] public delegate void DitambahEventHandler(float detik);

    /// <summary>
    /// Batas awal, ditentukan skrip level lewat <see cref="Mulai"/>. Level 1 mulai dari
    /// <see cref="GameManager.LamaPermainan"/>, sedangkan level 2 dan 3 melanjutkan sisanya.
    /// </summary>
    public float LamaDetik { get; private set; } = GameManager.LamaPermainan;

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
            Suara.Bunyikan("KokokAyam");
            if (GetTree().GetFirstNodeInGroup(LangitFajar.Grup) is LangitFajar langit)
            {
                Bekukan();
                langit.Terbit(() => EmitSignal(SignalName.Habis));
            }
            else
            {
                EmitSignal(SignalName.Habis);
            }
        }
    }

    /// <summary>Ucil dan penjaga berhenti selama matahari terbit, supaya tidak ada yang tertangkap.</summary>
    private void Bekukan()
    {
        foreach (string grup in new[] { "pemain", PatrolAI.Grup })
        {
            foreach (Node simpul in GetTree().GetNodesInGroup(grup))
                simpul.ProcessMode = ProcessModeEnum.Disabled;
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
