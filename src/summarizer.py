"""
智能摘要生成模块
"""

from typing import List, Dict, Any, Optional
import re


class Summarizer:
    """智能摘要生成器"""
    
    def __init__(
        self,
        max_summary_length: int = 500,
        min_summary_length: int = 100,
        preserve_key_points: bool = True
    ):
        """
        初始化摘要生成器
        
        Args:
            max_summary_length: 最大摘要长度
            min_summary_length: 最小摘要长度
            preserve_key_points: 是否保留关键点
        """
        self.max_summary_length = max_summary_length
        self.min_summary_length = min_summary_length
        self.preserve_key_points = preserve_key_points
    
    def summarize(
        self,
        texts: List[str],
        context: str = None
    ) -> str:
        """
        生成摘要
        
        Args:
            texts: 文本列表
            context: 上下文信息
            
        Returns:
            生成的摘要
        """
        if not texts:
            return ""
        
        # 合并文本
        combined = " ".join(texts)
        
        # 提取关键信息
        key_points = self._extract_key_points(combined)
        
        # 生成摘要
        summary = self._generate_summary(combined, key_points, context)
        
        return summary
    
    def _extract_key_points(self, text: str) -> List[str]:
        """提取关键信息点"""
        key_points = []
        
        # 提取问句（表示需求/问题）
        questions = re.findall(r'[^.!?]*\?', text)
        key_points.extend(questions[:3])  # 最多3个
        
        # 提取重要陈述句
        sentences = re.split(r'[.!?]', text)
        important_markers = ['需要', '应该', '必须', '重要', '关键', '目的', '目标']
        
        for sent in sentences:
            if any(marker in sent for marker in important_markers):
                if len(sent) > 10:
                    key_points.append(sent.strip())
        
        return list(set(key_points))[:5]  # 去重，最多5个
    
    def _generate_summary(
        self,
        text: str,
        key_points: List[str],
        context: str = None
    ) -> str:
        """生成摘要"""
        # 基础摘要（取前几句话）
        sentences = re.split(r'[.!?]', text)
        base_summary = ". ".join(sentences[:3]).strip()
        
        # 添加关键点
        if self.preserve_key_points and key_points:
            key_points_str = "\n关键点:\n" + "\n".join(f"- {kp}" for kp in key_points)
        else:
            key_points_str = ""
        
        # 组合摘要
        summary = base_summary
        if context:
            summary = f"[{context}]\n{summary}"
        
        if key_points_str:
            summary += f"\n{key_points_str}"
        
        # 限制长度
        if len(summary) > self.max_summary_length:
            summary = summary[:self.max_summary_length - 3] + "..."
        
        return summary
    
    def extract_action_items(self, text: str) -> List[Dict[str, str]]:
        """
        提取行动项
        
        Args:
            text: 输入文本
            
        Returns:
            行动项列表
        """
        actions = []
        
        # 匹配动词开头的句子
        action_patterns = [
            r'(?:需要|应该|必须|要|去做)\s*(.+?)[。.]',
            r'(?:我|我们)\s*(?:需要|应该|要|将)\s*(.+?)[。.]',
        ]
        
        for pattern in action_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                actions.append({
                    'action': match.strip(),
                    'type': 'inferred'
                })
        
        return actions
    
    def generate_structured_summary(
        self,
        conversation: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        生成结构化摘要
        
        Args:
            conversation: 对话历史
            
        Returns:
            结构化摘要
        """
        if not conversation:
            return {}
        
        # 汇总所有内容
        all_content = " ".join(
            turn.get('content', '') 
            for turn in conversation
        )
        
        # 提取关键信息
        key_points = self._extract_key_points(all_content)
        actions = self.extract_action_items(all_content)
        
        # 统计信息
        total_turns = len(conversation)
        speakers = list(set(
            turn.get('speaker', 'unknown')
            for turn in conversation
        ))
        
        return {
            'summary': self.summarize([turn.get('content', '') for turn in conversation]),
            'key_points': key_points,
            'action_items': actions,
            'statistics': {
                'total_turns': total_turns,
                'speakers': speakers,
                'topics': self._extract_topics(conversation)
            }
        }
    
    def _extract_topics(self, conversation: List[Dict[str, Any]]) -> List[str]:
        """提取主题"""
        topics = set()
        
        topic_markers = ['关于', '讨论', '主题', '问题', '项目', '功能']
        
        for turn in conversation:
            content = turn.get('content', '')
            for marker in topic_markers:
                if marker in content:
                    # 尝试提取主题词
                    idx = content.find(marker)
                    if idx >= 0:
                        after = content[idx + len(marker):]
                        words = after.split()[:2]
                        if words:
                            topics.add(words[0])
        
        return list(topics)[:5]  # 最多5个主题
