using System.Collections.Generic;
using Godot;

namespace MenjelangFajar;

/// <summary>
/// Pintu kamar Juragan, kamar Bagas, dan gudang di BukaanRumah.tscn. Bawaannya terkunci, jadi di
/// pembuka dan level 1 tidak bisa dimasuki. Semuanya berayun ke dalam ruangan supaya lorong dan
/// jalan setapak tetap bebas untuk patroli.
/// </summary>
public static class PintuRumah
{
    private const string Jalur = "Rumah/Bukaan/Pintu/";
    private const float KeDalam = 1.0f;

    /// <summary>Level 2: tertutup, tetapi bisa dibuka tanpa kunci.</summary>
    public static void BukaKunci(Node level)
    {
        foreach (Pintu pintu in Semua(level))
        {
            pintu.Terkunci = false;
            pintu.ArahBukaPaksa = KeDalam;
        }
    }

    /// <summary>Level 3: sudah terbuka, melanjutkan keadaan akhir level 2.</summary>
    public static void BukaSemua(Node level)
    {
        foreach (Pintu pintu in Semua(level))
            pintu.BukaLangsung(KeDalam);
    }

    private static IEnumerable<Pintu> Semua(Node level)
    {
        foreach (string nama in new[] { "KamarJuragan", "KamarBagas", "Gudang" })
            yield return level.GetNode<Pintu>(Jalur + nama);
    }
}
