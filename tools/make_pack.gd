extends SceneTree
# Builds a Godot resource pack from a JSON list of {"res": "res://...", "src": "/abs/path"}.
# godot --headless --script make_pack.gd -- out.pck files.json
func _init():
	var args = OS.get_cmdline_user_args()
	var spec = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	var p = PCKPacker.new()
	var err = p.pck_start(args[0])
	for item in spec:
		if err == OK: err = p.add_file(item.res, item.src)
	if err == OK: err = p.flush()
	print("PACK ", "OK" if err == OK else "FAILED %d" % err, " ", spec.size(), " files")
	quit(0 if err == OK else 1)
