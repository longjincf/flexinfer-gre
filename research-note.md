# When does one prefetch thread help FlexInfer?

**A CPU-only Linux replication of one mechanism** · 18 December 2026

On a Ryzen 5 5600 with local SATA SSD storage, one prefetch thread showed a small, more consistent gain at the wider weight budget. Under the tighter budget, the middle half of paired ratios straddled parity. Neither budget produced a win in every block.

| Effective weight budget | Sync median (tok/s) | Prefetch median (tok/s) | Median paired ratio [Q1, Q3] | Wins |
|---|---:|---:|---:|---:|
| 0.772 GiB | 0.2010 | 0.2040 | 1.017 [0.966, 1.022] | 3/5 |
| 1.216 GiB | 0.2718 | 0.2904 | 1.029 [1.016, 1.072] | 4/5 |

**Design.** We ran the unmodified [FlexInfer artifact](https://github.com/MarmotTech/FlexInfer/tree/20084147b094aaf4f948303162934c862fcfc605) on native Linux with four inference threads and zero GPU layers. A lossless GGUF repack aligned all 255 tensor offsets of Llama 3.2 3B Instruct Q4_K_M. Five randomized blocks each contained two synchronized budget comparisons and an unconstrained mmap reference. Each process ran separate four-token prompt and decode tests after warm-up. Ratios divide threaded by synchronous decode throughput within blocks.

**Execution.** All 25 formal processes passed identity and execution checks. Within budgets, observed locked memory matched. Median peak RSS rose by 38.8 and 26.2 MiB with prefetching. Independent system-call traces at the wider budget confirmed direct reads by compute threads in synchronous mode and one dedicated reader in threaded mode. Four short greedy CLI outputs matched the reference byte for byte. Three exploratory allocation failures remain archived.

**Interpretation.** A wider budget reduced whole-process reads from approximately 12.4 to 9.4 GB. This association was larger than the observed threading effect. Five pairs and short decode runs cannot establish a crossover point or isolate scheduling costs. The mmap reference benefited from potentially cached pages. This study imposed no cgroup memory cap and reproduces only one comparison motivated by [Du et al.](https://arxiv.org/abs/2503.03777). It makes no mobile or GPU performance claim.

**Next experiment.** Increase decode length and independent repetitions on the same host, then separately measure read completion and compute waits to distinguish overlap from storage and scheduling variability.
