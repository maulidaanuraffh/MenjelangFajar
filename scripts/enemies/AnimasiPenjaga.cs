using Godot;

namespace MenjelangFajar;

/// <summary>
/// Memilih animasi model penjaga (E-02) dari status PatrolAI dan gerak sebenarnya.
/// Dipasang di node Model, anak langsung dari penjaga. Tidak mengubah perilaku penjaga.
/// </summary>
public partial class AnimasiPenjaga : Node3D
{
    private const string Awalan = "HumanArmature|Man_";
    private const string Diam = Awalan + "Idle";
    private const string Jalan = Awalan + "Walk";
    private const string Lari = Awalan + "Run";
    private const string Duduk = Awalan + "Sitting";

    /// <summary>Laju (m/dtk) saat langkah animasi pas dengan lantai pada kecepatan putar 1.</summary>
    [Export] public float LajuJalan = 1.4f;
    [Export] public float LajuLari = 2.2f;

    [ExportGroup("Tidur di kursi")]
    /// <summary>Geseran model dari titik penjaga saat tidur. -Z berarti ke depan.</summary>
    [Export] public Vector3 GeserTidur = new(0, -0.19f, -0.27f);
    [Export] public float RebahDerajat = 20.0f;
    [Export] public float AngkatKakiDerajat = 32.0f;
    [Export] public float TundukDerajat = 42.0f;
    [Export] public float TelengDerajat = 14.0f;
    /// <summary>Nomor permukaan mata dan kulit di BaseHuman, untuk memejamkan mata. -1 berarti tidak dipakai.</summary>
    [Export] public int PermukaanMata = -1;
    [Export] public int PermukaanKulit = 2;

    private PatrolAI _penjaga;
    private AnimationPlayer _animasi;
    private Skeleton3D _rangka;
    private MeshInstance3D _badan;
    private Material _bahanMata;
    private Transform3D _posisiBiasa;
    private Vector3 _posisiLalu;
    private float _laju;
    private float _waktu;
    private int _leher;
    private bool _tidur;

    public override void _Ready()
    {
        _penjaga = GetParent<PatrolAI>();
        _animasi = GetNode<AnimationPlayer>("AnimationPlayer");
        _rangka = GetNode<Skeleton3D>("RootNode/HumanArmature/Skeleton3D");
        _leher = _rangka.FindBone("Neck");
        _badan = _rangka.GetNode<MeshInstance3D>("BaseHuman");
        if (PermukaanMata >= 0)
            _bahanMata = _badan.GetSurfaceOverrideMaterial(PermukaanMata);
        _posisiBiasa = Transform;
        _posisiLalu = _penjaga.GlobalPosition;
        _animasi.PlaybackDefaultBlendTime = 0.2;
        _animasi.Deterministic = true; // tulang yang tidak digerakkan sebuah animasi kembali ke pose asal
        foreach (string nama in new[] { Diam, Jalan, Lari })
            _animasi.GetAnimation(nama).LoopMode = Animation.LoopModeEnum.Linear;
        _animasi.Play(Diam);
    }

    /// <summary>Duduk diam di bangku dengan mata terbuka, untuk Mang Dirman di pembuka.</summary>
    public void DudukTerjaga()
    {
        _animasi.Play(Duduk, 0);
        _animasi.Seek(4.0, true);
        _animasi.Pause();
        SetProcess(false);
        SetPhysicsProcess(false);
    }

    public override void _PhysicsProcess(double delta)
    {
        Vector3 geser = _penjaga.GlobalPosition - _posisiLalu;
        geser.Y = 0;
        _posisiLalu = _penjaga.GlobalPosition;
        _laju = Mathf.Lerp(_laju, geser.Length() / (float)delta, 0.25f);
    }

    public override void _Process(double delta)
    {
        bool tidur = _penjaga.Status == PatrolAI.StatusAI.Sleeping;
        if (tidur != _tidur)
        {
            _tidur = tidur;
            if (tidur)
                MulaiTidur();
            else
                Transform = _posisiBiasa;
            if (PermukaanMata >= 0)
                _badan.SetSurfaceOverrideMaterial(PermukaanMata,
                    tidur ? _badan.GetActiveMaterial(PermukaanKulit) : _bahanMata);
        }

        if (tidur)
            Bernapas((float)delta);
        else if (_laju < 0.15f)
            Mainkan(Diam, 1.0f);
        else if (_penjaga.Status == PatrolAI.StatusAI.Chase)
            Mainkan(Lari, _laju / LajuLari);
        else
            Mainkan(Jalan, _laju / LajuJalan);
    }

    private void Mainkan(string nama, float kecepatan)
    {
        if (_animasi.CurrentAnimation != nama)
            _animasi.Play(nama);
        _animasi.SpeedScale = Mathf.Clamp(kecepatan, 0.4f, 2.0f);
    }

    /// <summary>Penjaga dimiringkan di kursi oleh level, sedangkan model duduk bersandar di atas dudukan.</summary>
    private void MulaiTidur()
    {
        _animasi.Play(Duduk, 0);
        _animasi.Seek(4.0, true);
        _animasi.Pause();
        AngkatKaki("L");
        AngkatKaki("R");

        Vector3 depan = -_penjaga.GlobalBasis.Z;
        var hadap = new Basis(Vector3.Up, Mathf.Atan2(-depan.X, -depan.Z));
        Basis rebah = hadap * new Basis(Vector3.Right, Mathf.DegToRad(RebahDerajat));
        GlobalTransform = new Transform3D(rebah * _posisiBiasa.Basis, _penjaga.GlobalPosition + hadap * GeserTidur);
        _waktu = 0;
    }

    /// <summary>Meluruskan lutut ke sandaran kaki. Telapak punya tulang sendiri, jadi ikut diputar.</summary>
    private void AngkatKaki(string sisi)
    {
        int betis = _rangka.FindBone("LowerLeg." + sisi);
        int telapak = _rangka.FindBone("Foot." + sisi);
        Transform3D poseBetis = _rangka.GetBoneGlobalPose(betis);
        Transform3D poseTelapak = _rangka.GetBoneGlobalPose(telapak);
        Vector3 lutut = poseBetis.Origin;
        var putar = new Transform3D(new Basis(Vector3.Right, Mathf.DegToRad(-AngkatKakiDerajat)), Vector3.Zero);
        putar = putar.Translated(lutut).TranslatedLocal(-lutut);
        _rangka.SetBoneGlobalPose(betis, putar * poseBetis);
        _rangka.SetBoneGlobalPose(telapak, putar * poseTelapak);
    }

    private void Bernapas(float dt)
    {
        _waktu += dt;
        float tunduk = Mathf.DegToRad(TundukDerajat + 3.0f * Mathf.Sin(_waktu * 1.6f));
        _rangka.SetBonePoseRotation(_leher, new Quaternion(Vector3.Back, Mathf.DegToRad(TelengDerajat))
            * new Quaternion(Vector3.Right, tunduk));
    }
}
