# dingtalk_notifier.py
import requests
import json
import time
import hmac
import hashlib
import base64
from datetime import datetime
from typing import Optional

class DingTalkNotifier:
    """钉钉消息通知器"""
    
    def __init__(self, webhook_url: str, secret: Optional[str] = None):
        self.webhook_url = webhook_url
        self.secret = secret
        
    def _get_signed_url(self) -> str:
        """如果配置了加签，生成签名URL"""
        if not self.secret:
            return self.webhook_url
            
        timestamp = str(round(time.time() * 1000))
        string_to_sign = f"{timestamp}\n{self.secret}"
        
        # 计算签名
        hmac_code = hmac.new(
            self.secret.encode('utf-8'),
            string_to_sign.encode('utf-8'),
            digestmod=hashlib.sha256
        ).digest()
        sign = base64.b64encode(hmac_code).decode('utf-8')
        
        return f"{self.webhook_url}&timestamp={timestamp}&sign={sign}"
    
    def send_message(self, title: str, text: str, is_success: bool = True, at_all: bool = False) -> bool:
        """发送钉钉消息
        
        Args:
            title: 消息标题
            text: 消息内容
            is_success: 是否成功状态
            at_all: 是否@所有人
            
        Returns:
            bool: 发送是否成功
        """
        message_type = "成功" if is_success else "失败"
        color = "#008000" if is_success else "#FF0000"
        
        # 构建消息内容
        text_content = (
            f"## 🗂️ 天翼云盘自动转存 {message_type}\n\n"
            f"**{title}**\n\n"
            f"**详情**: {text}\n\n"
            f"**时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            f"<font color='{color}'>**状态**: {'✅ 执行成功' if is_success else '❌ 执行失败'}</font>"
        )
        
        data = {
            "msgtype": "markdown",
            "markdown": {
                "title": f"云盘转存{message_type}",
                "text": text_content
            },
            "at": {
                "isAtAll": at_all,
                "atMobiles": []  # 可以在这里指定要@的手机号
            }
        }
        
        try:
            signed_url = self._get_signed_url()
            response = requests.post(
                signed_url,
                headers={"Content-Type": "application/json"},
                data=json.dumps(data),
                timeout=10
            )
            
            if response.status_code == 200:
                print(f"✅ 钉钉通知发送成功: {title}")
                return True
            else:
                print(f"❌ 钉钉通知发送失败: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ 发送钉钉通知异常: {e}")
            return False
    
    def send_task_start(self, task_count: int) -> bool:
        """发送任务开始通知"""
        return self.send_message(
            "📥 转存任务开始",
            f"开始处理 **{task_count}** 个转存任务，请耐心等待...",
            is_success=True
        )
    
    def send_task_complete(self, success_count: int, failed_count: int, total_count: int, at_all: bool = False) -> bool:
        """发送任务完成通知"""
        success_rate = (success_count / total_count * 100) if total_count > 0 else 0
        is_success = failed_count == 0
        
        status_emoji = "🎉" if is_success else "⚠️"
        status_text = "全部成功" if is_success else "部分失败"
        
        return self.send_message(
            f"{status_emoji} 转存任务完成",
            f"**任务统计**:\n"
            f"- 总计任务: {total_count} 个\n"
            f"- 成功: {success_count} 个\n"
            f"- 失败: {failed_count} 个\n"
            f"- 成功率: {success_rate:.1f}%\n\n"
            f"**执行状态**: {status_text}",
            is_success=is_success,
            at_all=at_all
        )
    
    def send_file_result(self, file_name: str, is_success: bool, error_msg: str = None, file_size: str = None) -> bool:
        """发送单个文件转存结果"""
        if is_success:
            size_info = f" ({file_size})" if file_size else ""
            return self.send_message(
                "✅ 文件转存成功",
                f"**文件名称**: {file_name}{size_info}\n"
                f"**转存状态**: 已成功保存到您的云盘",
                is_success=True
            )
        else:
            return self.send_message(
                "❌ 文件转存失败",
                f"**文件名称**: {file_name}\n"
                f"**错误信息**: {error_msg}\n"
                f"**建议**: 请检查分享链接是否有效或网络连接",
                is_success=False
            )
    
    def send_error_notification(self, error_type: str, error_message: str, task_info: str = None) -> bool:
        """发送错误通知"""
        details = f"**任务信息**: {task_info}\n" if task_info else ""
        return self.send_message(
            "🚨 系统发生错误",
            f"**错误类型**: {error_type}\n"
            f"{details}"
            f"**错误详情**: {error_message}\n\n"
            f"**建议**: 请检查程序配置或网络连接",
            is_success=False,
            at_all=True  # 错误时@所有人
        )
