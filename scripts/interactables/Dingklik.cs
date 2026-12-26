using Godot;

namespace MenjelangFajar;

/// <summary>
/// Dingklik (A-01): tekan E sekali untuk mengambil/membawa, lalu tekan E lagi untuk menaruh.
/// Saat dibawa, dingklik di-Reparent ke Kamera agar bergerak 100% sinkron tanpa berbayang
/// baik saat jalan (WASD) maupun saat menggerakkan mouse.
/// </summary>
public partial class Dingklik : CharacterBody3D, IBisaInteraksi
{
    public static bool SedangDibawa => _aktif != null;
    private static Dingklik _aktif;

    [Export] public float JarakBawa = 0.85f;
    [Export] public float OffsetBawahKamera = -0.18f;
    [Export] public float MarginTepi = 0.31f;

    private CharacterBody3D _pembawa;
    private Camera3D _kamera;
    private Node _indukAsli;
    private CollisionShape3D _tabrak;
    private bool _baruDiambil;

    public string Petunjuk => _pembawa == null ? "Ambil dingklik" : "";

    public override void _Ready()
    {
        MotionMode = MotionModeEnum.Floating;
        _tabrak = GetNode<CollisionShape3D>("Tabrak");
    }

    public override void _ExitTree()
    {
        if (_aktif == this)
            _aktif = null;
    }

    public void Interaksi(Node3D pemain)
    {
        // Tidak bisa diambil sambil berdiri di atasnya atau jika sudah membawa dingklik lain.
        if (_aktif != null || pemain is not CharacterBody3D badan || badan.GlobalPosition.Y > GlobalPosition.Y + 0.1f)
            return;

        _pembawa = badan;
        _kamera = badan.GetNodeOrNull<Camera3D>("Kepala/Kamera");
        _indukAsli = GetParent();
        _baruDiambil = true;
        _tabrak.Disabled = true;

        // Tempelkan langsung ke kamera agar 0 ms lag (tidak pernah berbayang saat WASD atau mouse).
        // Set _aktif SETELAH Reparent karena Reparent sempat memicu _ExitTree().
        if (_kamera != null)
        {
            Reparent(_kamera, false);
            Position = new Vector3(0, OffsetBawahKamera, -JarakBawa);
            Rotation = Vector3.Zero;
        }
        _aktif = this;
    }

    public override void _Process(double delta)
    {
        if (_pembawa == null)
            return;

        if (_baruDiambil)
        {
            _baruDiambil = false;
        }
        else if (Input.IsActionJustPressed("interact"))
        {
            Taruh();
            return;
        }

        // Jaga agar dingklik tidak menembus tembok di depan saat dibawa
        if (_kamera != null)
        {
            Vector3 asal = _kamera.GlobalPosition;
            Vector3 arah = -_kamera.GlobalTransform.Basis.Z;
            var kueri = PhysicsRayQueryParameters3D.Create(asal, asal + arah * (JarakBawa + MarginTepi), 1);
            kueri.Exclude = new Godot.Collections.Array<Rid> { GetRid(), _pembawa.GetRid() };
            var kena = GetWorld3D().DirectSpaceState.IntersectRay(kueri);

            float jarak = JarakBawa;
            if (kena.Count > 0)
            {
                float d = asal.DistanceTo((Vector3)kena["position"]);
                jarak = Mathf.Clamp(d - MarginTepi, 0.35f, JarakBawa);
            }

            Position = new Vector3(0, OffsetBawahKamera, -jarak);
            // Jaga dingklik tetap datar (tidak ikut miring pitch ke atas/bawah)
            GlobalRotation = new Vector3(0, _pembawa.Rotation.Y, 0);
        }
    }

    private void Taruh()
    {
        Vector3 posDunia = GlobalPosition;
        float rotY = _pembawa.Rotation.Y;

        if (_indukAsli != null)
            Reparent(_indukAsli, true);

        // Pastikan tidak ditaruh masuk ke dalam tembok (cek 4 arah datar)
        var ruang = GetWorld3D().DirectSpaceState;
        var kecualikan = new Godot.Collections.Array<Rid> { GetRid(), _pembawa.GetRid() };
        Vector3 kanan = _pembawa.GlobalTransform.Basis.X;
        kanan.Y = 0;
        kanan = kanan.Normalized();
        Vector3 depan = -_pembawa.GlobalTransform.Basis.Z;
        depan.Y = 0;
        depan = depan.Normalized();

        foreach (Vector3 arah in new[] { depan, -depan, kanan, -kanan })
        {
            Vector3 pusat = posDunia + new Vector3(0, 0.175f, 0);
            var kueri = PhysicsRayQueryParameters3D.Create(pusat, pusat + arah * MarginTepi, 1);
            kueri.Exclude = kecualikan;
            var kena = ruang.IntersectRay(kueri);
            if (kena.Count > 0)
            {
                float d = pusat.DistanceTo((Vector3)kena["position"]);
                posDunia -= arah * (MarginTepi - d);
            }
        }

        // Turunkan lurus ke lantai tepat di bawahnya
        Vector3 mulai = posDunia + new Vector3(0, 0.25f, 0);
        Vector3 bawah = new Vector3(posDunia.X, _pembawa.GlobalPosition.Y - 1.0f, posDunia.Z);
        var kueriLantai = PhysicsRayQueryParameters3D.Create(mulai, bawah, 1);
        kueriLantai.Exclude = kecualikan;
        var kenaLantai = ruang.IntersectRay(kueriLantai);
        float yLantai = kenaLantai.Count > 0 ? ((Vector3)kenaLantai["position"]).Y : _pembawa.GlobalPosition.Y;

        GlobalPosition = new Vector3(posDunia.X, yLantai, posDunia.Z);
        GlobalRotation = new Vector3(0, rotY, 0);

        _tabrak.Disabled = false;
        _pembawa = null;
        _kamera = null;
        _indukAsli = null;
        _aktif = null;
    }
}
