# Constructor Lab 中文指南

**我们做 Constructor Lab，想验证普通模型能否靠更好的任务拆分、工具和复查，在同类任务上交出接近强模型的成果。** 单次调用便宜，算上返工和复查还省不省？开发者需要在相同质量标准下比较两种做法。

**今天可以用它在本机比较两种做法的合格率和每项合格成果的成本。** 用自己的工具完成同一批任务，Lab 将每次尝试和评审对上具体版本，算入失败与重试。费用没记全就标为未知。

[English](README.md) · [跨项目示例](cross_project.py) · [记录和计费逻辑](lab/store.py) · [命令入口](lab/__main__.py) · [MIT 许可证](LICENSE) · [看两项结果](#两个项目怎么选做法)

## 两个项目怎么选做法

| 项目 | 要比较的做法 | 同一批任务的结果 |
| --- | --- | --- |
| [视频工坊](https://video.morain.xin/) | [接单流程](https://github.com/lilinping/auto-video-website)能否识别「不要批量」？ | 本地重放七条需求，修正规则后，单片误判从 **2/6 降至 0/6**，另一条批量需求两次都分对了。 |
| [Codex Doctor](https://github.com/lilinping/codex-latency-doctor) | [12 月 30 日的对照](https://github.com/lilinping/codex-latency-doctor/blob/main/GUIDE.zh-CN.md#measurements)比较重发要求与只发变化。 | 共 16 轮，两种做法分别有 **4/4** 份交付合格，只发变化的两批未缓存输入分别少了 **5.69%**、**5.97%**。 |

这两项对照分别验证了分类规则和输入方式。普通模型能否追上强模型、实际费用能降多少，仍需用同题模型对照验证。

| 想弄清什么 | Lab 怎么帮你 |
| --- | --- |
| 哪种做法交出的成果更好？ | 两组做同一批任务，独立评审按相同标准逐版验收，再比较合格任务的比例。 |
| 便宜的模型来回返工，还省钱吗 | 把失败、返工、评审的成本都算进去，再看每项合格成果要花多少钱。费用没记全就标为未知。 |
| 同一条验收结果收到两遍，会多算吗 | 每项任务只计一次。两份评审结论冲突时，先标出分歧，等人复核。 |

### Codex Doctor 的输入量怎么算

下表每格是两份合格交付的平均值，每份都包括首轮核对六条记录和续聊缩减到五条的输入。

| 每份合格交付的未缓存输入 token | 重发完整要求 | 只发变更 | 减少 |
| --- | ---: | ---: | ---: |
| 第一批 | 3,981.5 | 3,755 | 5.69% |
| 复测 | 3,935 | 3,700 | 5.97% |

确认原对话仍保留规则时，只发变更能减少未缓存输入。四组配对里两组更快、两组更慢，实际扣费未知。拿不准原要求还在不在，就发完整内容。

<a id="examples-and-implementation-guide--双语详细说明"></a>
<a id="一个视频例子--a-lesson-example"></a>
<a id="试着验一次--try-a-review"></a>
<a id="只试单文件--try-the-single-file-example"></a>
<a id="运行核心代码--run-the-core"></a>
<a id="想做什么--the-idea"></a>
<a id="如何复用--how-to-adapt-it"></a>
<a id="mixed-evidence-is-not-a-verdict--部分有证据不等于已验收"></a>
<a id="核对重发--verify-a-retry"></a>
<a id="验证进度--what-has-been-checked"></a>

## 在完整仓库运行账本

从仓库根目录运行[跨项目检查](cross_project.py)，需要 Python 3.9 或更高版本，只用标准库。

```sh
python3 -BEsS cross_project.py
```

内置测试记录只用来检查计算逻辑。末行应显示 `3 attempts, 1 qualified task, cost per qualified task: unknown`，即三次尝试、一项合格，单位成本未知。

## 怎样接入自己的项目

1. 用 [`Store.add_task`](lab/store.py) 定义目标和有顺序的验收条件。每次尝试分别用 `start_run` 和 `finish_run` 记录，保留对应的产物版本及失败记录。
2. 用 `log_cost` 记录投入。由独立复核者通过 `review` 按原顺序逐项判定。账本保存复核者姓名和判定依据，身份由团队核实。
3. 用 `summary` 查看尝试数、合格任务数和缺失的费用。这里的合格率只统计有运行记录的任务。保留最初的任务清单，另列尚未开工的任务，按同一标准验收后再比较。

### 什么时候能比较成本？

把失败、重试、监督、复核和维护都计入成本，除以验收通过的不同任务数。同一任务的两个版本通过，也只算一项。

模型和工具的实付费用与估算分开记，人工时间按小时费率折算。只要缺成本类别或价格、仍有尝试没结束、还没有任务通过，或待审结果可能改变合格数，`full_cost_per_qualified_task_usd` 就保持 `null`。

### 验收和重复记录

用 `store.artifact_coverage(run_id)` 检查每项要求的证据和产物版本。缺失、冲突或版本不符时保留待核状态。证据齐全后仍由独立评审逐项判断。参见[验收测试](tests/test_ledger.py)、[重发处理](lab/receipt_replay.py)、[事务记录](lab/longitudinal.py)和[重复及冲突测试](tests/test_receipt_replay.py)。

## 这套账本可以检验什么问题

要比较普通模型和强模型，先固定任务、工具、预算、重试上限和可接受的质量差距。让两种模型各按原方法做一遍，再让普通模型用改进方法做同一批任务。请评审在不知道模型和做法的情况下打分，按全部分配的任务比较合格率和单位成本，单列失败、未运行和待审项。

## 引用

按 [CITATION.cff](CITATION.cff) 附上发布标签或 `git rev-parse HEAD` 的提交号。报告对照结果时，写明验收条件、尝试数、合格数和成本覆盖范围，链接实际运行的[示例版本](cross_project.py)。
