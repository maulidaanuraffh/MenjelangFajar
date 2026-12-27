using Godot;

namespace MenjelangFajar;

/// <summary>
/// Tumpukan kacang di depan panel lemari arsip (level 3). Aturan GDD: jika terinjak, gerak
/// dan E terhenti 4 detik sementara waktu level tetap berjalan, dan pandangan Ucil terkunci ke
/// kacang. Hitungan berulang jika Ucil masuk lagi
/// atau tidak segera pergi. Panel hanya terjangkau dari atas kacang. Jika Ucil membawa sapu, E menyapu kacang ke tepi.
/// </summary>
public partial class TumpukanKacang : Area3D, IBisaInteraksi
{
    [Signal] public delegate void MulaiMenghitungEventHandler();
    [Signal] public delegate void SelesaiMenghitungEventHandler();
    [Signal] public delegate void DisapuEventHandler();

    [Export] public float LamaMenghitung = 4.0f;
    [Export] public float LamaMenyapu = 0.8f;

    /// <summary>Kesempatan pergi dari kacang (detik) sebelum Ucil menghitung lagi.</summary>
    [Export] public float JedaUlang = 1.2f;

    /// <summary>Lama kamera menunduk ke kacang, dan lama kembali ke arah pandang semula.</summary>
    [Export] public float LamaMenoleh = 0.35f;

    // Satu teks per detik. Sementara tampil di sini, nanti pindah ke sistem dialog.
    private static readonly string[] Hitungan =
    {
        "Satu…", "Satu… dua…", "Satu… dua… tiga…", "Pocong: “Cil! Itu nggak usah dihitung!”",
    };

    private Label _teks;
    private MultiMesh _butir;
    private Transform3D[] _awal;
    private Transform3D[] _tepi;

    private CharacterBody3D _pemain; // terisi selama Ucil berada di atas tumpukan
    private bool _sudahDihitung;
    private float _jeda;
    private float _sisa;
    private Tween _tatapan;
    private float _hadapAwal;
    private float _tundukAwal;

    private bool AdaSapu => GetTree().GetFirstNodeInGroup("pemain") is Node3D p && SapuLidi.YangDigenggam(p) != null;
    public string Petunjuk => AdaSapu ? "Sapu kacang" : "";

    public override void _Ready()
    {
        _teks = GetNode<Label>("Lapisan/Teks");
        SiapkanButir(GetNode<MultiMeshInstance3D>("Butir"));

        BodyEntered += SaatMasuk;
        BodyExited += SaatKeluar;
    }

    public override void _PhysicsProcess(double delta)
    {
        if (_sisa > 0)
        {
            _sisa -= (float)delta;
            if (_sisa <= 0)
                Selesai();
            else
                PerbaruiTeks();
        }
        else if (_pemain != null && !_sudahDihitung && _pemain.IsOnFloor())
        {
            Mulai(); // menunggu Ucil mendarat supaya tidak berhenti di udara
        }
        else if (_pemain != null && _sudahDihitung)
        {
            _jeda -= (float)delta;
            if (_jeda <= 0)
                _sudahDihitung = false; // belum pergi juga, jadi menghitung lagi
        }
    }

    /// <summary>Dipanggil PlayerController saat E ditekan ke arah tumpukan.</summary>
    public void Interaksi(Node3D pemain)
    {
        SapuLidi sapu = SapuLidi.YangDigenggam(pemain);
        if (sapu == null)
            return;
        sapu.Ayunkan(LamaMenyapu);
        Sapu();
    }

    private void Sapu()
    {
        CollisionLayer = 0;
        SetDeferred(PropertyName.Monitoring, false);
        _pemain = null;

        Tween gerak = CreateTween();
        gerak.TweenMethod(Callable.From<float>(GeserButir), 0.0f, 1.0f, LamaMenyapu)
            .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.Out);
        EmitSignal(SignalName.Disapu);
    }

    private void SaatMasuk(Node3D badan)
    {
        if (badan is not CharacterBody3D pemain || !badan.IsInGroup("pemain"))
            return;
        _pemain = pemain;
        _sudahDihitung = false;
    }

    private void SaatKeluar(Node3D badan)
    {
        if (badan == _pemain && _sisa <= 0)
            _pemain = null;
    }

    private void Mulai()
    {
        _sudahDihitung = true;
        _sisa = LamaMenghitung;
        _pemain.Velocity = Vector3.Zero;
        _pemain.SetPhysicsProcess(false); // gerak dan E berhenti
        TatapKacang();
        PerbaruiTeks();
        _teks.Visible = true;
        EmitSignal(SignalName.MulaiMenghitung);
    }

    private void Selesai()
    {
        _sisa = 0;
        _jeda = JedaUlang;
        _teks.Visible = false;
        LepasTatapan();
        _pemain.SetPhysicsProcess(true);
        EmitSignal(SignalName.SelesaiMenghitung);
    }

    /// <summary>Mouse diabaikan, kamera menunduk ke tengah tumpukan, lalu kembali menjelang hitungan selesai.</summary>
    private void TatapKacang()
    {
        var kepala = _pemain.GetNode<Node3D>("Kepala");
        _hadapAwal = _pemain.Rotation.Y;
        _tundukAwal = kepala.Rotation.X;
        _pemain.SetProcessUnhandledInput(false);

        Vector3 arah = GlobalPosition - kepala.GlobalPosition;
        float datar = new Vector2(arah.X, arah.Z).Length();
        // Jika Ucil berdiri tepat di tengah tumpukan, arah hadapnya dipertahankan.
        float hadap = datar < 0.1f ? _hadapAwal : _hadapAwal + Mathf.AngleDifference(_hadapAwal, Mathf.Atan2(-arah.X, -arah.Z));
        float tunduk = Mathf.Atan2(arah.Y, Mathf.Max(datar, 0.2f));

        _tatapan = CreateTween().SetTrans(Tween.TransitionType.Sine);
        _tatapan.TweenProperty(_pemain, "rotation:y", hadap, LamaMenoleh);
        _tatapan.Parallel().TweenProperty(kepala, "rotation:x", tunduk, LamaMenoleh);
        _tatapan.TweenInterval(LamaMenghitung - 2 * LamaMenoleh);
        _tatapan.TweenProperty(_pemain, "rotation:y", _hadapAwal, LamaMenoleh);
        _tatapan.Parallel().TweenProperty(kepala, "rotation:x", _tundukAwal, LamaMenoleh);
    }

    /// <summary>Arah pandang harus persis seperti semula, karena PlayerController mengingatnya sendiri.</summary>
    private void LepasTatapan()
    {
        _tatapan.Kill();
        _pemain.Rotation = new Vector3(0, _hadapAwal, 0);
        _pemain.GetNode<Node3D>("Kepala").Rotation = new Vector3(_tundukAwal, 0, 0);
        _pemain.SetProcessUnhandledInput(true);
    }

    private void PerbaruiTeks()
    {
        float bagian = 1.0f - _sisa / LamaMenghitung;
        _teks.Text = Hitungan[Mathf.Clamp((int)(bagian * Hitungan.Length), 0, Hitungan.Length - 1)];
    }

    private void SiapkanButir(MultiMeshInstance3D wadah)
    {
        // Disalin supaya hasil sapuan tidak terbawa saat level diulang.
        _butir = (MultiMesh)wadah.Multimesh.Duplicate();
        wadah.Multimesh = _butir;

        float tepi = ((BoxShape3D)GetNode<CollisionShape3D>("Jangkauan").Shape).Size.X / 2;
        int jumlah = _butir.InstanceCount;
        _awal = new Transform3D[jumlah];
        _tepi = new Transform3D[jumlah];
        var acak = new RandomNumberGenerator { Seed = 7 };
        for (int i = 0; i < jumlah; i++)
        {
            _awal[i] = _butir.GetInstanceTransform(i);
            float sisi = _awal[i].Origin.X < 0 ? -1.0f : 1.0f;
            var tujuan = new Vector3(sisi * (tepi + acak.RandfRange(0.05f, 0.3f)), 0.008f, _awal[i].Origin.Z * 1.1f);
            _tepi[i] = new Transform3D(_awal[i].Basis, tujuan);
        }
    }

    private void GeserButir(float bagian)
    {
        for (int i = 0; i < _awal.Length; i++)
        {
            Transform3D t = _awal[i];
            t.Origin = t.Origin.Lerp(_tepi[i].Origin, bagian);
            _butir.SetInstanceTransform(i, t);
        }
    }
}
