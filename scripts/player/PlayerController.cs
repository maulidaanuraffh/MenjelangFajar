using Godot;

namespace MenjelangFajar;

/// <summary>
/// Pengendali gerak, kamera orang pertama, dan RayCast3D interaksi untuk Ucil (tuyul).
/// Seluruh angka mengacu pada GDD Menjelang Fajar (Modul 2 & Modul 3, halaman 8–9).
/// </summary>
public partial class PlayerController : CharacterBody3D
{
    [ExportGroup("Kecepatan Gerak (m/s)")]
    [Export] public float KecepatanJalan = 1.85f;
    [Export] public float KecepatanLari = 3.15f;
    [Export] public float KecepatanMerunduk = 0.95f;

    [ExportGroup("Stamina")]
    [Export] public float StaminaMaks = 100.0f;
    [Export] public float KonsumsiStaminaLari = 26.0f;
    [Export] public float PemulihanStamina = 18.0f;
    [Export] public float JedaPulihStamina = 0.75f;
    [Export] public float AmbangLariSetelahHabis = 25.0f;

    [ExportGroup("Lompat & Fisika")]
    [Export] public float TinggiLompat = 0.45f;
    [Export] public float Gravitasi = 9.8f;

    [ExportGroup("Kamera & Postur")]
    [Export] public float SensitivitasMouse = 0.0025f;
    [Export] public float BatasPitchDerajat = 85.0f;
    [Export] public float TinggiMataBerdiri = 0.72f;
    [Export] public float TinggiMataMerunduk = 0.38f;
    [Export] public float TinggiTubuhBerdiri = 0.85f;
    [Export] public float TinggiTubuhMerunduk = 0.48f;
    [Export] public float KecepatanTransisiMerunduk = 12.0f;

    [ExportGroup("Interaksi (RayCast3D)")]
    [Export] public float JarakInteraksi = 1.35f;
    [Export] public float JarakInteraksiPocong = 3.0f;

    [ExportGroup("Ayunan Kamera (Head Bobbing)")]
    [Export] public float FrekuensiBobJalan = 7.2f;
    [Export] public float FrekuensiBobLari = 11.5f;
    [Export] public float FrekuensiBobMerunduk = 4.8f;
    [Export] public float AmplitudoBobJalan = 0.028f;
    [Export] public float AmplitudoBobLari = 0.048f;
    [Export] public float AmplitudoBobMerunduk = 0.016f;
    [Export] public float KecepatanPulihBob = 10.0f;

    /// <summary>Dipakai AI penjaga (Bagas 4 m, Mang Dirman 5 m) untuk mendeteksi langkah lari.</summary>
    public bool SedangBerlari { get; private set; }
    public bool SedangMerunduk { get; private set; }
    public bool SedangBergerak { get; private set; }

    // Kategori langkah yang dipakai AI, dikirim hanya ketika berubah.
    public int TingkatLangkah { get; private set; }
    [Signal] public delegate void LangkahBerubahEventHandler(int tingkat);
    public float Stamina { get; private set; } = 100.0f;
    public float RasioStamina => StaminaMaks > 0.0f ? Stamina / StaminaMaks : 1.0f;
    public bool KehabisanNapas { get; private set; }

    /// <summary>Objek interaksi yang sedang dibidik tengah kamera (null jika tidak ada).</summary>
    public Node3D TargetInteraksi { get; private set; }

    [Signal] public delegate void TargetInteraksiBerubahEventHandler(Node3D target);

    private Node3D _kepala;
    private Camera3D _kamera;
    private RayCast3D _rayInteraksi;
    private RayCast3D _cekAtas;
    private CollisionShape3D _kolider;
    private CapsuleShape3D _bentukKapsul;

    private float _pitch;
    private float _waktuBob;
    private float _jedaPulih;

    public override void _Ready()
    {
        Stamina = StaminaMaks;
        _kepala = GetNode<Node3D>("Kepala");
        _kamera = GetNode<Camera3D>("Kepala/Kamera");
        _rayInteraksi = GetNode<RayCast3D>("Kepala/Kamera/RayInteraksi");
        _cekAtas = GetNode<RayCast3D>("CekAtas");
        _kolider = GetNode<CollisionShape3D>("Kolider");
        _bentukKapsul = (CapsuleShape3D)_kolider.Shape;

        _kamera.Fov = 75.0f;
        _rayInteraksi.TargetPosition = new Vector3(0, 0, -JarakInteraksiPocong);

        Input.MouseMode = Input.MouseModeEnum.Captured;
    }

    public override void _ExitTree()
    {
        Input.MouseMode = Input.MouseModeEnum.Visible;
    }

    public override void _UnhandledInput(InputEvent @event)
    {
        if (@event is InputEventMouseMotion gerak && Input.MouseMode == Input.MouseModeEnum.Captured)
        {
            RotateY(-gerak.Relative.X * SensitivitasMouse);
            float batasRad = Mathf.DegToRad(BatasPitchDerajat);
            _pitch = Mathf.Clamp(_pitch - gerak.Relative.Y * SensitivitasMouse, -batasRad, batasRad);
            _kepala.Rotation = new Vector3(_pitch, 0, 0);
        }

        // Klik layar untuk menangkap mouse kembali jika sempat terlepas
        if (@event is InputEventMouseButton klik && klik.Pressed && Input.MouseMode != Input.MouseModeEnum.Captured)
        {
            Input.MouseMode = Input.MouseModeEnum.Captured;
        }
    }

    public override void _PhysicsProcess(double delta)
    {
        float dt = (float)delta;

        PerbaruiPosturMerunduk(dt);
        PerbaruiGerak(dt);
        PerbaruiAyunanKamera(dt);
        PerbaruiRayInteraksi();
    }

    private void PerbaruiAyunanKamera(float dt)
    {
        float lajuDatar = new Vector2(Velocity.X, Velocity.Z).Length();
        if (IsOnFloor() && lajuDatar > 0.15f)
        {
            float frekuensi = SedangMerunduk
                ? FrekuensiBobMerunduk
                : (SedangBerlari ? FrekuensiBobLari : FrekuensiBobJalan);
            float amplitudo = SedangMerunduk
                ? AmplitudoBobMerunduk
                : (SedangBerlari ? AmplitudoBobLari : AmplitudoBobJalan);

            _waktuBob += dt * frekuensi;
            Vector3 targetOffset = new Vector3(
                Mathf.Cos(_waktuBob * 0.5f) * amplitudo * 0.5f,
                Mathf.Sin(_waktuBob) * amplitudo,
                0.0f
            );
            _kamera.Position = _kamera.Position.Lerp(targetOffset, Mathf.Clamp(dt * 12.0f, 0, 1));
        }
        else
        {
            _waktuBob = 0.0f;
            _kamera.Position = _kamera.Position.Lerp(Vector3.Zero, Mathf.Clamp(dt * KecepatanPulihBob, 0, 1));
        }
    }

    private void PerbaruiPosturMerunduk(float dt)
    {
        bool inginMerunduk = Input.IsActionPressed("crouch");
        bool adaPenghalangAtas = _cekAtas.IsColliding();

        // Jika tombol Ctrl dilepas di kolong rak/ranjang/meja, tetap merunduk sampai ruang atas aman
        SedangMerunduk = inginMerunduk || (SedangMerunduk && adaPenghalangAtas);

        float targetTinggiTubuh = SedangMerunduk ? TinggiTubuhMerunduk : TinggiTubuhBerdiri;
        float targetTinggiMata = SedangMerunduk ? TinggiMataMerunduk : TinggiMataBerdiri;

        _bentukKapsul.Height = Mathf.Lerp(_bentukKapsul.Height, targetTinggiTubuh, dt * KecepatanTransisiMerunduk);
        _kolider.Position = new Vector3(0, _bentukKapsul.Height * 0.5f, 0);

        Vector3 posKepala = _kepala.Position;
        posKepala.Y = Mathf.Lerp(posKepala.Y, targetTinggiMata, dt * KecepatanTransisiMerunduk);
        _kepala.Position = posKepala;
    }

    private void PerbaruiGerak(float dt)
    {
        Vector3 kecepatan = Velocity;

        // Gravitasi
        if (!IsOnFloor())
        {
            kecepatan.Y -= Gravitasi * dt;
        }

        // Lompat (tinggi tepat 0,45 m: v = sqrt(2 * g * h))
        if (Input.IsActionJustPressed("jump") && IsOnFloor() && !SedangMerunduk)
        {
            kecepatan.Y = Mathf.Sqrt(2.0f * Gravitasi * TinggiLompat);
        }

        // Arah gerak WASD
        Vector2 inputArah = Input.GetVector("move_left", "move_right", "move_forward", "move_back");
        Vector3 arah = (Transform.Basis * new Vector3(inputArah.X, 0, inputArah.Y)).Normalized();

        SedangBergerak = arah.LengthSquared() > 0.001f;
        bool inginLari = SedangBergerak && !SedangMerunduk && Input.IsActionPressed("sprint") && IsOnFloor();
        SedangBerlari = inginLari && !KehabisanNapas && Stamina > 0.5f;

        if (SedangBerlari)
        {
            Stamina = Mathf.Max(0.0f, Stamina - KonsumsiStaminaLari * dt);
            _jedaPulih = JedaPulihStamina;
            if (Stamina <= 0.01f)
            {
                KehabisanNapas = true;
                SedangBerlari = false;
            }
        }
        else
        {
            if (_jedaPulih > 0.0f)
            {
                _jedaPulih = Mathf.Max(0.0f, _jedaPulih - dt);
            }
            else if (Stamina < StaminaMaks)
            {
                Stamina = Mathf.Min(StaminaMaks, Stamina + PemulihanStamina * dt);
                if (KehabisanNapas && Stamina >= AmbangLariSetelahHabis)
                    KehabisanNapas = false;
            }
        }

        int langkah = !SedangBergerak || SedangMerunduk ? 0 : SedangBerlari ? 2 : 1;
        if (langkah != TingkatLangkah)
        {
            TingkatLangkah = langkah;
            EmitSignal(SignalName.LangkahBerubah, langkah);
        }

        float laju = SedangMerunduk
            ? KecepatanMerunduk
            : (SedangBerlari ? KecepatanLari : KecepatanJalan);

        if (SedangBergerak)
        {
            kecepatan.X = arah.X * laju;
            kecepatan.Z = arah.Z * laju;
        }
        else
        {
            kecepatan.X = Mathf.MoveToward(kecepatan.X, 0, laju);
            kecepatan.Z = Mathf.MoveToward(kecepatan.Z, 0, laju);
        }

        Velocity = kecepatan;
        MoveAndSlide();
    }

    private void PerbaruiRayInteraksi()
    {
        Node3D targetBaru = null;

        if (_rayInteraksi.IsColliding())
        {
            if (_rayInteraksi.GetCollider() is Node3D objek)
            {
                float jarak = _kamera.GlobalPosition.DistanceTo(_rayInteraksi.GetCollisionPoint());
                float batas = objek.IsInGroup("pocong") ? JarakInteraksiPocong : JarakInteraksi;
                if (objek is IBisaInteraksi benda)
                    batas = Mathf.Min(batas, benda.Jangkauan);

                if (jarak <= batas)
                {
                    targetBaru = objek;
                }
            }
        }

        if (targetBaru != TargetInteraksi)
        {
            TargetInteraksi = targetBaru;
            EmitSignal(SignalName.TargetInteraksiBerubah, TargetInteraksi);
        }

        if (!Dingklik.SedangDibawa && TargetInteraksi != null && Input.IsActionJustPressed("interact"))
        {
            if (TargetInteraksi.HasMethod("Interaksi"))
            {
                TargetInteraksi.Call("Interaksi", this);
            }
        }
    }
}
