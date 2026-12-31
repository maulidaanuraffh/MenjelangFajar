using Godot;

namespace MenjelangFajar;

/// <summary>
/// Pintu lemari yang sekali dibuka tetap terbuka. Area ini menutupi bagian depan lemari, sedangkan
/// daun pintu yang diputar ditentukan oleh skrip level.
/// </summary>
public partial class PintuLemari : Area3D, IBisaInteraksi
{
    [Signal] public delegate void DibukaEventHandler();

    [Export] public float SudutBuka = -95.0f;
    [Export] public float LamaBuka = 0.6f;

    /// <summary>Daun pintu pada model lemari, dengan titik putar di engselnya.</summary>
    public Node3D Daun { get; set; }

    public bool SudahDibuka { get; private set; }

    private Tween _getar;

    public string Petunjuk => "Buka lemari";

    public void Interaksi(Node3D pemain)
    {
        SudahDibuka = true;
        Suara.Bunyikan("PintuBuka", this);
        CollisionLayer = 0;
        _getar?.Kill();
        CreateTween().TweenProperty(Daun, "rotation:y", Mathf.DegToRad(SudutBuka), LamaBuka)
            .SetTrans(Tween.TransitionType.Back).SetEase(Tween.EaseType.Out);
        EmitSignal(SignalName.Dibuka);
    }

    /// <summary>Pintu tersentak dua kali, seperti diketuk dari dalam.</summary>
    public void Bergetar()
    {
        if (SudahDibuka)
            return;
        _getar?.Kill();
        Suara.Bunyikan("KetukLemari", this);
        _getar = CreateTween();
        for (int i = 0; i < 3; i++) // seirama dengan tiga ketukan di ketuk_lemari.ogg
        {
            _getar.TweenProperty(Daun, "rotation:y", Mathf.DegToRad(-5.0f), 0.07f);
            _getar.TweenProperty(Daun, "rotation:y", 0.0f, 0.12f);
            _getar.TweenInterval(0.01f);
        }
    }
}
