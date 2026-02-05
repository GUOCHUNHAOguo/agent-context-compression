"""
核心压缩算法模块
实现多种上下文压缩策略
"""

from typing import List, Dict, Any, Tuple
import numpy as np
from collections import defaultdict


class ContextCompressor:
    """上下文压缩器"""
    
    SUPPORTED_STRATEGIES = ['importance', 'clustering', 'sliding_window', 'hybrid']
    
    def __init__(
        self,
        max_tokens: int = 4000,
        strategy: str = 'hybrid',
        preserve_order: bool = True,
        importance_weight: float = 0.4,
        relevance_weight: float = 0.3,
        recency_weight: float = 0.3
    ):
        """
        初始化压缩器
        
        Args:
            max_tokens: 最大 token 数量
            strategy: 压缩策略
            preserve_order: 是否保留原始顺序
            importance_weight: 重要性权重
            relevance_weight: 相关性权重
            recency_weight: 时效性权重
        """
        self.max_tokens = max_tokens
        self.strategy = strategy
        self.preserve_order = preserve_order
        self.weights = {
            'importance': importance_weight,
            'relevance': relevance_weight,
            'recency': recency_weight
        }
        
    def compress(
        self,
        contexts: List[Dict[str, Any]],
        query: str = None
    ) -> List[Dict[str, Any]]:
        """
        压缩上下文列表
        
        Args:
            contexts: 上下文列表，每个包含 content, metadata 等
            query: 查询关键词（用于相关性计算）
            
        Returns:
            压缩后的上下文列表
        """
        if not contexts:
            return []
            
        # 计算每个上下文的综合评分
        scored_contexts = self._score_contexts(contexts, query)
        
        # 根据策略选择压缩方法
        if self.strategy == 'importance':
            result = self._compress_by_importance(scored_contexts)
        elif self.strategy == 'clustering':
            result = self._compress_by_clustering(scored_contexts)
        elif self.strategy == 'sliding_window':
            result = self._compress_by_sliding_window(scored_contexts)
        elif self.strategy == 'hybrid':
            result = self._hybrid_compress(scored_contexts)
        else:
            result = contexts
            
        # 限制 token 数量
        result = self._limit_tokens(result)
        
        return result
    
    def _score_contexts(
        self,
        contexts: List[Dict[str, Any]],
        query: str = None
    ) -> List[Tuple[Dict[str, Any], float]]:
        """计算上下文综合评分"""
        scored = []
        
        for i, ctx in enumerate(contexts):
            # 重要性评分
            importance = ctx.get('importance_score', 0.5)
            
            # 相关性评分
            relevance = self._calculate_relevance(ctx.get('content', ''), query) if query else 0.5
            
            # 时效性评分（越新的上下文分数越高）
            recency = 1.0 - (i / len(contexts)) if len(contexts) > 1 else 1.0
            
            # 综合评分
            total_score = (
                self.weights['importance'] * importance +
                self.weights['relevance'] * relevance +
                self.weights['recency'] * recency
            )
            
            scored.append((ctx, total_score))
        
        return sorted(scored, key=lambda x: x[1], reverse=True)
    
    def _calculate_relevance(self, content: str, query: str) -> float:
        """计算内容与查询的相关性"""
        if not query or not content:
            return 0.5
            
        content_words = set(content.lower().split())
        query_words = set(query.lower().split())
        
        if not query_words:
            return 0.5
            
        overlap = len(content_words & query_words)
        return min(overlap / len(query_words), 1.0)
    
    def _compress_by_importance(
        self,
        scored_contexts: List[Tuple[Dict[str, Any], float]]
    ) -> List[Dict[str, Any]]:
        """按重要性排序压缩"""
        return [ctx for ctx, _ in scored_contexts]
    
    def _compress_by_clustering(
        self,
        scored_contexts: List[Tuple[Dict[str, Any], float]]
    ) -> List[Dict[str, Any]]:
        """聚类压缩"""
        # 简单聚类：按主题分组，保留每组最重要的
        clusters = defaultdict(list)
        
        for ctx, score in scored_contexts:
            topic = ctx.get('topic', 'default')
            clusters[topic].append((ctx, score))
        
        result = []
        for topic, items in clusters.items():
            # 按评分排序，取前 N 个
            sorted_items = sorted(items, key=lambda x: x[1], reverse=True)
            for ctx, _ in sorted_items[:3]:  # 每组最多3个
                result.append(ctx)
        
        return result
    
    def _compress_by_sliding_window(
        self,
        scored_contexts: List[Tuple[Dict[str, Any], float]]
    ) -> List[Dict[str, Any]]:
        """滑动窗口压缩"""
        window_size = min(10, len(scored_contexts))
        
        # 保留最近的高分上下文
        if self.preserve_order:
            return [ctx for ctx, _ in scored_contexts[:window_size]]
        else:
            return [ctx for ctx, _ in scored_contexts[:window_size]]
    
    def _hybrid_compress(
        self,
        scored_contexts: List[Tuple[Dict[str, Any], float]]
    ) -> List[Dict[str, Any]]:
        """混合压缩策略"""
        result = []
        
        # 1. 选择高分上下文（50%）
        high_priority = len(scored_contexts) // 2
        
        # 2. 选择最近的上下文（30%）
        recent_count = int(len(scored_contexts) * 0.3)
        
        # 3. 选择不同主题的上下文（20%）
        topic_count = len(scored_contexts) - high_priority - recent_count
        
        # 按评分选高分
        selected = set()
        for ctx, _ in scored_contexts[:high_priority]:
            result.append(ctx)
            selected.add(id(ctx))
        
        # 按顺序选最近的
        for ctx, _ in scored_contexts:
            if len(result) >= high_priority + recent_count:
                break
            if id(ctx) not in selected:
                result.append(ctx)
                selected.add(id(ctx))
        
        return result
    
    def _limit_tokens(
        self,
        contexts: List[Dict[str, Any]],
        tokens_per_item: int = 200
    ) -> List[Dict[str, Any]]:
        """限制 token 数量"""
        max_items = self.max_tokens // tokens_per_item
        
        if len(contexts) <= max_items:
            return contexts
        
        if self.preserve_order:
            return contexts[:max_items]
        else:
            return contexts[-max_items:]
    
    def estimate_tokens(self, text: str) -> int:
        """估算文本 token 数量（简单版本）"""
        return len(text.split()) // 0.75
