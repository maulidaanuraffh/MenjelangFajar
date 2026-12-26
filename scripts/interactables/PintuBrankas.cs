using Godot;

namespace MenjelangFajar;

/// <summary>
/// Pintu brankas (C-01). Pita buku mengganjalnya sehingga sedikit terbuka sejak awal.
/// Membuka brankas belum memulai pelarian.
/// </summary>
public partial class PintuBrankas : AnimatableBody3D, IBisaInteraksi
{
    [Signal] public delegate void TerbukaEventHandler();

    [Export] public float SudutTerbuka = 95.0f;
    [Export] public float LamaBuka = 0.7f;

    /// <summary>Sengaja dekat, sehingga Ucil harus berdiri di tempat kacang ditebar.</summary>
    [Export] public float JarakJangkau = 0.9f;

    /// <summary>Dibuka kuncinya oleh level setelah panel digeser.</summary>
    public bool Terkunci { get; set; } = true;

    private bool _dibuka;

    public string Petunjuk => Terkunci || _dibuka ? "" : "Buka brankas";
    public bool PerluMerunduk => true;
    public float Jangkauan => JarakJangkau;

    public void Interaksi(Node3D pemain)
    {
        if (Terkunci || _dibuka || !IBisaInteraksi.SedangMerunduk(pemain))
            return;
        _dibuka = true;

        Tween buka = CreateTween(); // induknya adalah engsel, sumbu putar pintu
        buka.TweenProperty(GetParent(), "rotation:y", Mathf.DegToRad(SudutTerbuka), LamaBuka)
            .SetTrans(Tween.TransitionType.Sine);
        buka.TweenCallback(Callable.From(() => EmitSignal(SignalName.Terbuka)));
    }
}
