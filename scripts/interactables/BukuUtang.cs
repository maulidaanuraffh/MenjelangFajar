using Godot;

namespace MenjelangFajar;

/// <summary>Buku Utang (C-05). Mengambilnya memulai pelarian.</summary>
public partial class BukuUtang : Area3D, IBisaInteraksi
{
    [Signal] public delegate void DiambilEventHandler();

    /// <summary>Sengaja dekat, sehingga Ucil harus berdiri di tempat kacang ditebar.</summary>
    [Export] public float JarakJangkau = 1.0f;

    /// <summary>Dibuka kuncinya oleh level setelah brankas terbuka.</summary>
    public bool Terkunci { get; set; } = true;

    public string Petunjuk => Terkunci ? "" : "Ambil Buku Utang";
    public bool PerluMerunduk => true;
    public float Jangkauan => JarakJangkau;

    public void Interaksi(Node3D pemain)
    {
        if (Terkunci || !IBisaInteraksi.SedangMerunduk(pemain))
            return;
        Terkunci = true;
        CollisionLayer = 0;
        EmitSignal(SignalName.Diambil);

        // Buku diangkat ke depan mata sebentar, lalu disimpan ke bawah layar.
        Reparent(pemain.GetNode("Kepala/Kamera"));
        Basis miring = Basis.FromEuler(new Vector3(Mathf.DegToRad(60), 0, 0)) * new Basis(Vector3.Up, Mathf.Pi);
        Tween ambil = CreateTween();
        ambil.TweenProperty(this, "transform", new Transform3D(miring, new Vector3(0, -0.12f, -0.4f)), 0.3f)
            .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.Out);
        ambil.TweenInterval(0.6f);
        ambil.TweenProperty(this, "transform", new Transform3D(miring, new Vector3(0, -0.6f, -0.4f)), 0.3f);
        ambil.TweenCallback(Callable.From(QueueFree));
    }
}
