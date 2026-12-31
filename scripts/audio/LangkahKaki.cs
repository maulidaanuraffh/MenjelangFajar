using Godot;

namespace MenjelangFajar;

/// <summary>
/// Membunyikan langkah setiap induknya menempuh jarak satu langkah. Permukaan dikenali dari nama
/// lantai di bawah kaki, lalu diputar lewat simpul anak bernama Rumput, Batu, atau Kayu. Permukaan
/// yang simpulnya belum ada tidak berbunyi.
/// </summary>
public partial class LangkahKaki : Node3D
{
    private const uint LapisanDunia = 1;

    [Export] public float JarakLangkah = 0.55f;
    [Export] public float JarakLangkahLari = 0.85f;
    [Export] public float BedaVolumeMerunduk = -12.0f;
    [Export] public float BedaVolumeLari = 6.0f;

    /// <summary>Penjaga dibuat lebih keras supaya kedatangannya terdengar dari jauh.</summary>
    [Export] public float VolumeTambahan;

    /// <summary>Di atas laju ini dianggap berlari. Ucil berjalan 1,85 m/s dan berlari 3,15 m/s.</summary>
    [Export] public float LajuLari = 2.3f;

    private CollisionObject3D _induk;
    private PlayerController _ucil;
    private Vector3 _terakhir;
    private float _jarak;

    public override void _Ready()
    {
        _induk = GetParent<CollisionObject3D>();
        _ucil = _induk as PlayerController;
        _terakhir = _induk.GlobalPosition;
    }

    public override void _PhysicsProcess(double delta)
    {
        Vector3 geser = _induk.GlobalPosition - _terakhir;
        _terakhir = _induk.GlobalPosition;
        geser.Y = 0;
        float laju = geser.Length() / (float)delta;

        if (laju < 0.2f || laju > 8.0f) // diam, atau baru dipindahkan oleh adegan
        {
            _jarak = JarakLangkah * 0.6f; // langkah pertama cepat terdengar
            return;
        }

        bool lari = laju > LajuLari;
        _jarak += geser.Length();
        if (_jarak < (lari ? JarakLangkahLari : JarakLangkah))
            return;
        _jarak = 0;

        if (Permukaan() is not string nama || GetNodeOrNull<AudioStreamPlayer3D>(nama) is not AudioStreamPlayer3D pemutar)
            return;
        if (!pemutar.HasMeta("volume"))
            pemutar.SetMeta("volume", pemutar.VolumeDb); // volume dari Inspector menjadi patokan
        float beda = _ucil is { SedangMerunduk: true } ? BedaVolumeMerunduk : lari ? BedaVolumeLari : 0;
        pemutar.VolumeDb = pemutar.GetMeta("volume").AsSingle() + VolumeTambahan + beda;
        pemutar.Play();
    }

    /// <summary>Kosong saat melompat atau saat permukaannya tidak dikenal.</summary>
    private string Permukaan()
    {
        Vector3 kaki = _induk.GlobalPosition;
        var sinar = PhysicsRayQueryParameters3D.Create(kaki + Vector3.Up * 0.2f, kaki + Vector3.Down * 0.15f, LapisanDunia);
        sinar.Exclude = new Godot.Collections.Array<Rid> { _induk.GetRid() };
        Godot.Collections.Dictionary kena = GetWorld3D().DirectSpaceState.IntersectRay(sinar);
        if (kena.Count == 0 || kena["collider"].AsGodotObject() is not CollisionObject3D lantai)
            return null;

        uint pemilik = lantai.ShapeFindOwner(kena["shape"].AsInt32());
        string nama = (lantai.ShapeOwnerGetOwner(pemilik) as Node)?.Name.ToString() ?? "";
        if (nama.Contains("Tanah"))
            return "Rumput";
        if (nama.Contains("Kamar") || nama.Contains("RuangTengah") || nama.Contains("RuangKerja"))
            return "Kayu";
        return nama.Contains("Jalan") || nama.Contains("Lantai") ? "Batu" : null;
    }
}
