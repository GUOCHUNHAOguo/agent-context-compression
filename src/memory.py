"""
记忆管理模块
整合压缩、摘要、重要性评分等功能
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from .compression import ContextCompressor
from .summarizer import Summarizer
from .importance import ImportanceScorer


class MemoryManager:
    """记忆管理器"""
    
    def __init__(
        self,
        compressor: ContextCompressor = None,
        summarizer: Summarizer = None,
        scorer: ImportanceScorer = None,
        max_history: int = 100
    ):
        """
        初始化记忆管理器
        
        Args:
            compressor: 上下文压缩器
            summarizer: 摘要生成器
            scorer: 重要性评分器
            max_history: 最大历史记录数
        """
        self.compressor = compressor or ContextCompressor()
        self.summarizer = summarizer or Summarizer()
        self.scorer = scorer or ImportanceScorer()
        self.max_history = max_history
        
        self.contexts: List[Dict[str, Any]] = []
        self.summary = None
        self.metadata = {
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'version': '1.0'
        }
    
    def add_context(
        self,
        content: str,
        metadata: Dict[str, Any] = None,
        auto_score: bool = True
    ) -> Dict[str, Any]:
        """
        添加上下文
        
        Args:
            content: 上下文内容
            metadata: 元数据
            auto_score: 是否自动计算重要性评分
            
        Returns:
            添加的上下文记录
        """
        record = {
            'id': len(self.contexts),
            'content': content,
            'metadata': metadata or {},
            'timestamp': datetime.now().isoformat(),
            'importance_score': 0.5
        }
        
        if auto_score:
            record['importance_score'] = self.scorer.score(content, metadata)
        
        self.contexts.append(record)
        self._maintain_history()
        self._update_metadata()
        
        return record
    
    def _maintain_history(self):
        """维护历史记录数量"""
        if len(self.contexts) > self.max_history:
            # 删除最旧的低分记录
            self.contexts = self.contexts[-self.max_history:]
    
    def _update_metadata(self):
        """更新元数据"""
        self.metadata['updated_at'] = datetime.now().isoformat()
        self.metadata['total_contexts'] = len(self.contexts)
    
    def get_compressed_context(
        self,
        query: str = None,
        strategy: str = None
    ) -> List[Dict[str, Any]]:
        """
        获取压缩后的上下文
        
        Args:
            query: 查询关键词
            strategy: 压缩策略
            
        Returns:
            压缩后的上下文
        """
        strategy = strategy or self.compressor.strategy
        
        return self.compressor.compress(self.contexts, query)
    
    def get_summary(
        self,
        conversation: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        生成摘要
        
        Args:
            conversation: 对话历史，默认使用所有上下文
            
        Returns:
            结构化摘要
        """
        conversation = conversation or self.contexts
        
        if not conversation:
            return {}
        
        return self.summarizer.generate_structured_summary(conversation)
    
    def query(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        查询相关上下文
        
        Args:
            query: 查询字符串
            top_k: 返回数量
            
        Returns:
            相关上下文列表
        """
        # 评分
        scored = self.scorer.batch_score(self.contexts)
        
        # 计算相关性并重新排序
        for item, score in scored:
            relevance = self.compressor._calculate_relevance(
                item.get('content', ''), query
            )
            item['relevance_score'] = relevance
        
        # 综合排序
        def combined_score(item):
            return item.get('importance_score', 0.5) * 0.6 + \
                   item.get('relevance_score', 0.5) * 0.4
        
        scored = sorted(scored, key=combined_score, reverse=True)
        
        return [item for item, _ in scored[:top_k]]
    
    def clear(self):
        """清空所有上下文"""
        self.contexts = []
        self.summary = None
        self._update_metadata()
    
    def export(self) -> Dict[str, Any]:
        """
        导出完整状态
        
        Returns:
            完整状态字典
        """
        return {
            'contexts': self.contexts,
            'summary': self.get_summary(),
            'metadata': self.metadata
        }
    
    def import_data(self, data: Dict[str, Any]):
        """
        导入数据
        
        Args:
            data: 状态字典
        """
        self.contexts = data.get('contexts', [])
        self.metadata = data.get('metadata', self.metadata)
        self._update_metadata()
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        if not self.contexts:
            return {'total': 0}
        
        scores = [c.get('importance_score', 0) for c in self.contexts]
        
        return {
            'total_contexts': len(self.contexts),
            'avg_importance': sum(scores) / len(scores) if scores else 0,
            'high_importance_count': sum(1 for s in scores if s > 0.7),
            'date_range': {
                'first': self.contexts[0].get('timestamp', ''),
                'last': self.contexts[-1].get('timestamp', '')
            }
        }
