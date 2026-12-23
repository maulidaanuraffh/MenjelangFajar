using Godot;

namespace MenjelangFajar;

/// <summary>
/// Sapu lidi (C-04) di kolong meja kerja. Setelah diambil dengan E, sapu menempel pada kamera
/// sehingga terlihat digenggam Ucil, dan tumpukan kacang bisa disapu.
/// </summary>
public partial class SapuLidi : Area3D, IBisaInteraksi
{
    private const string JalurKamera = "Kepala/Kamera";

    [ExportGroup("Saat digenggam (relatif terhadap kamera)")]
    [Export] public Vector3 PosisiGenggam = new(0.05f, -0.105f, -0.25f);
    [Export] public Vector3 RotasiGenggam = new(80.0f, 10.0f, 0.0f);

    /// <summary>Dikecilkan dan didekatkan ke kamera supaya sapu tidak menembus dinding.</summary>
    [Export] public float SkalaGenggam = 0.16f;
    [Export] public float LamaMengambil = 0.25f;

    public string Petunjuk => "Ambil sapu lidi";

    /// <summary>Sapu yang sedang digenggam pemain, atau null jika belum diambil.</summary>
    public static SapuLidi YangDigenggam(Node3D pemain)
    {
        foreach (Node anak in pemain.GetNode(JalurKamera).GetChildren())
        {
            if (anak is SapuLidi sapu)
                return sapu;
        }
        return null;
    }

    /// <summary>Dipanggil PlayerController saat E ditekan ke arah sapu.</summary>
    public void Interaksi(Node3D pemain)
    {
        CollisionLayer = 0; // tidak bisa dibidik lagi
        foreach (Node anak in FindChildren("*", nameof(MeshInstance3D), true, false))
            ((MeshInstance3D)anak).CastShadow = GeometryInstance3D.ShadowCastingSetting.Off;

        Reparent(pemain.GetNode(JalurKamera));
        CreateTween().TweenProperty(this, "transform", PoseGenggam(0), LamaMengambil)
            .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.Out);
    }

    /// <summary>Ayunan ke kiri dan kanan selama menyapu.</summary>
    public void Ayunkan(float lama)
    {
        Tween ayun = CreateTween();
        foreach (float sudut in new[] { 25.0f, -25.0f, 0.0f })
            ayun.TweenProperty(this, "transform", PoseGenggam(sudut), lama / 3).SetTrans(Tween.TransitionType.Sine);
    }

    private Transform3D PoseGenggam(float ayunan)
    {
        Vector3 derajat = RotasiGenggam + new Vector3(0, ayunan, 0);
        var arah = new Vector3(Mathf.DegToRad(derajat.X), Mathf.DegToRad(derajat.Y), Mathf.DegToRad(derajat.Z));
        Basis putar = Basis.FromEuler(arah);
        return new Transform3D(putar.Scaled(Vector3.One * SkalaGenggam), PosisiGenggam);
    }
}
