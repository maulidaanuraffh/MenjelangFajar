using System;
using System.Collections.Generic;
using Godot;

namespace MenjelangFajar;

/// <summary>
/// Menyebar ratusan pohon & semak liar di hutan luar dan lahan kosong timur laut menggunakan
/// MultiMeshInstance3D (GPU instancing: hanya 2 draw call total sehingga FPS tetap tinggi).
/// </summary>
public partial class HutanLuar : Node3D
{
    [Export] public int JumlahPohon = 220;
    [Export] public int JumlahSemak = 360;
    [Export] public int SeedAcak = 20261227;

    public override void _Ready()
    {
        Mesh meshPohon = AmbilMesh("res://assets/models/pohon.glb");
        Mesh meshSemak = AmbilMesh("res://assets/models/semak.glb");
        if (meshPohon == null || meshSemak == null)
            return;

        var rng = new Random(SeedAcak);
        var daftarPohon = new List<(float x, float z, Transform3D tf)>(JumlahPohon);
        var daftarSemak = new List<(float x, float z, Transform3D tf)>(JumlahSemak);

        // 1. Sebar acak pohon hutan rimbun di semua sisi luar (-24..48, -32..46) + lahan kosong timur laut
        for (int coba = 0; coba < 12000 && daftarPohon.Count < JumlahPohon; coba++)
        {
            float x = Rentang(rng, -24.0f, 48.0f);
            float z = Rentang(rng, -32.0f, 46.0f);
            if (DalamZonaTerlarang(x, z, 1.0f))
                continue;
            if (TerlaluDekat(daftarPohon, x, z, 2.35f))
                continue;

            float rot = Rentang(rng, 0.0f, Mathf.Tau);
            float sx = Rentang(rng, 0.80f, 1.60f);
            float sy = sx * Rentang(rng, 0.90f, 1.15f);
            var basis = new Basis(Vector3.Up, rot).Scaled(new Vector3(sx, sy, sx));
            daftarPohon.Add((x, z, new Transform3D(basis, new Vector3(x, -0.02f, z))));
        }

        // 2. Sebar acak semak liar (sebagian mengelompok alami di sekitar pohon, sebagian tersebar bebas)
        for (int coba = 0; coba < 16000 && daftarSemak.Count < JumlahSemak; coba++)
        {
            float x, z;
            if (daftarPohon.Count > 0 && rng.NextDouble() < 0.60)
            {
                var p = daftarPohon[rng.Next(daftarPohon.Count)];
                float ang = Rentang(rng, 0.0f, Mathf.Tau);
                float dist = Rentang(rng, 0.75f, 2.9f);
                x = p.x + Mathf.Cos(ang) * dist;
                z = p.z + Mathf.Sin(ang) * dist;
            }
            else
            {
                x = Rentang(rng, -23.0f, 47.0f);
                z = Rentang(rng, -31.0f, 45.0f);
            }

            if (DalamZonaTerlarang(x, z, 0.55f))
                continue;
            if (TerlaluDekat(daftarSemak, x, z, 0.95f))
                continue;

            float rot = Rentang(rng, 0.0f, Mathf.Tau);
            float sx = Rentang(rng, 0.75f, 1.75f);
            float sy = Rentang(rng, 0.55f, 1.40f);
            var basis = new Basis(Vector3.Up, rot).Scaled(new Vector3(sx, sy, sx));
            daftarSemak.Add((x, z, new Transform3D(basis, new Vector3(x, -0.02f, z))));
        }

        PasangMultiMesh("HutanPohonMultiMesh", meshPohon, daftarPohon, GeometryInstance3D.ShadowCastingSetting.On);
        PasangMultiMesh("HutanSemakMultiMesh", meshSemak, daftarSemak, GeometryInstance3D.ShadowCastingSetting.Off);
        PasangKoliderHutan(daftarPohon, daftarSemak);
    }

    /// <summary>Satu StaticBody3D gabungan untuk semua batang pohon & semak yang terjangkau pemain (0 draw call tambahan).</summary>
    private void PasangKoliderHutan(
        List<(float x, float z, Transform3D tf)> pohon,
        List<(float x, float z, Transform3D tf)> semak)
    {
        var badan = new StaticBody3D { Name = "TabrakHutan" };
        var bentukBatang = new CylinderShape3D { Radius = 0.22f, Height = 2.6f };
        var bentukSemak = new CylinderShape3D { Radius = 0.38f, Height = 0.85f };

        foreach (var (x, z, tf) in pohon)
        {
            if (x < -13.0f || x > 37.0f || z < -25.0f || z > 39.0f)
                continue;
            float sx = tf.Basis.X.Length();
            badan.AddChild(new CollisionShape3D
            {
                Shape = bentukBatang,
                Position = new Vector3(x, 1.3f * sx, z),
                Scale = new Vector3(sx, sx, sx),
            });
        }

        foreach (var (x, z, tf) in semak)
        {
            if (x < -13.0f || x > 37.0f || z < -25.0f || z > 39.0f)
                continue;
            float sx = tf.Basis.X.Length();
            badan.AddChild(new CollisionShape3D
            {
                Shape = bentukSemak,
                Position = new Vector3(x, 0.42f * sx, z),
                Scale = new Vector3(sx, sx, sx),
            });
        }

        AddChild(badan);
    }

    private void PasangMultiMesh(string nama, Mesh mesh, List<(float x, float z, Transform3D tf)> daftar,
        GeometryInstance3D.ShadowCastingSetting bayangan)
    {
        var mm = new MultiMesh
        {
            TransformFormat = MultiMesh.TransformFormatEnum.Transform3D,
            Mesh = mesh,
            InstanceCount = daftar.Count,
        };
        for (int i = 0; i < daftar.Count; i++)
            mm.SetInstanceTransform(i, daftar[i].tf);

        var node = new MultiMeshInstance3D
        {
            Name = nama,
            Multimesh = mm,
            CastShadow = bayangan,
        };
        AddChild(node);
    }

    private static bool DalamZonaTerlarang(float x, float z, float margin)
    {
        // Rumah utama + serambi + ruang kerja
        if (x >= 4.0f - margin && x <= 24.5f + margin && z >= 5.8f - margin && z <= 26.2f + margin)
            return true;
        // Gudang + bangku Mang Dirman + jalur setapak + area prolog
        if (x >= -0.5f - margin && x <= 10.8f + margin && z >= -12.0f - margin && z <= 26.2f + margin)
            return true;
        return false;
    }

    private static bool TerlaluDekat(List<(float x, float z, Transform3D tf)> daftar, float x, float z, float minJarak)
    {
        float min2 = minJarak * minJarak;
        for (int i = 0; i < daftar.Count; i++)
        {
            float dx = x - daftar[i].x;
            float dz = z - daftar[i].z;
            if (dx * dx + dz * dz < min2)
                return true;
        }
        return false;
    }

    private static float Rentang(Random rng, float min, float maks) =>
        min + (float)rng.NextDouble() * (maks - min);

    private static Mesh AmbilMesh(string jalur)
    {
        PackedScene scene = GD.Load<PackedScene>(jalur);
        if (scene == null)
            return null;
        Node akar = scene.Instantiate();
        Mesh hasil = CariMesh(akar);
        akar.Free();
        return hasil;
    }

    private static Mesh CariMesh(Node n)
    {
        if (n is MeshInstance3D mi && mi.Mesh != null)
            return mi.Mesh;
        foreach (Node anak in n.GetChildren())
        {
            Mesh m = CariMesh(anak);
            if (m != null)
                return m;
        }
        return null;
    }
}
