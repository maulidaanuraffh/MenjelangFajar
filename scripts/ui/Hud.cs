using Godot;

namespace MenjelangFajar;

/// <summary>
/// HUD selama bermain: waktu, tujuan, petunjuk interaksi, titik bidik, dan pesan Pocong.
/// Uang, akta, serta ikon kecurigaan ditambahkan bersama level 1 dan 2.
/// </summary>
public partial class Hud : CanvasLayer
{
    private Label _waktu;
    private Label _tujuan;
    private Label _interaksi;
    private Label _pesan;
    private double _sisaPesan;

    public override void _Ready()
    {
        _waktu = GetNode<Label>("%Waktu");
        _tujuan = GetNode<Label>("%Tujuan");
        _interaksi = GetNode<Label>("%Interaksi");
        _pesan = GetNode<Label>("%Pesan");
    }

    public void AturTujuan(string teks) => _tujuan.Text = teks;

    public void Pesan(string teks, double detik)
    {
        _pesan.Text = teks;
        _sisaPesan = detik;
    }

    public override void _Process(double delta)
    {
        if (_sisaPesan > 0 && (_sisaPesan -= delta) <= 0)
            _pesan.Text = "";

        if (GetTree().GetFirstNodeInGroup(WaktuLevel.Grup) is WaktuLevel waktu)
        {
            _waktu.Text = WaktuLevel.Tulis(waktu.Sisa);
            _waktu.Modulate = waktu.Sisa <= 30 ? new Color(1, 0.45f, 0.35f) : Colors.White;
        }

        var pemain = GetTree().GetFirstNodeInGroup("pemain") as PlayerController;
        _interaksi.Text = pemain == null ? "" : TeksInteraksi(pemain);
    }

    private static string TeksInteraksi(PlayerController pemain)
    {
        Node3D target = pemain.TargetInteraksi;
        if (!IsInstanceValid(target) || target is not IBisaInteraksi benda || benda.Petunjuk == "")
            return "";
        if (!benda.Siap)
            return benda.Petunjuk;
        string tombol = benda.PerluMerunduk && !pemain.SedangMerunduk ? "Ctrl + E" : "E";
        return $"[{tombol}] {benda.Petunjuk}";
    }
}
