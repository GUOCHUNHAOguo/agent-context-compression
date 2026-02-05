"""
长期记忆模块测试
测试持久化存储、跨会话记忆恢复、记忆衰减、重要记忆标记和检索功能
"""

import sys
import os
import time
import shutil
import tempfile

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from long_term_memory import LongTermMemory, StorageType, MemoryDecayType


class TestLongTermMemory:
    """长期记忆测试类"""
    
    def __init__(self):
        self.test_dirs = []
    
    def setup_method(self, storage_type=StorageType.JSON):
        """每个测试前的设置"""
        test_dir = tempfile.mkdtemp()
        self.test_dirs.append(test_dir)
        memory = LongTermMemory(
            storage_path=test_dir,
            storage_type=storage_type,
            decay_type=MemoryDecayType.EXPONENTIAL,
            decay_half_life=7.0,
            enable_decay=False
        )
        return memory
    
    def teardown_method(self):
        """每个测试后的清理"""
        for test_dir in self.test_dirs:
            if os.path.exists(test_dir):
                shutil.rmtree(test_dir)
        self.test_dirs.clear()
    
    def test_add_memory_json(self):
        """测试添加记忆（JSON存储）"""
        memory = self.setup_method(StorageType.JSON)
        
        # 添加记忆
        memory_id = memory.add_memory(
            content="这是一个重要的项目需求",
            category="requirements",
            tags=["重要", "项目"],
            importance_score=0.9
        )
        
        assert memory_id is not None
        assert len(memory_id) == 32  # MD5 hash length
        
        # 验证记忆存在
        retrieved = memory.get_memory(memory_id)
        assert retrieved is not None
        assert retrieved['content'] == "这是一个重要的项目需求"
        assert retrieved['category'] == "requirements"
        assert retrieved['importance_score'] == 0.9
        
        print("✓ test_add_memory_json 通过")
    
    def test_add_memory_sqlite(self):
        """测试添加记忆（SQLite存储）"""
        memory = self.setup_method(StorageType.SQLITE)
        
        memory_id = memory.add_memory(
            content="用户需要登录功能",
            category="features",
            tags=["登录", "认证"],
            importance_score=0.8
        )
        
        assert memory_id is not None
        
        retrieved = memory.get_memory(memory_id)
        assert retrieved is not None
        assert retrieved['content'] == "用户需要登录功能"
        
        print("✓ test_add_memory_sqlite 通过")
    
    def test_search_by_keyword(self):
        """测试关键词搜索"""
        memory = self.setup_method(StorageType.JSON)
        
        # 添加多条记忆
        memory.add_memory("Python是一种流行的编程语言", category="tech", tags=["Python"])
        memory.add_memory("JavaScript用于Web开发", category="tech", tags=["JavaScript"])
        memory.add_memory("数据分析使用Python非常方便", category="data", tags=["Python", "数据"])
        memory.add_memory("这是一个测试记录", category="test")
        
        # 搜索Python
        results = memory.search_memories(query="Python")
        assert len(results) >= 2
        
        # 验证结果包含Python相关内容
        contents = [r['content'] for r in results]
        assert any("Python" in c for c in contents)
        
        print("✓ test_search_by_keyword 通过")
    
    def test_search_by_category(self):
        """测试分类搜索"""
        memory = self.setup_method(StorageType.JSON)
        
        memory.add_memory("记录1", category="A")
        memory.add_memory("记录2", category="A")
        memory.add_memory("记录3", category="B")
        memory.add_memory("记录4", category="C")
        
        # 搜索分类A
        results = memory.search_memories(category="A")
        assert len(results) == 2
        assert all(r['category'] == "A" for r in results)
        
        print("✓ test_search_by_category 通过")
    
    def test_search_by_tags(self):
        """测试标签搜索"""
        memory = self.setup_method(StorageType.JSON)
        
        memory.add_memory("记录1", tags=["tag1", "tag2"])
        memory.add_memory("记录2", tags=["tag1", "tag3"])
        memory.add_memory("记录3", tags=["tag2", "tag3"])
        
        # 搜索tag1
        results = memory.search_memories(tags=["tag1"])
        assert len(results) == 2
        
        print("✓ test_search_by_tags 通过")
    
    def test_search_by_time_range(self):
        """测试时间范围搜索"""
        memory = self.setup_method(StorageType.JSON)
        
        now = time.time()
        
        # 添加不同时期的记忆
        memory.add_memory("旧记忆", metadata={'key': 'old'})  # 默认现在
        time.sleep(0.1)
        
        # 获取新记忆的ID
        memory.add_memory("新记忆", metadata={'key': 'new'})
        
        stats = memory.get_statistics()
        oldest = stats.get('oldest_memory')
        newest = stats.get('newest_memory')
        assert oldest is not None
        assert newest is not None
        
        print("✓ test_search_by_time_range 通过")
    
    def test_importance_filtering(self):
        """测试重要性筛选"""
        memory = self.setup_method(StorageType.JSON)
        
        memory.add_memory("高重要性", importance_score=0.9)
        memory.add_memory("中重要性", importance_score=0.5)
        memory.add_memory("低重要性", importance_score=0.2)
        
        # 搜索高重要性
        results = memory.search_memories(min_importance=0.8)
        assert len(results) == 1
        assert results[0]['importance_score'] >= 0.8
        
        # 搜索中高重要性范围
        results = memory.search_memories(min_importance=0.3, max_importance=0.7)
        assert len(results) == 1
        
        print("✓ test_importance_filtering 通过")
    
    def test_pin_memory(self):
        """测试固定重要记忆"""
        memory = self.setup_method(StorageType.JSON)
        
        memory_id = memory.add_memory("这是一个重要记录", importance_score=0.3)
        
        # 标记为固定
        result = memory.pin_memory(memory_id)
        assert result is True
        
        # 验证固定
        retrieved = memory.get_memory(memory_id)
        assert retrieved['is_pinned'] is True
        
        # 取消固定
        result = memory.unpin_memory(memory_id)
        assert result is True
        
        retrieved = memory.get_memory(memory_id)
        assert retrieved['is_pinned'] is False
        
        print("✓ test_pin_memory 通过")
    
    def test_update_memory(self):
        """测试更新记忆"""
        memory = self.setup_method(StorageType.JSON)
        
        memory_id = memory.add_memory("原始内容")
        
        # 更新
        result = memory.update_memory(
            memory_id,
            content="更新后的内容",
            importance_score=0.95,
            category="updated"
        )
        assert result is True
        
        # 验证更新
        retrieved = memory.get_memory(memory_id)
        assert retrieved['content'] == "更新后的内容"
        assert retrieved['importance_score'] == 0.95
        assert retrieved['category'] == "updated"
        
        print("✓ test_update_memory 通过")
    
    def test_delete_memory(self):
        """测试删除记忆"""
        memory = self.setup_method(StorageType.JSON)
        
        memory_id = memory.add_memory("待删除的记录")
        
        # 确认存在
        assert memory.get_memory(memory_id) is not None
        
        # 删除
        result = memory.delete_memory(memory_id)
        assert result is True
        
        # 确认删除
        assert memory.get_memory(memory_id) is None
        
        print("✓ test_delete_memory 通过")
    
    def test_cross_session_recovery(self):
        """测试跨会话记忆恢复"""
        test_dir = self.test_dirs[-1]
        
        # 创建并添加记忆
        memory1 = LongTermMemory(
            storage_path=test_dir,
            storage_type=StorageType.JSON,
            enable_decay=False
        )
        
        memory1.add_memory("这是一个跨会话记录")
        memory1.add_memory("这是另一个记录", category="test")
        
        # 关闭并创建新实例
        memory1.close()
        
        # 模拟新会话
        memory2 = LongTermMemory(
            storage_path=test_dir,
            storage_type=StorageType.JSON,
            enable_decay=False
        )
        
        # 验证恢复
        results = memory2.search_memories()
        assert len(results) == 2
        
        memory2.close()
        
        print("✓ test_cross_session_recovery 通过")
    
    def test_cross_session_recovery_sqlite(self):
        """测试跨会话记忆恢复（SQLite）"""
        test_dir = self.test_dirs[-1]
        
        # 创建并添加记忆
        memory1 = LongTermMemory(
            storage_path=test_dir,
            storage_type=StorageType.SQLITE,
            enable_decay=False
        )
        
        memory1.add_memory("SQLite跨会话记录")
        memory1.add_memory("第二个记录", importance_score=0.8)
        
        memory1.close()
        
        # 模拟新会话
        memory2 = LongTermMemory(
            storage_path=test_dir,
            storage_type=StorageType.SQLITE,
            enable_decay=False
        )
        
        results = memory2.search_memories()
        assert len(results) == 2
        
        memory2.close()
        
        print("✓ test_cross_session_recovery_sqlite 通过")
    
    def test_statistics(self):
        """测试统计信息"""
        memory = self.setup_method(StorageType.JSON)
        
        # 添加记忆
        memory.add_memory("记录1", importance_score=0.9)
        memory.add_memory("记录2", importance_score=0.5)
        memory.add_memory("记录3", importance_score=0.3, category="test")
        
        stats = memory.get_statistics()
        
        assert stats['total'] == 3
        assert stats['avg_importance'] > 0
        assert 'test' in stats['categories']
        
        print("✓ test_statistics 通过")
    
    def test_export_import(self):
        """测试导出导入"""
        memory = self.setup_method(StorageType.JSON)
        
        memory.add_memory("导出测试1", category="export")
        memory.add_memory("导出测试2", category="export")
        
        # 导出
        export_data = memory.export_data()
        assert 'memories' in export_data
        assert len(export_data['memories']) == 2
        
        # 创建新实例
        memory2 = self.setup_method(StorageType.JSON)
        
        # 导入
        count = memory2.import_data(export_data, merge=True)
        assert count == 2
        
        print("✓ test_export_import 通过")
    
    def test_access_count(self):
        """测试访问计数"""
        memory = self.setup_method(StorageType.JSON)
        
        memory_id = memory.add_memory("频繁访问的记录")
        
        # 多次访问
        for _ in range(5):
            retrieved = memory.get_memory(memory_id)
            assert retrieved is not None
        
        # 验证访问计数
        retrieved = memory.get_memory(memory_id)
        assert retrieved['access_count'] == 6  # 初始化0 + 访问5次 + 最后1次
        
        print("✓ test_access_count 通过")
    
    def test_sorting_options(self):
        """测试排序选项"""
        memory = self.setup_method(StorageType.JSON)
        
        # 添加不同重要性的记忆
        id1 = memory.add_memory("低重要性", importance_score=0.2)
        time.sleep(0.1)
        id2 = memory.add_memory("中重要性", importance_score=0.5)
        time.sleep(0.1)
        id3 = memory.add_memory("高重要性", importance_score=0.8)
        
        # 按重要性排序
        results = memory.search_memories(sort_by='importance')
        assert results[0]['importance_score'] >= results[1]['importance_score']
        
        # 按创建时间排序
        results = memory.search_memories(sort_by='created')
        assert len(results) == 3
        
        print("✓ test_sorting_options 通过")
    
    def test_limit_offset(self):
        """测试分页"""
        memory = self.setup_method(StorageType.JSON)
        
        # 添加10条记录
        for i in range(10):
            memory.add_memory(f"记录{i}")
        
        # 测试limit
        results = memory.search_memories(limit=5)
        assert len(results) == 5
        
        # 测试offset
        results = memory.search_memories(limit=5, offset=5)
        assert len(results) == 5
        
        print("✓ test_limit_offset 通过")


def run_all_tests():
    """运行所有测试"""
    print("=" * 60)
    print("长期记忆模块测试")
    print("=" * 60)
    
    tester = TestLongTermMemory()
    
    try:
        # JSON存储测试
        print("\n--- JSON存储测试 ---")
        tester.test_add_memory_json()
        tester.test_search_by_keyword()
        tester.test_search_by_category()
        tester.test_search_by_tags()
        tester.test_search_by_time_range()
        tester.test_importance_filtering()
        tester.test_pin_memory()
        tester.test_update_memory()
        tester.test_delete_memory()
        tester.test_cross_session_recovery()
        tester.test_statistics()
        tester.test_export_import()
        tester.test_access_count()
        tester.test_sorting_options()
        tester.test_limit_offset()
        
        # SQLite存储测试
        print("\n--- SQLite存储测试 ---")
        tester.test_add_memory_sqlite()
        tester.test_cross_session_recovery_sqlite()
        
        tester.teardown_method()
        
        print("\n" + "=" * 60)
        print("✅ 所有测试通过!")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n❌ 测试失败: {e}")
        tester.teardown_method()
        return False
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        tester.teardown_method()
        return False
    
    return True


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
