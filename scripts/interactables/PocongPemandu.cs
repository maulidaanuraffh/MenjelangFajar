using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace MenjelangFajar;

/// <summary>
/// Pocong yang bisa diajak bicara dengan E dari jarak sampai 3 m. Ia mengambang pelan dan menoleh
/// ke arah Ucil. Di pembuka percakapannya diatur lewat sinyal <see cref="Disapa"/>, sedangkan di
/// level 1 sampai 3 ia membacakan daftar petunjuk dari skrip level (<see cref="BeriPetunjuk"/>).
/// </summary>
public partial class PocongPemandu : Area3D, IBisaInteraksi
{
    [Signal] public delegate void DisapaEventHandler();

    private const uint LapisanDinding = 1;

    [Export] public float TinggiAyun = 0.03f;
    [Export] public float KecepatanToleh = 3.0f;
    [Export] public float LamaPetunjuk = 6.0f;

    private Node3D _model;
    private double _waktu;
    private Hud _hud;
    private Func<IEnumerable<string>> _daftar;
    private string _terakhir;

    public string Petunjuk { get; set; } = "Bicara dengan Pocong";

    /// <summary>Sinar interaksi menembus dinding, jadi Pocong hanya bisa disapa jika memang terlihat.</summary>
    public float Jangkauan => TerhalangDinding() ? 0 : float.MaxValue;

    public override void _Ready() => _model = GetNode<Node3D>("Model");

    public override void _Process(double delta)
    {
        _waktu += delta;
        _model.Position = new Vector3(0, TinggiAyun * (1 + Mathf.Sin((float)_waktu * 1.8f)), 0);

        if (GetTree().GetFirstNodeInGroup("pemain") is not Node3D pemain)
            return;
        Vector3 arah = pemain.GlobalPosition - GlobalPosition;
        float sudut = Mathf.Atan2(-arah.X, -arah.Z); // wajah Pocong menghadap -Z
        float putar = Mathf.LerpAngle(GlobalRotation.Y, sudut, Mathf.Min((float)delta * KecepatanToleh, 1));
        GlobalRotation = new Vector3(0, putar, 0);
    }

    /// <summary>
    /// Dipanggil skrip level. <paramref name="daftar"/> mengembalikan petunjuk untuk tujuan yang
    /// belum selesai, dari yang paling penting. Setiap E menampilkan satu, lalu bergilir.
    /// </summary>
    public void BeriPetunjuk(Hud hud, Func<IEnumerable<string>> daftar)
    {
        _hud = hud;
        _daftar = daftar;
        Petunjuk = "Minta petunjuk";
    }

    /// <summary>Menampilkan ucapan Pocong di HUD.</summary>
    public void Bilang(string teks)
    {
        _terakhir = teks;
        _hud?.Pesan($"Pocong: “{teks}”", LamaPetunjuk);
    }

    public void Interaksi(Node3D pemain)
    {
        EmitSignal(SignalName.Disapa);
        if (_daftar == null)
            return;
        List<string> sisa = _daftar().ToList();
        if (sisa.Count > 0)
            Bilang(sisa[(sisa.IndexOf(_terakhir) + 1) % sisa.Count]);
    }

    private bool TerhalangDinding()
    {
        if (GetViewport().GetCamera3D() is not Camera3D kamera
            || GetTree().GetFirstNodeInGroup("pemain") is not PlayerController pemain)
            return false;
        RayCast3D sinar = pemain.GetNode<RayCast3D>("Kepala/Kamera/RayInteraksi");
        if (!sinar.IsColliding())
            return false;
        var cari = PhysicsRayQueryParameters3D.Create(kamera.GlobalPosition, sinar.GetCollisionPoint(), LapisanDinding);
        cari.Exclude = new Godot.Collections.Array<Rid> { pemain.GetRid() };
        return GetWorld3D().DirectSpaceState.IntersectRay(cari).Count > 0;
    }
}
