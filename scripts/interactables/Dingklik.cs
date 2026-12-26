using Godot;

namespace MenjelangFajar;

/// <summary>
/// Dingklik (A-01): tekan E sekali untuk mengambil/membawa, lalu tekan E lagi untuk menaruh.
/// Mengikuti arah pandang Ucil dengan mulus di _Process (tanpa jitter) dan tertahan dinding.
/// </summary>
public partial class Dingklik : CharacterBody3D, IBisaInteraksi
{
    public static bool SedangDibawa => _aktif != null;
    private static Dingklik _aktif;

    [Export] public float JarakBawa = 0.85f;
    [Export] public float OffsetBawahKamera = -0.18f;

    private CharacterBody3D _pembawa;
    private Camera3D _kamera;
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
        _aktif = this;
        _baruDiambil = true;
        _tabrak.Disabled = true;
    }

    public override void _Process(double delta)
    {
        if (_pembawa == null)
            return;

        // Tunggu 1 frame agar tombol E saat mengambil tidak langsung menaruh kembali.
        if (_baruDiambil)
        {
            _baruDiambil = false;
        }
        else if (Input.IsActionJustPressed("interact"))
        {
            Taruh();
            return;
        }

        PerbaruiPosisiBawa();
    }

    private void PerbaruiPosisiBawa()
    {
        Vector3 asal = _kamera != null
            ? _kamera.GlobalPosition
            : _pembawa.GlobalPosition + new Vector3(0, 0.8f, 0);
        Vector3 arahBidik = _kamera != null
            ? -_kamera.GlobalTransform.Basis.Z
            : -_pembawa.GlobalTransform.Basis.Z;

        Vector3 tujuan = asal + arahBidik * JarakBawa + new Vector3(0, OffsetBawahKamera, 0);

        // Cek tembok/perabot/lantai di arah bidik agar dingklik tidak menembus objek saat dibawa.
        var ruang = GetWorld3D().DirectSpaceState;
        var kueri = PhysicsRayQueryParameters3D.Create(asal, tujuan, 1);
        kueri.Exclude = new Godot.Collections.Array<Rid> { GetRid(), _pembawa.GetRid() };
        var kena = ruang.IntersectRay(kueri);

        Vector3 posAkhir = tujuan;
        if (kena.Count > 0)
        {
            Vector3 titik = (Vector3)kena["position"];
            posAkhir = titik - arahBidik * 0.25f;
        }

        // Jangan sampai tenggelam menembus lantai saat pemain menunduk.
        posAkhir.Y = Mathf.Max(posAkhir.Y, _pembawa.GlobalPosition.Y + 0.04f);

        GlobalPosition = posAkhir;
        Rotation = new Vector3(0, _pembawa.Rotation.Y, 0);
    }

    private void Taruh()
    {
        PerbaruiPosisiBawa();
        // Turunkan rata ke lantai tepat di bawah posisi bawa.
        GlobalPosition = new Vector3(GlobalPosition.X, _pembawa.GlobalPosition.Y, GlobalPosition.Z);
        _tabrak.Disabled = false;
        _pembawa = null;
        _kamera = null;
        _aktif = null;
    }
}
