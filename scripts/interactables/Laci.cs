using Godot;

namespace MenjelangFajar;

/// <summary>
/// Laci yang ditarik ke arah -Z. Benda di dalamnya dijadikan anak laci supaya ikut bergeser,
/// dan baru bisa dibidik setelah laci terbuka karena area ini menutupinya.
/// </summary>
public partial class Laci : Area3D, IBisaInteraksi
{
    [Export] public float JarakTarik = 0.24f;
    [Export] public float LamaTarik = 0.4f;

    public string Petunjuk => "Buka laci";

    public void Interaksi(Node3D pemain)
    {
        CollisionLayer = 0;
        Suara.Bunyikan("Laci", this);
        var laci = GetParent<Node3D>();
        CreateTween().TweenProperty(laci, "position:z", laci.Position.Z - JarakTarik, LamaTarik)
            .SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.Out);
    }
}
