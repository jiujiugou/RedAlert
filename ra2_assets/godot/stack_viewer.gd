extends Node2D

const LOGICAL := Vector2(320, 180)
const DIR_COUNT := 8
const OUTPUT_SCALE := 4
const DIR_NAMES := ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]

var _shader: Shader
var _args := {}
var _root_dir := ""
var _unit_dir := ""
var _slices_img: Image
var _normal_img: Image
var _material_img: Image = null
var _shadow_tex: Texture2D
var _scw := 0
var _sch := 0
var _cw := 0
var _ch := 0
var _count := 0
var _squash := 0.56
var _step := 1.0
var _unit_nodes: Array[Node] = []
var _interactive := false
var _view_dir := 2
var _overview := false


func _ready() -> void:
	_root_dir = ProjectSettings.globalize_path("res://").path_join("../..").simplify_path()
	_shader = load("res://stack_lit.gdshader")
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--"):
			var kv := a.substr(2).split("=", true, 1)
			_args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	if not _args.has("unit"):
		push_error("usage: godot --path ra2_assets/godot -- --unit=ra1_p0/veh/s_heavy_tank [--capture=out.png] [--dirs=2] [--single] [--cols=4] [--overview]")
		get_tree().quit(2)
		return
	_load_unit()
	_build_bg()
	_interactive = not _args.has("capture")
	if _interactive:
		if _args.has("overview"):
			_overview = true
			_show_overview()
		else:
			_view_dir = int(String(_args.get("dirs", "2")).split(",")[0])
			_show_single(_view_dir)
		return
	_build_capture_scene()
	_capture.call_deferred()


func _load_tex(path: String) -> ImageTexture:
	var img := Image.load_from_file(path)
	if img == null:
		push_error("cannot load " + path)
		return null
	return ImageTexture.create_from_image(img)


func _load_unit() -> void:
	_unit_dir = _root_dir.path_join(_args["unit"])
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(_unit_dir.path_join("meta.json")))
	_cw = int(meta["cell_w"])
	_ch = int(meta["cell_h"])
	_count = int(meta["slices"]["count"])
	_squash = float(meta.get("squash", _squash))
	_step = float(meta.get("layer_step", _step))
	_scw = int(meta["shadow"]["cell_w"])
	_sch = int(meta["shadow"]["cell_h"])
	_slices_img = Image.load_from_file(_unit_dir.path_join(meta["slices"]["file"]))
	_normal_img = Image.load_from_file(_unit_dir.path_join(meta["slices"]["normal"]))
	_material_img = null
	var mat_rel := String(meta["slices"].get("material", ""))
	if mat_rel != "" and FileAccess.file_exists(_unit_dir.path_join(mat_rel)):
		_material_img = Image.load_from_file(_unit_dir.path_join(mat_rel))
	_shadow_tex = _load_tex(_unit_dir.path_join(meta["shadow"]["file"]))


func _build_bg() -> void:
	var bg := Sprite2D.new()
	bg.texture = _load_tex(_root_dir.path_join("ra2_assets/textures/grass_320x180.png"))
	bg.centered = false
	bg.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(bg)


func _clear_units() -> void:
	for n in _unit_nodes:
		remove_child(n)
		n.queue_free()
	_unit_nodes.clear()


func _show_single(d: int) -> void:
	_overview = false
	_clear_units()
	_add_unit(d, Vector2(LOGICAL.x * 0.5, LOGICAL.y * 0.64))
	get_window().title = "s_heavy_tank  dir %d %s  |  A/D: rotate   Space: 8-dir overview   Esc: quit" % [d, DIR_NAMES[d]]


func _show_overview() -> void:
	_overview = true
	_clear_units()
	var cols := 4
	var dirs: Array[int] = [0, 1, 2, 3, 4, 5, 6, 7]
	for i in dirs.size():
		var cx := (float(i % cols) + 0.5) * LOGICAL.x / float(cols)
		var cy := (float(i / cols) + 0.5) * LOGICAL.y / 2.0 + LOGICAL.y * 0.06
		_add_unit(dirs[i], Vector2(round(cx), round(cy)))
	get_window().title = "s_heavy_tank  8-dir overview  |  Space: single view   Esc: quit"


func _build_capture_scene() -> void:
	var dirs: Array[int] = []
	for s in String(_args.get("dirs", "0,1,2,3,4,5,6,7")).split(","):
		if s.strip_edges() != "":
			dirs.append(int(s))
	var single := _args.has("single")
	var cols: int = int(_args.get("cols", "4"))
	if single:
		_add_unit(dirs[0], Vector2(LOGICAL.x * 0.5, LOGICAL.y * 0.64))
		return
	var rows := int(ceil(float(dirs.size()) / float(cols)))
	for i in dirs.size():
		var cx := (float(i % cols) + 0.5) * LOGICAL.x / float(cols)
		var cy := (float(i / cols) + 0.5) * LOGICAL.y / float(rows) + LOGICAL.y * 0.06
		_add_unit(dirs[i], Vector2(round(cx), round(cy)))


func _add_unit(pl_dir: int, anchor: Vector2) -> void:
	var yaw_deg := float(pl_dir - 2) * 45.0
	var yaw_rad := deg_to_rad(yaw_deg)
	var c := cos(yaw_rad)
	var s := sin(yaw_rad)

	var sh := Sprite2D.new()
	sh.texture = _shadow_tex
	sh.hframes = DIR_COUNT
	sh.frame = pl_dir
	sh.position = anchor
	sh.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(sh)
	_unit_nodes.append(sh)

	for z in _count:
		var albedo_layer := _slices_img.get_region(Rect2i(z * _cw, 0, _cw, _ch))
		var normal_layer := _normal_img.get_region(Rect2i(z * _cw, 0, _cw, _ch))
		var material_layer := _material_img.get_region(Rect2i(z * _cw, 0, _cw, _ch)) if _material_img != null else null
		var spr := Sprite2D.new()
		spr.texture = ImageTexture.create_from_image(albedo_layer)
		spr.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		var mat := ShaderMaterial.new()
		mat.shader = _shader
		mat.set_shader_parameter("normal_tex", ImageTexture.create_from_image(normal_layer))
		mat.set_shader_parameter("use_material", material_layer != null)
		if material_layer != null:
			mat.set_shader_parameter("material_tex", ImageTexture.create_from_image(material_layer))
		mat.set_shader_parameter("yaw_deg", yaw_deg)
		spr.material = mat
		var x_axis := Vector2(c, _squash * s)
		var y_axis := Vector2(-s, _squash * c)
		var origin := Vector2(round(anchor.x), round(anchor.y - z * _step))
		spr.transform = Transform2D(x_axis, y_axis, origin)
		add_child(spr)
		_unit_nodes.append(spr)


func _unhandled_input(event: InputEvent) -> void:
	if not _interactive:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_A, KEY_LEFT:
				_view_dir = (_view_dir + 7) % 8
				_show_single(_view_dir)
			KEY_D, KEY_RIGHT:
				_view_dir = (_view_dir + 1) % 8
				_show_single(_view_dir)
			KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6, KEY_7, KEY_8:
				_view_dir = event.keycode - KEY_1
				_show_single(_view_dir)
			KEY_SPACE:
				if _overview:
					_show_single(_view_dir)
				else:
					_show_overview()
			KEY_ESCAPE:
				get_tree().quit()


func _capture() -> void:
	await get_tree().process_frame
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img = img.duplicate()
	var out_path: String = _args["capture"]
	if not out_path.is_absolute_path():
		out_path = _root_dir.path_join(out_path)
	if img.get_size() != Vector2i(LOGICAL) * OUTPUT_SCALE:
		img.resize(int(LOGICAL.x) * OUTPUT_SCALE, int(LOGICAL.y) * OUTPUT_SCALE, Image.INTERPOLATE_NEAREST)
	img.save_png(out_path)
	print("captured ", img.get_size(), " -> ", out_path)
	get_tree().quit(0)
