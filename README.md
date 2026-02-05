# Agent Context Compression

智能上下文记忆压缩系统，用于高效管理和压缩对话/任务上下文。

## 功能特性

- **上下文压缩**: 基于 token 数量、重要性、相关性进行智能压缩
- **智能摘要生成**: 自动生成对话/上下文摘要
- **关键信息提取**: 提取最重要的信息点
- **多种压缩策略**:
  - 重要性排序
  - 聚类压缩
  - 滑动窗口
  - 混合策略

## 安装

```bash
pip install -r requirements.txt
```

## 快速开始

```python
from src.compression import ContextCompressor
from src.memory import MemoryManager

# 初始化
compressor = ContextCompressor(max_tokens=4000)
manager = MemoryManager(compressor)

# 添加上下文
manager.add_context("用户想开发一个web应用...")
manager.add_context("需要支持用户认证...")

# 获取压缩后的上下文
compressed = manager.get_compressed_context()
```

## 项目结构

```
agent-context-compression/
├── src/
│   ├── compression.py      # 核心压缩算法
│   ├── summarizer.py        # 智能摘要
│   ├── importance.py        # 重要性评分
│   └── memory.py            # 记忆管理
├── tests/
├── README.md
└── requirements.txt
```

## API 文档

### ContextCompressor

主要压缩类。

```python
compressor = ContextCompressor(
    max_tokens=4000,      # 最大 token 数量
    strategy='hybrid',     # 压缩策略
    preserve_order=True    # 是否保留顺序
)
```

### MemoryManager

记忆管理类。

```python
manager = MemoryManager(compressor)
manager.add_context(content, metadata={})
compressed = manager.get_compressed_context()
```

## 压缩策略

1. **importance**: 基于重要性评分排序
2. **clustering**: 使用聚类算法分组压缩
3. **sliding_window**: 滑动窗口保留最近上下文
4. **hybrid**: 混合策略，综合多种方法

## 许可证

MIT
