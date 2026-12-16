# AIplaynarutoPhonegame

研究用屏幕画面理解《火影忍者》手游决斗场，由 AI 选择战术，最终通过软件模拟多点触屏。独立研究项目，与游戏官方无关联。仅在获准的测试环境使用，不读取游戏内存、不修改客户端。默认离线，不上传录像。

**当前进度** 已实现独立的画面区域观测工具和冷却计时、动作有效性检查原型。两者尚未自动串联。暂无真实忍者数据库、训练好的对战模型、云端请求或设备控制。

## 先运行离线实验

~~~powershell
python arena.py
python -m pip install -r requirements.txt
python -m unittest -v
~~~

第一条命令只用标准库，打印不同调用频率的费用。测试中的技能和数值均为虚构。

## 对局知识与分工

1. 按游戏版本、忍者具体形态、技能、长短按和派生阶段整理资料，记录技能效果、范围、起算时机、基础冷却、刷新条件、证据和核验时间。先做一组固定对阵。未确认的数据留空。
2. 本地持续更新双方位置、动作、资源、技能剩余时间和置信度。替身、受击保护、抓取与霸体等交互规则应单独验证。arena.py 只处理已确认起算的固定冷却，每回合新建 Round。对手计时归零只表示推算到期。特殊刷新、漏看施放或暂停需要重新校正。
3. 在关键事件发生时向策略模型提供近期连续画面、状态变化、相关技能条目和候选动作。返回有时限的战术意图。由本地检查状态版本、动作合法性和时效。preview 只演示冷却与时效门槛，100 ms 是实验值。
4. 安卓候选方案为 [scrcpy](https://github.com/Genymobile/scrcpy) 的 USB 投屏和[控制协议实现](https://github.com/Genymobile/scrcpy/blob/master/server/src/main/java/com/genymobile/scrcpy/control/Controller.java)。先在自有测试应用验证两个触点独立按下、移动和抬起，断开时释放。设备权限与系统版本需实测。iOS 需要另行评估。

## API 预算与验证

以[阿里云百炼](https://help.aliyun.com/zh/model-studio/model-pricing)北京区 qwen3-vl-plus 首档每百万输入 1 元、输出 10 元估算。每次假设图文合计输入 1000 token，输出共 30 token。每小时费用为 3600 × 每秒请求数 × (输入量 × 输入单价 + 输出量 × 输出单价) / 1000000。实际用量以账单为准，多帧、技能资料、推理输出和重试会增加用量。

先从录像截取 50 个决策时刻，隐藏后续画面，人工列出可接受动作。分别比较本地规则、API 看单帧、API 看短序列加状态。记录可接受率、过期率、采集到完整可执行指令的 P50/P95 和每次费用。若 API 经常超时，保留复盘和低频战术用途。若主要错误是漏识别，再微调小型视觉检测器。

## 其他开源参考

- [mobile-agent](https://github.com/KYRIE66nb/mobile-agent) 提供豆槽校准及替身计时思路。
- [CVAT](https://github.com/cvat-ai/cvat) 用于标注视频，[ByteTrack](https://github.com/FoundationVision/ByteTrack) 用于检测后的目标跟踪。按整局分开训练与验证集。
- [imitation](https://github.com/HumanCompatibleAI/imitation) 可用带操作标签的样本学习选择动作。[DIAMBRA Agents](https://github.com/diambra/agents) 提供格斗策略实验参考。
- 本地视觉模型候选为 [Qwen3-VL 4B](https://ollama.com/library/qwen3-vl:4b)，实际延迟待测。

原创代码采用 MIT 许可。仓库不分发游戏素材或第三方代码。
## 首个实验 · 记录查克拉豆亮灭

当前版本只观测画面。程序对比每个选区和点亮时的平均 BGR 颜色，连续三帧一致才报告变化。输出是颜色匹配结果，不能单独证明发生了替身。技能消耗、遮挡和闪光都可能造成误判。

使用 Python 3.10+ 和带桌面窗口支持的 OpenCV。先准备一段自己的横屏录像，找到所有待测豆都亮起的时刻，以下以第 12 秒为例。

~~~powershell
python -m pip install -r requirements.txt
python observe.py match.mp4 --calibrate --at 12
python observe.py match.mp4 > events.jsonl
python -m unittest -v
~~~

在弹窗中依次框选每颗豆的发光中心，避开边框。每框一次按 Enter，全部选完按 Esc，保存到 regions.json。再次标定会覆盖此文件。可用 --config 指定不同文件，分别记录双方。选区按画面比例保存，镜头移动或黑边变化后需重新标定。

使用摄像头时固定机位，在待测豆亮起时执行第一条命令。第二条命令持续观测，按 Ctrl+C 停止。

~~~powershell
python observe.py cam:0 --calibrate
python observe.py cam:0 --tolerance 65
~~~

每行 JSON 包含从零开始的确认帧 frame、毫秒数 ms、按框选顺序排列的布尔数组 lit 和匹配数 count。录像使用媒体时间，摄像头使用开始采集后的经过时间。调大 tolerance 会放宽颜色匹配。60 FPS 下三帧确认会额外等待约 33 ms，尚未计入采集、计算和机械动作。

