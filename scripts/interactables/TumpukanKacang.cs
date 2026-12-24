using Godot;

namespace MenjelangFajar;

/// <summary>
/// Tumpukan kacang di depan panel lemari arsip (level 3). Aturan GDD: jika terinjak, gerak
/// dan E terhenti 4 detik sementara waktu level tetap berjalan, dan efeknya hanya berulang
/// saat Ucil masuk lagi. Jika Ucil membawa sapu, E menyapu kacang ke tepi.
/// </summary>
public partial class TumpukanKacang : Area3D, IBisaInteraksi
{
    [Signal] public delegate void MulaiMenghitungEventHandler();
    [Signal] public delegate void SelesaiMenghitungEventHandler();
    [Signal] public delegate void DisapuEventHandler();

    [Export] public float LamaMenghitung = 4.0f;
    [Export] public float LamaMenyapu = 0.8f;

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
    private float _sisa;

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
        _pemain.SetPhysicsProcess(false); // gerak dan E berhenti, kamera masih bisa menoleh
        PerbaruiTeks();
        _teks.Visible = true;
        EmitSignal(SignalName.MulaiMenghitung);
    }

    private void Selesai()
    {
        _sisa = 0;
        _teks.Visible = false;
        _pemain?.SetPhysicsProcess(true);
        EmitSignal(SignalName.SelesaiMenghitung);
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

        int jumlah = _butir.InstanceCount;
        _awal = new Transform3D[jumlah];
        _tepi = new Transform3D[jumlah];
        var acak = new RandomNumberGenerator { Seed = 7 };
        for (int i = 0; i < jumlah; i++)
        {
            _awal[i] = _butir.GetInstanceTransform(i);
            float sisi = _awal[i].Origin.X < 0 ? -1.0f : 1.0f;
            var tujuan = new Vector3(sisi * acak.RandfRange(0.62f, 0.85f), 0.008f, _awal[i].Origin.Z * 1.2f);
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
