"""
单元测试
"""

import sys
import os

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from compression import ContextCompressor
from importance import ImportanceScorer
from summarizer import Summarizer
from memory import MemoryManager


def test_importance_scorer():
    """测试重要性评分"""
    scorer = ImportanceScorer()
    
    # 测试基本评分
    text1 = "这是一个重要的需求，必须立即实现。"
    score1 = scorer.score(text1)
    assert 0 <= score1 <= 1
    assert score1 > 0.5  # 包含重要关键词
    
    # 测试问题评分
    text2 = "如何实现这个功能？"
    score2 = scorer.score(text2)
    assert score2 > 0.5  # 包含问题
    
    print(f"✓ ImportanceScorer 测试通过")


def test_summarizer():
    """测试摘要生成"""
    summarizer = Summarizer()
    
    texts = [
        "用户想要开发一个Web应用。",
        "需要支持用户注册和登录功能。",
        "系统应该能够处理高并发请求。"
    ]
    
    summary = summarizer.summarize(texts)
    assert isinstance(summary, str)
    assert len(summary) > 0
    
    # 测试行动项提取
    actions = summarizer.extract_action_items(
        "我们需要实现用户认证功能。"
    )
    assert len(actions) > 0
    
    print(f"✓ Summarizer 测试通过")


def test_compressor():
    """测试压缩器"""
    compressor = ContextCompressor(max_tokens=500)
    
    contexts = [
        {'content': '上下文1', 'importance_score': 0.8},
        {'content': '上下文2', 'importance_score': 0.5},
        {'content': '上下文3', 'importance_score': 0.9},
        {'content': '上下文4', 'importance_score': 0.3},
    ]
    
    # 测试重要性排序
    result = compressor.compress(contexts, strategy='importance')
    assert len(result) <= 4
    
    # 测试滑动窗口
    result = compressor.compress(contexts, strategy='sliding_window')
    assert len(result) <= 10
    
    print(f"✓ ContextCompressor 测试通过")


def test_memory_manager():
    """测试记忆管理器"""
    manager = MemoryManager()
    
    # 添加上下文
    manager.add_context("用户想要一个电商网站")
    manager.add_context("需要购物车和支付功能")
    manager.add_context("这是一个重要的bug，必须立即修复", 
                        metadata={'type': 'bug'})
    
    assert len(manager.contexts) == 3
    
    # 测试压缩
    compressed = manager.get_compressed_context()
    assert isinstance(compressed, list)
    
    # 测试查询
    results = manager.query("功能", top_k=2)
    assert len(results) <= 2
    
    # 测试统计
    stats = manager.get_statistics()
    assert stats['total_contexts'] == 3
    
    print(f"✓ MemoryManager 测试通过")


def test_full_workflow():
    """完整工作流测试"""
    # 初始化
    scorer = ImportanceScorer()
    summarizer = Summarizer()
    compressor = ContextCompressor()
    manager = MemoryManager(compressor, summarizer, scorer)
    
    # 模拟对话
    conversation = [
        "我想开发一个人工智能助手。",
        "需要支持自然语言理解和生成。",
        "这是一个关键需求，必须仔细设计。",
        "系统架构应该如何设计？",
        "建议使用Transformer模型。"
    ]
    
    for i, text in enumerate(conversation):
        manager.add_context(text, metadata={'turn': i})
    
    # 生成摘要
    summary = manager.get_summary()
    assert 'summary' in summary
    assert 'key_points' in summary
    
    # 压缩上下文
    compressed = manager.get_compressed_context(query="架构")
    assert isinstance(compressed, list)
    
    # 查询相关
    relevant = manager.query("模型", top_k=3)
    assert isinstance(relevant, list)
    
    print(f"✓ Full Workflow 测试通过")


if __name__ == '__main__':
    test_importance_scorer()
    test_summarizer()
    test_compressor()
    test_memory_manager()
    test_full_workflow()
    print("\n✅ 所有测试通过!")
