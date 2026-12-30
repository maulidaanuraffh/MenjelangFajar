extends PointLight2D

var waktu := 0.0
var energi_awal := 1.5

func _ready():
	energi_awal = energy

func _process(delta):
	waktu += delta

	var kedipan = sin(waktu * 8.0) * 0.12
	var variasi = randf_range(-0.08, 0.08)

	energy = energi_awal + kedipan + variasi
