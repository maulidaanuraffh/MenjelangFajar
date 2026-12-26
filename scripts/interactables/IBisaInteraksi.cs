using Godot;

namespace MenjelangFajar;

/// <summary>
/// Benda yang bisa dipakai dengan E. PlayerController memanggil <see cref="Interaksi"/>,
/// sedangkan HUD membaca <see cref="Petunjuk"/> untuk teks di bawah titik bidik.
/// </summary>
public interface IBisaInteraksi
{
    /// <summary>Teks petunjuk dari GDD, misalnya "Geser panel". Kosong berarti tidak tampil.</summary>
    string Petunjuk { get; }

    /// <summary>Salah jika teks hanya menyebut syarat yang kurang, sehingga [E] tidak ditampilkan.</summary>
    bool Siap => true;

    bool PerluMerunduk => false;

    /// <summary>Jarak terjauh dari mata Ucil (meter), jika lebih dekat daripada jangkauan biasa.</summary>
    float Jangkauan => float.MaxValue;

    void Interaksi(Node3D pemain);

    static bool SedangMerunduk(Node3D pemain) => pemain is PlayerController { SedangMerunduk: true };
}
