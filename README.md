# Constructor Lab: an evidence ledger for AI-assisted delivery

**Did the result pass, and what did it cost to get there?** Record goals, versions, attempts and review decisions in a local ledger. Teams can keep their own tools and compare results only when the acceptance standard is the same. A completed build is not necessarily an accepted delivery.

| Question | What the ledger can show |
| --- | --- |
| Did the same request count twice? | A duplicate receipt does not become a new attempt; when two receipts conflict, hold the result for review. |
| Is the result good enough to ship? | Separate a completed attempt from a version that passed the declared criteria. |
| Was it cheaper? | Include failures, rework and review; missing costs or pending qualification block the comparison. |

Run `python3 -BEsS cross_project.py` from the repo root. The two fictional projects show three attempts and one accepted task. Start here if you want to see the workflow without an account or production data. The examples do not measure real productivity or validate an external reviewer. This is a local evidence ledger, not an agent runner or a model.

**Current progress:** the offline model, sample tasks and receipt replay are runnable. **Next:** collect comparable real cases with an independent reviewer before making savings claims.

[中文示例与双语详细说明](#simplified-chinese)

<a id="simplified-chinese"></a>
## Examples and implementation guide · 双语详细说明

**一个本地验收账本，供软件、游戏和内容团队共用。** 先定什么叫通过，再记录每次尝试、独立复核和成本。一个包能打开，不代表学习目标达成；同一任务返工两次，也不能算两份成果。

**A local evidence ledger for software, game and content teams.** Set the acceptance rules first, then record attempts, independent review and cost. A playable build is not necessarily an accepted result, and two attempts are not two deliveries.

```sh
python3 -BEsS cross_project.py
```

[从两个虚构项目上手 / Run two fictional projects](cross_project.py)：软件从失败复核到合格；游戏包已构建、尚未复核。共 3 次尝试、1 项合格；缺成本数据就显示未知。无需联网、账号或真实项目数据。

## 一个视频例子 · A lesson example

**交付了一份文件，还是解决了一个问题？**

**Was a file produced, or was the problem solved?**

一段教学视频顺利导出，字幕也没错，可学生还没看清题目，答案就出现了。只统计“导出成功”，就看不见这个问题。

A lesson video exports and the captions are correct, but the answer appears before the learner can think. Counting successful exports would hide the problem.

**可运行的离线核心：** [查看实现](lab) · [运行入口](lab/__main__.py) · [测试](tests) · [原始许可](LICENSE)

**Runnable offline core:** [Implementation](lab) · [CLI](lab/__main__.py) · [Tests](tests) · [License](LICENSE)

## 想做什么 · The idea

让软件、游戏和内容团队在原来的工具里工作，保留同一条证据链：**目标 → 尝试 → 版本 → 独立验收 → 是否值得复用**。如果一个做法看起来更快，先确认质量标准相同，再算失败、返工、复核、监督和维护。缺记录时不宣称节省。

Keep each project in its own tools. Connect the **goal, attempts, version, independent review and decision to reuse**. Compare methods only at the same quality bar, including failed attempts, rework, review, supervision and maintenance. Missing evidence rules out a savings claim.

## 试着验一次 · Try a review

下面所有角色、版本、数据和结果均为虚构。先定三条规则：① 视频能播到结尾；② 字幕与题目一致；③ 题目完整出现后至少等 **5 秒**才揭晓答案。三项全过才交付。

This is a fictional example. Before editing, agree on three checks: ① playback reaches the end, ② captions match the question and ③ learners have **at least five seconds** after the complete question appears before the answer is shown. All three are required.

| 版本 / Cut | 播放 / Playback | 字幕 / Captions | 题目完整 / Prompt visible | 答案出现 / Reveal |
|---|---|---|---:|---:|
| A | ✓ | ✓ | 00:08 | 00:11 |
| B | ✓ | ✓ | 00:08 | 00:14 |

如果复核员先收到 A，再收到 B，最后又收到**完全相同的 B 回执**，该记几次尝试、几次合格交付？

A reviewer receives A, then B, then an **identical copy of B’s review receipt**. How many attempts and accepted deliveries should count?

<details>
<summary>展开核对 · Check your answer</summary>

**1 个任务，2 次尝试，1 次合格交付。** A 只留了 3 秒，过 2/3；B 留了 6 秒，过 3/3。相同回执重发不加次数。若同一编号给出互相矛盾的结果，先核实，不覆盖原记录。A 仍保留在返工记录中。

**One task, two attempts, one accepted delivery.** A gives three seconds (2/3); B gives six (3/3). A duplicate receipt adds nothing. Conflicting evidence for the same ID calls for review, not replacement. A stays in the rework history.

**还不知道什么？** 这段示例没有学习效果对照，也没有完整投入记录。能说 B 满足这三条标准，不能说学得更好、制作更快或成本更低。

**What remains unknown?** There is no learning-outcome comparison or complete effort record. B meets the three checks. That does not establish better learning, faster production or lower cost.

</details>

## 只试单文件 · Try the single-file example

下载 [example.py](example.py)，在文件所在目录用 Python 3.9 或更高版本运行。只用标准库，不联网，不读项目数据。

Download [example.py](example.py) and run this in its directory with Python 3.9 or later. It uses the standard library, makes no network requests and reads no project data.

```sh
python3 -IBS example.py
```

预期输出 / Expected output:

```text
A: 3s | 2/3
B: 6s | 3/3
回执 / receipts: 3
尝试 / attempts: 2
合格交付 / accepted lessons: 1
```

试着把 `INBOX = (A, B, B)` 改为 `INBOX = (A, B, B._replace(answer_second=10))`。B 的两份报告矛盾，复核前应显示 `HOLD`，合格数回到 0。

Change `INBOX = (A, B, B)` to `INBOX = (A, B, B._replace(answer_second=10))`. The conflicting reports put B on hold. The accepted count returns to zero pending review.

这个示例只判断一节课，每个版本代表一次尝试，多个合格版本也只交付一节课。它使用预先写好的检查结果，不分析真实视频。

The example covers one lesson. Each cut represents one attempt, and multiple passing cuts still deliver only one lesson. It evaluates supplied checks; it does not analyze a video.

## 运行核心代码 · Run the core

下载完整仓库，在仓库根目录执行。需要 Python 3.9+，仅使用标准库。回执重放还需要支持目录锁的 POSIX 文件系统和带 JSON 函数的 SQLite。无需账户、密钥或联网。

Download the complete repository and run these commands from its root. Use Python 3.9+ with the standard library. Receipt replay also requires POSIX directory locks and SQLite JSON functions. No account, key or network access is needed.

```sh
python3 -BEsS -m lab lesson
python3 -BEsS -m unittest discover -s tests -v
```

第一行用[内存账本](lab/store.py)登记示例中同一任务的两次尝试，区分完成和通过。输出中 `reviews` 是 A 失败、B 通过，`attempts` 为 2，`qualified_tasks` 为 1。缺少投入记录时，`full_cost_per_qualified_task_usd` 为 `null`，不是 0。

The first command uses an [in-memory ledger](lab/store.py) to distinguish completion from acceptance. A fails and B passes. Look for two attempts and one qualified task. Without complete records, the cost per qualified task is `null`, not zero.

**费用齐了，验收还没齐。** 假设两节课合计花了 6 美元，一节通过，另一节已完成但待审。此时 `full_cost_usd` 是 `"6"`，`tasks_awaiting_qualification` 是 1，每项合格成本仍为 `null`。第二节通过后是 3 美元；未通过则是 6 美元，失败成本也计算在内。同一任务已有合格版本，其他待审尝试仍计费，但不会再增加合格数。

**All costs recorded, one review outstanding.** Two fictional lessons cost $6 in total. One passed, the other is complete but unreviewed. The total is known, but the cost per qualified lesson stays `null` until review: $3 if the second passes or $6 if it fails. `tasks_awaiting_qualification` counts distinct tasks with a completed attempt awaiting review and no pass yet. Other attempts on an already accepted task still cost money but cannot add a second delivery.

### 核对重发 · Verify a retry

下面的测试独立于教学评分。事件 3 重复了事件 2，又把整份快照重发了一次。运行以下命令，验证[回执重放](lab/receipt_replay.py)不会重复记账。测试结束会自动移除本次临时目录。

This test is separate from lesson scoring. Event 3 repeats event 2. The entire snapshot is then sent twice. Verify that [replay](lab/receipt_replay.py) counts it once. The temporary directory is removed when the test exits.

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

预期输出 / Expected: `1 [3] False`。同一请求号只接受相同字节；结果冲突会被标记为 `held`。回执不是执行许可，也不能替代质量验收。

A request ID binds to the same bytes. Conflicting outcomes for a claim are marked `held`. An acknowledgment grants no execution rights and does not prove quality.

### 如何复用 · How to adapt it

- [尝试与验收 / Attempts and review](lab/store.py) · `add_task` 先约定条件；每次返工新建 `start_run`，用 `finish_run` 记录过程，再按原顺序用 `review` 逐项复核。程序只登记复核人和依据，不验证身份。Set criteria first. Record every retry separately, then review each criterion in order. The software records the reviewer and basis; it does not authenticate the reviewer.
- [成本检查 / Cost checks](tests/test_ledger.py) · 用 `log_cost` 记录每次投入，`summary` 累加所有尝试，同一任务只计一次合格。示例测试中的数字全为虚构。Record each attempt. Summaries include rework without counting a lesson twice. Test values are fictional.
- [回执事务 / Receipt transactions](lab/longitudinal.py) · [并发、重试与冲突测试 / Concurrency, retry and conflict tests](tests/test_receipt_replay.py)。重放只接收合成事件和专用临时目录。Use synthetic events and a dedicated scratch directory only.

### Mixed evidence is not a verdict · 部分有证据，不等于已验收

Use `store.artifact_coverage(run_id)` to read one attempted version against its declared rules.
If a fictional clip decodes but the reviewer cannot judge its motion, the states are `verified, unknown`
even if delivery succeeded. The query combines `artifact` receipts for the exact rule in that attempt,
not delivery receipts or other versions. It expects explicitly versioned evidence, for example
`{"schema": "artifact-check/v1", "observation": "20 frames decoded", "frames": 20}`.
Known measurements remain on their original receipts. Missing, pending, conflicting, malformed or legacy
unversioned evidence stays unknown for the affected rule. The attempt ID binds the version; a namesake
rule or receipt from another attempt or scope does not supply evidence. Conflicts between artifact
sources in one attempt remain unknown. The view neither authenticates sources nor acquires permissions.
If an observation could not be made, record it as pending; a database read failure raises an error.
Even `all_verified=True` cannot qualify a task; independent review still uses Boolean checks.

一段片子能播放、文件也已送达，不代表运动连贯。查询仅看该版本同名判据的成片证据，保留已验证项；
缺失、未定、矛盾、损坏或缺版本的旧回执只让对应项保持未知。原回执和测量值不改写，
送达不能替代成片证据，同名来源冲突不合并为通过；无权观察则待核，数据库读失败会报错。查询不改变复核结果。
以下合成测试不读取真实素材，不联网：

```sh
python3 -BEsS -m unittest discover -s tests -p test_ledger.py -v
```

## 验证进度 · What has been checked

- **已离线复核 / Checked offline**：已复跑上面的虚构示例，验证 5 秒边界、重复回执和矛盾待核。The fictional walkthrough was rerun to check the five-second threshold, duplicate receipts and contradictory reports.
- **尚未证实 / Not established**：跨项目复用是否提高交付质量或降低总成本。Whether reuse across projects improves quality or reduces total cost.
- **下一步 / Next**：在新任务开始前约定验收标准，换一位复核者检查结果，再判断方法是否值得复用。Set criteria before a new task starts and have a separate reviewer check the outcome before recommending reuse.

公开的是可运行的离线核心和合成测试。未包含私有采集器、在线执行、真实项目数据或素材。示例里的复核是脚本模拟，不代表真实人员已经独立验收。

This release contains the working offline core and synthetic tests. It excludes private collectors, online execution, real project data and media. Reviews in the walkthrough are scripted, not independent human sign-off.
