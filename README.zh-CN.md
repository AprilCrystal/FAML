# FAML · Fuck Any Markup Language

[English](README.md) · **简体中文**

**Human-unreadable. Machine-inconvenient.**

受够了 TOML、YAML 和 XML？恭喜，你现在有了另一种以 ML 结尾的格式。

FAML 给每个字母编上号。碰到重复文本，就让它引用最近那次出现的位置。
一个字节写错，七个服务连错主机，配置文件依然合法。

## 30 秒制造一起模拟事故

Python 3.11+，零第三方依赖。演示只在内存里改配置，不联网，也不写回文件。

```console
python demo.py
```

| 样品 | 原文件 | FAML | 膨胀系数 | 解码还原 |
| --- | ---: | ---: | ---: | --- |
| [本项目的 pyproject.toml](pyproject.toml) | 335 B | [738 B](examples/pyproject.faml) | 2.20× | 逐字节一致 |
| [七个服务的集群配置](examples/cluster.toml) | 448 B | [466 B](examples/cluster.faml) | 1.04× | 逐字节一致 |

### 雪崩演示

第一行 `host = "cache01.example.org"` 编码后长这样：

```text
8 15 19 20 63 82 63 65 3 1 3 8 5 53 54 77 5 24 1 13 16 12 5 77 15 18 7 65
```

第 4 行存的是 `1:L1S1E28`，第 8 行存的是 `1:L4S1E28`。一路引用到最后一个服务。
直接编辑 **编码后的文件**，把第一行的 `54` 改成 `55`，也就是把字符 `1` 改成 `2`。

```text
One byte changed in line 1: 54 -> 55
Default: cache01.example.org -> cache02.example.org
...
7/7 services redirected. TOML still valid.
Single point of failure. Distributed by design.
```

这是引用链导致的错误传播。改原始 TOML 再重新编码会重新计算引用，没这么刺激。

## 自己试试

```console
python faml.py encode pyproject.toml my.faml
python faml.py decode my.faml restored.toml
python -m unittest -v
```

默认不覆盖已有文件。追加 `--force` 可覆盖目标，但不能原地转换。
编解码器把输入当 UTF-8 文本，保留 BOM、换行风格、空行、注释及文件末尾换行状态。
面向小型配置文件，整文件读入，默认解码上限 400 万个 Unicode 码点。没有校验和或保密能力。

## FAML 1 速查

| 编码 | 含义 |
| --- | --- |
| 1–26 | a–z |
| 27–52 | A–Z |
| 53–62 | 0–9 |
| 63 | 空格 |
| 64–95 | 按 ASCII 顺序排列的标点 |
| `0:96E8` | 其他字符用十六进制 Unicode 码点表示，例如「雨」 |
| `1:L6S3E9` | 复制已解码第 6 行第 3 至 9 个字符，含两端 |

每行的指令用单个 ASCII 空格分隔。行号和列号从 1 开始，按 Unicode 码点计数。
CR、LF 和 CRLF 原样保留。匹配不跨行，可以引用当前行已经解码的部分。

从左到右，若接下来五个字符在上文完整出现过，就选起点最近的一次，向右尽量延伸到不重叠的最长匹配。
即使更早的匹配更长，或者引用更费空间，也坚持就近原则。引用还原的内容可以继续被引用。

**FAQ · 压缩率为什么是负的？** 因为我们优先保证了不可读性。
