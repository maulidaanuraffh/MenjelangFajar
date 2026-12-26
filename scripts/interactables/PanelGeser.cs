using Godot;

namespace MenjelangFajar;

/// <summary>Panel bawah lemari arsip (B-01). Tahap pertama menuju Buku Utang.</summary>
public partial class PanelGeser : AnimatableBody3D, IBisaInteraksi
{
    [Signal] public delegate void TerbukaEventHandler();

    [Export] public float JarakGeser = -0.72f;
    [Export] public float LamaGeser = 0.6f;

    /// <summary>Sengaja dekat, sehingga Ucil harus berdiri di tempat kacang ditebar.</summary>
    [Export] public float JarakJangkau = 0.75f;

    private bool _dibuka;

    public string Petunjuk => _dibuka ? "" : "Geser panel";
    public bool PerluMerunduk => true;
    public float Jangkauan => JarakJangkau;

    public void Interaksi(Node3D pemain)
    {
        if (_dibuka || !IBisaInteraksi.SedangMerunduk(pemain))
            return;
        _dibuka = true;

        Tween geser = CreateTween();
        geser.TweenProperty(this, "position:x", Position.X + JarakGeser, LamaGeser)
            .SetTrans(Tween.TransitionType.Sine);
        geser.TweenCallback(Callable.From(() => EmitSignal(SignalName.Terbuka)));
    }
}
