using Godot;

namespace MenjelangFajar;

/// <summary>
/// HUD selama bermain: waktu, tujuan, petunjuk interaksi, titik bidik, dan pesan Pocong.
/// Skrip ini hanya mengisi teks. Letak diatur di Hud.tscn, sedangkan warna, font, dan kotak
/// diatur di surat_utang.tres. Uang, akta, serta ikon kecurigaan menyusul bersama level 1 dan 2.
/// </summary>
public partial class Hud : CanvasLayer
{
    /// <summary>Mulai sisa detik ini, waktu memakai gaya kritis.</summary>
    [Export] public float BatasKritis = 30.0f;
    [Export] public float LebarPesanMaksimum = 860.0f;

    [ExportGroup("Gaya di tema")]
    [Export] public StringName GayaWaktu = "HudWaktu";
    [Export] public StringName GayaWaktuKritis = "HudWaktuKritis";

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

        // Teks di Hud.tscn hanya contoh untuk memudahkan penataan di editor.
        Isi(_tujuan, "");
        Isi(_interaksi, "");
        Isi(_pesan, "");
    }

    public void AturTujuan(string teks) => Isi(_tujuan, teks);

    public void Pesan(string teks, double detik)
    {
        // Kertasnya selebar teks. Teks yang terlalu panjang dilipat ke baris berikutnya.
        float lebar = _pesan.GetThemeFont("font").GetStringSize(teks, fontSize: _pesan.GetThemeFontSize("font_size")).X;
        float tepi = _pesan.GetThemeStylebox("normal").GetMinimumSize().X;
        _pesan.CustomMinimumSize = new Vector2(Mathf.Min(Mathf.Ceil(lebar) + 2, LebarPesanMaksimum) + tepi, 0);
        Isi(_pesan, teks);
        _sisaPesan = detik;
    }

    public override void _Process(double delta)
    {
        if (_sisaPesan > 0 && (_sisaPesan -= delta) <= 0)
            Isi(_pesan, "");

        if (GetTree().GetFirstNodeInGroup(WaktuLevel.Grup) is WaktuLevel waktu)
        {
            _waktu.Text = WaktuLevel.Tulis(waktu.Sisa);
            _waktu.ThemeTypeVariation = waktu.Sisa <= BatasKritis ? GayaWaktuKritis : GayaWaktu;
        }

        var pemain = GetTree().GetFirstNodeInGroup("pemain") as PlayerController;
        Isi(_interaksi, pemain == null ? "" : TeksInteraksi(pemain));
    }

    /// <summary>Label kosong disembunyikan supaya kotak dari tema tidak ikut tampil.</summary>
    private static void Isi(Label label, string teks)
    {
        label.Text = teks;
        label.Visible = teks != "";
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
