# FlexInfer on a Ryzen 5 5600

单台 Linux 机器上的 CPU、内存与本地 SATA SSD 局部复现。显卡仅作主机身份标记。见 [报告](report.md)、[英文研究笔记](research-note.md)、[计划](plan.json)、[执行核验](methods.md) 和 [汇总](summary.csv)。

## 实验边界

- [Du 等的论文](https://arxiv.org/html/2503.03777v1)讨论异步预取、平衡锁页和张量保留。这里只改变同一 FlexInfer 构建的请求预取线程数。独立 mmap 参考没有该预算限制。
- [MarmotTech 上游](https://github.com/MarmotTech/FlexInfer/tree/20084147b094aaf4f948303162934c862fcfc605) 的 README、docs/artifact.md、docs/benchmark.md 和 build-host.sh 对应本次版本。上游分叉基点 c7499c557 与 GTC 的 99f3dc3 分开。本地经 git bundle 传给目标机，在新克隆内运行构建。build-host.sh 会删除当前目录的 host 和 build-host。
- 只读参考 Documents/GapToCUDA@7b87870a4f7de5b6650c01ca9d94293c216659cf 的 explore/017.0.1-Mac与9070GRE开工预检及冻结执行单.md 和 bench/paper017/run_9070_e2.sh 的连接、设备预检和固定提交方法。未执行其 GPU 脚本。Documents/PCV@ad61021dc6c837811f1361a5ef5433e8dd433da1 的 [check.py](https://github.com/longjincf/PCV/blob/ad61021dc6c837811f1361a5ef5433e8dd433da1/check.py) 只计数历史裁决。本次独立实现请求、进程观察、输出核对和副本故障测试。未用 [GTC 旧结果](https://longjincf.github.io/PCV/gtc/) 填充任何样本。
- 已有 unsloth Llama-3.2-3B-Instruct-GGUF Q4_K_M 本地清单与实算原文件摘要一致，使用者需自行具备模型使用权。没有分发权重。align.py 仅支持这里的 GGUF v3 类型集合，保留词表与所有张量内容，重写偏移表并在每个负载末尾补零，逐一回读验证。原始目录无写入。没有原始 checkpoint，未执行 scripts/convert-hf-models.sh 中会挑选第一个匹配 F16 文件的流程。
- 公开交接只含方法、审查过的派生数据、文档和摘要。原始进程日志与本机路径只保存在私有实验目录。归档证明内部一致性，无法证明主机本身可信。

## 从新目录准备

Linux x86-64、Python 3.12 标准库、git、CMake、GCC、strace。在空目录复制脚本，确认 hwmon1/name 为 k10temp，CPU 0–5 对应不同物理核。不要在已有归档内重跑。脚本使用调用者权限，模型路径参数指向自备的相同原件。

```bash
bash probe.sh
bash build.sh
bash prepare.sh "$MODEL"
python3 run.py smoke ref - 2 1
python3 run.py pilot0 2 0 2 1
python3 run.py pilot1 2 1 2 1
```

## 证据口径

raw 下每个独立子目录包含事前 request.json、实际 actual.json、stdout、stderr、result.json 和 samples.json。samples 每项依次是启动后秒数、k10temp 毫摄氏度、六个逻辑核 scaling_cur_freq 千赫兹、VmLck KiB 与线程数、进程 read_bytes。采样约 150 ms，可能漏掉短暂峰值。进程结束后在回收前读取 /proc/PID/io，read_bytes 为内核归因到进程的存储读取字节，包括加载与预热，不能表示设备总线字节。wait4 的 ru_maxrss 为 KiB，ru_majflt 和 ru_minflt 是整进程缺页次数。墙钟包含启动和最多约一个采样周期的收尾，排除事前哈希和冷却。strace 行记录的是跟踪器及子进程范围，不能用作计时样本。

examples/llama-bench/llama-bench.cpp 的 equal_mparams 允许相同参数复用模型，pp 与 tg 分别新建上下文，预热完整 pp 和一次 tg。两者均从位置零开始。test_prompt 和 test_gen 依模型配置首位使用 BOS，余下取 std::rand() 对词表大小取模，tg 每次 decode 后再取一个数。源码未调用 srand，同一 libc 的独立进程从默认种子 1 开始，顺序、预热、长度及重复数必须相同。没有把两行拼成请求，也没有逐 token 延迟、TTFT、p99 或冷缓存估计。

## 本轮其他诊断与正式命令

在同一个新目录中执行。首轮 smoke、pilot0、pilot1 使用 run_initial.py，后来打开 /proc/PID/io 的时点移到进程存活时，保留描述符到退出后读取。前三项的最终 read_bytes 留空。Q8 仅用于原版分配器诊断，复跑完整准备过程需另行提供相同 Q8 原件。各个 run_id 的 request.json 是本地执行命令的权威记录。

```bash
python3 run.py p4 4 0 2 1
python3 run.py p1 1 0 2 1
python3 run.py p0.5 0.5 0 2 1
python3 run.py p1.5 1.5 0 2 1
python3 align.py "$Q8" q8.gguf > q8offsets.txt
sha256sum "$Q8" q8.gguf >> input.txt
python3 run.py q8a 3.5 0 2 1 bench src q8.gguf
python3 run.py t15 1.5 1 2 1
python3 run.py t05 0.5 1 2 1
for i in 0 1; do python3 run.py trace$i 1.5 $i 1 1 trace; done
python3 trace_audit.py > trace-summary.json
python3 run.py textref ref - 5 1 cli
for a in 1.5 0.5; do
  for i in 0 1; do python3 run.py text${a}_$i $a $i 5 1 cli; done
done
python3 tokens.py > tokens.json
python3 verify.py > gate.txt
test "$(grep -c '^text[01].*,PASS,PASS,PASS,' verdicts.csv)" = 4 && python3 formal.py freeze src 4 0.5 1.5 model.gguf
python3 -u formal.py execute > formal.log 2>&1
```

冻结前检查试跑的权重预算、读取、驻留与四组文本输出。formal.py 专用于本轮固定配置。重新试验应将公开快照的 plan.json 放在其他目录，避免覆盖。输出文件全部相对工作目录。无上游修改，未使用兼容或插桩构建。strace 是单独的外部诊断。trace.py 是初筛，trace_audit.py 会合并 unfinished/resumed 系统调用，并以 offsets.txt 核对每个张量的读取长度。两者有差异时以完整解析为准。

## 离线复核

完整本地目录中运行下列命令，只重建派生文件。verify.py 在临时副本分别删除 stdout 和改变实测二进制摘要。audit_plan.py 另核对冻结摘要、随机顺序、上下文、全进程读块计数和时间间隔。建议 Python 3.12，不要以 -O 关闭断言。

```bash
python3 archive.py check
python3 verify.py
python3 audit_plan.py
python3 evidence.py
python3 trace_audit.py
python3 analyze.py
python3 summarize.py
python3 plots.py
```

公开版可独立重算配对与图表，无法用它重放未公开的原始进程证据。

```bash
python3 replay.py
git diff --exit-code -- pairs.csv summary.csv figure1.svg figure2.svg
```
