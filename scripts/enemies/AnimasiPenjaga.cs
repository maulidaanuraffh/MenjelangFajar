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
    /// <summary>Jika aktif, penjaga tidur baring slonjoran di atas sofa alih-alih duduk.</summary>
    [Export] public bool ModeBaring = false;
    /// <summary>Geseran model saat baring di sofa (X = sepanjang sofa, Y = tinggi, -Z = ke depan).</summary>
    [Export] public Vector3 GeserBaring = new(0.79f, 0.48f, 0.01f);
    [Export] public float MiringKepalaBaringDerajat = 1.0f;
    /// <summary>Geseran model dari titik penjaga saat tidur duduk. -Z berarti ke depan.</summary>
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
    private bool _dalamTransisi;
    private bool _mataMerem;
    private bool _poseTerekam;
    private Vector3[] _posBaring;
    private Quaternion[] _rotBaring;
    private Vector3[] _posDuduk;
    private Quaternion[] _rotDuduk;
    private Vector3[] _posBerdiri;
    private Quaternion[] _rotBerdiri;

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
        PatrolAI.StatusAI st = _penjaga.Status;
        bool tidur = st == PatrolAI.StatusAI.Sleeping;
        bool transisi = st == PatrolAI.StatusAI.WakingUp || st == PatrolAI.StatusAI.GoingToSleep;

        if (transisi)
        {
            _tidur = false;
            _dalamTransisi = true;
            PastikanPoseTerekam();
            float p = Mathf.Clamp(_penjaga.ProgresTransisiTidur, 0.0f, 1.0f);
            AturMataMerem(p < 0.22f);
            TerapkanTransisiTidur(p);
            return;
        }

        if (_dalamTransisi)
        {
            _dalamTransisi = false;
            if (!tidur)
            {
                _rangka.ResetBonePoses();
                Transform = _posisiBiasa;
                AturMataMerem(false);
            }
        }

        if (tidur != _tidur)
        {
            _tidur = tidur;
            if (tidur)
                MulaiTidur();
            else
            {
                _rangka.ResetBonePoses();
                Transform = _posisiBiasa;
            }
            AturMataMerem(tidur);
        }

        if (tidur)
            Bernapas((float)delta);
        else if (_laju < 0.15f)
            Mainkan(Diam, 1.0f);
        else if (st == PatrolAI.StatusAI.Chase)
            Mainkan(Lari, _laju / LajuLari);
        else
            Mainkan(Jalan, _laju / LajuJalan);
    }

    private void AturMataMerem(bool merem)
    {
        if (PermukaanMata < 0 || _mataMerem == merem)
            return;
        _mataMerem = merem;
        _badan.SetSurfaceOverrideMaterial(PermukaanMata,
            merem ? _badan.GetActiveMaterial(PermukaanKulit) : _bahanMata);
    }

    private void Mainkan(string nama, float kecepatan)
    {
        if (_animasi.CurrentAnimation != nama)
            _animasi.Play(nama);
        _animasi.SpeedScale = Mathf.Clamp(kecepatan, 0.4f, 2.0f);
    }

    private Basis HitungBasisHadapTidur()
    {
        Vector3 depan = -Basis.FromEuler(_penjaga.RotasiAcuanTidur).Z;
        return new Basis(Vector3.Up, Mathf.Atan2(-depan.X, -depan.Z));
    }

    private Basis HitungBasisBaringLokal()
    {
        var baring = new Basis(new Vector3(0, 0, 1), new Vector3(-1, 0, 0), new Vector3(0, -1, 0));
        return new Basis(Vector3.Back, Mathf.DegToRad(-MiringKepalaBaringDerajat)) * baring;
    }

    private void PastikanPoseTerekam()
    {
        if (_poseTerekam)
            return;

        // 1. Rekam pose berdiri (Idle)
        _rangka.ResetBonePoses();
        _animasi.Play(Diam, 0);
        _animasi.Seek(0.0, true);
        _animasi.Advance(0);
        _animasi.Pause();
        SimpanPoseRangka(out _posBerdiri, out _rotBerdiri);

        // 2. Rekam pose duduk di tepi sofa (Sitting)
        _rangka.ResetBonePoses();
        _animasi.Play(Duduk, 0);
        _animasi.Seek(4.0, true);
        _animasi.Advance(0);
        _animasi.Pause();
        if (!ModeBaring)
        {
            AngkatKaki("L");
            AngkatKaki("R");
        }
        SimpanPoseRangka(out _posDuduk, out _rotDuduk);

        // 3. Rekam pose baring di sofa
        if (ModeBaring)
        {
            _rangka.ResetBonePoses();
            _animasi.Play(Diam, 0);
            _animasi.Seek(0.0, true);
            _animasi.Advance(0);
            _animasi.Pause();
            AturPoseBaring();
            SimpanPoseRangka(out _posBaring, out _rotBaring);
        }
        else
        {
            _posBaring = _posDuduk;
            _rotBaring = _rotDuduk;
        }

        _poseTerekam = true;
    }

    private void SimpanPoseRangka(out Vector3[] posisi, out Quaternion[] rotasi)
    {
        int n = _rangka.GetBoneCount();
        posisi = new Vector3[n];
        rotasi = new Quaternion[n];
        for (int i = 0; i < n; i++)
        {
            posisi[i] = _rangka.GetBonePosePosition(i);
            rotasi[i] = _rangka.GetBonePoseRotation(i);
        }
    }

    private void InterpolasiRangka(Vector3[] posA, Quaternion[] rotA, Vector3[] posB, Quaternion[] rotB, float u)
    {
        int n = _rangka.GetBoneCount();
        for (int i = 0; i < n; i++)
        {
            _rangka.SetBonePosePosition(i, posA[i].Lerp(posB[i], u));
            _rangka.SetBonePoseRotation(i, rotA[i].Slerp(rotB[i], u));
        }
    }

    /// <summary>Transisi mulus 3 tahap: Baring (0.0) <-> Duduk di tepi sofa (0.5) <-> Berdiri di depan sofa (1.0).</summary>
    private void TerapkanTransisiTidur(float p)
    {
        _animasi.Pause();
        Basis hadap = HitungBasisHadapTidur();
        Vector3 acuan = _penjaga.PosisiAcuanTidur;
        Vector3 posBerdiri = _penjaga.PosisiBerdiriTransisi;
        Quaternion qBerdiri = _penjaga.GlobalBasis.Orthonormalized().GetRotationQuaternion();

        if (!ModeBaring)
        {
            float u = Mathf.SmoothStep(0.0f, 1.0f, p);
            InterpolasiRangka(_posDuduk, _rotDuduk, _posBerdiri, _rotBerdiri, u);
            Quaternion qTidurDuduk = (hadap * new Basis(Vector3.Right, Mathf.DegToRad(RebahDerajat))).GetRotationQuaternion();
            Vector3 posTidurDuduk = acuan + hadap * GeserTidur;
            GlobalTransform = new Transform3D(new Basis(qTidurDuduk.Slerp(qBerdiri, u)) * _posisiBiasa.Basis,
                posTidurDuduk.Lerp(posBerdiri, u));
            return;
        }

        Vector3 posBaring = acuan + hadap * GeserBaring;
        Quaternion qBaring = (hadap * HitungBasisBaringLokal()).GetRotationQuaternion();

        Vector3 posDuduk = acuan + hadap * new Vector3(0.0f, -0.02f, -0.38f);
        Quaternion qDuduk = (hadap * new Basis(Vector3.Right, Mathf.DegToRad(-6.0f))).GetRotationQuaternion();

        if (p <= 0.5f)
        {
            float u = Mathf.SmoothStep(0.0f, 1.0f, p * 2.0f);
            InterpolasiRangka(_posBaring, _rotBaring, _posDuduk, _rotDuduk, u);
            Quaternion q = qBaring.Slerp(qDuduk, u);
            Vector3 pos = posBaring.Lerp(posDuduk, u) + new Vector3(0.0f, 0.09f * Mathf.Sin(u * Mathf.Pi), 0.0f);
            GlobalTransform = new Transform3D(new Basis(q) * _posisiBiasa.Basis, pos);
        }
        else
        {
            float u = Mathf.SmoothStep(0.0f, 1.0f, (p - 0.5f) * 2.0f);
            InterpolasiRangka(_posDuduk, _rotDuduk, _posBerdiri, _rotBerdiri, u);
            Quaternion q = qDuduk.Slerp(qBerdiri, u);
            Vector3 pos = posDuduk.Lerp(posBerdiri, u);
            GlobalTransform = new Transform3D(new Basis(q) * _posisiBiasa.Basis, pos);
        }
    }

    /// <summary>Penjaga tidur di kursi/sofa: baring slonjoran atau duduk bersandar.</summary>
    private void MulaiTidur()
    {
        Basis hadap = HitungBasisHadapTidur();
        Vector3 acuan = _penjaga.PosisiAcuanTidur;

        if (ModeBaring)
        {
            _rangka.ResetBonePoses();
            _animasi.Play(Diam, 0);
            _animasi.Seek(0.0, true);
            _animasi.Advance(0);
            _animasi.Pause();
            AturPoseBaring();

            // Rebahkan tubuh telentang sepanjang sofa: kepala ke -X (utara), wajah menghadap atas (+Y).
            GlobalTransform = new Transform3D(hadap * HitungBasisBaringLokal() * _posisiBiasa.Basis, acuan + hadap * GeserBaring);
            _waktu = 0;
            return;
        }

        _rangka.ResetBonePoses();
        _animasi.Play(Duduk, 0);
        _animasi.Seek(4.0, true);
        _animasi.Advance(0);
        _animasi.Pause();
        AngkatKaki("L");
        AngkatKaki("R");

        Basis rebah = hadap * new Basis(Vector3.Right, Mathf.DegToRad(RebahDerajat));
        GlobalTransform = new Transform3D(rebah * _posisiBiasa.Basis, acuan + hadap * GeserTidur);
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

    /// <summary>Pose baring santai di sofa: punggung nempel bantalan, kepala nekuk di pegangan, kaki naik, tangan kanan nempel dada, kiri menjuntai natural.</summary>
    private void AturPoseBaring()
    {
        // Ruang Skeleton3D (HumanArmature -90° X):
        // +X = kiri Bagas (tepi depan sofa), -X = kanan Bagas (sandaran), -Y = atas (langit), +Y = bawah (lantai), +Z = kepala, -Z = kaki.

        // 1. Punggung bawah tetap rata nempel sofa, dada atas (Torso) & leher (Neck) melengkung naik ke pegangan sofa utara.
        PutarTulang("Torso", Vector3.Right, 16.0f);
        PutarTulang("Neck", Vector3.Right, 26.0f);
        PutarTulang("Neck", Vector3.Up, 12.0f);

        // 2. Kaki kanan lurus numpang di atas pegangan sofa, kaki kiri ditekuk santai dengan telapak menempel rata ke dinding dalam pegangan sofa.
        PutarKaki("L", -28.0f, 3.5f, 36.5f, -8.5f);
        PutarKaki("R", -21.0f, -2.0f, 4.5f, 0.0f);

        // 3. Tangan kanan (.R, sisi sandaran): siku & lengan diangkat sedikit di atas permukaan baju agar tidak tembus, telapak menelungkup di tengah dada/perut.
        ArahkanTulang("UpperArm.R", "LowerArm.R", new Vector3(-0.38f, -0.05f, -0.92f));
        int dada = _rangka.FindBone("Torso");
        int perut = _rangka.FindBone("Abdomen");
        int bahuL = _rangka.FindBone("UpperArm.L");
        int bahuR = _rangka.FindBone("UpperArm.R");
        int sikuR = _rangka.FindBone("LowerArm.R");
        if (dada >= 0 && perut >= 0 && bahuL >= 0 && bahuR >= 0 && sikuR >= 0)
        {
            float lebarBahu = (_rangka.GetBoneGlobalPose(bahuL).Origin - _rangka.GetBoneGlobalPose(bahuR).Origin).Length();
            Vector3 tengahDada = 0.5f * (_rangka.GetBoneGlobalPose(dada).Origin + _rangka.GetBoneGlobalPose(perut).Origin);
            Vector3 titikDada = tengahDada + new Vector3(-lebarBahu * 0.02f, -lebarBahu * 0.36f, lebarBahu * 0.06f);
            Vector3 arahLengan = titikDada - _rangka.GetBoneGlobalPose(sikuR).Origin;
            ArahkanTulang("LowerArm.R", "Palm.R", arahLengan);
            PutarTulang("LowerArm.R", arahLengan, -85.0f);
            PutarTulang("Palm.R", Vector3.Back, 16.0f);
        }

        // 4. Tangan kiri (.L, sisi tepi depan sofa): menjuntai turun melewati bibir sofa dengan tekukan siku anatomis.
        ArahkanTulang("UpperArm.L", "LowerArm.L", new Vector3(0.48f, 0.81f, -0.33f));
        ArahkanTulang("LowerArm.L", "Palm.L", new Vector3(0.16f, 0.82f, -0.55f));
        ArahkanTulang("Palm.L", "MiddleHand.L", new Vector3(0.08f, 0.85f, -0.52f));
    }

    /// <summary>Memutar tulang agar segmen dari tulang ke tulang ujung mengarah persis ke arahTarget (ruang Skeleton3D).</summary>
    private void ArahkanTulang(string namaTulang, string namaUjung, Vector3 arahTarget)
    {
        int tulang = _rangka.FindBone(namaTulang);
        int ujung = _rangka.FindBone(namaUjung);
        if (tulang < 0 || ujung < 0) return;

        Transform3D poseTulang = _rangka.GetBoneGlobalPose(tulang);
        Vector3 arahSekarang = _rangka.GetBoneGlobalPose(ujung).Origin - poseTulang.Origin;
        if (arahSekarang.LengthSquared() < 1e-10f || arahTarget.LengthSquared() < 1e-10f) return;

        var q = new Quaternion(arahSekarang.Normalized(), arahTarget.Normalized());
        var putar = new Transform3D(new Basis(q), Vector3.Zero);
        putar = putar.Translated(poseTulang.Origin).TranslatedLocal(-poseTulang.Origin);
        _rangka.SetBoneGlobalPose(tulang, putar * poseTulang);
    }

    private void PutarKaki(string sisi, float angkatPaha, float bukaPaha, float tekukLutut, float tekukEngkel = 0.0f)
    {
        int paha = _rangka.FindBone("UpperLeg." + sisi);
        int betis = _rangka.FindBone("LowerLeg." + sisi);
        int telapak = _rangka.FindBone("Foot." + sisi);
        if (paha < 0 || betis < 0) return;

        Vector3 pinggul = _rangka.GetBoneGlobalPose(paha).Origin;
        var putarPaha = BuatPutarDiTitik(pinggul, Vector3.Back, bukaPaha)
            * BuatPutarDiTitik(pinggul, Vector3.Right, angkatPaha);
        _rangka.SetBoneGlobalPose(paha, putarPaha * _rangka.GetBoneGlobalPose(paha));
        if (telapak >= 0)
            _rangka.SetBoneGlobalPose(telapak, putarPaha * _rangka.GetBoneGlobalPose(telapak));

        Vector3 lutut = _rangka.GetBoneGlobalPose(betis).Origin;
        var putarLutut = BuatPutarDiTitik(lutut, Vector3.Right, tekukLutut);
        _rangka.SetBoneGlobalPose(betis, putarLutut * _rangka.GetBoneGlobalPose(betis));
        if (telapak >= 0)
        {
            _rangka.SetBoneGlobalPose(telapak, putarLutut * _rangka.GetBoneGlobalPose(telapak));
            if (Mathf.Abs(tekukEngkel) > 0.01f)
            {
                Vector3 engkel = _rangka.GetBoneGlobalPose(telapak).Origin;
                var putarEngkel = BuatPutarDiTitik(engkel, Vector3.Right, tekukEngkel);
                _rangka.SetBoneGlobalPose(telapak, putarEngkel * _rangka.GetBoneGlobalPose(telapak));
            }
        }
    }

    private static Transform3D BuatPutarDiTitik(Vector3 sendi, Vector3 sumbu, float derajat)
    {
        var putar = new Transform3D(new Basis(sumbu.Normalized(), Mathf.DegToRad(derajat)), Vector3.Zero);
        return putar.Translated(sendi).TranslatedLocal(-sendi);
    }

    /// <summary>Memutar satu tulang di ruang rangka; anak-anaknya otomatis ikut tanpa rekursi ganda.</summary>
    private void PutarTulang(string namaTulang, Vector3 sumbu, float derajat)
    {
        int tulang = _rangka.FindBone(namaTulang);
        if (tulang < 0) return;
        Transform3D pose = _rangka.GetBoneGlobalPose(tulang);
        _rangka.SetBoneGlobalPose(tulang, BuatPutarDiTitik(pose.Origin, sumbu, derajat) * pose);
    }

    private void Bernapas(float dt)
    {
        _waktu += dt;
        if (ModeBaring)
        {
            float angguk = Mathf.DegToRad(26.0f + 2.5f * Mathf.Sin(_waktu * 1.4f));
            float tengok = Mathf.DegToRad(14.0f + 2.0f * Mathf.Cos(_waktu * 0.9f));
            _rangka.SetBonePoseRotation(_leher, new Quaternion(Vector3.Up, tengok)
                * new Quaternion(Vector3.Right, angguk));
            return;
        }
        float tunduk = Mathf.DegToRad(TundukDerajat + 3.0f * Mathf.Sin(_waktu * 1.6f));
        _rangka.SetBonePoseRotation(_leher, new Quaternion(Vector3.Back, Mathf.DegToRad(TelengDerajat))
            * new Quaternion(Vector3.Right, tunduk));
    }
}