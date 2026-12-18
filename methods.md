# 执行核验与局限

## 研究对象

[论文第 4.1 节](https://arxiv.org/html/2503.03777v1#S4.SS1)描述 Ubuntu 服务器、AMD 7995WX、512 GB 内存，以及用 cgroup 和 CPU 亲和性模拟资源受限环境的方法。论文还单独考察锁页与张量保留策略。这里仅验证同一上游二进制中同步读取与单线程预取的差别。未限制整机内存，未重建论文的全部消融，未测手机或 AMD GPU 性能。

## 主机和代码

原生 Linux 7.0.0-43-generic，systemd-detect-virt 回报 none。Ryzen 5 5600，6 核 12 线程，使用 0–5 六个不同物理核，计算线程 4。rocm-smi 确认 RX 9070 GRE。RAM 39 GiB，预检时可用 37 GiB，mlock 软限制 5,119,240 KiB。系统盘为 238.5 GiB 非旋转 SATA SSD，/dev/sda3 的 ext4 本地挂载，启动时可用约 42 GiB。NVMe 上的 NTFS 分区未挂载。未改驱动、调频、权限或全局缓存策略。预检发现已有低占用的 llama-server，未干预，无法排除后台负载。

固定 [MarmotTech/FlexInfer 20084147](https://github.com/MarmotTech/FlexInfer/tree/20084147b094aaf4f948303162934c862fcfc605)。CMake 3.28.3、GCC 13.3、Release、GGML_NATIVE=ON，关闭 OpenMP、LLAMAFILE、CUDA、HIPBLAS、Vulkan。编译并行数 8。flexinfer-bench 映射 libllama-prefetch 和 libggml-prefetch，llama-bench 映射对应普通库。每次启动请求 -ngl 0，结合实际映射、模型加载日志及两行 JSON 的后端字段核验。没有可用于推断 GPU 放置的信息。

## 权重和读路径

原 Q4_K_M 为 GGUF v3，llama 28 层，GPT-2 BPE 容器、llama-bpe 预分词、128256 词、BOS 128000。255 个原始张量起点均未按 4096 B 对齐。隔离副本的数据区起点从 7,837,888 改为 7,839,744 B，实际重排、补齐和比较后全部起点对齐。rope_freqs 与 token_embd 的逻辑尺寸仍不整除 4096。读取时 ggml/src/ggml.c 的 ggml_flexinfer_get_aligned_read_size 检查目标地址、偏移与可用分配空间，再按向上取整长度 pread。首个嵌入读为偏移 7,856,128、长度 323,207,168 B，逻辑负载为 323,205,120 B。

src/llama.cpp 1757 附近的日志先于 open，单凭该行不足以确认成功。计时组另取可见模型 fd 的八进制 flags，核对 O_DIRECT 位及 /proc 读取量。open 失败会抛错，read_raw_aligned_fallback 使用对齐中转缓冲，仍为直接 I/O。独立诊断 trace0/1 采用 pp1、tg1、-am 1.5。针对权重的 637 与 639 次 pread64 均匹配重排表的偏移、补齐长度及完整返回值。未看到需要中转的异常权重请求，无法仅凭系统调用排除内部等价复制。跟踪进程的父进程身份不等于受测进程身份，其耗时、采样和内存不并入正式组。

同步诊断中主线程和两批计算线程均有权重读。预取诊断中主线程读取 1,160,376,320 B，单个工作线程读取 4,705,837,056 B。两次诊断的 255 个唯一文件偏移中，118 个块内张量偏移有至少四次读取。预取另多取两个张量。加载日志的 283 是 src/llama.cpp 在筛选保留集合之前计数的张量对象数，含共享嵌入和跨层重复的 rope_freqs。它在完全驻留时仍显示 283。ggml/src/ggml.c 20049–20100 附近对释放、等待、同步读取均有节点数大于 900 的条件。本轮每次正式进程有 7 次 902 节点计算图记录。mlock 返回值在上游未检查，报告另列 VmLck 采样峰值。

## 试跑如何改变设计

- 原版 -am 2 的两种设置都在 blk.27.ffn_gate.weight 分配时中止，需要 14,155,776 B，剩余 8,036,352 B。-am 1 也分配失败。其有效预算约 0.717 GiB，小于初始锁页估算 0.602 加流式缓冲估算 0.158，size_t 减法回绕与日志中约 172 亿 GiB 剩余量一致。代码把共享嵌入作为两个对象，而最低窗口依据文件张量计算。混合量化的 FFN 大小也不统一。尚未分别隔离这些因素的贡献。
- -am 4 可运行，release_after_use=false，不能验证预取增益。额外试过同架构的 Q8_0，同步加载成功。最终选择原版可用的两个 Q4_K_M 窗口。部分探索进程与 Q8 准备或试跑重叠，完全排除在配对比较之外。没有尝试把中止、驻留、其他量化或跟踪计时作为替代样本。
- 起初考虑 pp16、tg16 和两次内部重复。低成本 pp2、tg2 探路已观察整进程约 7–9 GB。按完整 pp 预热、一次 tg 预热和逐图流式读量推算，长方案约需每进程 43–63 GB。改用 pp4、tg4、一次内部重复，预估每进程 9.4–12.5 GB，正式组约 220 GB。未增加多线程档位。
- 请求上下文为 4、batch 和 ubatch 为 64，运行库将三个值调整到 32。规划使用 4 个位置的 KV 估算约 0.4 MiB，实际每个上下文 KV 为 3.50 MiB。-am 0.5 低于窗口加保留量的门槛，被调至约 0.772 GiB。-am 1.5 经扣减为约 1.216 GiB。上游以 2³⁰ 换算并打印 GB，报告统一用 GiB。二者均非 RSS 硬上限。
- 合成输入由 tokens.py 在目标机按源码顺序重放，验证默认 rand 序列等于 srand(1)，未在计时进程逐 token 插桩。每个进程一次模型加载，两套上下文。日志 -v 仅用于上游规划和运行配置，计时组没有 strace 或外部 profiler。哈希预读会影响页面缓存，尤其是 mmap。没有真实冷缓存试验。
- 固定文本为 `The capital of France is`，上下文 128，seed 请求 42，temp 0，生成 5 个 token。四组输出均与 llama-cli 逐字节相同，正文为 ` Paris. The capital of`，无首个分歧。common/sampling.cpp 选择 greedy，src/llama-sampling.cpp 的 seed 查询仅对随机采样器返回实际种子，故日志 4294967295 是默认哨兵。CLI 的上下文与规划不同，单个短文本仅支持有限一致性，不能证明计时进程或任意输入的输出正确。
