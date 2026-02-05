"""
长期记忆模块
提供持久化存储、跨会话记忆恢复、记忆衰减、重要记忆标记和检索功能
"""

import json
import os
import sqlite3
import time
import hashlib
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum
from threading import Lock
import shutil


class StorageType(Enum):
    """存储类型"""
    JSON = "json"
    SQLITE = "sqlite"


class MemoryDecayType(Enum):
    """记忆衰减类型"""
    LINEAR = "linear"       # 线性衰减
    EXPONENTIAL = "exponential"  # 指数衰减
    STEP = "step"           # 阶梯衰减


class LongTermMemory:
    """长期记忆管理器"""
    
    def __init__(
        self,
        storage_path: str = "./memory",
        storage_type: StorageType = StorageType.SQLITE,
        decay_type: MemoryDecayType = MemoryDecayType.EXPONENTIAL,
        decay_half_life: float = 7.0,  # 记忆半衰期（天）
        max_importance_score: float = 1.0,
        enable_decay: bool = True,
        backup_count: int = 5
    ):
        """
        初始化长期记忆管理器
        
        Args:
            storage_path: 存储路径
            storage_type: 存储类型 (JSON/SQLite)
            decay_type: 记忆衰减类型
            decay_half_life: 记忆半衰期（天）
            max_importance_score: 最大重要性评分
            enable_decay: 是否启用记忆衰减
            backup_count: 备份数量
        """
        self.storage_path = storage_path
        self.storage_type = storage_type
        self.decay_type = decay_type
        self.decay_half_life = decay_half_life
        self.max_importance_score = max_importance_score
        self.enable_decay = enable_decay
        self.backup_count = backup_count
        
        self._lock = Lock()
        self._memories: Dict[str, Dict[str, Any]] = {}
        self._last_decay_time = time.time()
        
        # 创建存储目录
        os.makedirs(storage_path, exist_ok=True)
        
        # 初始化存储
        if storage_type == StorageType.JSON:
            self._init_json_storage()
        else:
            self._init_sqlite_storage()
        
        # 恢复跨会话记忆
        self._recover_memories()
    
    def _init_json_storage(self):
        """初始化JSON存储"""
        self.json_file = os.path.join(self.storage_path, "memories.json")
        self.backup_dir = os.path.join(self.storage_path, "backups")
        os.makedirs(self.backup_dir, exist_ok=True)
        
        if not os.path.exists(self.json_file):
            self._save_json()
    
    def _init_sqlite_storage(self):
        """初始化SQLite存储"""
        self.db_file = os.path.join(self.storage_path, "memories.db")
        
        with self._lock:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            # 创建记忆表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    content TEXT NOT NULL,
                    category TEXT,
                    tags TEXT,
                    importance_score REAL DEFAULT 0.5,
                    is_pinned INTEGER DEFAULT 0,
                    access_count INTEGER DEFAULT 0,
                    last_accessed REAL,
                    created_at REAL,
                    updated_at REAL,
                    metadata TEXT
                )
            ''')
            
            # 创建索引
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_category ON memories(category)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_created ON memories(created_at)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_importance ON memories(importance_score)')
            
            conn.commit()
            conn.close()
    
    def _recover_memories(self):
        """恢复跨会话记忆"""
        if self.storage_type == StorageType.JSON:
            self._recover_json()
        else:
            self._recover_sqlite()
    
    def _recover_json(self):
        """从JSON恢复记忆"""
        if not os.path.exists(self.json_file):
            return
        
        try:
            with open(self.json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self._memories = data.get('memories', {})
                self._last_decay_time = data.get('last_decay_time', time.time())
        except (json.JSONDecodeError, IOError):
            # 尝试从备份恢复
            self._restore_from_backup()
    
    def _recover_sqlite(self):
        """从SQLite恢复记忆"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        cursor.execute('SELECT id, content, category, tags, importance_score, is_pinned, access_count, last_accessed, created_at, updated_at, metadata FROM memories')
        
        for row in cursor.fetchall():
            memory_id, content, category, tags, importance, is_pinned, access_count, last_accessed, created_at, updated_at, metadata = row
            
            self._memories[memory_id] = {
                'id': memory_id,
                'content': content,
                'category': category,
                'tags': json.loads(tags) if tags else [],
                'importance_score': importance,
                'is_pinned': bool(is_pinned),
                'access_count': access_count,
                'last_accessed': last_accessed,
                'created_at': created_at,
                'updated_at': updated_at,
                'metadata': json.loads(metadata) if metadata else {}
            }
        
        conn.close()
    
    def _restore_from_backup(self):
        """从备份恢复"""
        if not os.path.exists(self.backup_dir):
            return
        
        # 找到最新的备份
        backups = sorted([
            f for f in os.listdir(self.backup_dir)
            if f.startswith('memories_') and f.endswith('.json')
        ], reverse=True)
        
        if not backups:
            return
        
        latest_backup = os.path.join(self.backup_dir, backups[0])
        try:
            with open(latest_backup, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self._memories = data.get('memories', {})
        except (json.JSONDecodeError, IOError):
            pass
    
    def _backup_json(self):
        """备份JSON文件"""
        if not os.path.exists(self.backup_dir):
            os.makedirs(self.backup_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = os.path.join(self.backup_dir, f"memories_{timestamp}.json")
        
        try:
            shutil.copy2(self.json_file, backup_file)
            
            # 清理旧备份
            backups = sorted([
                f for f in os.listdir(self.backup_dir)
                if f.startswith('memories_') and f.endswith('.json')
            ])
            
            while len(backups) > self.backup_count:
                old_backup = os.path.join(self.backup_dir, backups[0])
                os.remove(old_backup)
                backups.pop(0)
        except (IOError, OSError):
            pass
    
    def _save_json(self):
        """保存JSON文件"""
        with open(self.json_file, 'w', encoding='utf-8') as f:
            json.dump({
                'memories': self._memories,
                'last_decay_time': self._last_decay_time,
                'updated_at': datetime.now().isoformat()
            }, f, ensure_ascii=False, indent=2)
    
    def _save_sqlite(self, memory: Dict[str, Any]):
        """保存到SQLite"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO memories 
            (id, content, category, tags, importance_score, is_pinned, 
             access_count, last_accessed, created_at, updated_at, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            memory['id'],
            memory['content'],
            memory.get('category'),
            json.dumps(memory.get('tags', [])),
            memory['importance_score'],
            int(memory.get('is_pinned', False)),
            memory.get('access_count', 0),
            memory.get('last_accessed'),
            memory.get('created_at', time.time()),
            time.time(),
            json.dumps(memory.get('metadata', {}))
        ))
        
        conn.commit()
        conn.close()
    
    def _generate_id(self, content: str) -> str:
        """生成记忆ID"""
        timestamp = str(time.time())
        return hashlib.md5(f"{timestamp}:{content}".encode()).hexdigest()
    
    def add_memory(
        self,
        content: str,
        category: str = None,
        tags: List[str] = None,
        importance_score: float = None,
        is_pinned: bool = False,
        metadata: Dict[str, Any] = None
    ) -> str:
        """
        添加新记忆
        
        Args:
            content: 记忆内容
            category: 分类
            tags: 标签列表
            importance_score: 重要性评分 (0-1)
            is_pinned: 是否固定（重要记忆）
            metadata: 元数据
            
        Returns:
            记忆ID
        """
        current_time = time.time()
        memory_id = self._generate_id(content)
        
        memory = {
            'id': memory_id,
            'content': content,
            'category': category,
            'tags': tags or [],
            'importance_score': importance_score if importance_score is not None else 0.5,
            'is_pinned': is_pinned,
            'access_count': 0,
            'last_accessed': current_time,
            'created_at': current_time,
            'updated_at': current_time,
            'metadata': metadata or {}
        }
        
        with self._lock:
            self._memories[memory_id] = memory
            
            if self.storage_type == StorageType.JSON:
                self._save_json()
            else:
                self._save_sqlite(memory)
        
        return memory_id
    
    def get_memory(self, memory_id: str) -> Optional[Dict[str, Any]]:
        """
        获取单个记忆
        
        Args:
            memory_id: 记忆ID
            
        Returns:
            记忆内容，不存在则返回None
        """
        with self._lock:
            if memory_id not in self._memories:
                return None
            
            memory = self._memories[memory_id].copy()
            
            # 更新访问信息
            memory['access_count'] += 1
            memory['last_accessed'] = time.time()
            self._memories[memory_id] = memory
            
            # 持久化
            if self.storage_type == StorageType.JSON:
                self._save_json()
            else:
                self._save_sqlite(memory)
        
        return memory
    
    def search_memories(
        self,
        query: str = None,
        category: str = None,
        tags: List[str] = None,
        start_time: float = None,
        end_time: float = None,
        min_importance: float = None,
        max_importance: float = None,
        is_pinned: bool = None,
        limit: int = 50,
        offset: int = 0,
        sort_by: str = 'relevance'  # relevance, importance, recency, created
    ) -> List[Dict[str, Any]]:
        """
        搜索记忆
        
        Args:
            query: 关键词搜索
            category: 分类筛选
            tags: 标签筛选
            start_time: 开始时间戳
            end_time: 结束时间戳
            min_importance: 最小重要性
            max_importance: 最大重要性
            is_pinned: 固定筛选
            limit: 返回数量限制
            offset: 偏移量
            sort_by: 排序方式
            
        Returns:
            符合条件的记忆列表
        """
        # 应用记忆衰减
        if self.enable_decay:
            self._apply_decay()
        
        results = []
        
        with self._lock:
            for memory in self._memories.values():
                # 关键词匹配
                if query and query.lower() not in memory['content'].lower():
                    if not any(query.lower() in tag.lower() for tag in memory.get('tags', [])):
                        continue
                
                # 分类筛选
                if category and memory.get('category') != category:
                    continue
                
                # 标签筛选
                if tags:
                    if not any(tag in memory.get('tags', []) for tag in tags):
                        continue
                
                # 时间筛选
                created_at = memory.get('created_at', 0)
                if start_time and created_at < start_time:
                    continue
                if end_time and created_at > end_time:
                    continue
                
                # 重要性筛选
                importance = memory.get('importance_score', 0)
                if min_importance is not None and importance < min_importance:
                    continue
                if max_importance is not None and importance > max_importance:
                    continue
                
                # 固定筛选
                if is_pinned is not None and memory.get('is_pinned') != is_pinned:
                    continue
                
                results.append(memory.copy())
        
        # 排序
        if sort_by == 'importance':
            results.sort(key=lambda x: x.get('importance_score', 0), reverse=True)
        elif sort_by == 'recency':
            results.sort(key=lambda x: x.get('last_accessed', 0), reverse=True)
        elif sort_by == 'created':
            results.sort(key=lambda x: x.get('created_at', 0), reverse=True)
        else:  # relevance - 综合评分
            for mem in results:
                mem['_score'] = self._calculate_relevance_score(mem, query)
            results.sort(key=lambda x: x.get('_score', 0), reverse=True)
        
        return results[offset:offset + limit]
    
    def _calculate_relevance_score(self, memory: Dict[str, Any], query: str) -> float:
        """计算相关性评分"""
        if not query:
            return memory.get('importance_score', 0.5)
        
        score = 0.0
        query_lower = query.lower()
        content_lower = memory.get('content', '').lower()
        
        # 内容匹配
        if query_lower in content_lower:
            score += 0.5
        
        # 标签匹配
        for tag in memory.get('tags', []):
            if query_lower in tag.lower():
                score += 0.3
        
        # 重要性权重
        score += memory.get('importance_score', 0.5) * 0.2
        
        return min(score, 1.0)
    
    def update_memory(
        self,
        memory_id: str,
        content: str = None,
        category: str = None,
        tags: List[str] = None,
        importance_score: float = None,
        is_pinned: bool = None,
        metadata: Dict[str, Any] = None
    ) -> bool:
        """
        更新记忆
        
        Args:
            memory_id: 记忆ID
            content: 新内容
            category: 新分类
            tags: 新标签
            importance_score: 新重要性评分
            is_pinned: 是否固定
            metadata: 新元数据
            
        Returns:
            是否成功
        """
        with self._lock:
            if memory_id not in self._memories:
                return False
            
            memory = self._memories[memory_id]
            
            if content is not None:
                memory['content'] = content
            if category is not None:
                memory['category'] = category
            if tags is not None:
                memory['tags'] = tags
            if importance_score is not None:
                memory['importance_score'] = max(0, min(1, importance_score))
            if is_pinned is not None:
                memory['is_pinned'] = is_pinned
            if metadata is not None:
                memory['metadata'].update(metadata)
            
            memory['updated_at'] = time.time()
            
            if self.storage_type == StorageType.JSON:
                self._save_json()
            else:
                self._save_sqlite(memory)
        
        return True
    
    def delete_memory(self, memory_id: str) -> bool:
        """
        删除记忆
        
        Args:
            memory_id: 记忆ID
            
        Returns:
            是否成功
        """
        with self._lock:
            if memory_id not in self._memories:
                return False
            
            del self._memories[memory_id]
            
            if self.storage_type == StorageType.JSON:
                self._save_json()
            else:
                conn = sqlite3.connect(self.db_file)
                cursor = conn.cursor()
                cursor.execute('DELETE FROM memories WHERE id = ?', (memory_id,))
                conn.commit()
                conn.close()
        
        return True
    
    def pin_memory(self, memory_id: str) -> bool:
        """标记记忆为重要（固定）"""
        return self.update_memory(memory_id, is_pinned=True)
    
    def unpin_memory(self, memory_id: str) -> bool:
        """取消固定记忆"""
        return self.update_memory(memory_id, is_pinned=False)
    
    def _apply_decay(self):
        """应用记忆衰减"""
        current_time = time.time()
        interval = 3600  # 每小时最多执行一次
        
        if current_time - self._last_decay_time < interval:
            return
        
        self._last_decay_time = current_time
        
        with self._lock:
            for memory_id, memory in self._memories.items():
                if memory.get('is_pinned', False):
                    continue  # 固定记忆不衰减
                
                age_days = (current_time - memory.get('created_at', current_time)) / 86400
                
                if self.decay_type == MemoryDecayType.LINEAR:
                    decay_factor = max(0, 1 - age_days / (self.decay_half_life * 2))
                elif self.decay_type == MemoryDecayType.EXPONENTIAL:
                    decay_factor = 0.5 ** (age_days / self.decay_half_life)
                else:  # STEP
                    decay_factor = 1.0 if age_days < self.decay_half_life else 0.5
                
                # 应用衰减
                new_score = memory.get('importance_score', 0.5) * decay_factor
                memory['importance_score'] = max(0.1, new_score)  # 保持最低0.1
            
            # 保存
            if self.storage_type == StorageType.JSON:
                self._save_json()
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取记忆统计信息"""
        with self._lock:
            memories = list(self._memories.values())
        
        if not memories:
            return {
                'total': 0,
                'pinned': 0,
                'categories': {},
                'avg_importance': 0,
                'avg_access_count': 0,
                'oldest_memory': None,
                'newest_memory': None
            }
        
        categories = {}
        total_importance = 0
        total_access = 0
        
        for mem in memories:
            total_importance += mem.get('importance_score', 0)
            total_access += mem.get('access_count', 0)
            
            cat = mem.get('category', 'uncategorized')
            categories[cat] = categories.get(cat, 0) + 1
        
        created_times = [m.get('created_at', 0) for m in memories]
        
        return {
            'total': len(memories),
            'pinned': sum(1 for m in memories if m.get('is_pinned', False)),
            'categories': categories,
            'avg_importance': total_importance / len(memories),
            'avg_access_count': total_access / len(memories),
            'oldest_memory': datetime.fromtimestamp(min(created_times)).isoformat() if created_times else None,
            'newest_memory': datetime.fromtimestamp(max(created_times)).isoformat() if created_times else None
        }
    
    def clear_all(self, confirm: str = None):
        """
        清空所有记忆
        
        Args:
            confirm: 确认字符串，需设置为 "CONFIRM" 才能执行
        """
        if confirm != "CONFIRM":
            print("警告: 清空所有记忆需要确认。请传递 confirm='CONFIRM'")
            return
        
        with self._lock:
            # 备份当前数据
            if self.storage_type == StorageType.JSON:
                self._backup_json()
            
            self._memories.clear()
            
            if self.storage_type == StorageType.JSON:
                self._save_json()
            else:
                conn = sqlite3.connect(self.db_file)
                cursor = conn.cursor()
                cursor.execute('DELETE FROM memories')
                conn.commit()
                conn.close()
    
    def export_data(self) -> Dict[str, Any]:
        """导出所有数据"""
        with self._lock:
            return {
                'version': '1.0',
                'exported_at': datetime.now().isoformat(),
                'storage_type': self.storage_type.value,
                'settings': {
                    'decay_type': self.decay_type.value,
                    'decay_half_life': self.decay_half_life,
                    'enable_decay': self.enable_decay
                },
                'memories': list(self._memories.values()),
                'statistics': self.get_statistics()
            }
    
    def import_data(self, data: Dict[str, Any], merge: bool = True) -> int:
        """
        导入数据
        
        Args:
            data: 导入的数据
            merge: 是否合并（True则追加，False则替换）
            
        Returns:
            导入的记忆数量
        """
        imported_count = 0
        
        with self._lock:
            if not merge:
                self._memories.clear()
            
            for mem in data.get('memories', []):
                if mem['id'] not in self._memories:
                    self._memories[mem['id']] = mem
                    imported_count += 1
            
            # 保存
            if self.storage_type == StorageType.JSON:
                self._save_json()
        
        return imported_count
    
    def close(self):
        """关闭连接，释放资源"""
        # 保存最终状态
        if self.storage_type == StorageType.JSON:
            self._save_json()
