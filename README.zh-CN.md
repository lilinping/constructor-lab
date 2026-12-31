# Constructor Lab 中文指南

**同一批任务换两种做法，哪种合格率更高？每份合格成果的成本差多少？** 构造器 Lab 帮你按同一套标准比较。 你用自己的工具做任务。Lab 在本机用 Python 记录每次尝试的版本、评审结论和花费，失败与返工也计入成本。

我们用它查了两件事。[视频工坊](https://video.morain.xin/)改过推荐规则后，还会把单片需求当成批量制作吗？用 [Codex Doctor](https://github.com/lilinping/codex-latency-doctor) 少发重复要求，还能答对吗？[看两项结果](#两个项目怎么选做法)。

[English](README.md) · [课程示例](example.py) · [跨项目示例](cross_project.py) · [记录和计费逻辑](lab/store.py) · [命令入口](lab/__main__.py) · [MIT 许可证](LICENSE)

| 想弄清什么 | Lab 怎么帮你 |
| --- | --- |
| 哪种做法交出的成果更好？ | 两组做同一批任务，独立评审按相同标准逐版验收，再比较合格任务的比例。 |
| 便宜的模型来回返工，还省钱吗 | 把失败、返工、评审的成本都算进去，再看每项合格成果要花多少钱。费用没记全就标为未知。 |
| 同一条验收结果收到两遍，会多算吗 | 每项任务只计一次。两份评审结论冲突时，先标出分歧，等人复核。 |

## 两个项目怎么选做法

**视频工坊该推荐哪项服务？** 在[工坊接单流程](https://github.com/lilinping/auto-video-website)的本地测试里，有条需求写着“不要批量，只做一条咖啡宣传片”，系统却推荐批量服务。评审补上一条识别否定语义的规则后，我们用 Lab 按相同标准复核同一组七条需求。六条单片需求中，**误判从 2/6 降至 0/6**。另一条确实需要批量制作，两次都推荐正确。这次只测了七条需求的分类，没测成交量或模型能力。

**Codex Doctor 续聊时要重发完整要求吗？** Lab 复核了 [Doctor 12 月 30 日的同题实测](https://github.com/lilinping/codex-latency-doctor/blob/main/GUIDE.zh-CN.md#measurements)。每份交付含两轮，先核对六条记录，再缩到五条。共 16 轮，两种做法各有 **4/4 份交付合格**。下表每格都按两份合格交付取平均，首轮和续聊一起算。

| 每份合格交付的未缓存输入 token | 重发完整要求 | 只发变更 | 减少 |
| --- | ---: | ---: | ---: |
| 第一批 | 3,981.5 | 3,755 | 5.69% |
| 复测 | 3,935 | 3,700 | 5.97% |

确认原对话仍保留规则时，只发变更能减少未缓存输入。四组配对里两组更快、两组更慢，实际扣费未知。拿不准原要求还在不在，就发完整内容。

## 一节课什么时候算通过？

一次真实的课堂交接中，教师端和学生端的 18 项内容全部一致。要验收“两端收到的材料是否相同”，这些证据够了。把脱敏结果放进账本，改问“学生学会了吗”，就缺少独立证据，**这 1 项仍待评审**。按程序是否跑完来算，就会提前记成通过。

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

两组先约定相同的验收条件。把**所有尝试的成本**加起来，包括失败、重试、返工、监督、复核和维护，再除以**通过验收的不同任务数**。同一节课即使有两个版本通过，也只算一节。

模型和工具的实付费用与估算分开记，人工时间按小时费率折算。只要缺成本类别或价格、仍有尝试没结束、还没有任务通过，或待审结果可能改变合格数，`full_cost_per_qualified_task_usd` 就保持 `null`。

假设两节课合计花了 6 美元，一节通过，一节待审。两节都通过，平均每节合格课花 3 美元。只有一节通过，这一节就要分摊全部 6 美元。复核前，第二节计入 `tasks_awaiting_qualification`，单位成本保持未知。

<a id="想做什么--the-idea"></a>
<a id="如何复用--how-to-adapt-it"></a>

## 怎样接入自己的项目

1. 用 [`Store.add_task`](lab/store.py) 定义目标和有顺序的验收条件。每次尝试分别用 `start_run` 和 `finish_run` 记录，保留对应的产物版本及失败记录。
2. 用 `log_cost` 记录投入。由独立复核者通过 `review` 按原顺序逐项判定。账本保存复核者姓名和判定依据，身份由团队核实。
3. 用 `summary` 查看尝试数、合格任务数和缺失的费用。这里的合格率只统计有运行记录的任务。保留最初的任务清单，另列尚未开工的任务，按同一标准验收后再比较。

<a id="mixed-evidence-is-not-a-verdict--部分有证据不等于已验收"></a>

### 成片证据能说明什么？

`store.artifact_coverage(run_id)` 对照该次尝试的版本和规则读取证据。比如视频能解码、运动连贯性还没核实，两项状态分别为 `verified` 和 `unknown`。带版本的成片观察可以这样记录。

```python
{"schema": "artifact-check/v1", "observation": "20 frames decoded", "frames": 20}
```

文件送到了，动作是否连贯仍需单独检查。证据必须对应这次交付的版本和具体规则。证据缺失、待定、损坏、互相矛盾或没有版本时，对应项保持未知。原始测量值保留在回执里，数据库读取失败会报错。即使 `all_verified=True`，独立评审仍要逐项给出通过或不通过的布尔值。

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

让普通模型换一种做法，能不能以更低成本交出接近强模型的成果？构造器 Lab 最初想弄清这个问题。下面用剪辑课程说明怎么设计对照。

1. **先定比较条件。** 各组用同一批课程、同样的素材和工具，预算与重试上限相同。先约定能接受多大的质量差距。成片都要能播完、字幕正确，并至少留出五秒答题时间。
2. **只改做法。** 普通模型和强模型各按原方法做一遍。普通模型另做一组同题任务，先列清单，剪完检查答题时间，在相同预算内修订。
3. **让评审盲评。** 隐去模型和做法。各组按通过的课程数除以原先分配的课程总数，每节课最多计一次。失败、未开工和待审分别列出。比较普通模型改进前后与强模型的合格率差距，再看每节合格课的完整成本。

以上是实验设计。这里的示例使用虚构记录，尚未开展模型对照或测量真实项目成本。

## 引用

按 [CITATION.cff](CITATION.cff) 附上发布标签或 `git rev-parse HEAD` 的提交号。报告对照结果时，写明验收条件、尝试数、合格数和成本覆盖范围，链接实际运行的[示例版本](cross_project.py)。
