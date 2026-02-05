"""
重要性评分模块
基于多种指标评估内容重要性
"""

from typing import List, Dict, Any, Tuple
import re
from collections import Counter


class ImportanceScorer:
    """重要性评分器"""
    
    def __init__(
        self,
        keyword_weight: float = 0.3,
        position_weight: float = 0.2,
        length_weight: float = 0.15,
        question_weight: float = 0.2,
        entity_weight: float = 0.15
    ):
        """
        初始化评分器
        
        Args:
            keyword_weight: 关键词权重
            position_weight: 位置权重
            length_weight: 长度权重
            question_weight: 问题权重
            entity_weight: 实体权重
        """
        self.weights = {
            'keyword': keyword_weight,
            'position': position_weight,
            'length': length_weight,
            'question': question_weight,
            'entity': entity_weight
        }
        
        # 重要关键词列表
        self.important_keywords = {
            '必须', '关键', '重要', '核心', '紧急', '首要',
            '目标', '需求', '要求', '规范', '限制', '约束',
            'bug', '错误', '问题', '失败', '异常',
            'first', 'important', 'critical', 'urgent',
            'must', 'need', 'require', 'essential'
        }
        
        # 动作词
        self.action_words = {
            '创建', '开发', '实现', '设计', '构建', '修改',
            '修复', '优化', '测试', '部署', '集成',
            'create', 'develop', 'implement', 'design',
            'build', 'fix', 'optimize', 'test', 'deploy'
        }
    
    def score(self, content: str, metadata: Dict[str, Any] = None) -> float:
        """
        计算内容重要性评分（0-1）
        
        Args:
            content: 文本内容
            metadata: 元数据
            
        Returns:
            重要性评分
        """
        if not content or not content.strip():
            return 0.0
        
        # 各维度评分
        keyword_score = self._score_keywords(content)
        position_score = self._score_position(content, metadata)
        length_score = self._score_length(content)
        question_score = self._score_questions(content)
        entity_score = self._score_entities(content)
        
        # 加权平均
        total_score = (
            self.weights['keyword'] * keyword_score +
            self.weights['position'] * position_score +
            self.weights['length'] * length_score +
            self.weights['question'] * question_score +
            self.weights['entity'] * entity_score
        )
        
        return min(max(total_score, 0.0), 1.0)
    
    def _score_keywords(self, content: str) -> float:
        """关键词评分"""
        content_lower = content.lower()
        words = set(re.findall(r'\b\w+\b', content_lower))
        
        score = 0.0
        
        # 检查重要关键词
        for kw in self.important_keywords:
            if kw.lower() in content_lower:
                score += 0.2
                
        # 检查动作词
        for aw in self.action_words:
            if aw.lower() in content_lower:
                score += 0.1
                
        # 检查大写缩写词（通常是重要概念）
        acronyms = re.findall(r'\b[A-Z]{2,}\b', content)
        if acronyms:
            score += 0.1
            
        return min(score, 1.0)
    
    def _score_position(self, content: str, metadata: Dict[str, Any] = None) -> float:
        """位置评分"""
        if metadata is None:
            metadata = {}
        
        # 开头内容通常更重要
        first_paragraph = content.split('\n')[0][:200]
        if len(first_paragraph) > 50:
            return 0.8
        elif len(first_paragraph) > 0:
            return 0.5
            
        return 0.3
    
    def _score_length(self, content: str) -> float:
        """长度评分"""
        word_count = len(content.split())
        char_count = len(content)
        
        # 太短或太长的内容可能不重要
        if word_count < 5:
            return 0.2
        elif word_count > 500:
            return 0.4
        else:
            # 中等长度最优
            return 0.7
    
    def _score_questions(self, content: str) -> float:
        """问题评分"""
        questions = content.count('?')
        
        if questions >= 2:
            return 0.9
        elif questions == 1:
            return 0.7
        else:
            # 检查是否以问题形式开头
            if content.strip().startswith(('谁', '什么', '哪里', '如何', '为什么',
                                          'who', 'what', 'where', 'how', 'why')):
                return 0.6
            return 0.3
    
    def _score_entities(self, content: str) -> float:
        """实体评分"""
        # 识别代码片段
        code_blocks = len(re.findall(r'```[\s\S]*?```', content))
        if code_blocks > 0:
            return 0.8
        
        # 识别变量/函数名
        identifiers = re.findall(r'\b[a-z_]+\s*\([^)]*\)\s*\{', content)
        if len(identifiers) > 2:
            return 0.7
        
        # 识别数字（可能是版本号、数量等）
        numbers = re.findall(r'\b\d+\.\d+\b|\b\d{3,}\b', content)
        if len(numbers) > 0:
            return 0.5
            
        return 0.3
    
    def batch_score(
        self,
        items: List[Dict[str, Any]]
    ) -> List[Tuple[Dict[str, Any], float]]:
        """
        批量评分
        
        Args:
            items: 项目列表，每个包含 content 和 metadata
            
        Returns:
            排序后的评分列表
        """
        scored = []
        for item in items:
            content = item.get('content', '')
            metadata = item.get('metadata', {})
            score = self.score(content, metadata)
            scored.append((item, score))
        
        return sorted(scored, key=lambda x: x[1], reverse=True)
    
    def score_with_reason(
        self,
        content: str,
        metadata: Dict[str, Any] = None
    ) -> Tuple[float, Dict[str, float]]:
        """
        计算评分并返回各维度得分
        
        Returns:
            (总评分, 各维度得分)
        """
        scores = {
            'keyword': self._score_keywords(content),
            'position': self._score_position(content, metadata),
            'length': self._score_length(content),
            'question': self._score_questions(content),
            'entity': self._score_entities(content)
        }
        
        total = sum(
            self.weights[k] * v 
            for k, v in scores.items()
        )
        
        return min(max(total, 0.0), 1.0), scores
