using Godot;

namespace MenjelangFajar;

/// <summary>
/// Daun jendela timur, meneruskan semuanya ke kait. Dari lantai pemain hanya mendapat pengamatan
/// singkat, karena jalan kabur lewat dingklik sengaja tidak disebut. Jika yang dibidik adalah
/// Pocong di balik kacanya, E diteruskan ke Pocong.
/// </summary>
public partial class DaunJendela : Area3D, IBisaInteraksi
{
    private const uint LapisanInteraksi = 8;

    private KaitJendela _kait;
    private RayCast3D _sinar;
    private float _jangkauanBiasa;

    /// <summary>Diisi oleh level selama Pocong di luar jendela boleh diajak bicara.</summary>
    public PocongPemandu Pocong { get; set; }

    public bool Siap => PocongDibidik() || _kait.Siap;
    public string Petunjuk => PocongDibidik() ? Pocong.Petunjuk : _kait.Petunjuk;
    public float Jangkauan => PocongDibidik() ? float.MaxValue : _jangkauanBiasa;

    public override void _Ready()
    {
        _kait = GetNode<KaitJendela>("../Kait");
        AddToGroup("pocong"); // supaya jangkauannya bisa sampai 3 m saat Pocong dibidik
    }

    public void Interaksi(Node3D pemain)
    {
        if (PocongDibidik())
            Pocong.Interaksi(pemain);
        else
            _kait.Interaksi(pemain);
    }

    /// <summary>Sinar interaksi Ucil diteruskan melewati kaca.</summary>
    private bool PocongDibidik()
    {
        if (_sinar == null)
        {
            if (GetTree().GetFirstNodeInGroup("pemain") is not PlayerController pemain)
                return false;
            _sinar = pemain.GetNode<RayCast3D>("Kepala/Kamera/RayInteraksi");
            _jangkauanBiasa = pemain.JarakInteraksi;
        }
        if (Pocong == null)
            return false;

        var cari = PhysicsRayQueryParameters3D.Create(_sinar.GlobalPosition, _sinar.ToGlobal(_sinar.TargetPosition), LapisanInteraksi);
        cari.CollideWithAreas = true;
        cari.Exclude = new Godot.Collections.Array<Rid> { GetRid(), _kait.GetRid() };
        Godot.Collections.Dictionary kena = GetWorld3D().DirectSpaceState.IntersectRay(cari);
        return kena.Count > 0 && kena["collider"].AsGodotObject() == Pocong;
    }
}
