using System;
using System.Collections.Generic;
using Godot;

namespace MenjelangFajar;

/// <summary>
/// AI bersama untuk Bagas (dalam rumah) dan Mang Dirman (halaman luar).
/// Menggunakan 6 kondisi FSM sesuai GDD halaman 10:
/// Sleeping, Patrol, Idle, Investigate, Suspicious, dan Catch.
/// </summary>
public partial class PatrolAI : CharacterBody3D
{
    public const string Grup = "penjaga";

    public enum StatusAI
    {
        Sleeping,
        WakingUp,
        GoingToSleep,
        Patrol,
        Idle,
        Investigate,
        Suspicious,
        Chase,
        Return,
        Catch
    }

    [Signal] public delegate void TertangkapEventHandler(string namaPenjaga);

    [ExportGroup("Identitas & Mode")]
    [Export] public string NamaPenjaga = "Penjaga";
    [Export] public bool Aktif = true;
    [Export] public bool ModeTidur;
    [Export] public bool PekaRadio;

    [ExportGroup("Gerak & Rute")]
    [Export] public float KecepatanJalan = 1.5f;
    [Export] public float KecepatanKejar = 2.45f;
    [Export] public float JarakTangkap = 1.05f;
    [Export] public float WaktuMenyerahKejar = 4.0f;
    [Export] public float KecepatanPutar = 6.0f;
    [Export] public float JedaTitik = 1.0f;
    [Export] public float JarakSampai = 0.25f;
    [Export] public Vector3[] RutePatroli = Array.Empty<Vector3>();

    [ExportGroup("Batas Zona (0 = tanpa batas)")]
    [Export] public float BatasXMin;
    [Export] public float BatasXMax;

    [ExportGroup("Deteksi (Penglihatan & Pendengaran)")]
    [Export] public float JarakPandang = 5.0f;
    [Export] public float SudutPandangDerajat = 60.0f;
    [Export] public float JarakDengarLari = 4.0f;
    /// <summary>Laju kenaikan kecurigaan saat Ucil berjalan berdiri di dekat penjaga tidur (relatif terhadap lari).</summary>
    [Export] public float PengaliCurigaJalanTidur = 0.35f;
    [Export] public float WaktuDeteksi = 1.5f;
    [Export] public float TinggiMata = 1.45f;

    [ExportGroup("Transisi Tidur & Bangun")]
    [Export] public float DurasiBangun = 1.2f;
    [Export] public float DurasiTidurKembali = 1.45f;
    [Export] public float JarakBerdiriDepanKursi = 0.62f;

    public StatusAI Status { get; private set; } = StatusAI.Patrol;

    /// <summary>Persentase kecurigaan 0..1 untuk ditampilkan di HUD.</summary>
    public float Kecurigaan { get; private set; }

    /// <summary>0 = tidur penuh di sofa/kursi, 1 = berdiri penuh di depan sofa/kursi.</summary>
    public float ProgresTransisiTidur { get; private set; }
    public Vector3 PosisiAcuanTidur => _posisiAwalTidur;
    public Vector3 RotasiAcuanTidur => _rotasiAwalTidur;
    public Vector3 PosisiBerdiriTidur { get; private set; }
    public Vector3 PosisiBerdiriTransisi { get; private set; }

    private int _indeksTitik;
    private float _sisaJeda;
    private Vector3 _targetInvestigasi;
    private float _durasiInvestigasi;
    private Action _setelahInvestigasi;
    private bool _sedangCekRadio;
    private bool _sudahMenangkap;
    private Vector3 _posisiTerakhirPemain;
    private float _waktuHilangPandang;
    private Vector3 _posisiAwalTidur;
    private Vector3 _rotasiAwalTidur;
    private readonly Stack<Vector3> _jejakBalik = new();
    private readonly Queue<Vector3> _jejakPemain = new();
    private Vector3 _titikTerakhirRekamPemain;
    private Vector3 _posisiCekMacet;
    private float _waktuMacet;

    private SpotLight3D _senter;
    private CollisionShape3D _tabrak;

    public override void _Ready()
    {
        AddToGroup(Grup);
        _senter = GetNodeOrNull<SpotLight3D>("Senter");
        _tabrak = GetNodeOrNull<CollisionShape3D>("Tabrak");
        _posisiAwalTidur = GlobalPosition;
        _rotasiAwalTidur = Rotation;
        HitungPosisiBerdiriTidur();

        if (!Aktif)
        {
            Status = StatusAI.Idle;
            AturSenter(false);
            return;
        }

        if (ModeTidur)
        {
            Status = StatusAI.Sleeping;
            ProgresTransisiTidur = 0.0f;
            AturSenter(false);
            AturTabrak(false);
        }
        else
        {
            Status = RutePatroli.Length > 0 ? StatusAI.Patrol : StatusAI.Idle;
            ProgresTransisiTidur = 1.0f;
            AturSenter(true);
            AturTabrak(true);
        }
    }

    private void HitungPosisiBerdiriTidur()
    {
        var basisAwal = Basis.FromEuler(_rotasiAwalTidur);
        Vector3 depan = -basisAwal.Z;
        depan.Y = 0;
        depan = depan.LengthSquared() > 1e-4f ? depan.Normalized() : Vector3.Back;
        PosisiBerdiriTidur = new Vector3(
            _posisiAwalTidur.X + depan.X * JarakBerdiriDepanKursi,
            0.02f,
            _posisiAwalTidur.Z + depan.Z * JarakBerdiriDepanKursi);
        PosisiBerdiriTransisi = PosisiBerdiriTidur;
    }

    /// <summary>Mengatur mode tidur secara aman dari skrip level (setelah _Ready anak).</summary>
    public void AturTidur(bool tidur)
    {
        ModeTidur = tidur;
        if (!Aktif)
            return;
        if (tidur)
        {
            Status = StatusAI.Sleeping;
            ProgresTransisiTidur = 0.0f;
            AturSenter(false);
            AturTabrak(false);
        }
        else
        {
            Status = RutePatroli.Length > 0 ? StatusAI.Patrol : StatusAI.Idle;
            ProgresTransisiTidur = 1.0f;
            AturSenter(true);
            AturTabrak(true);
        }
    }

    /// <summary>Dipanggil oleh RadioBaterai (khusus Mang Dirman saat PekaRadio = true).</summary>
    public void PanggilKeRadio(Vector3 lokasi, float durasiCek = 8.0f, Action setelahSelesai = null)
    {
        if (!Aktif || !PekaRadio || Status == StatusAI.Catch || Status == StatusAI.Suspicious)
            return;

        _targetInvestigasi = lokasi;
        _durasiInvestigasi = durasiCek;
        _setelahInvestigasi = setelahSelesai;
        _sedangCekRadio = true;
        _sisaJeda = 0;
        Status = StatusAI.Investigate;
    }

    public override void _PhysicsProcess(double delta)
    {
        if (!Aktif || _sudahMenangkap)
            return;

        float dt = (float)delta;
        var pemain = GetTree().GetFirstNodeInGroup("pemain") as PlayerController;

        if (Status == StatusAI.Sleeping)
        {
            ProsesTidur(pemain, dt);
            return;
        }

        if (Status == StatusAI.WakingUp)
        {
            ProsesBangun(pemain, dt);
            return;
        }

        if (Status == StatusAI.GoingToSleep)
        {
            ProsesTidurKembali(pemain, dt);
            return;
        }

        if (Status == StatusAI.Chase)
        {
            ProsesKejar(pemain, dt);
            return;
        }

        // 1. Cek pandangan langsung terlebih dahulu (pandangan selalu mengalahkan bunyi).
        if (pemain != null && BisaMelihat(pemain))
        {
            Status = StatusAI.Suspicious;
            HadapKe(pemain.GlobalPosition, dt * 1.6f);
            Velocity = Vector3.Zero;
            Kecurigaan = Mathf.Min(Kecurigaan + dt / Mathf.Max(WaktuDeteksi, 0.1f), 1.0f);

            if (Kecurigaan >= 1.0f)
                MulaiKejar(pemain);
            return;
        }

        // Jika Ucil hilang dari pandangan saat Suspicious, batalkan hitungan & kembali ke rute.
        if (Status == StatusAI.Suspicious)
        {
            Kecurigaan = 0.0f;
            if (_jejakBalik.Count > 0)
                Status = StatusAI.Return;
            else
                Status = _sedangCekRadio
                    ? StatusAI.Investigate
                    : (RutePatroli.Length > 0 ? StatusAI.Patrol : StatusAI.Idle);
        }
        else if (Kecurigaan > 0.0f)
        {
            Kecurigaan = Mathf.Max(Kecurigaan - dt * 1.5f, 0.0f);
        }

        // 2. Cek suara langkah lari Ucil (berjalan & merunduk senyap).
        if (Status != StatusAI.Return && pemain != null && pemain.SedangBerlari
            && JarakDatar(GlobalPosition, pemain.GlobalPosition) <= JarakDengarLari
            && DalamZona(pemain.GlobalPosition))
        {
            if (!_sedangCekRadio)
            {
                if (_jejakBalik.Count == 0)
                    _jejakBalik.Push(GlobalPosition);
                _targetInvestigasi = pemain.GlobalPosition;
                _durasiInvestigasi = 2.5f;
                _setelahInvestigasi = null;
                _sisaJeda = 0;
                Status = StatusAI.Investigate;
            }
        }

        // 3. Jalankan state aktif.
        switch (Status)
        {
            case StatusAI.Patrol:
                ProsesPatroli(dt);
                break;
            case StatusAI.Idle:
                ProsesIdle(dt);
                break;
            case StatusAI.Investigate:
                ProsesInvestigasi(dt);
                break;
            case StatusAI.Return:
                ProsesKembali(dt);
                break;
        }
    }

    private void ProsesTidur(PlayerController pemain, float dt)
    {
        if (pemain == null)
            return;

        // Di Level 1, kecurigaan Bagas naik cepat saat Ucil berlari, naik lambat saat berjalan berdiri,
        // dan benar-benar senyap saat Ucil merunduk (Ctrl) atau diam.
        bool dalamJarak = JarakDatar(GlobalPosition, pemain.GlobalPosition) <= JarakDengarLari;
        if (dalamJarak && pemain.SedangBergerak && !pemain.SedangMerunduk)
        {
            float faktor = pemain.SedangBerlari ? 1.0f : PengaliCurigaJalanTidur;
            Kecurigaan = Mathf.Min(Kecurigaan + (dt * faktor) / Mathf.Max(WaktuDeteksi, 0.1f), 1.0f);
            if (Kecurigaan >= 1.0f)
            {
                MulaiBangun(pemain);
            }
        }
        else if (Kecurigaan > 0.0f)
        {
            Kecurigaan = Mathf.Max(Kecurigaan - dt * 0.6f, 0.0f);
        }
    }

    private void MulaiBangun(PlayerController pemain)
    {
        Status = StatusAI.WakingUp;
        Velocity = Vector3.Zero;
        PosisiBerdiriTransisi = PosisiBerdiriTidur;
        AturTabrak(false);
        if (pemain != null)
        {
            _posisiTerakhirPemain = pemain.GlobalPosition;
            _jejakPemain.Clear();
            _jejakPemain.Enqueue(pemain.GlobalPosition);
            _titikTerakhirRekamPemain = pemain.GlobalPosition;
        }
    }

    private void ProsesBangun(PlayerController pemain, float dt)
    {
        Velocity = Vector3.Zero;
        ProgresTransisiTidur = Mathf.Min(ProgresTransisiTidur + dt / Mathf.Max(DurasiBangun, 0.2f), 1.0f);

        // Tetap rekam arah lari Ucil selama Bagas bangun dari sofa
        if (pemain != null)
        {
            if (JarakDatar(pemain.GlobalPosition, _titikTerakhirRekamPemain) >= 0.45f)
            {
                _jejakPemain.Enqueue(pemain.GlobalPosition);
                _titikTerakhirRekamPemain = pemain.GlobalPosition;
            }
            _posisiTerakhirPemain = pemain.GlobalPosition;

            if (ProgresTransisiTidur > 0.55f)
                HadapKe(pemain.GlobalPosition, dt * 1.4f);
        }

        if (ProgresTransisiTidur <= 0.55f)
            Rotation = new Vector3(0, _rotasiAwalTidur.Y, 0);

        GlobalPosition = _posisiAwalTidur.Lerp(PosisiBerdiriTransisi, ProgresTransisiTidur);

        if (ProgresTransisiTidur >= 1.0f)
        {
            GlobalPosition = PosisiBerdiriTransisi;
            AturTabrak(true);
            AturSenter(true);
            _jejakBalik.Clear();
            _jejakBalik.Push(PosisiBerdiriTidur);

            _waktuHilangPandang = 0.0f;
            _waktuMacet = 0.0f;
            _posisiCekMacet = GlobalPosition;
            Status = StatusAI.Chase;
        }
    }

    private void ProsesTidurKembali(PlayerController pemain, float dt)
    {
        Velocity = Vector3.Zero;

        // Jika Ucil kembali berlari berisik saat Bagas baru mau rebahan, langsung bangun lagi!
        if (pemain != null && ((pemain.SedangBerlari && JarakDatar(GlobalPosition, pemain.GlobalPosition) <= JarakDengarLari)
            || (ProgresTransisiTidur > 0.45f && BisaMelihat(pemain))))
        {
            Kecurigaan = 1.0f;
            MulaiBangun(pemain);
            return;
        }

        // Putar badan membelakangi sofa sambil duduk di tepi sofa
        if (ProgresTransisiTidur > 0.45f)
        {
            Rotation = new Vector3(0,
                Mathf.LerpAngle(Rotation.Y, _rotasiAwalTidur.Y, Mathf.Clamp(dt * 8.0f, 0, 1)), 0);
        }
        else
        {
            Rotation = _rotasiAwalTidur;
        }

        ProgresTransisiTidur = Mathf.Max(ProgresTransisiTidur - dt / Mathf.Max(DurasiTidurKembali, 0.2f), 0.0f);
        GlobalPosition = _posisiAwalTidur.Lerp(PosisiBerdiriTransisi, ProgresTransisiTidur);

        if (ProgresTransisiTidur <= 0.0f)
        {
            GlobalPosition = _posisiAwalTidur;
            Rotation = _rotasiAwalTidur;
            ProgresTransisiTidur = 0.0f;
            Status = StatusAI.Sleeping;
        }
    }

    private void MulaiKejar(PlayerController pemain)
    {
        Status = StatusAI.Chase;
        ProgresTransisiTidur = 1.0f;
        AturTabrak(true);
        AturSenter(true);
        Rotation = new Vector3(0, Rotation.Y, 0);

        // Simpan titik awal sebelum mengejar agar bisa menelusuri jalan pulang dengan tepat
        if (_jejakBalik.Count == 0)
            _jejakBalik.Push(ModeTidur ? PosisiBerdiriTidur : GlobalPosition);

        _posisiTerakhirPemain = pemain.GlobalPosition;
        _jejakPemain.Clear();
        _jejakPemain.Enqueue(pemain.GlobalPosition);
        _titikTerakhirRekamPemain = pemain.GlobalPosition;
        _waktuHilangPandang = 0.0f;
        _waktuMacet = 0.0f;
        _posisiCekMacet = GlobalPosition;
    }

    private void ProsesKejar(PlayerController pemain, float dt)
    {
        if (pemain == null)
            return;

        if (JarakDatar(GlobalPosition, pemain.GlobalPosition) <= JarakTangkap)
        {
            TangkapPemain();
            return;
        }

        // Rekam jejak tiap 0,6 m saat mengejar supaya jalan pulang lewat pintu & belokan yang sama
        if (_jejakBalik.Count == 0 || JarakDatar(GlobalPosition, _jejakBalik.Peek()) >= 0.6f)
            _jejakBalik.Push(GlobalPosition);

        bool dalamZona = DalamZona(pemain.GlobalPosition);
        bool terlihatLangsung = dalamZona && BisaMelihat(pemain);
        bool cukupDekat = dalamZona && JarakDatar(GlobalPosition, pemain.GlobalPosition) <= 4.5f;

        if (terlihatLangsung)
        {
            _waktuHilangPandang = 0.0f;
            _posisiTerakhirPemain = pemain.GlobalPosition;
            _jejakPemain.Clear();
            _jejakPemain.Enqueue(pemain.GlobalPosition);
            _titikTerakhirRekamPemain = pemain.GlobalPosition;
        }
        else if (dalamZona && (cukupDekat || _waktuHilangPandang < 1.8f))
        {
            if (!cukupDekat)
                _waktuHilangPandang += dt;
            else
                _waktuHilangPandang += dt * 0.35f;

            if (JarakDatar(pemain.GlobalPosition, _titikTerakhirRekamPemain) >= 0.45f)
            {
                _jejakPemain.Enqueue(pemain.GlobalPosition);
                _titikTerakhirRekamPemain = pemain.GlobalPosition;
            }
            _posisiTerakhirPemain = pemain.GlobalPosition;
        }
        else
        {
            _waktuHilangPandang += dt;
        }

        if (_waktuHilangPandang >= WaktuMenyerahKejar)
        {
            Kecurigaan = 0.0f;
            _jejakPemain.Clear();
            _waktuMacet = 0.0f;
            _posisiCekMacet = GlobalPosition;
            Status = StatusAI.Return;
            return;
        }

        while (_jejakPemain.Count > 1 && JarakDatar(GlobalPosition, _jejakPemain.Peek()) <= 0.45f)
            _jejakPemain.Dequeue();

        Vector3 sasaran = _jejakPemain.Count > 0 ? _jejakPemain.Peek() : _posisiTerakhirPemain;
        if (DalamZona(sasaran))
            BergerakMenuju(sasaran, dt, KecepatanKejar);
        else
            _waktuHilangPandang += dt * 1.5f;
    }

    private void ProsesKembali(float dt)
    {
        if (_jejakBalik.Count == 0)
        {
            if (ModeTidur)
            {
                Velocity = Vector3.Zero;
                // Pakai posisi berdiri aktual tepat di depan sofa agar transisi 0 mm tanpa snap/teleport
                PosisiBerdiriTransisi = GlobalPosition;
                ProgresTransisiTidur = 1.0f;
                AturSenter(false);
                AturTabrak(false);
                Status = StatusAI.GoingToSleep;
            }
            else
            {
                Status = RutePatroli.Length > 0 ? StatusAI.Patrol : StatusAI.Idle;
            }
            return;
        }

        // Saat tinggal titik terakhir menuju depan sofa, jika masih di sisi samping sofa, memutar lewat depan sofa dulu agar tidak menabrak pegangan samping sofa
        if (ModeTidur && _jejakBalik.Count == 1)
        {
            Vector3 depanSofa = (PosisiBerdiriTidur - _posisiAwalTidur);
            depanSofa.Y = 0;
            if (depanSofa.LengthSquared() > 1e-4f)
            {
                Vector3 nDepan = depanSofa.Normalized();
                Vector3 nSamping = new Vector3(-nDepan.Z, 0, nDepan.X);
                Vector3 rel = GlobalPosition - PosisiBerdiriTidur;
                float maju = rel.X * nDepan.X + rel.Z * nDepan.Z;
                float samping = rel.X * nSamping.X + rel.Z * nSamping.Z;

                // Jika posisi masih di belakang garis depan sofa & di samping pegangan sofa, tambah titik belok di depan ruang tengah
                if (maju < -0.08f && Mathf.Abs(samping) > 0.35f)
                {
                    Vector3 titikPutar = PosisiBerdiriTidur + nDepan * 0.35f + nSamping * samping;
                    _jejakBalik.Push(titikPutar);
                }
            }
        }

        Vector3 titikPulang = _jejakBalik.Peek();
        float batasSampai = (ModeTidur && _jejakBalik.Count == 1) ? 0.10f : JarakSampai;
        if (BergerakMenuju(titikPulang, dt, KecepatanJalan, batasSampai))
        {
            _jejakBalik.Pop();
            _waktuMacet = 0.0f;
            _posisiCekMacet = GlobalPosition;
            return;
        }

        // Anti-macet: jangan pernah pop titik akhir depan sofa (supaya tidak teleport); buat titik belok memutari perabot
        if (Tertahan(dt))
        {
            if (ModeTidur && _jejakBalik.Count == 1)
            {
                Vector3 depanSofa = (PosisiBerdiriTidur - _posisiAwalTidur).Normalized();
                Vector3 titikBelok = new Vector3(
                    Mathf.Max(GlobalPosition.X, PosisiBerdiriTidur.X) + depanSofa.X * 0.35f,
                    GlobalPosition.Y,
                    GlobalPosition.Z + depanSofa.Z * 0.35f);
                _jejakBalik.Push(titikBelok);
            }
            else
            {
                _jejakBalik.Pop();
            }
            _waktuMacet = 0.0f;
            _posisiCekMacet = GlobalPosition;
        }
    }

    /// <summary>Benar jika penjaga tidak maju selama 1,2 detik karena tertahan dinding atau perabot.</summary>
    private bool Tertahan(float dt)
    {
        if (JarakDatar(GlobalPosition, _posisiCekMacet) > 0.1f)
        {
            _posisiCekMacet = GlobalPosition;
            _waktuMacet = 0.0f;
            return false;
        }
        _waktuMacet += dt;
        return _waktuMacet >= 1.2f;
    }

    private bool DalamZona(Vector3 pos)
    {
        if (BatasXMin != 0 && pos.X < BatasXMin)
            return false;
        if (BatasXMax != 0 && pos.X > BatasXMax)
            return false;
        return true;
    }

    private void ProsesPatroli(float dt)
    {
        if (RutePatroli == null || RutePatroli.Length == 0)
        {
            Status = StatusAI.Idle;
            return;
        }

        Vector3 tujuan = RutePatroli[_indeksTitik];
        if (BergerakMenuju(tujuan, dt))
        {
            _indeksTitik = (_indeksTitik + 1) % RutePatroli.Length;
            _sisaJeda = JedaTitik;
            Status = StatusAI.Idle;
        }
    }

    private void ProsesIdle(float dt)
    {
        Velocity = Vector3.Zero;
        if (RutePatroli == null || RutePatroli.Length == 0)
            return;

        _sisaJeda -= dt;
        if (_sisaJeda <= 0)
            Status = StatusAI.Patrol;
    }

    private void ProsesInvestigasi(float dt)
    {
        if (_sisaJeda > 0)
        {
            Velocity = Vector3.Zero;
            _sisaJeda -= dt;
            if (_sisaJeda <= 0)
            {
                Action selesai = _setelahInvestigasi;
                _setelahInvestigasi = null;
                _sedangCekRadio = false;
                selesai?.Invoke();
                if (_jejakBalik.Count > 0)
                    Status = StatusAI.Return; // kembali dulu ke titik rute tempat suara terdengar
                else
                    Status = RutePatroli.Length > 0 ? StatusAI.Patrol : StatusAI.Idle;
            }
            return;
        }

        // Suara bisa berasal dari balik dinding, jadi penjaga yang tertahan cukup berhenti di situ.
        if (BergerakMenuju(_targetInvestigasi, dt) || Tertahan(dt))
        {
            _waktuMacet = 0.0f;
            _sisaJeda = _durasiInvestigasi;
        }
    }

    private bool BergerakMenuju(Vector3 tujuan, float dt, float? lajuKhusus = null, float? jarakSampaiKhusus = null)
    {
        Vector3 selisih = tujuan - GlobalPosition;
        selisih.Y = 0;

        if (selisih.Length() <= (jarakSampaiKhusus ?? JarakSampai))
        {
            Velocity = Vector3.Zero;
            return true;
        }

        Vector3 arah = selisih.Normalized();
        float laju = lajuKhusus ?? KecepatanJalan;

        // Jika langkah sebelumnya menabrak sisi perabot/sofa secara tegak lurus, belokkan menyusuri tepi penghalang
        if (GetSlideCollisionCount() > 0)
        {
            Vector3 normal = GetSlideCollision(0).GetNormal();
            normal.Y = 0;
            if (normal.LengthSquared() > 1e-4f)
            {
                normal = normal.Normalized();
                if (arah.Dot(normal) < -0.55f)
                {
                    Vector3 t1 = new Vector3(-normal.Z, 0, normal.X);
                    Vector3 t2 = -t1;
                    Vector3 geser = t1.Dot(arah) >= t2.Dot(arah) ? t1 : t2;
                    arah = (arah * 0.35f + geser * 0.85f).Normalized();
                }
            }
        }

        HadapKe(GlobalPosition + arah, dt);

        Vector3 kec = arah * laju;
        if (!IsOnFloor())
            kec.Y = Velocity.Y - 9.8f * dt;

        Velocity = kec;
        MoveAndSlide();
        return false;
    }

    private void HadapKe(Vector3 titik, float dt)
    {
        Vector3 arah = titik - GlobalPosition;
        arah.Y = 0;
        if (arah.LengthSquared() < 0.0001f)
            return;

        float targetY = Mathf.Atan2(-arah.X, -arah.Z);
        Rotation = new Vector3(0, Mathf.LerpAngle(Rotation.Y, targetY, Mathf.Clamp(dt * KecepatanPutar, 0, 1)), 0);
    }

    private bool BisaMelihat(PlayerController pemain)
    {
        Vector3 mataPenjaga = GlobalPosition + new Vector3(0, TinggiMata, 0);
        float tinggiTarget = pemain.SedangMerunduk ? 0.35f : 0.70f;
        Vector3 targetPemain = pemain.GlobalPosition + new Vector3(0, tinggiTarget, 0);

        Vector3 vektor = targetPemain - mataPenjaga;
        float jarak = vektor.Length();
        if (jarak > JarakPandang)
            return false;

        // Cek sudut pandang (setengah kerucut dari arah depan -Z penjaga)
        Vector3 depan = -GlobalTransform.Basis.Z;
        depan.Y = 0;
        Vector3 arahDatar = new Vector3(vektor.X, 0, vektor.Z);
        if (arahDatar.LengthSquared() > 0.0001f)
        {
            float sudut = Mathf.RadToDeg(depan.Normalized().AngleTo(arahDatar.Normalized()));
            if (sudut > SudutPandangDerajat * 0.5f)
                return false;
        }

        // Cek penghalang pandangan (dinding, lemari, kolong ranjang pada lapisan 1 = Dunia)
        var ruang = GetWorld3D().DirectSpaceState;
        var kueri = PhysicsRayQueryParameters3D.Create(mataPenjaga, targetPemain, 1);
        kueri.Exclude = new Godot.Collections.Array<Rid> { GetRid(), pemain.GetRid() };
        var kena = ruang.IntersectRay(kueri);
        return kena.Count == 0;
    }

    private void TangkapPemain()
    {
        if (_sudahMenangkap)
            return;
        _sudahMenangkap = true;
        Status = StatusAI.Catch;
        Velocity = Vector3.Zero;
        EmitSignal(SignalName.Tertangkap, NamaPenjaga);
    }

    private void AturSenter(bool nyala)
    {
        if (_senter != null)
            _senter.Visible = nyala;
    }

    private void AturTabrak(bool aktif)
    {
        if (_tabrak != null)
            _tabrak.Disabled = !aktif;
    }

    private static float JarakDatar(Vector3 a, Vector3 b)
    {
        Vector2 d = new Vector2(a.X - b.X, a.Z - b.Z);
        return d.Length();
    }
}
