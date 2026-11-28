extends Control

## 小游戏「横屏 + 触摸 + 渲染」探针
##
## 用途：在真正投入迁移之前，用最小的项目验证
##   1. 导出的小游戏能不能横屏显示（而不是被拉成竖屏）
##   2. 触摸事件是否正常（按钮 / 任意点击）
##   3. 安全区（刘海、微信胶囊）在什么位置
##   4. 每帧渲染是否正常跑起来（方块在转、FPS 有数）
##   5. GDScript 在 WASM 里跑不跑得动
##
## 用法见同目录 README.md。项目刻意只用 GDScript，不用任何 C#。

var _fps := 0.0
var _taps := 0
var _touches: Array[Dictionary] = []

var _info: Label
var _status: Label
var _box: ColorRect


func _ready() -> void:
	_build_ui()
	_dump_environment()


func _build_ui() -> void:
	var bg := ColorRect.new()
	bg.color = Color(0.10, 0.11, 0.15)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)

	_info = Label.new()
	_info.position = Vector2(24, 18)
	_info.add_theme_font_size_override("font_size", 20)
	_info.add_theme_color_override("font_color", Color(0.82, 0.90, 1.0))
	add_child(_info)

	_status = Label.new()
	_status.position = Vector2(24, 620)
	_status.add_theme_font_size_override("font_size", 28)
	_status.add_theme_color_override("font_color", Color(1.0, 0.90, 0.42))
	_status.text = "tap anywhere, or press the button"
	add_child(_status)

	# 一直在转的方块：证明 _process 和每帧绘制都在跑
	_box = ColorRect.new()
	_box.size = Vector2(120, 120)
	_box.pivot_offset = Vector2(60, 60)
	_box.color = Color(0.36, 0.45, 0.94)
	_box.position = Vector2(580, 300)
	_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_box)

	var btn := Button.new()
	btn.text = "TAP"
	btn.position = Vector2(1000, 540)
	btn.size = Vector2(220, 120)
	btn.add_theme_font_size_override("font_size", 40)
	btn.pressed.connect(_on_button_pressed)
	add_child(btn)


func _on_button_pressed() -> void:
	_taps += 1
	_status.text = "button taps: %d" % _taps
	print("[probe] button tap #%d" % _taps)


func _dump_environment() -> void:
	var info := Engine.get_version_info()
	print("=== MINIGAME PROBE START ===")
	print("engine           : ", info.get("string", "?"))
	print("window size      : ", DisplayServer.window_get_size())
	print("screen size      : ", DisplayServer.screen_get_size())
	print("safe area        : ", DisplayServer.get_display_safe_area())
	print("screen scale     : ", DisplayServer.screen_get_scale())
	print("viewport size    : ", get_viewport_rect().size)
	print("renderer         : ", RenderingServer.get_video_adapter_name())
	print("=== MINIGAME PROBE END ===")


func _process(delta: float) -> void:
	_fps = lerpf(_fps, Engine.get_frames_per_second(), 0.1)
	_box.rotation += delta * 1.6

	# 触摸点 0.6 秒后消失
	for i in range(_touches.size() - 1, -1, -1):
		_touches[i]["life"] = float(_touches[i]["life"]) - delta
		if float(_touches[i]["life"]) <= 0.0:
			_touches.remove_at(i)

	var view := get_viewport_rect().size
	var window := DisplayServer.window_get_size()

	_info.text = "engine %s\nviewport  %d x %d\nwindow    %d x %d\nsafe area %s\nfps %.0f\ntaps %d" % [
		str(Engine.get_version_info().get("string", "?")),
		int(view.x), int(view.y),
		window.x, window.y,
		str(DisplayServer.get_display_safe_area()),
		_fps,
		_taps,
	]

	queue_redraw()


func _draw() -> void:
	# 安全区：红框。横屏正常时它会贴着可见区域边缘；如果整块偏到一边，说明方向或适配有问题
	var window := DisplayServer.window_get_size()
	if window.x <= 0 or window.y <= 0:
		return

	var safe: Rect2i = DisplayServer.get_display_safe_area()
	var k := size / Vector2(window)
	draw_rect(Rect2(Vector2(safe.position) * k, Vector2(safe.size) * k), Color(1, 0.28, 0.28), false, 3.0)

	# 触点
	for t in _touches:
		draw_circle(t["pos"], 36.0, Color(1, 1, 1, 0.26))


func _input(event: InputEvent) -> void:
	# 分开写：避免依赖动态类型下的短路求值
	if event is InputEventScreenTouch:
		if event.pressed:
			_add_touch(event.position)
	elif event is InputEventMouseButton:
		if event.pressed:
			_add_touch(event.position)


func _add_touch(pos: Vector2) -> void:
	_touches.append({"pos": pos, "life": 0.6})
	_status.text = "touch at %d, %d" % [int(pos.x), int(pos.y)]
	print("[probe] touch at ", pos)
