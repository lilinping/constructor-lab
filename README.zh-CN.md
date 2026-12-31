# Constructor Lab 中文指南

**构造器 Lab 帮你比较不同 AI 工作方法的合格率和每项合格成果的成本。** 普通模型用上更好的方法、工具和反馈，能不能以更低的成本达到强模型的水平？Lab 让你用同一批任务检验这个问题。

[English](README.md) · [课程示例](example.py) · [跨项目示例](cross_project.py) · [记录和计费逻辑](lab/store.py) · [命令入口](lab/__main__.py) · [MIT 许可证](LICENSE)

| 想弄清什么 | Lab 怎么帮你 |
| --- | --- |
| 改了工作方法，质量真的提高了吗 | 让两组做同样的题，按同一标准独立验收，比较最终有多少项合格。 |
| 便宜的模型来回返工，还省钱吗 | 把失败、返工、评审的成本都算进去，再看每项合格成果要花多少钱。费用没记全就标为未知。 |
| 同一条验收结果收到两遍，会多算吗 | 每项任务只计一次。两份评审结论冲突时，先标出分歧，等人复核。 |

仓库提供模拟样例。普通模型能否达到强模型的水平，仍需做同题对照实验。

## 一节课什么时候算通过？

一次真实的课堂交接中，教师端和学生端的 18 项内容全部一致，交接核对通过。学员是否学会，还缺独立证据。把脱敏结果放进账本，以学习效果为验收目标，**这 1 项仍待评审**。如果程序结束就算通过，会提前计入 1 项。

[看验课演示和输出](#先用一个文件试着验课) · [看评分代码](example.py#L22-L39)

下面用同一节课两个剪辑版本的模拟回执做对照。两种算法都要求至少留出 5 秒答题时间。

| 收到的回执 | 逐份累计通过数 | Lab 统计的合格课数 |
| --- | ---: | ---: |
| 同一份通过回执发了两遍 | 2 | 1 |
| 第二份回执与第一份结论冲突 | 1 | 0，待核 |

第一种情况少重复计入 1 节，第二种情况避免提前放行 1 节。这两项对照都没有测量真人学习效果或模型能力。

<a id="examples-and-implementation-guide--双语详细说明"></a>
<a id="一个视频例子--a-lesson-example"></a>
<a id="试着验一次--try-a-review"></a>
<a id="只试单文件--try-the-single-file-example"></a>

## 先用一个文件试着验课

下载 [example.py](example.py)，在文件所在目录用 Python 3.9 或更高版本运行。只用标准库，输入是虚构的复核结果。

```sh
python3 -IBS example.py
python3 -IBS example.py --conflict
```

第一条命令会输出下方的结果。验收要求视频能播到结尾、字幕正确、留给学习者的答题时间**至少五秒**。题目在第 8 秒完整出现。A 版在第 11 秒揭晓答案，B 版在第 14 秒揭晓。两版的前两项都通过。

```text
A: 3s | 2/3
B: 6s | 3/3
回执 / receipts: 3
尝试 / attempts: 2
合格交付 / accepted lessons: 1
```

第二条命令只改最后一份回执，把 B 版揭晓答案的时间从第 14 秒改为第 10 秒。程序显示 `B: 待核 / HOLD` 和 `accepted lessons: 0`，尝试数仍为 2。脚本只对给定观察评分，不分析视频，也无法判断学习效果。

<a id="运行核心代码--run-the-core"></a>

## 在完整仓库运行账本

在仓库根目录执行。前两条命令使用内存账本，无需账号或网络。

```sh
python3 -BEsS cross_project.py
python3 -BEsS -m lab lesson
python3 -BEsS -m unittest discover -s tests -p test_ledger.py -v
```

| 入口 | 输入 | 看什么结果 |
| --- | --- | --- |
| [两个项目](cross_project.py) | 一项软件修复和一个游戏版本 | 软件第二次尝试通过，游戏已构建但待审。三次尝试，一项合格 |
| [课程命令](lab/__main__.py) | 上面的三份回执 | `reviews` 里 A 未通过、B 通过，`qualified_tasks` 为 1 |
| [账本测试](tests/test_ledger.py) | 合成的验收条件、证据和费用 | 核对通过边界以及缺失记录对汇总的影响 |

### 什么时候能比较成本？

先确认两组任务的通过条件相同。失败、返工、复核、监督和维护都要计入。同一任务即使有多版通过，也只算一项合格交付。投入记录不全时，`full_cost_per_qualified_task_usd` 为 `null`。

假设两节课合计花了 6 美元，一节通过，一节待审。只有第二节的结果出来后才能确定分母。两节都通过，每节合格成本是 3 美元。只有一节通过，成本就是 6 美元。复核前，第二节计入 `tasks_awaiting_qualification`，单位成本保持未知。

<a id="想做什么--the-idea"></a>
<a id="如何复用--how-to-adapt-it"></a>

## 怎样接入自己的项目

1. 用 [`Store.add_task`](lab/store.py) 定义目标和有顺序的验收条件。每次尝试分别用 `start_run` 和 `finish_run` 记录，保留对应的产物版本及失败记录。
2. 用 `log_cost` 记录投入。由独立复核者通过 `review` 按原顺序逐项判定。账本保存复核者姓名和判定依据，身份由团队核实。
3. 用 `summary` 查尝试数、合格任务数和缺失的成本类别。按相同条件复核后，再判断方法是否值得复用。

<a id="mixed-evidence-is-not-a-verdict--部分有证据不等于已验收"></a>

### 成片证据能说明什么？

`store.artifact_coverage(run_id)` 对照该次尝试的版本和规则读取证据。比如视频能解码、运动连贯性还没核实，两项状态分别为 `verified` 和 `unknown`。带版本的成片观察可以这样记录。

```python
{"schema": "artifact-check/v1", "observation": "20 frames decoded", "frames": 20}
```

送达回执、其他版本和同名规则不能填补缺口。缺失、待定、损坏、互相矛盾或无版本的证据会让对应项保持未知。原始量值保留在回执里，数据库读取失败会报错。即使 `all_verified=True`，仍需独立复核者逐项给出布尔判定。

<a id="核对重发--verify-a-retry"></a>

### 如何核对重发

[回执重放](lab/receipt_replay.py) 只接受合成事件，必须使用 `/tmp` 下的独立私有临时目录。需要 POSIX 目录锁和 SQLite JSON 函数。[事务实现](lab/longitudinal.py)和[重放测试](tests/test_receipt_replay.py)覆盖重试、并发和冲突。

<details>
<summary>在 POSIX 终端将同一份快照发送两次</summary>

```sh
python3 -IBS - <<'PY'
import hashlib, json, subprocess, sys, tempfile

events = [
    {"id": 1, "kind": "CLAIM", "contract": 7},
    {"id": 2, "kind": "SUCCEEDED", "contract": 7, "claim": 1, "proof": 9},
    {"id": 3, "kind": "SUCCEEDED", "contract": 7, "claim": 1, "proof": 9}
]
data = json.dumps(events).encode()
with tempfile.TemporaryDirectory(prefix="lab-replay-", dir="/tmp") as scratch:
    cmd = [sys.executable, "-BEsS", "-m", "lab", "replay-receipts", "--synthetic",
           "--scratch", scratch, "--request-id", "1", "--sha256", hashlib.sha256(data).hexdigest()]
    first = json.loads(subprocess.check_output(cmd, input=data))
    again = json.loads(subprocess.check_output(cmd, input=data))
    assert first == again and first["poll"] == 1
    assert len(first["claims"]) == 1 and first["duplicate_events"] == [3]
    assert first["grants_execution"] is False
    print(first["poll"], first["duplicate_events"], first["grants_execution"])
PY
```

预期输出为 `1 [3] False`。事件 3 重复事件 2。同一请求号只接受相同字节，冲突结果标记为 `held`。回执不授予执行权限，也不能替代质量验收。退出时自动移除临时目录。

</details>

<a id="验证进度--what-has-been-checked"></a>

在满足环境要求的系统上，用 `python3 -BEsS -m unittest discover -s tests -v` 运行完整测试。示例使用脚本复核和合成数据，真实项目中的效率和成本变化尚未测量。

## 这套账本可以检验什么问题

**同一道题，普通模型能否靠改进工作方法缩小与强模型的差距？** 比如给两种模型同一段课程素材、相同的工具权限和预算，要求学生至少有五秒思考时间。先让两种模型按原方法完成任务，再让普通模型先列检查项、逐条自查并返工。让独立评审在不知道版本来源的情况下按同一套标准打分。比较改进前后的合格率差距，同时计算每次合格交付的完整成本。

以上是实验设计。这里的示例使用虚构记录，尚未开展模型对照或测量真实项目成本。

## 引用

按 [CITATION.cff](CITATION.cff) 附上发布标签或 `git rev-parse HEAD` 的提交号。报告对照结果时，写明验收条件、尝试数、合格数和成本覆盖范围，链接实际运行的[示例版本](cross_project.py)。
