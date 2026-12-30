using Godot;

namespace MenjelangFajar;

/// <summary>
/// Minimap kotak ala GTA di pojok kiri bawah + Peta Besar layar penuh saat menekan tombol M.
/// Menggambar denah 2D langsung dari grid denah_rumah.txt (0,5 m/sel, baris_asal = 24)
/// sehingga tembus atap, akurat sampai sentimeter, dan sangat ringan di GPU.
/// </summary>
public partial class PetaMini : Control
{
    private const float UkuranSel = 0.5f;
    private const int BarisAsal = 24;
    private const int SkalaPikselSel = 4; // 48*4 = 192 px lebar, 76*4 = 304 px tinggi

    private const float UkuranKotakMini = 168.0f;
    private const float MarginKiri = 24.0f;
    private const float MarginBawah = 48.0f; // memberi ruang pas untuk bar stamina tepat di bawah minimap
    private const float RadiusPandangMini = 11.5f; // meter dari Ucil ke tepi kotak minimap
    private const float JarakDeteksiRadarPenjaga = 14.0f;

    private static readonly string[] Denah =
    {
        "................................................",
        "..############..................................",
        "..#gggggggggg#..................................",
        "..#gggggggggg#............***...................",
        "..#gggggggggg#...........*......................",
        "..#gggggggggg#..................................",
        "..#gggggggggg=..................................",
        "..#gggggggggg=..................................",
        "..#gggggggggg#.2.1..............................",
        "..#gggggggggg#..................................",
        "..#gggggggggg#..................................",
        "..#gggggggggg#..................................",
        "..#gggggggggg#..................................",
        "..##==###++###..................................",
        ".........,,.....................................",
        ".*.......,,.....**..............................",
        ".*.....,,,,.....**..............................",
        ".......,,.......................................",
        ".....,,,,...***.................................",
        ".....,,.....**..................................",
        "..*..,,.........................................",
        "..*..,,.........................................",
        ".....,,,,.......................................",
        ".......,,,,.....................................",
        ".........,,,,...................................",
        "....**.....,,...................................",
        "....**.....,,.....***...........................",
        "...........,,.....**............................",
        ".........,,,,...................................",
        ".......,,,,.....................................",
        "..**...,,.......................................",
        "..**...,,.....**................................",
        ".......,,.....**................................",
        ".......,,,,.....................................",
        ".........,,.....................................",
        ".*.......,,....**...............................",
        ".*.......,,.....................................",
        ".........,,...........#######==#########==####..",
        ".........,,...........#jjjjjjjjjjjjjj#bbbbbbb#..",
        ".*.......,,....***....#jjjjjjjjjjjjjj#bbbbbbb#..",
        ".*.....,,,,....*......#jjjjjjjjjjjjjj#bbbbbbb#..",
        ".......,,.............#jjjjjjjjjjjjjj#bbbbbbb#..",
        ".....,,,,...**........=jjjjjjjjjjjjjj#bbbbbbb=..",
        ".....,,.....**........=jjjjjjjjjjjjjj#bbbbbbb=..",
        "..*..,,...............#jjjjjjjjjjjjjj#bbbbbbb#..",
        "..*..,,.....**........#jjjjjjjjjjjjjj#bbbbbbb#..",
        ".....,,...............#jjjjjjjjjjjjjj#bbbbbbb#..",
        ".....,,,,.............#jjjjjjjjjjjjjj#bbbbbbb#..",
        ".......,,...***.......#jjjjjjjjjjjjjj#bbbbbbb#..",
        ".*.....,,.............#jjjjjjjjjjjjjj#bbbbbbb#..",
        ".*.....,,......##########++##############++###..",
        ".......,,......#lllllllllllllllllllllllllllll#..",
        ".......,,......#lllllllllllllllllllllllllllll#..",
        ".......,,......#lllllllllllllllllllllllllllll#..",
        ".......,,......#lllllllllllllllllllllllllllll#..",
        ".......,,##==###########KK#####llll###########..",
        ".*.....,,#ddddddddd#tttttttttt#llll#kkkkkkkkk#..",
        ".*.....,,#ddddddddd#tttttttttt#llll#kkkkkkkkk#..",
        ".*.....,,#ddddddddd#tttttttttt#llll#kkkkkkkkk#..",
        ".......,,+ddddddddd#tttttttttt#llll#kkkkkkkkk#..",
        ".......,,+ddddddddd#tttttttttt#llll#kkkkkkkkk#..",
        ".......,,#ddddddddd#tttttttttt#llll#kkkkkkkkk#..",
        "~~~~~~~..#ddddddddd_tttttttttt#llll#kkkkkkkkkJ6.",
        ".........#ddddddddd_tttttttttt#llllKkkkkkkkkkJ..",
        ".........=ddddddddd#tttttttttt#llllKkkkkkkkkk#..",
        "........5=ddddddddd#tttttttttt#llll#kkkkkkkkk#..",
        ".........#ddddddddd#tttttttttt#llll#kkkkkkkkk#..",
        ".........#ddddddddd#tttttttttt#llll#kkkkkkkkk#..",
        ".........#ddddddddd#tttttttttt######kkkkkkkkk#..",
        "......3..#ddddddddd#tttttttttt#....#kkkkkkkkk#..",
        ".........###==#######==#KK#==##....#kkkkkkkkk#..",
        "...4................ssssssssss.....#kkkkkkkkk#..",
        "....................ssssssssss.....###########..",
        "....................ssssssssss..................",
        "................................................",
        "................................................",
    };

    private static readonly (string Nama, Vector2 Dunia)[] LabelRuangan =
    {
        ("Gudang", new Vector2(4.0f, -8.2f)),
        ("Kamar Juragan", new Vector2(14.8f, 10.0f)),
        ("Kamar Bagas", new Vector2(20.8f, 10.0f)),
        ("Lorong", new Vector2(14.8f, 14.2f)),
        ("Dapur", new Vector2(7.2f, 19.5f)),
        ("Ruang Tengah", new Vector2(12.5f, 19.5f)),
        ("Ruang Kerja", new Vector2(20.2f, 20.0f)),
        ("Serambi", new Vector2(12.5f, 24.0f)),
    };

    private ImageTexture _teksturDenah;
    private Font _font;
    private bool _modeBesar;

    public bool SedangBesar => _modeBesar;

    public override void _Ready()
    {
        SetAnchorsPreset(LayoutPreset.FullRect);
        MouseFilter = MouseFilterEnum.Ignore;
        _font = GD.Load<FontFile>("res://assets/fonts/InknutAntiqua-SemiBold.ttf") ?? ThemeDB.FallbackFont;
        _teksturDenah = BangunTeksturDenah();
    }

    public override void _UnhandledInput(InputEvent @event)
    {
        if (!IsVisibleInTree())
            return;

        if (@event is InputEventKey k && k.Pressed && !k.Echo)
        {
            if (k.Keycode == Key.M)
            {
                _modeBesar = !_modeBesar;
                GetViewport().SetInputAsHandled();
                QueueRedraw();
            }
            else if (_modeBesar && k.Keycode == Key.Escape)
            {
                _modeBesar = false;
                GetViewport().SetInputAsHandled();
                QueueRedraw();
            }
        }
    }

    public override void _Process(double delta)
    {
        if (IsVisibleInTree())
            QueueRedraw();
    }

    public override void _Draw()
    {
        if (_teksturDenah == null)
            return;

        var pemain = GetTree().GetFirstNodeInGroup("pemain") as Node3D;
        if (pemain == null)
            return;

        if (_modeBesar)
            GambarPetaBesar(pemain);
        else
            GambarMinimap(pemain);
    }

    private void GambarMinimap(Node3D pemain)
    {
        Vector2 ukuranLayar = GetViewportRect().Size;
        Rect2 kotak = new(
            MarginKiri,
            ukuranLayar.Y - MarginBawah - UkuranKotakMini,
            UkuranKotakMini,
            UkuranKotakMini
        );

        // Latar gelap + bingkai tipis serasi tema surat_utang
        DrawRect(kotak.Grow(3.0f), new Color(0.04f, 0.05f, 0.08f, 0.86f));
        DrawRect(kotak, new Color(0.07f, 0.10f, 0.13f, 0.94f));

        // Hitung potongan tekstur denah di sekitar posisi Ucil
        float duniaW = Denah[0].Length * UkuranSel;
        float duniaH = Denah.Length * UkuranSel;
        float asalZ = -BarisAsal * UkuranSel;

        Vector2 posUcil = new(pemain.GlobalPosition.X, pemain.GlobalPosition.Z);
        float pxPerMeter = UkuranKotakMini / (RadiusPandangMini * 2.0f);

        // Gambar potongan denah yang masuk ke dalam kotak minimap
        Rect2 areaDunia = new(
            posUcil.X - RadiusPandangMini,
            posUcil.Y - RadiusPandangMini,
            RadiusPandangMini * 2.0f,
            RadiusPandangMini * 2.0f
        );
        Rect2 batasDenah = new(0.0f, asalZ, duniaW, duniaH);
        Rect2 irisan = areaDunia.Intersection(batasDenah);

        if (irisan.Size.X > 0.01f && irisan.Size.Y > 0.01f)
        {
            Rect2 src = new(
                (irisan.Position.X / UkuranSel) * SkalaPikselSel,
                ((irisan.Position.Y - asalZ) / UkuranSel) * SkalaPikselSel,
                (irisan.Size.X / UkuranSel) * SkalaPikselSel,
                (irisan.Size.Y / UkuranSel) * SkalaPikselSel
            );
            Rect2 dst = new(
                kotak.Position.X + (irisan.Position.X - areaDunia.Position.X) * pxPerMeter,
                kotak.Position.Y + (irisan.Position.Y - areaDunia.Position.Y) * pxPerMeter,
                irisan.Size.X * pxPerMeter,
                irisan.Size.Y * pxPerMeter
            );
            DrawTextureRectRegion(_teksturDenah, dst, src);
        }

        Vector2 DuniaKeMini(Vector3 pos3)
        {
            Vector2 p = kotak.GetCenter() + new Vector2(pos3.X - posUcil.X, pos3.Z - posUcil.Y) * pxPerMeter;
            return new Vector2(
                Mathf.Clamp(p.X, kotak.Position.X + 5.0f, kotak.End.X - 5.0f),
                Mathf.Clamp(p.Y, kotak.Position.Y + 5.0f, kotak.End.Y - 5.0f)
            );
        }

        // Ikon Pocong (toska lembut)
        foreach (Node n in GetTree().GetNodesInGroup("pocong"))
        {
            if (n is Node3D pocong && pocong.IsVisibleInTree())
            {
                Vector2 p = kotak.GetCenter() + new Vector2(pocong.GlobalPosition.X - posUcil.X, pocong.GlobalPosition.Z - posUcil.Y) * pxPerMeter;
                if (kotak.Grow(-4.0f).HasPoint(p))
                {
                    DrawCircle(p, 4.2f, new Color(0.05f, 0.12f, 0.12f, 0.9f));
                    DrawCircle(p, 2.8f, new Color(0.45f, 0.88f, 0.82f, 0.95f));
                }
            }
        }

        // Ikon Penjaga (muncul jika dekat atau sedang curiga/mengejar)
        foreach (Node n in GetTree().GetNodesInGroup(PatrolAI.Grup))
        {
            if (n is PatrolAI penjaga && penjaga.IsVisibleInTree())
            {
                float jarak = pemain.GlobalPosition.DistanceTo(penjaga.GlobalPosition);
                bool waspada = penjaga.Kecurigaan > 0.05f
                    || penjaga.Status == PatrolAI.StatusAI.Chase
                    || penjaga.Status == PatrolAI.StatusAI.WakingUp;
                if (jarak > JarakDeteksiRadarPenjaga && !waspada)
                    continue;

                Vector2 p = DuniaKeMini(penjaga.GlobalPosition);
                if (!penjaga.ModeTidur && penjaga.Aktif && kotak.Grow(-20.0f).HasPoint(p))
                {
                    Vector3 depanP = -penjaga.GlobalTransform.Basis.Z;
                    float sudutP = Mathf.Atan2(depanP.Z, depanP.X);
                    GambarKerucut(p, sudutP, 18.0f, 0.50f, new Color(0.92f, 0.22f, 0.18f, 0.24f));
                }
                DrawCircle(p, 4.8f, new Color(0.10f, 0.02f, 0.02f, 0.9f));
                DrawCircle(p, 3.3f, penjaga.ModeTidur
                    ? new Color(0.86f, 0.58f, 0.22f, 0.95f)
                    : new Color(0.92f, 0.20f, 0.18f, 1.0f));
            }
        }

        // Panah Ucil di tengah kotak minimap
        Vector3 depanUcil = -pemain.GlobalTransform.Basis.Z;
        float sudutUcil = Mathf.Atan2(depanUcil.Z, depanUcil.X);
        Vector2 tengah = kotak.GetCenter();
        GambarKerucut(tengah, sudutUcil, 24.0f, 0.58f, new Color(0.75f, 0.88f, 1.0f, 0.18f));
        GambarPanah(tengah, sudutUcil, 6.5f, new Color(0.95f, 0.92f, 0.82f, 1.0f));

        // Bingkai & label kecil [M] Peta + Utara (U)
        DrawRect(kotak, new Color(0.56f, 0.48f, 0.34f, 0.78f), false, 1.5f);
        DrawString(_font, new Vector2(kotak.Position.X + 6, kotak.Position.Y + 13), "U",
            HorizontalAlignment.Left, -1, 10, new Color(0.84f, 0.78f, 0.64f, 0.85f));
        DrawString(_font, new Vector2(kotak.End.X - 46, kotak.Position.Y + 13), "[M] Peta",
            HorizontalAlignment.Left, -1, 9, new Color(0.84f, 0.78f, 0.64f, 0.78f));
    }

    private void GambarPetaBesar(Node3D pemain)
    {
        Vector2 ukuranLayar = GetViewportRect().Size;

        // Latar belakang gelap transparan menutupi layar
        DrawRect(new Rect2(Vector2.Zero, ukuranLayar), new Color(0.02f, 0.03f, 0.06f, 0.72f));

        float duniaW = Denah[0].Length * UkuranSel; // 24 m
        float duniaH = Denah.Length * UkuranSel;    // 38 m
        float asalZ = -BarisAsal * UkuranSel;       // -12 m

        float tinggiPeta = Mathf.Min(ukuranLayar.Y - 140.0f, 560.0f);
        float pxPerMeter = tinggiPeta / duniaH;
        float lebarPeta = duniaW * pxPerMeter;

        Rect2 kotakPeta = new(
            (ukuranLayar.X - lebarPeta) * 0.5f,
            (ukuranLayar.Y - tinggiPeta) * 0.5f - 8.0f,
            lebarPeta,
            tinggiPeta
        );
        Rect2 panel = new(kotakPeta.Position.X - 24.0f, kotakPeta.Position.Y - 40.0f,
            kotakPeta.Size.X + 48.0f, kotakPeta.Size.Y + 86.0f);

        DrawRect(panel, new Color(0.05f, 0.07f, 0.11f, 0.94f));
        DrawRect(panel, new Color(0.62f, 0.53f, 0.36f, 0.85f), false, 2.0f);

        // Judul atas
        DrawString(_font, new Vector2(panel.Position.X, panel.Position.Y + 26.0f),
            "PETA RUMAH JURAGAN BROTO", HorizontalAlignment.Center, panel.Size.X, 14,
            new Color(0.92f, 0.86f, 0.72f, 0.95f));

        // Denah penuh
        DrawTextureRect(_teksturDenah, kotakPeta, false);
        DrawRect(kotakPeta, new Color(0.56f, 0.48f, 0.34f, 0.70f), false, 1.5f);

        Vector2 DuniaKeBesar(Vector2 d) => new(
            kotakPeta.Position.X + d.X * pxPerMeter,
            kotakPeta.Position.Y + (d.Y - asalZ) * pxPerMeter
        );

        // Nama ruangan
        foreach (var (nama, posDunia) in LabelRuangan)
        {
            Vector2 p = DuniaKeBesar(posDunia);
            DrawString(_font, p + new Vector2(-42, 4), nama, HorizontalAlignment.Center, 84, 9,
                new Color(0.92f, 0.88f, 0.76f, 0.88f));
        }

        // Ikon Pocong
        foreach (Node n in GetTree().GetNodesInGroup("pocong"))
        {
            if (n is Node3D pocong && pocong.IsVisibleInTree())
            {
                Vector2 p = DuniaKeBesar(new Vector2(pocong.GlobalPosition.X, pocong.GlobalPosition.Z));
                DrawCircle(p, 5.5f, new Color(0.05f, 0.12f, 0.12f, 0.95f));
                DrawCircle(p, 3.8f, new Color(0.45f, 0.88f, 0.82f, 1.0f));
            }
        }

        // Ikon Penjaga
        foreach (Node n in GetTree().GetNodesInGroup(PatrolAI.Grup))
        {
            if (n is PatrolAI penjaga && penjaga.IsVisibleInTree())
            {
                Vector2 p = DuniaKeBesar(new Vector2(penjaga.GlobalPosition.X, penjaga.GlobalPosition.Z));
                if (!penjaga.ModeTidur && penjaga.Aktif)
                {
                    Vector3 depanP = -penjaga.GlobalTransform.Basis.Z;
                    float sudutP = Mathf.Atan2(depanP.Z, depanP.X);
                    GambarKerucut(p, sudutP, 26.0f, 0.50f, new Color(0.92f, 0.22f, 0.18f, 0.28f));
                }
                DrawCircle(p, 6.0f, new Color(0.10f, 0.02f, 0.02f, 0.95f));
                DrawCircle(p, 4.2f, penjaga.ModeTidur
                    ? new Color(0.86f, 0.58f, 0.22f, 1.0f)
                    : new Color(0.92f, 0.20f, 0.18f, 1.0f));
            }
        }

        // Ikon Ucil
        Vector2 pUcil = DuniaKeBesar(new Vector2(pemain.GlobalPosition.X, pemain.GlobalPosition.Z));
        Vector3 depanUcil = -pemain.GlobalTransform.Basis.Z;
        float sudutUcil = Mathf.Atan2(depanUcil.Z, depanUcil.X);
        GambarKerucut(pUcil, sudutUcil, 28.0f, 0.58f, new Color(0.75f, 0.88f, 1.0f, 0.24f));
        GambarPanah(pUcil, sudutUcil, 8.0f, new Color(0.96f, 0.93f, 0.84f, 1.0f));

        // Legenda & petunjuk tutup di bagian bawah panel
        float yLeg = kotakPeta.End.Y + 20.0f;
        float x0 = panel.Position.X + 28.0f;
        GambarPanah(new Vector2(x0, yLeg - 3), -Mathf.Pi * 0.5f, 5.0f, new Color(0.96f, 0.93f, 0.84f, 1.0f));
        DrawString(_font, new Vector2(x0 + 10, yLeg + 1), "Ucil", HorizontalAlignment.Left, -1, 10, new Color(0.88f, 0.84f, 0.74f, 0.92f));

        DrawCircle(new Vector2(x0 + 62, yLeg - 3), 4.0f, new Color(0.92f, 0.20f, 0.18f, 1.0f));
        DrawString(_font, new Vector2(x0 + 70, yLeg + 1), "Penjaga", HorizontalAlignment.Left, -1, 10, new Color(0.88f, 0.84f, 0.74f, 0.92f));

        DrawCircle(new Vector2(x0 + 144, yLeg - 3), 4.0f, new Color(0.45f, 0.88f, 0.82f, 1.0f));
        DrawString(_font, new Vector2(x0 + 152, yLeg + 1), "Pocong", HorizontalAlignment.Left, -1, 10, new Color(0.88f, 0.84f, 0.74f, 0.92f));

        DrawString(_font, new Vector2(panel.Position.X, panel.End.Y - 10.0f),
            "Tekan [M] atau [Esc] untuk menutup peta", HorizontalAlignment.Center, panel.Size.X, 10,
            new Color(0.76f, 0.70f, 0.56f, 0.82f));
    }

    private void GambarPanah(Vector2 pusat, float sudut, float ukuran, Color warna)
    {
        Vector2 depan = new(Mathf.Cos(sudut), Mathf.Sin(sudut));
        Vector2 kanan = new(-depan.Y, depan.X);
        Vector2[] titik =
        {
            pusat + depan * (ukuran * 1.25f),
            pusat - depan * (ukuran * 0.75f) + kanan * (ukuran * 0.80f),
            pusat - depan * (ukuran * 0.35f),
            pusat - depan * (ukuran * 0.75f) - kanan * (ukuran * 0.80f),
        };
        DrawColoredPolygon(titik, warna);
        DrawPolyline(new[] { titik[0], titik[1], titik[2], titik[3], titik[0] },
            new Color(0.06f, 0.06f, 0.08f, 0.90f), 1.3f);
    }

    private void GambarKerucut(Vector2 pusat, float sudut, float radius, float setengahLebarRad, Color warna)
    {
        const int segmen = 8;
        Vector2[] titik = new Vector2[segmen + 2];
        titik[0] = pusat;
        for (int i = 0; i <= segmen; i++)
        {
            float a = sudut - setengahLebarRad + (2.0f * setengahLebarRad * i / segmen);
            titik[i + 1] = pusat + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * radius;
        }
        DrawColoredPolygon(titik, warna);
    }

    private static ImageTexture BangunTeksturDenah()
    {
        int wSel = Denah[0].Length;
        int hSel = Denah.Length;
        var img = Image.CreateEmpty(wSel * SkalaPikselSel, hSel * SkalaPikselSel, false, Image.Format.Rgba8);

        Color warnaTanah = new(0.07f, 0.11f, 0.13f, 1.0f);
        Color warnaJalan = new(0.18f, 0.21f, 0.24f, 1.0f);
        Color warnaSemak = new(0.09f, 0.19f, 0.16f, 1.0f);
        Color warnaRuang = new(0.22f, 0.28f, 0.35f, 1.0f);
        Color warnaSerambi = new(0.24f, 0.24f, 0.26f, 1.0f);
        Color warnaDinding = new(0.76f, 0.72f, 0.63f, 1.0f);
        Color warnaPintu = new(0.84f, 0.56f, 0.22f, 1.0f);
        Color warnaJendela = new(0.36f, 0.66f, 0.88f, 1.0f);

        for (int r = 0; r < hSel; r++)
        {
            string baris = Denah[r];
            for (int c = 0; c < wSel; c++)
            {
                char ch = baris[c];
                Color col = ch switch
                {
                    '#' => warnaDinding,
                    '+' or 'K' or '_' => warnaPintu,
                    '=' or 'J' => warnaJendela,
                    ',' => warnaJalan,
                    '*' or '~' => warnaSemak,
                    's' => warnaSerambi,
                    'd' or 't' or 'l' or 'j' or 'b' or 'g' or 'k' => warnaRuang,
                    _ => warnaTanah,
                };
                for (int dy = 0; dy < SkalaPikselSel; dy++)
                {
                    for (int dx = 0; dx < SkalaPikselSel; dx++)
                        img.SetPixel(c * SkalaPikselSel + dx, r * SkalaPikselSel + dy, col);
                }
            }
        }
        return ImageTexture.CreateFromImage(img);
    }
}
