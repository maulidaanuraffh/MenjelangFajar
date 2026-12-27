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
    private readonly Queue<Vector3> _jalurInvestigasi = new();
    private readonly Queue<Vector3> _jalurPulang = new();
    private Vector3 _titikTerakhirRekamPemain;
    private Vector3 _posisiCekMacet;
    private float _waktuMacet;
    private float _waktuHitungUlangJalur;

    /// <summary>Graf simpul pintu & koridor rumah agar penjaga selalu memutar lewat pintu terbuka, bukan menabrak tembok.</summary>
    private static readonly Vector3[] SimpulRumah =
    {
        new(7.6f, 0.05f, 19.5f),   // 0: Dapur tengah
        new(8.9f, 0.05f, 19.5f),   // 1: Dapur sisi bukaan ruang tengah
        new(11.3f, 0.05f, 19.5f),  // 2: Ruang Tengah sisi bukaan dapur (aman dari sofa)
        new(12.5f, 0.05f, 17.2f),  // 3: Ruang Tengah depan pintu lorong
        new(12.5f, 0.05f, 14.5f),  // 4: Lorong depan pintu ruang tengah & kamar Juragan
        new(13.0f, 0.05f, 12.2f),  // 5: Dalam Kamar Juragan dekat pintu
        new(16.5f, 0.05f, 14.5f),  // 6: Simpang L lorong
        new(21.0f, 0.05f, 14.5f),  // 7: Lorong depan Kamar Bagas
        new(21.0f, 0.05f, 12.2f),  // 8: Dalam Kamar Bagas dekat pintu
        new(16.5f, 0.05f, 20.0f),  // 9: Lorong depan pintu Ruang Kerja
        new(18.7f, 0.05f, 20.0f),  // 10: Dalam Ruang Kerja dekat pintu
    };

    private static readonly (int a, int b)[] SisiRumah =
    {
        (0, 1), (1, 2), (2, 3), (3, 4), (4, 5),
        (4, 6), (6, 7), (7, 8), (6, 9), (9, 10),
    };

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
        _jalurInvestigasi.Clear();
        _jalurInvestigasi.Enqueue(lokasi);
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

        // Jika Ucil hilang dari pandangan saat Suspicious, lanjut kembali ke rute / investigasi.
        if (Status == StatusAI.Suspicious)
        {
            if (_sedangCekRadio)
                Status = StatusAI.Investigate;
            else
                MulaiKembali();
        }

        // 2. Cek suara langkah Ucil (bisa terdengar lintas ruangan jika ada jalur pintu terbuka):
        // lari naik cepat, jalan berdiri naik lambat, jongkok/diam senyap.
        bool terdengar = pemain != null && pemain.SedangBergerak && !pemain.SedangMerunduk
            && JarakDatar(GlobalPosition, pemain.GlobalPosition) <= JarakDengarLari
            && DalamZona(pemain.GlobalPosition);

        if (terdengar)
        {
            float faktor = pemain.SedangBerlari ? 1.0f : PengaliCurigaJalanTidur;
            Kecurigaan = Mathf.Min(Kecurigaan + (dt * faktor) / Mathf.Max(WaktuDeteksi, 0.1f), 1.0f);

            if (Kecurigaan >= 1.0f)
            {
                MulaiKejar(pemain);
                return;
            }

            // Lari langsung memicu investigasi ke sumber suara; jalan berdiri memicu investigasi saat kecurigaan >= 45%.
            if (!_sedangCekRadio && (pemain.SedangBerlari || Kecurigaan >= 0.45f))
            {
                if (_jejakBalik.Count == 0)
                    _jejakBalik.Push(ModeTidur ? PosisiBerdiriTidur : GlobalPosition);
                _targetInvestigasi = pemain.GlobalPosition;
                IsiJalur(_jalurInvestigasi, GlobalPosition, _targetInvestigasi);
                _durasiInvestigasi = 2.5f;
                _setelahInvestigasi = null;
                _sisaJeda = 0;
                Status = StatusAI.Investigate;
            }
        }
        else if (Kecurigaan > 0.0f)
        {
            Kecurigaan = Mathf.Max(Kecurigaan - dt * 0.8f, 0.0f);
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

        // Di Level 1, kecurigaan Bagas naik cepat saat Ucil berlari, naik lambat saat berjalan berdiri
        // dalam radius dengar (meski di balik dinding dapur), dan senyap saat merunduk (Ctrl) atau diam.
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

            // Jika Ucil ada di ruangan lain (misal Dapur), susun rute memutar lewat pintu terbuka
            IsiJalur(_jejakPemain, GlobalPosition, _posisiTerakhirPemain);
            _waktuHilangPandang = 0.0f;
            _waktuMacet = 0.0f;
            _waktuHitungUlangJalur = 0.0f;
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
        IsiJalur(_jejakPemain, GlobalPosition, pemain.GlobalPosition);
        _titikTerakhirRekamPemain = pemain.GlobalPosition;
        _waktuHilangPandang = 0.0f;
        _waktuMacet = 0.0f;
        _waktuHitungUlangJalur = 0.0f;
        _posisiCekMacet = GlobalPosition;
    }

    private void ProsesKejar(PlayerController pemain, float dt)
    {
        if (pemain == null)
            return;

        if (JarakDatar(GlobalPosition, pemain.GlobalPosition) <= JarakTangkap && !TerhalangTembok(pemain))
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

        _waktuHitungUlangJalur += dt;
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

            _posisiTerakhirPemain = pemain.GlobalPosition;
            if (_waktuHitungUlangJalur >= 0.35f && JarakDatar(pemain.GlobalPosition, _titikTerakhirRekamPemain) >= 0.45f)
            {
                _waktuHitungUlangJalur = 0.0f;
                // Jika terhalang tembok, hitung ulang rute lewat pintu terbuka supaya tidak menabrak tembok
                if (TerhalangTembok(GlobalPosition, pemain.GlobalPosition))
                    IsiJalur(_jejakPemain, GlobalPosition, pemain.GlobalPosition);
                else
                    _jejakPemain.Enqueue(pemain.GlobalPosition);
                _titikTerakhirRekamPemain = pemain.GlobalPosition;
            }
        }
        else
        {
            _waktuHilangPandang += dt;
        }

        if (_waktuHilangPandang >= WaktuMenyerahKejar)
        {
            Kecurigaan = 0.0f;
            _jejakPemain.Clear();
            MulaiKembali();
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

    private void MulaiKembali()
    {
        _waktuMacet = 0.0f;
        _posisiCekMacet = GlobalPosition;
        _jejakBalik.Clear();

        Vector3 tujuanPulang;
        if (ModeTidur)
            tujuanPulang = PosisiBerdiriTidur;
        else if (RutePatroli != null && RutePatroli.Length > 0)
            tujuanPulang = RutePatroli[_indeksTitik];
        else
        {
            Status = StatusAI.Idle;
            return;
        }

        IsiJalur(_jalurPulang, GlobalPosition, tujuanPulang);
        Status = StatusAI.Return;
    }

    private void ProsesKembali(float dt)
    {
        if (_jalurPulang.Count == 0)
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
        if (ModeTidur && _jalurPulang.Count == 1)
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

                if (maju < -0.08f && Mathf.Abs(samping) > 0.35f)
                {
                    Vector3 titikPutar = PosisiBerdiriTidur + nDepan * 0.35f + nSamping * samping;
                    SisipkanDiDepan(_jalurPulang, titikPutar);
                }
            }
        }

        Vector3 titikPulang = _jalurPulang.Peek();
        float batasSampai = (ModeTidur && _jalurPulang.Count == 1) ? 0.10f : JarakSampai;
        if (BergerakMenuju(titikPulang, dt, KecepatanJalan, batasSampai))
        {
            _jalurPulang.Dequeue();
            _waktuMacet = 0.0f;
            _posisiCekMacet = GlobalPosition;
            return;
        }

        // Anti-macet: jika tersangkut perabot, hitung ulang jalur lewat pintu atau buat titik belok
        if (Tertahan(dt))
        {
            if (ModeTidur && _jalurPulang.Count == 1)
            {
                Vector3 depanSofa = (PosisiBerdiriTidur - _posisiAwalTidur).Normalized();
                Vector3 titikBelok = new Vector3(
                    Mathf.Max(GlobalPosition.X, PosisiBerdiriTidur.X) + depanSofa.X * 0.35f,
                    GlobalPosition.Y,
                    GlobalPosition.Z + depanSofa.Z * 0.35f);
                SisipkanDiDepan(_jalurPulang, titikBelok);
            }
            else
            {
                _jalurPulang.Dequeue();
            }
            _waktuMacet = 0.0f;
            _posisiCekMacet = GlobalPosition;
        }
    }

    private static void SisipkanDiDepan(Queue<Vector3> antrean, Vector3 titikBaru)
    {
        var lama = antrean.ToArray();
        antrean.Clear();
        antrean.Enqueue(titikBaru);
        foreach (Vector3 t in lama)
            antrean.Enqueue(t);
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
                MulaiKembali();
            }
            return;
        }

        // Ikuti jalur investigasi melewati pintu terbuka; berhenti jika sudah sampai atau tertahan.
        Vector3 sasaranInv = _jalurInvestigasi.Count > 0 ? _jalurInvestigasi.Peek() : _targetInvestigasi;
        if (BergerakMenuju(sasaranInv, dt))
        {
            if (_jalurInvestigasi.Count > 0)
                _jalurInvestigasi.Dequeue();
            if (_jalurInvestigasi.Count == 0)
            {
                _waktuMacet = 0.0f;
                _sisaJeda = _durasiInvestigasi;
            }
        }
        else if (Tertahan(dt))
        {
            _jalurInvestigasi.Clear();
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

    private bool TerhalangTembok(PlayerController pemain) =>
        TerhalangTembok(GlobalPosition, pemain.GlobalPosition, pemain.GetRid());

    /// <summary>
    /// Benar jika ada tembok (3,2 m) atau pintu tertutup (2,1 m) di antara dua titik.
    /// Dicek di ketinggian 1,35 m agar semak (<= 1 m) dan perabot rendah (<= 0,9 m) tidak dianggap tembok.
    /// </summary>
    private bool TerhalangTembok(Vector3 posisiA, Vector3 posisiB, Rid? kecualikanTambahan = null)
    {
        Vector3 dari = new(posisiA.X, 1.35f, posisiA.Z);
        Vector3 ke = new(posisiB.X, 1.35f, posisiB.Z);
        if (dari.DistanceSquaredTo(ke) < 0.001f)
            return false;
        var ruang = GetWorld3D().DirectSpaceState;
        var kueri = PhysicsRayQueryParameters3D.Create(dari, ke, 1);
        var eksklusi = new Godot.Collections.Array<Rid> { GetRid() };
        if (kecualikanTambahan.HasValue)
            eksklusi.Add(kecualikanTambahan.Value);
        kueri.Exclude = eksklusi;
        return ruang.IntersectRay(kueri).Count > 0;
    }

    /// <summary>Mengisi antrean titik jalan terpendek melewati pintu terbuka (Dijkstra atas graf rumah) jika terhalang tembok.</summary>
    private void IsiJalur(Queue<Vector3> antrean, Vector3 asal, Vector3 tujuan)
    {
        antrean.Clear();
        if (!TerhalangTembok(asal, tujuan))
        {
            antrean.Enqueue(tujuan);
            return;
        }

        int n = SimpulRumah.Length;
        float[] jarak = new float[n];
        int[] induk = new int[n];
        bool[] selesai = new bool[n];
        for (int i = 0; i < n; i++)
        {
            jarak[i] = float.MaxValue;
            induk[i] = -1;
            if (!TerhalangTembok(asal, SimpulRumah[i]))
                jarak[i] = JarakDatar(asal, SimpulRumah[i]);
        }

        for (int langkah = 0; langkah < n; langkah++)
        {
            int u = -1;
            float terbaik = float.MaxValue;
            for (int i = 0; i < n; i++)
            {
                if (!selesai[i] && jarak[i] < terbaik)
                {
                    terbaik = jarak[i];
                    u = i;
                }
            }
            if (u < 0)
                break;
            selesai[u] = true;

            foreach (var (a, b) in SisiRumah)
            {
                int v = a == u ? b : (b == u ? a : -1);
                if (v < 0 || selesai[v])
                    continue;
                if (TerhalangTembok(SimpulRumah[u], SimpulRumah[v]))
                    continue;
                float baru = jarak[u] + JarakDatar(SimpulRumah[u], SimpulRumah[v]);
                if (baru < jarak[v])
                {
                    jarak[v] = baru;
                    induk[v] = u;
                }
            }
        }

        int simpulAkhir = -1;
        float totalTerbaik = float.MaxValue;
        for (int i = 0; i < n; i++)
        {
            if (jarak[i] < float.MaxValue && !TerhalangTembok(SimpulRumah[i], tujuan))
            {
                float total = jarak[i] + JarakDatar(SimpulRumah[i], tujuan);
                if (total < totalTerbaik)
                {
                    totalTerbaik = total;
                    simpulAkhir = i;
                }
            }
        }

        if (simpulAkhir < 0)
        {
            antrean.Enqueue(tujuan);
            return;
        }

        var urutan = new Stack<Vector3>();
        for (int cur = simpulAkhir; cur >= 0; cur = induk[cur])
            urutan.Push(SimpulRumah[cur]);
        while (urutan.Count > 0)
            antrean.Enqueue(urutan.Pop());
        antrean.Enqueue(tujuan);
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
