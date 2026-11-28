# 微信小游戏方案（含与抖音的对比）

> 一句话结论：**微信比抖音更可行** —— 有 Godot 中国站的官方整合包（适配 Godot **4.6.1**）、
> **横屏完全支持**、总包上限 **30MB**（抖音 20MB）。但 **C# 依然不支持**，照样要转 GDScript。

---

## 一、两个平台直接对比

| 对比项 | 微信小游戏 | 抖音小游戏 |
|---|---|---|
| Godot 适配来源 | **Godot 中国站官方方案**（`godot-cn.com`），提供引擎+导出模板整合包 | 抖音开放平台官方 `addons/ttsdk` |
| 适配 Godot 版本 | **4.6.1**（持续跟进） | 4.5（推荐） |
| 官方 Demo | 有（开源，演示登录/授权/分享/广告） | 有（SDK 文档 + 示例） |
| **横屏** | ✅ **完全支持**（`portrait` / `landscape`） | ⚠️ 官方 Godot 文档写「暂时仅竖屏」；第三方插件可选 |
| 主包上限 | **4MB** | **4MB** |
| 总包上限 | **30MB**（主包 + 分包） | 20MB（开通虚拟支付 30MB） |
| 单个普通分包 | **不限大小** | ≤ 20MB |
| 是否支持 C# | ❌ 不支持 | ❌ 不支持 |
| 生态体量 | 最大（微信 13 亿月活入口） | 增长快，视频挂载带来量 |
| 变现 | 激励视频 / Banner / 插屏 / 内购 | 同左 |
| 真机兼容坑 | 有（见第五节），但 4.6.x 配套模板已修 | 未知（需实测） |

**对你这个横屏横版项目来说，微信是唯一一个「官方支持 + 横屏可行」的组合。**

---

## 二、微信的 Godot 方案是什么

Godot 中国站（`godot-cn.com/solutions/wechat-mini-game`）提供的「微信小游戏支持」包含三块：

| 组成 | 内容 |
|---|---|
| **导出整合包** | 已集成微信小游戏导出选项的 Godot 编辑器 + 配套 Release 导出模板。**当前适配 Godot 4.6.1** |
| **微信 API 封装** | 5 个单例类，GDScript 直接调：登录、授权、分享、广告、运行环境检测 |
| **测试 Demo** | 开源示例项目，用来验证导出后在微信开发者工具里的运行效果 |

> ⚠️ 关键约束：整合包里的**引擎和导出模板必须成对使用**。升级时要整体替换，
> 不能只换其中一个，否则运行时会因为文件不匹配直接崩。

社区里还有人做了「Godot 小游戏工具箱」（`get.godots.app`），也能一键导出微信小游戏工程，
导出时会自动写入 `project.config.json` 的 AppID、`game.json` 的屏幕方向、把 `.pck` 改名成 `.bin`，
并生成 `engine/` 分包。它和官方整合包是两条可选路线。

---

## 三、横屏怎么配

微信原生支持横屏，`game.json` 里：

```json
{
  "deviceOrientation": "landscape"
}
```

合法值只有两个：`portrait`（竖屏，不随手机旋转）/ `landscape`（横屏，随手机旋转）。

`project.godot` 需要改成：

```ini
[display]
window/size/viewport_width = 1280
window/size/viewport_height = 720
window/stretch/mode = "canvas_items"
window/stretch/aspect = "expand"
window/handheld/orientation = 4          ; SCREEN_LANDSCAPE

[rendering]
renderer/rendering_method = "gl_compatibility"
renderer/rendering_method.mobile = "gl_compatibility"
```

**安全区**：刘海屏左侧有挖孔、右上角有微信胶囊按钮，横屏时通常被压在右上。
UI 层要按安全区内缩：

```gdscript
func _apply_safe_area() -> void:
    var safe := DisplayServer.get_display_safe_area()
    $Root/Hud.offset_left = safe.position.x
    $Root/Hud.offset_top = safe.position.y
```

现有项目的触摸按钮是 `TouchScreenButton`（Godot 原生支持触屏），可以直接沿用，
但**按钮位置要重新排**（横屏 + 安全区 + 拇指可达范围）。

---

## 四、包体预算（微信 30MB，比抖音宽松很多）

| 项目 | 体积 | 微信下怎么处理 |
|---|---|---|
| Godot WASM 引擎 | 3~6MB | 放 **engine 分包**（微信单个普通分包不限大小，很友好） |
| `game.pck`（场景+脚本） | 约 300KB | 放 engine 分包或单独分包 |
| `ps/` 图片 | 259KB | 主包或分包都行 |
| `ps/font/simhei.ttf` | **9.4MB** | **必须子集化**（只留游戏里出现的字，约 150KB）。子集化也能显著降低内存占用 |
| `audio/bgm/` | 4.3MB | 放分包即可（30MB 装得下），但建议转 ogg 降到 1MB 左右 |
| `audio/sfx/` | 376KB | 转 ogg 约 120KB |

**主包（4MB）建议只放**：`game.js`、`game.json`、`project.config.json`、加载背景图、Logo。
其余全部进分包，首启时按需加载并显示进度条。

微信的 30MB 总包给了足够余量，**不需要像抖音那样把 BGM 全塞 CDN**，这是明显优势。

---

## 五、真机上已知的坑（社区实践）

有人在 iOS 真机上踩过，这里记下来省时间：

| 坑 | 现象 | 处理 |
|---|---|---|
| **Wasm EH section 不支持** | 开发者工具正常，iPhone 真机启动就报 `ObjectDB` / `add_instance` 一堆红错，空项目也一样 | iOS 微信基础库 3.17 不认 Wasm 异常处理段。Godot 官方 4.7 有这问题，**4.6.x 配套模板已修**（把 `-sSUPPORT_LONGJMP='wasm'` 换成 `'emscripten'`）。**所以务必用整合包配套的版本，别自己升到 4.7** |
| 离树节点 `can_process()` 报错 | `Condition "!is_inside_tree()" is true` | 微信真机触摸事件密集，同一帧内先移除了节点又调 `can_process`。迁移时避免在输入回调里直接 `queue_free` 后继续操作 |
| 振动 API 不可用 | `browser does not support vibration` | Godot 的 `Input.vibrate_handheld` 走 `navigator.vibrate`，微信要走 `wx.vibrateShort`。要用就调微信 API 单例 |
| `user://` 写入中断 | `Parse JSON failed. Error at line 0` | 异常退出可能写出空文件。**读存档前先判空**（我们的 `GameState` 用 `ConfigFile`，同样要加判空/降级） |
| 分包进度负数 | 进度条算出负无穷 | 平台侧 bug（`uint32` 最大值当哨兵），做进度条时钳到 0~1 |

**结论**：微信这条路能走通，但必须用**配套版本的整合包**，不要自己换 Godot 版本。

---

## 六、代码迁移

**这一部分和抖音完全一样**，没有额外的语言负担：

- 44 个 C# 文件 / 9138 行 → 约 7500~8500 行 GDScript；
- 文件映射表、API 差异清单见 `docs/douyin_minigame_plan.md` 第四节、第五节（两个平台共用同一套迁移）。

平台差异只在**导出配置和开放能力**：

| 能力 | 微信 | 抖音 |
|---|---|---|
| 导出插件 | Godot 中国站整合包（或小游戏工具箱） | `addons/ttsdk` 或 `godot_for_minigame` |
| 屏幕方向配置 | `game.json` → `deviceOrientation` | 同左（字段名一样） |
| 登录 | `wx.login` | `tt.login` |
| 分享 | `wx.shareAppMessage` | `tt.shareAppMessage` |
| 激励视频 | `wx.createRewardedVideoAd` | `tt.createRewardedVideoAd` |
| 本地存储 | `wx.setStorageSync` / **`user://` 直接可用** | 同左 |

**存档这块有好消息**：Godot 的 `user://` 在小游戏环境里会被映射到平台本地存储
（微信的 FileSystemManager / 抖音的用户目录），所以现有的 `ConfigFile` 存档代码**基本不用改**。

---

## 七、分阶段计划（微信版）

| 阶段 | 内容 | 判定标准 |
|---|---|---|
| **P0 横屏验证** | 下载 Godot 中国站整合包（4.6.1），新建空项目（Sprite + Label），导出微信小游戏 + landscape，用微信开发者工具打开，再上传体验版用**真机**打开 | 真机上能看到横屏画面，控制台无 `ObjectDB` 红错 |
| P1 骨架 | `game_layers` / `scene_paths` / `game_state` / `audio_manager` / `hit_box` / `hurt_box` | 空关卡能跑、能存档 |
| P2 角色关卡 | `player`（1180 行）+ `tong_guan` + `coin` + 一个教学关 | 能跑跳捡币通关 |
| P3 系统 | 三选一 / 商城 / 背包 / 成就 / 设置 / 按钮布局 | 功能对齐 |
| P4 平台适配 | 横屏安全区、触屏按钮重排、分包加载、微信登录/分享/广告（可选） | 真机可玩 |
| P5 包体性能 | 字体子集化、音频转 ogg、分包拆分 | 主包 < 4MB，总包 < 30MB |
| P6 上架 | 见第八节 | 过审 |

P0 依然建议先做，成本 1~2 小时，但它决定后面所有工作是否值得。

---

## 八、微信上架要求（跟抖音的差异）

### 资质

- [ ] **软件著作权**（微信审核必备）
- [ ] 小游戏类目（休闲游戏等）+ 对应资质
- [ ] 主体：个人 / 企业（个人可选类目更少）
- [ ] 版号：休闲类小游戏在一定条件下可免版号上架（政策会变，以当时后台提示为准）

### 素材

- [ ] 图标 512×512 PNG，透明底
- [ ] 截图 3~8 张（横屏建议 1920×1080）
- [ ] 游戏简介
- [ ] 隐私政策（微信要求《用户隐私保护指引》并在后台配置）

### 技术必接

- [ ] **用户隐私保护指引**（后台配置，接口调用前需授权）
- [ ] 分享能力（非强制，但不接很难获量）
- [ ] 激励视频广告（做变现才需要，组件必须在初始化后创建）
- [ ] 服务器域名：本项目纯单机，**不需要**（这是比抖音省事的地方，抖音要求 HTTPS 域名但单机同样可空）

### 微信独有的注意点

- 微信小游戏的**首次启动会显示"微信小游戏"加载页**，需要准备 `game.json` 里的背景图和 Logo；
- 个人主体能上的类目有限，商业化建议企业主体；
- 一年只能改一次**名称**，起名前想清楚。

---

## 九、结论与建议

1. **要做横屏小游戏，优先微信**：官方 4.6.1 整合包 + 横屏完全支持 + 30MB 总包，
   比抖音的「官方仅竖屏 + 第三方插件」稳得多。
2. **C# 依然要转 GDScript**（9138 行），这部分工作量两个平台一样，躲不掉。
3. **先做 P0 横屏真机验证**：用整合包导出一个空项目，iPhone 上能横屏跑起来，再投入迁移。
4. 迁移可以按 P1→P3 逐模块交付，每块都能单独在编辑器里跑，你边测我边推进。

> 如果你愿意接受**竖屏纵向玩法**（比如把「通天塔」改成竖屏爬塔，或做下落式），
> 那抖音的官方 ttsdk 也能用，两个平台就能共用一套代码 —— 但这是玩法层面的改动，得你来定。
