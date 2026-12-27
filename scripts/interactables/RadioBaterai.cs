using Godot;

namespace MenjelangFajar;

/// <summary>
/// Radio baterai di bangku sisi timur gudang (B-03).
/// Sesuai GDD hal. 9–10:
/// - Tekan E saat radio mati -> lampu berkedip, jeda 3 detik -> musik mulai.
/// - Memanggil penjaga yang PekaRadio = true (hanya Mang Dirman, Bagas mengabaikan).
/// - Mang Dirman berdiri 8 detik menghadap radio lalu mematikannya dan kembali patroli.
/// - Radio bisa dipakai lagi setelah dimatikan.
/// </summary>
public partial class RadioBaterai : StaticBody3D, IBisaInteraksi
{
    [Export] public float JedaMulaiDetik = 3.0f;
    [Export] public float LamaPeriksaDetik = 8.0f;
    [Export] public Vector3 OffsetTitikBerdiri = new(0.5f, 0.0f, 1.0f);

    private enum StatusRadio
    {
        Mati,
        MenungguJeda,
        Menyala
    }

    private StatusRadio _status = StatusRadio.Mati;
    private float _sisaJeda;
    private float _waktuKedip;
    private OmniLight3D _lampuIndikator;

    public bool Siap => _status == StatusRadio.Mati;

    public string Petunjuk => _status switch
    {
        StatusRadio.Mati => "Nyalakan radio",
        StatusRadio.MenungguJeda => "Radio mulai berbunyi...",
        _ => "Radio sedang menyala"
    };

    public override void _Ready()
    {
        // Lampu indikator kecil di radio yang berkedip saat aktif
        _lampuIndikator = new OmniLight3D
        {
            Position = new Vector3(0, 0.16f, 0.12f),
            LightColor = new Color(1.0f, 0.72f, 0.20f),
            LightEnergy = 1.6f,
            OmniRange = 2.2f,
            Visible = false,
        };
        AddChild(_lampuIndikator);
    }

    public void Interaksi(Node3D pemain)
    {
        if (_status != StatusRadio.Mati)
            return;

        _status = StatusRadio.MenungguJeda;
        _sisaJeda = JedaMulaiDetik;
        _waktuKedip = 0.0f;
        _lampuIndikator.Visible = true;

        if (GetTree().CurrentScene?.GetNodeOrNull<Hud>("Hud") is Hud hud)
            hud.Pesan("Lampu radio berkedip... musik mulai dalam 3 detik.", 3.0);
    }

    public override void _Process(double delta)
    {
        if (_status == StatusRadio.Mati)
            return;

        float dt = (float)delta;
        _waktuKedip += dt;

        // Kedip cepat saat jeda 3 detik, kedip lembut saat musik menyala
        float lajuKedip = _status == StatusRadio.MenungguJeda ? 12.0f : 5.0f;
        _lampuIndikator.LightEnergy = 0.6f + 1.2f * (0.5f + 0.5f * Mathf.Sin(_waktuKedip * lajuKedip));

        if (_status == StatusRadio.MenungguJeda)
        {
            _sisaJeda -= dt;
            if (_sisaJeda <= 0.0f)
                MulaiBunyi();
        }
    }

    private void MulaiBunyi()
    {
        _status = StatusRadio.Menyala;
        _lampuIndikator.LightColor = new Color(0.35f, 1.0f, 0.45f);

        if (GetTree().CurrentScene?.GetNodeOrNull<Hud>("Hud") is Hud hud)
            hud.Pesan("♪ Musik radio berbunyi! Mang Dirman menuju bangku.", 4.0);

        Vector3 titikBerdiri = GlobalPosition + OffsetTitikBerdiri;
        titikBerdiri.Y = 0.05f;

        bool adaYangMerespons = false;
        foreach (Node node in GetTree().GetNodesInGroup(PatrolAI.Grup))
        {
            if (node is PatrolAI penjaga && penjaga.PekaRadio)
            {
                penjaga.PanggilKeRadio(titikBerdiri, LamaPeriksaDetik, Matikan);
                adaYangMerespons = true;
            }
        }

        // Jika dites tanpa Mang Dirman aktif (misal di Level 1), matikan otomatis setelah durasi cek
        if (!adaYangMerespons)
        {
            GetTree().CreateTimer(LamaPeriksaDetik).Timeout += Matikan;
        }
    }

    public void Matikan()
    {
        if (!IsInstanceValid(this))
            return;
        _status = StatusRadio.Mati;
        _lampuIndikator.Visible = false;
        _lampuIndikator.LightColor = new Color(1.0f, 0.72f, 0.20f);
    }
}
