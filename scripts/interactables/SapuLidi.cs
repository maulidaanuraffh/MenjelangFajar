using Godot;

namespace MenjelangFajar;

/// <summary>
/// Sapu lidi (C-04) di kolong meja kerja. Diambil dengan E (merunduk dulu jika sapunya di kolong),
/// lalu menempel pada kamera sehingga terlihat digenggam Ucil. Q meletakkannya di lantai, dan sapu bisa diambil lagi.
/// </summary>
public partial class SapuLidi : Area3D, IBisaInteraksi
{
    private const string JalurKamera = "Kepala/Kamera";
    private const uint LapisanDunia = 1;
    private const uint LapisanInteraksi = 8;

    [ExportGroup("Saat digenggam (relatif terhadap kamera)")]
    [Export] public Vector3 PosisiGenggam = new(0.05f, -0.105f, -0.25f);
    [Export] public Vector3 RotasiGenggam = new(80.0f, 10.0f, 0.0f);

    /// <summary>Dikecilkan dan didekatkan ke kamera supaya sapu tidak menembus dinding.</summary>
    [Export] public float SkalaGenggam = 0.16f;
    [Export] public float LamaMengambil = 0.25f;

    [ExportGroup("Saat diletakkan")]
    [Export] public float JarakLetak = 0.5f;
    [Export] public Vector3 UkuranRebah = new(0.32f, 0.12f, 0.9f);
    [Export] public float TinggiRebah = 0.09f;

    /// <summary>Benda serendah ini di atas sapu dianggap kolong, sehingga Ucil harus merunduk.</summary>
    [Export] public float TinggiKolong = 1.0f;

    public string Petunjuk => "Ambil sapu lidi";
    public bool PerluMerunduk => DiKolong();

    private Node _tempatAsal;
    private CharacterBody3D _pemegang;
    private Tween _gerak;

    /// <summary>Sapu yang sedang digenggam pemain, atau null jika tidak ada.</summary>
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
        if (pemain is not CharacterBody3D badan || (PerluMerunduk && !IBisaInteraksi.SedangMerunduk(pemain)))
            return;
        _pemegang = badan;
        _tempatAsal = GetParent();
        CollisionLayer = 0; // tidak bisa dibidik selama digenggam
        AturBayangan(false);

        Reparent(pemain.GetNode(JalurKamera));
        GerakBaru().TweenProperty(this, "transform", PoseGenggam(0), LamaMengambil)
            .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.Out);
    }

    public override void _PhysicsProcess(double delta)
    {
        // Gerak pemain dimatikan saat menghitung kacang dan saat kabur, jadi sapu tetap digenggam.
        if (_pemegang != null && _pemegang.IsPhysicsProcessing() && Input.IsActionJustPressed("lepas"))
            Letakkan();
    }

    /// <summary>Benar jika ada meja atau perabot lain tepat di atas bagian tengah sapu.</summary>
    private bool DiKolong()
    {
        Vector3 tengah = ToGlobal(Vector3.Up * (UkuranRebah.Z / 2));
        var sinar = PhysicsRayQueryParameters3D.Create(tengah, tengah + Vector3.Up * TinggiKolong, LapisanDunia);
        return GetWorld3D().DirectSpaceState.IntersectRay(sinar).Count > 0;
    }

    /// <summary>Ayunan ke kiri dan kanan selama menyapu.</summary>
    public void Ayunkan(float lama)
    {
        Tween ayun = GerakBaru();
        foreach (float sudut in new[] { 25.0f, -25.0f, 0.0f })
            ayun.TweenProperty(this, "transform", PoseGenggam(sudut), lama / 3).SetTrans(Tween.TransitionType.Sine);
    }

    private void Letakkan()
    {
        // Benda interaksi seperti sajen dihindari dulu supaya bidikannya tidak saling menutupi.
        Transform3D? tempat = CariTempatRebah(LapisanDunia | LapisanInteraksi) ?? CariTempatRebah(LapisanDunia);
        if (tempat is not Transform3D rebah)
            return; // terlalu sempit, sapu tetap digenggam
        _pemegang = null;
        Reparent(_tempatAsal);
        CollisionLayer = LapisanInteraksi;
        AturBayangan(true);
        GerakBaru().TweenProperty(this, "global_transform", rebah, LamaMengambil)
            .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
    }

    /// <summary>Lantai kosong terdekat, dimulai dari depan Ucil, lalu samping, lalu belakang.</summary>
    private Transform3D? CariTempatRebah(uint hindari)
    {
        Vector3 kaki = _pemegang.GlobalPosition;
        Vector3 depan = -_pemegang.GlobalBasis.Z;
        foreach (float putar in new[] { 0.0f, 45.0f, -45.0f, 90.0f, -90.0f, 135.0f, -135.0f, 180.0f })
        {
            Vector3 ke = depan.Rotated(Vector3.Up, Mathf.DegToRad(putar));
            foreach (float jarak in new[] { JarakLetak, JarakLetak * 0.5f })
            {
                Vector3 titik = Lantai(kaki + ke * jarak);
                foreach (float sudut in new[] { 90.0f, 60.0f, 120.0f, 30.0f, 150.0f, 0.0f })
                {
                    Vector3 arah = ke.Rotated(Vector3.Up, Mathf.DegToRad(sudut));
                    if (Kosong(kaki, titik, arah, hindari))
                        return PoseRebah(titik, arah);
                }
            }
        }
        return null;
    }

    private Vector3 Lantai(Vector3 titik)
    {
        // Dingklik dilewati, karena sapu akan melayang begitu dingkliknya digeser.
        var abaikan = new Godot.Collections.Array<Rid>();
        PhysicsDirectSpaceState3D ruang = GetWorld3D().DirectSpaceState;
        while (true)
        {
            var sinar = PhysicsRayQueryParameters3D.Create(titik + Vector3.Up * 0.3f, titik + Vector3.Down * 3, LapisanDunia, abaikan);
            Godot.Collections.Dictionary kena = ruang.IntersectRay(sinar);
            if (kena.Count == 0)
                return titik;
            if (kena["collider"].AsGodotObject() is not CharacterBody3D)
                return kena["position"].AsVector3();
            abaikan.Add(kena["rid"].AsRid());
        }
    }

    private bool Kosong(Vector3 kaki, Vector3 titik, Vector3 arah, uint hindari)
    {
        PhysicsDirectSpaceState3D ruang = GetWorld3D().DirectSpaceState;
        Vector3 naik = Vector3.Up * 0.3f;
        var tujuan = new Vector3(titik.X, kaki.Y, titik.Z);
        if (!tujuan.IsEqualApprox(kaki)
            && ruang.IntersectRay(PhysicsRayQueryParameters3D.Create(kaki + naik, tujuan + naik, LapisanDunia)).Count > 0)
            return false;

        var bentuk = new PhysicsShapeQueryParameters3D
        {
            Shape = new BoxShape3D { Size = UkuranRebah },
            Transform = new Transform3D(Basis.LookingAt(arah), titik + Vector3.Up * (UkuranRebah.Y / 2 + 0.02f)),
            CollisionMask = hindari,
            CollideWithAreas = true,
        };
        return ruang.IntersectShape(bentuk, 1).Count == 0;
    }

    private Transform3D PoseRebah(Vector3 titik, Vector3 arah)
    {
        // Titik asal model ada di alas sapu, jadi digeser setengah panjang supaya tengahnya di titik.
        var putar = new Basis(arah.Cross(Vector3.Up), arah, Vector3.Up);
        return new Transform3D(putar, titik - arah * (UkuranRebah.Z / 2) + Vector3.Up * TinggiRebah);
    }

    private Transform3D PoseGenggam(float ayunan)
    {
        Vector3 derajat = RotasiGenggam + new Vector3(0, ayunan, 0);
        var arah = new Vector3(Mathf.DegToRad(derajat.X), Mathf.DegToRad(derajat.Y), Mathf.DegToRad(derajat.Z));
        Basis putar = Basis.FromEuler(arah);
        return new Transform3D(putar.Scaled(Vector3.One * SkalaGenggam), PosisiGenggam);
    }

    private Tween GerakBaru()
    {
        _gerak?.Kill();
        return _gerak = CreateTween();
    }

    private void AturBayangan(bool nyala)
    {
        foreach (Node anak in FindChildren("*", nameof(MeshInstance3D), true, false))
        {
            ((MeshInstance3D)anak).CastShadow = nyala
                ? GeometryInstance3D.ShadowCastingSetting.On
                : GeometryInstance3D.ShadowCastingSetting.Off;
        }
    }
}
