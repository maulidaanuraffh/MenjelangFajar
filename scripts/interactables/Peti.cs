using Godot;

namespace MenjelangFajar;

/// <summary>
/// Peti sitaan di ruang kerja yang bisa dibuka dan ditutup. Di level 3 ada kantong uang terakhir
/// di atas kain sarungnya, sedangkan Buku Utang ada di brankas di balik lemari arsip.
/// </summary>
public partial class Peti : Area3D, IBisaInteraksi
{
    [Export] public float SudutBuka = 95.0f;
    [Export] public float LamaGerak = 0.6f;

    private Node3D _tutup;
    private Tween _gerak;

    public bool Terbuka { get; private set; }

    /// <summary>Diisi oleh level. Selama masih ada, E pada peti yang terbuka mengambil isinya.</summary>
    public KantongUang Isi { get; set; }

    private bool AdaIsi => IsInstanceValid(Isi) && !Isi.IsQueuedForDeletion();
    private bool SedangBergerak => _gerak != null && _gerak.IsRunning();

    public string Petunjuk
    {
        get
        {
            if (!Terbuka)
                return "Buka peti";
            if (!AdaIsi)
                return "Tutup peti";
            return SedangBergerak ? "" : Isi.Petunjuk;
        }
    }

    public override void _Ready() => _tutup = GetNode<Node3D>("../Model/PetiKayu/PetiKayu_Tutup");

    public void Interaksi(Node3D pemain)
    {
        if (Terbuka && AdaIsi)
        {
            if (!SedangBergerak) // supaya isinya sempat terlihat sebelum diambil
                Isi.Interaksi(pemain);
            return;
        }

        Terbuka = !Terbuka;
        _gerak?.Kill(); // E lagi di tengah gerakan langsung berbalik arah
        _gerak = CreateTween();
        _gerak.TweenProperty(_tutup, "rotation:x", Terbuka ? Mathf.DegToRad(SudutBuka) : 0.0f, LamaGerak)
            .SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.InOut);
    }
}
