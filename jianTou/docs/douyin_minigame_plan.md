# 抖音小游戏迁移方案

> 📌 **微信小游戏更可行**：Godot 中国站提供官方整合包（适配 Godot **4.6.1**）、横屏完全支持、总包 30MB。
> 详见 `docs/wechat_minigame_plan.md`。本文**第四、五节的迁移内容两个平台通用**，只有导出与开放能力不同。

> 结论先说：**当前项目不能直接导出抖音小游戏**，因为它是 C# 项目。要做，必须先把脚本翻译成 GDScript。
> 本文给出两条技术路线的对比、横屏的具体做法、44 个文件的迁移映射、包体预算、上架硬性要求和风险清单。
>
> 项目现状：44 个 C# 文件 / 9138 行、42 个 `.tscn` 场景、资源 `ps/` 9.8MB + `audio/` 4.6MB。

---

## 一、为什么不能直接发布

抖音官方《Godot 引擎适配》文档的兼容性表：

| 类别 | 条目 | 移动端 Web | 抖音小游戏 |
|---|---|---|---|
| 引擎 | GDScript | 支持 | **支持** |
| 引擎 | **C# 及其他语言** | **不支持** | **不支持** |
| 引擎 | GDExtension | 可选 | 暂不支持 |
| 系统 | 多线程 | 可选 | **不支持** |
| 渲染 | 渲染器 | Compatibility | **Compatibility** |
| 纹素 | 纹理格式 | ASTC/ETC2 | ASTC/ETC2 |
| 输入 | 键盘 IME | VirtualKeyboard | 仅 VirtualKeyboard |
| 输入 | 麦克风 | 支持 | 暂不支持 |
| UI | 横竖屏 | 需要适配 | **暂时仅竖屏** |

本项目同时踩了三条：

| 项目现状 | 平台要求 | 结论 |
|---|---|---|
| `config/features = ["4.6", "C#", "Mobile"]` | `["4.5", 无 C#, Compatibility]` | **必须翻译成 GDScript + 换 Compatibility 渲染器** |
| 44 个 `.cs` / 9138 行 | 只认 GDScript | 全部重写 |
| `renderer/rendering_method = "mobile"` | Compatibility | 改设置（但部分材质/光照表现会变） |

**关键点**：Godot 的 .NET 版**不支持 Web 导出**（官方明确），所以「导出网页 → 套壳」这条路也走不通。
`game.js` + WASM 是唯一形态，而 WASM 里跑不了 .NET 运行时。

---

## 二、两条技术路线

| | 官方 `addons/ttsdk` | 开源 `godot_for_minigame`（MIT） |
|---|---|---|
| 来源 | 抖音开放平台官方 | 个人开源，CI 有导出冒烟测试 |
| Godot 版本 | **4.5**（推荐） | **4.6.1**（与当前项目版本接近） |
| 平台 | 抖音 | 微信 / 抖音 / TikTok |
| 屏幕方向 | 文档写「暂时仅竖屏」 | **导出时可选方向（含 landscape）** |
| 语言 | GDScript | GDScript |
| SDK | `tt.*` 全套官方能力 | `MiniGameSDK`，225 方法 / 84 信号 |
| 包体 | 引擎 + pck，需分包 | 内置 Brotli 引擎模板，约 6MB |
| 风险 | 横屏可能走不通 | 个人维护，长期可靠性未知 |

**判断**：因为你选了**横屏横版**，官方 ttsdk 的「仅竖屏」是硬伤 ——
**`godot_for_minigame` 是横屏唯一现实可行的方案**。官方插件可作为竖屏备选。

---

## 三、横屏怎么实现（具体）

平台层面横屏是支持的吗？**是**。`game.json` 的 `deviceOrientation`：

```json
{
  "deviceOrientation": "landscape"
}
```

> 合法值：`portrait`（竖屏，不随手机旋转）/ `landscape`（横屏，随手机旋转）。
> 而且 `deviceOrientation` 的**默认值本来就是 `landscape`**。
> 另外 `tt.setDeviceOrientation({ value: "landscape" })`（基础库 3.66.0+）可以运行时转屏。

所以「官方 Godot 文档写仅竖屏」更像**导出插件还没做横屏适配**，而不是平台不支持。

### 具体配置

1. **project.godot**

```ini
[display]
window/size/viewport_width = 1280
window/size/viewport_height = 720
window/stretch/mode = "canvas_items"
window/stretch/aspect = "expand"      ; 不同长宽比铺满，不裁切
window/handheld/orientation = 4        ; SCREEN_LANDSCAPE

[rendering]
renderer/rendering_method = "gl_compatibility"
renderer/rendering_method.mobile = "gl_compatibility"
```

2. **导出**：`godot_for_minigame` 的 Dock 里选 `tt`，方向填 `landscape`，输出目录单独指定。

3. **安全区**：抖音小游戏右上角有「更多」胶囊按钮，刘海屏左侧有摄像头挖孔。
   用 `DisplayServer.get_display_safe_area()` 拿安全区，UI 层（HUD、暂停键）整体内缩：

```gdscript
func _apply_safe_area() -> void:
    var safe := DisplayServer.get_display_safe_area()
    var win := DisplayServer.window_get_size()
    $Root/HudPanel.offset_left = safe.position.x
    $Root/HudPanel.offset_top = safe.position.y
```

4. **触屏**：现有 `TouchScreenButton` 方案可以直接沿用（Godot 原生支持触屏），
   但要确认 `InputEventScreenTouch` 在 WASM + ScriptProcessor 环境下的多点触控行为。

---

## 四、代码迁移映射（44 个文件）

命名规则：`cs/xxx/Yyy.cs` → `gd/xxx/yyy.gd`（snake_case）。

### 核心层（先迁，其它都依赖）

| 现有 C# | 行数 | 迁到 | 说明 |
|---|---|---|---|
| `core/GameLayers.cs` | 30 | `core/game_layers.gd` | 常量，直接照抄 |
| `core/IDamageable.cs` | 11 | — | GDScript 无接口，改成「有 `take_damage` 方法就算」的鸭子类型 |
| `core/ScenePaths.cs` | 109 | `core/scene_paths.gd` | 常量类，改成 `const` 字典或一组常量 |
| `core/GameState.cs` | 450 | `core/game_state.gd` | autoload，ConfigFile 用法基本一致 |
| `core/AudioManager.cs` | 379 | `core/audio_manager.gd` | 音频总线 + 事件接线，`NodeAdded` 订阅可保留 |
| `core/TouchLayout.cs` | 345 | `core/touch_layout.gd` | 归一化坐标存盘，逻辑可原样搬 |

### 战斗与道具

| 现有 C# | 行数 | 迁到 | 注意 |
|---|---|---|---|
| `player/Player.cs` | **1180** | `player/player.gd` | 最大的一块，移动/跳跃/梯子/蹲/瞬移/攻击/相机限制全在里面 |
| `player/Player2.cs` | 92 | `player/player2.gd` | 继承 `player.gd` |
| `player/IdleWatcher.cs` | 314 | `player/idle_watcher.gd` | 计时 + 显隐 |
| `enemy/EnemyBase.cs` | 258 | `enemy/enemy_base.gd` | 基类 |
| `enemy/Enemy.cs` / `EnemyFly.cs` / `EnemyFar.cs` | 100/118/260 | 同名 `.gd` | 继承 `enemy_base.gd` |
| `enemy/EnemyBullet.cs` | 80 | `enemy/enemy_bullet.gd` | |
| `enemy/CoinW.cs` | 147 | `enemy/coin_w.gd` | |
| `core/HitBox.cs` / `HurtBox.cs` | 48/76 | `core/hit_box.gd` / `hurt_box.gd` | 伤害链路的核心，先迁这两个 |
| `organ/Coin.cs` / `CoinSpe.cs` | 133/96 | `organ/coin.gd` / `coin_spe.gd` | **注意 `_Ready` 里记基准位置的坑** |
| `organ/FarHitBullet.cs` | 77 | `organ/far_hit_bullet.gd` | |
| `organ/TongGuan.cs` | 141 | `organ/tong_guan.gd` | 通关结算 |
| `organ/SwitchGate.cs` | 320 | `organ/switch_gate.gd` | R/B 机关，Area2D 自建 |
| `organ/DownHatch.cs` | 142 | `organ/down_hatch.gd` | ↓ 下钻 |
| `organ/TiZi.cs` | 41 | `organ/ti_zi.gd` | 梯子 |

### 场景管理

| 现有 C# | 行数 | 迁到 | 注意 |
|---|---|---|---|
| `scene/TutorialLevel.cs` | 224 | `scene/tutorial_level.gd` | 教学关抽卡、按钮显隐 |
| `scene/EndlessRunner.cs` | **613** | `scene/endless_runner.gd` | 程序生成地形，逻辑独立，好迁 |

### UI

| 现有 C# | 行数 | 迁到 |
|---|---|---|
| `ui/UpgradePanel.cs` | 346 | `ui/upgrade_panel.gd` |
| `ui/UpgradePool.cs` | 312 | `upgrade/upgrade_pool.gd` |
| `ui/HomeTouchLayoutMenu.cs` | 383 | `ui/home_touch_layout_menu.gd` |
| `ui/HomeShopMenu.cs` | 275 | `ui/home_shop_menu.gd` |
| `ui/HomeBagMenu.cs` | 251 | `ui/home_bag_menu.gd` |
| `ui/HomeAchievementMenu.cs` | 240 | `ui/home_achievement_menu.gd` |
| `ui/MenuBackground.cs` | 203 | `ui/menu_background.gd` |
| `ui/ClearPanel.cs` | 174 | `ui/clear_panel.gd` |
| `ui/PauseMenu.cs` | 138 | `ui/pause_menu.gd` |
| `ui/HealthHud.cs` | 124 | `ui/health_hud.gd` |
| `ui/HomeSettingsMenu.cs` | 122 | `ui/home_settings_menu.gd` |
| `ui/HomeMenu.cs` | 101 | `ui/home_menu.gd` |
| `ui/DeathPanel.cs` | 82 | `ui/death_panel.gd` |
| `ui/Home2Menu.cs` / `HomeZhuxianMenu.cs` / `HomeJiaoxueMenu.cs` | 76/83/73 | 同名 `.gd` |
| `upgrade/UpgradeOption.cs` | 51 | `upgrade/upgrade_option.gd` |

**合计约 9138 行 C# → 约 7500~8500 行 GDScript**（GDScript 更短，但少了泛型和 LINQ 的便利）。

---

## 五、API 差异清单（迁移时最容易踩的）

| C# 写法 | GDScript 写法 |
|---|---|
| `[Export] public int Foo = 4;` | `@export var foo: int = 4` |
| `[ExportGroup("刷新费用")]` | `@export_group("刷新费用")` |
| `[Signal] public delegate void DiedEventHandler();` | `signal died` |
| `EmitSignal(SignalName.Died)` | `died.emit()` |
| `xxx.Died += OnDied` | `xxx.died.connect(on_died)` |
| `GetNodeOrNull<T>("Path") is T node` | `var node := get_node_or_null("Path") as T` |
| `partial class Player : CharacterBody2D` | `extends CharacterBody2D` |
| `private readonly List<UpgradeOption> _pending = new();` | `var _pending: Array[UpgradeOption] = []` |
| `Dictionary<string, Entry>` | `Dictionary`（无泛型） |
| `$"刷新（{cost}）"` | `"刷新（%d）" % cost` |
| `Mathf.Clamp(x, 0, 1)` | `clampf(x, 0.0, 1.0)` |
| `Mathf.RoundToInt(x)` | `roundi(x)` |
| `Mathf.Lerp(a, b, t)` | `lerpf(a, b, t)` |
| `CreateTween()` | `create_tween()` |
| `TweenProperty(node, "position:y", y, t)` | `tween_property(node, "position:y", y, t)` |
| `Callable.From(() => ...)` | 直接传 `func(): ...` 或方法名 |
| `async Task` / `await ToSignal(...)` | `await get_tree().process_frame` |
| `Time.GetTicksMsec()` | `Time.get_ticks_msec()` |
| `GD.Print(...)` / `GD.PushWarning(...)` | `print(...)` / `push_warning(...)` |
| `Color(1f, 0.9f, 0.35f)` | `Color(1, 0.9, 0.35)` |
| `new Vector2(1f, 2f)` | `Vector2(1, 2)` |
| `if (obj is Player p)` | `if obj is Player:` 然后 `var p := obj as Player` |
| `.Select(...).Where(...)`（LINQ） | 手写 `for` 循环 |
| `interface IDamageable` | 鸭子类型：`if obj.has_method("take_damage")` |
| `ConfigFile` 读写 | 完全一样，无需改 |
| `AudioStreamWAV` 的 `LoopMode` | `loop_mode = AudioStreamWAV.LOOP_FORWARD`，逻辑一致 |

**已经算好消息的部分**：项目里的核心结构（信号、伤害链路、ConfigFile 存档、Tween、Area2D 判定）
在 GDScript 里都是一一对应的，没有需要换设计的架构问题。

---

## 六、包体预算（主包 4MB / 总包 20MB）

平台规则：
- 未分包：整包 ≤ 20MB
- 分包后：**主包 ≤ 4MB**，单个分包 ≤ 20MB，合计 ≤ 20MB（开通虚拟支付 30MB）

当前资源：

| 项目 | 体积 | 处理方式 | 处理后可到 |
|---|---|---|---|
| Godot WASM 引擎 | — | 只能放**分包**（Brotli 后约 3~6MB） | 3~6MB |
| `ps/` 图片 | **259KB** | 保持不变（像素图本来就小） | 259KB |
| `ps/font/simhei.ttf` | **9.4MB** | **必须子集化**：只留实际用到的汉字（约 200 字） | **约 100~200KB** |
| `audio/bgm/` | **4.3MB** | 转 ogg 96~128kbps，或放分包按需加载 | 约 800KB~1.5MB |
| `audio/sfx/` | 376KB | 转 ogg 64kbps | 约 120KB |
| `node/` 场景 | 504KB | 打包进 pck | 约 300KB |
| GDScript 代码 | — | 打包进 pck | 约 200KB |

**结论**：资源侧压到 **2MB 以内**没问题（字体是最大变量）。真正的包体压力来自 **WASM 引擎**，
它必须进分包，主包只留 loader + 首屏。

分包建议：

```
主包（< 4MB）：game.js / game.json / project.config.json / 首屏 loading 图
分包 1（引擎）：engine.wasm.br + godot.js        ← 启动时加载
分包 2（游戏）：game.pck                           ← 进游戏时加载
```

代价：**首次进入会有 2 次分包下载**，需要自己做进度条 + 失败重试，体验设计要跟上。

---

## 七、分阶段实施计划

| 阶段 | 内容 | 产出 |
|---|---|---|
| **P0 横屏验证**（必须先做） | 装 Godot 4.6.1 + `godot_for_minigame` 插件 + 抖音开发者工具，用**空项目**（一个 Sprite + 一个 Label）导出 landscape，在开发者工具和真机上看是否正常横屏 | 一张真机截图 + 结论 |
| P1 骨架迁移 | `GameLayers` / `ScenePaths` / `GameState` / `AudioManager` / `HitBox` / `HurtBox` | 能在空关卡跑起来、存档正常 |
| P2 角色与关卡 | `Player`（1180 行，最大） + `TongGuan` + `Coin` + 一个教学关 | 能跑能跳能捡币能通关 |
| P3 系统 | `UpgradePanel` / `UpgradePool` / `TutorialUi` / `TutorialLevel` / 商城 / 背包 / 成就 / 设置 | 功能对齐 |
| P4 抖音适配 | 横屏 + 安全区 + 触屏按钮位置 + 分包加载 + 云存档（可选） | 真机可玩 |
| P5 包体与性能 | 字体子集化、音频转 ogg、剔除未使用资源、Compatibility 渲染器调优 | 主包 < 4MB |
| P6 上架 | 见第八节 | 过审 |

**P0 大概 1~2 小时，但它决定后面所有工作是否有意义 —— 建议先做这个再决定是否全面迁移。**

---

## 八、上架硬性要求（缺一个就过不了审）

### 资质

- [ ] **软件著作权登记证书**（电子软著可准入，但**不能用于备案**）
- [ ] 主体认证（个人 / 企业；有商业化建议企业）
- [ ] 游戏类目 + 对应资质
- [ ] 备案（平台在版本提审通过后自动申报；有版号可跳过）

### 素材

- [ ] 游戏图标：512×512 PNG，透明底，≤ 200KB
- [ ] 截图 3~8 张（横屏建议 1920×1080，至少 3 张）
- [ ] 游戏视频（可选，15~30 秒，≤ 30MB，MP4）
- [ ] 游戏介绍 30~500 字
- [ ] **隐私政策 H5 链接**
- [ ] **用户协议 H5 链接**
- [ ] 客服信息（QQ / 微信 / 电话）

### 技术必接

- [ ] **侧边栏复访能力**（全部小游戏必接，不接审核必挂）
- [ ] 客服能力（**有内购就必须接**）
- [ ] 敏感词过滤（有用户自定义输入才需要 —— 本游戏没有输入框，可跳过）
- [ ] 所有网络域名必须 **HTTPS / WSS**（本项目目前纯本地，无需网络，这一条可忽略）
- [ ] 支付回调必须服务端签名验证（不做内购就不用）

### 本项目特有的注意事项

- 目前是**纯单机**，没有服务器 → 存档用 `user://`（平台会映射到小游戏本地存储）
- 没有内购 → 可以只接广告（激励视频），但**广告组件必须在游戏初始化完成后创建**，不能在全局作用域顶层创建
- 成就 / 商城 / 背包这些系统可以保留，但要确认 UI 在 1280×720 横屏 + 安全区下不越界

---

## 九、风险清单

| 风险 | 等级 | 说明 | 对策 |
|---|---|---|---|
| **横屏可能不被官方 Godot 适配支持** | 🔴 高 | 官方文档写「暂时仅竖屏」；只有第三方插件宣称可选方向 | **P0 先验证**，验证不过就只能改竖屏玩法或换引擎 |
| 包体 4MB 主包 + WASM 引擎 | 🟠 中 | 引擎必须放分包，首启有 2 次下载 | 做加载进度条；精简引擎特性（2d_full → 2d） |
| 翻译量大（9138 行） | 🟠 中 | 我无法本地运行 Godot，只能保证语法与结构正确，运行问题要靠你测 | 按 P1→P3 分模块交付，每块你都能单独试 |
| Compatibility 渲染器表现差异 | 🟡 低 | 现在是 mobile 渲染器，切兼容模式后部分效果（2D 影响小）可能变 | 项目是纯 2D + 平涂色块，风险很小 |
| 字体 9.4MB | 🟡 低 | 全字库 simhei | 用 `fonttools` 子集化，只留游戏里出现的字 |
| 音频后端（ScriptProcessor） | 🟡 低 | 延迟比 AudioWorklet 高，BGM 可能有起播延迟 | 音效提前预加载；BGM 淡入掩盖 |
| 多线程不支持 | 🟡 低 | 现有代码没用线程，无影响 | — |
| Godot 4.6 vs 官方 4.5 | 🟡 低 | 官方 ttsdk 只认 4.5 | 走第三方插件（支持 4.6.1）或用 4.5 重开项目 |

---

## 十、建议的下一步

1. **先做 P0 横屏验证**（1~2 小时，不改这个项目的任何代码）：
   - 装 Godot 4.6.1（标准版，不是 .NET 版）
   - 装 `godot_for_minigame` release 包到新空项目 `addons/` 下
   - 新建一个 Sprite + Label，导出 `tt` + `landscape`
   - 用抖音开发者工具打开产物，看是不是横屏
2. 验证通过 → 按 P1 开始迁移（我可以逐模块交付，每块你都能单独跑）
3. 验证失败 → 两个选择：改竖屏纵向玩法（复用「通天塔」思路），或换 Cocos/Laya 重做

**在 P0 之前，不建议动现有项目的任何代码** —— 现在这套 C# 版本仍然是可玩的完整版本，
不要为了一个还没验证的平台把它改坏。
