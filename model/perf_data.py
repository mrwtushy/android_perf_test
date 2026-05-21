"""
性能数据模型

定义性能数据的数据结构和相关操作。
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Optional


@dataclass
class PerfData:
    """
    性能数据模型

    用于存储单次采集的性能指标数据。
    """

    timestamp: datetime
    """采集时间戳"""
    
    device_id: str
    """设备ID"""
    
    metric_type: str
    """指标类型 (CPU/Memory/FPS/Logcat)"""
    
    value: float
    """指标数值"""
    
    unit: str
    """单位 (%, MB, fps, 行)"""
    
    raw_data: Optional[str] = None
    """原始输出数据，用于调试"""

    def to_dict(self) -> Dict[str, str]:
        """
        转换为字典格式

        Returns:
            字典表示的性能数据
        """
        return {
            'timestamp': self.timestamp.strftime('%Y-%m-%d %H:%M:%S.%f'),
            'device_id': self.device_id,
            'metric_type': self.metric_type,
            'value': str(self.value),
            'unit': self.unit,
            'raw_data': self.raw_data or ''
        }

    def to_csv_row(self) -> str:
        """
        转换为CSV行格式

        Returns:
            CSV格式的字符串
        """
        timestamp_str = self.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        return f'{timestamp_str},{self.device_id},{self.metric_type},{self.value},{self.unit}'
