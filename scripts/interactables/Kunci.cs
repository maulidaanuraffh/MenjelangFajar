using Godot;

namespace MenjelangFajar;

/// <summary>
/// Kunci pintu (C-07). Statusnya disimpan di GameManager, lalu dipakai oleh <see cref="Pintu"/>.
/// Kunci lorong di level 1 dan kunci ruang kerja di level 2 memakai scene yang sama.
/// </summary>
public partial class Kunci : Area3D, IBisaInteraksi
{
    public string Petunjuk => "Ambil kunci";

    public void Interaksi(Node3D pemain)
    {
        CollisionLayer = 0;
        GameManager.Instance.AmbilKunci();

        // Kunci diangkat ke depan mata sebentar, lalu disimpan ke bawah layar.
        Reparent(pemain.GetNode("Kepala/Kamera"));
        Basis tegak = Basis.FromEuler(new Vector3(Mathf.DegToRad(80), 0, 0));
        Tween ambil = CreateTween();
        ambil.TweenProperty(this, "transform", new Transform3D(tegak, new Vector3(0, -0.06f, -0.3f)), 0.25f)
            .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.Out);
        ambil.TweenInterval(0.5f);
        ambil.TweenProperty(this, "transform", new Transform3D(tegak, new Vector3(0, -0.5f, -0.3f)), 0.25f);
        ambil.TweenCallback(Callable.From(QueueFree));
    }
}
