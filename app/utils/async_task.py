import json
import threading
import time
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Callable, Dict, Any, Optional
from flask import current_app
from app import db
from app.models import AsyncTask, AsyncTaskType, AsyncTaskStatus, User


class AsyncTaskHandler(ABC):
    @abstractmethod
    def handle(self, payload: Dict[str, Any]) -> Any:
        pass
    
    @abstractmethod
    def get_task_type(self) -> AsyncTaskType:
        pass


class EmailTaskHandler(AsyncTaskHandler):
    def get_task_type(self) -> AsyncTaskType:
        return AsyncTaskType.EMAIL
    
    def handle(self, payload: Dict[str, Any]) -> Any:
        from flask_mail import Message
        from app import mail
        
        recipient = payload.get('recipient')
        subject = payload.get('subject')
        body = payload.get('body')
        html = payload.get('html')
        
        if not recipient:
            raise ValueError("缺少收件人邮箱")
        
        if not subject:
            raise ValueError("缺少邮件主题")
        
        msg = Message(
            subject=subject,
            recipients=[recipient],
            body=body,
            html=html
        )
        
        try:
            mail.send(msg)
            return {"status": "success", "recipient": recipient, "sent_at": datetime.utcnow().isoformat()}
        except Exception as e:
            raise Exception(f"邮件发送失败: {str(e)}")


class SMSTaskHandler(AsyncTaskHandler):
    def get_task_type(self) -> AsyncTaskType:
        return AsyncTaskType.SMS
    
    def handle(self, payload: Dict[str, Any]) -> Any:
        phone_number = payload.get('phone_number')
        template_id = payload.get('template_id')
        template_params = payload.get('template_params', {})
        message = payload.get('message')
        
        if not phone_number:
            raise ValueError("缺少手机号码")
        
        sms_provider = current_app.config.get('SMS_PROVIDER', 'mock')
        
        if sms_provider == 'mock':
            result = {
                "status": "success",
                "provider": "mock",
                "phone_number": phone_number,
                "message": message or f"短信已发送 (模板ID: {template_id}, 参数: {template_params})",
                "sent_at": datetime.utcnow().isoformat()
            }
            current_app.logger.info(f"[Mock SMS] 发送到 {phone_number}: {message or '模板短信'}")
            return result
        
        elif sms_provider == 'aliyun':
            return self._send_aliyun_sms(phone_number, template_id, template_params)
        
        elif sms_provider == 'tencent':
            return self._send_tencent_sms(phone_number, template_id, template_params)
        
        else:
            raise ValueError(f"不支持的短信服务商: {sms_provider}")
    
    def _send_aliyun_sms(self, phone_number: str, template_id: str, params: Dict) -> Dict:
        try:
            from aliyunsdkcore.client import AcsClient
            from aliyunsdkcore.request import CommonRequest
            
            access_key = current_app.config.get('ALIYUN_ACCESS_KEY')
            access_secret = current_app.config.get('ALIYUN_ACCESS_SECRET')
            sign_name = current_app.config.get('ALIYUN_SMS_SIGN_NAME')
            
            if not all([access_key, access_secret, sign_name]):
                raise ValueError("阿里云短信配置不完整")
            
            client = AcsClient(access_key, access_secret, 'cn-hangzhou')
            
            request = CommonRequest()
            request.set_accept_format('json')
            request.set_domain('dysmsapi.aliyuncs.com')
            request.set_method('POST')
            request.set_protocol_type('https')
            request.set_version('2017-05-25')
            request.set_action_name('SendSms')
            
            request.add_query_param('PhoneNumbers', phone_number)
            request.add_query_param('SignName', sign_name)
            request.add_query_param('TemplateCode', template_id)
            request.add_query_param('TemplateParam', json.dumps(params, ensure_ascii=False))
            
            response = client.do_action_with_exception(request)
            result = json.loads(response.decode('utf-8'))
            
            if result.get('Code') == 'OK':
                return {
                    "status": "success",
                    "provider": "aliyun",
                    "phone_number": phone_number,
                    "biz_id": result.get('BizId'),
                    "sent_at": datetime.utcnow().isoformat()
                }
            else:
                raise Exception(f"阿里云短信发送失败: {result.get('Message')}")
                
        except ImportError:
            raise Exception("请安装阿里云SDK: pip install aliyun-python-sdk-core")
    
    def _send_tencent_sms(self, phone_number: str, template_id: str, params: Dict) -> Dict:
        try:
            from tencentcloud.common import credential
            from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException
            from tencentcloud.sms.v20190711 import sms_client, models
            
            secret_id = current_app.config.get('TENCENT_SECRET_ID')
            secret_key = current_app.config.get('TENCENT_SECRET_KEY')
            sms_sdk_app_id = current_app.config.get('TENCENT_SMS_APP_ID')
            sign_name = current_app.config.get('TENCENT_SMS_SIGN_NAME')
            
            if not all([secret_id, secret_key, sms_sdk_app_id]):
                raise ValueError("腾讯云短信配置不完整")
            
            cred = credential.Credential(secret_id, secret_key)
            client = sms_client.SmsClient(cred, "ap-guangzhou")
            
            req = models.SendSmsRequest()
            req.PhoneNumberSet = [phone_number]
            req.TemplateID = template_id
            req.SmsSdkAppid = sms_sdk_app_id
            req.Sign = sign_name
            req.TemplateParamSet = list(params.values()) if params else None
            
            resp = client.SendSms(req)
            
            if resp.SendStatusSet and resp.SendStatusSet[0].Code == 'Ok':
                return {
                    "status": "success",
                    "provider": "tencent",
                    "phone_number": phone_number,
                    "serial_no": resp.SendStatusSet[0].SerialNo,
                    "sent_at": datetime.utcnow().isoformat()
                }
            else:
                error_msg = resp.SendStatusSet[0].Message if resp.SendStatusSet else "未知错误"
                raise Exception(f"腾讯云短信发送失败: {error_msg}")
                
        except ImportError:
            raise Exception("请安装腾讯云SDK: pip install tencentcloud-sdk-python")


class NotificationTaskHandler(AsyncTaskHandler):
    def get_task_type(self) -> AsyncTaskType:
        return AsyncTaskType.NOTIFICATION
    
    def handle(self, payload: Dict[str, Any]) -> Any:
        user_id = payload.get('user_id')
        title = payload.get('title')
        content = payload.get('content')
        notification_type = payload.get('type')
        related_id = payload.get('related_id')
        related_type = payload.get('related_type')
        
        if not user_id:
            raise ValueError("缺少用户ID")
        
        if not title:
            raise ValueError("缺少通知标题")
        
        user = User.query.get(user_id)
        if not user:
            raise ValueError(f"用户不存在: {user_id}")
        
        from app.models import Notification, NotificationType
        
        type_enum = None
        if notification_type:
            try:
                type_enum = NotificationType(notification_type)
            except ValueError:
                type_enum = NotificationType.SYSTEM_ALERT
        
        notification = Notification(
            user_id=user_id,
            title=title,
            content=content,
            type=type_enum,
            related_id=related_id,
            related_type=related_type
        )
        db.session.add(notification)
        db.session.commit()
        
        return {
            "status": "success",
            "notification_id": notification.id,
            "user_id": user_id,
            "created_at": notification.created_at.isoformat() if notification.created_at else None
        }


class ContractReminderTaskHandler(AsyncTaskHandler):
    def get_task_type(self) -> AsyncTaskType:
        return AsyncTaskType.CONTRACT_REMINDER
    
    def handle(self, payload: Dict[str, Any]) -> Any:
        from app.utils.contract_reminder import ContractReminderService
        
        sent_count = ContractReminderService.check_and_send_reminders()
        
        return {
            "status": "success",
            "sent_count": sent_count,
            "processed_at": datetime.utcnow().isoformat()
        }


class TaskQueue:
    _handlers: Dict[AsyncTaskType, AsyncTaskHandler] = {}
    _lock = threading.Lock()
    
    @classmethod
    def register_handler(cls, handler: AsyncTaskHandler):
        with cls._lock:
            cls._handlers[handler.get_task_type()] = handler
    
    @classmethod
    def get_handler(cls, task_type: AsyncTaskType) -> Optional[AsyncTaskHandler]:
        return cls._handlers.get(task_type)


TaskQueue.register_handler(EmailTaskHandler())
TaskQueue.register_handler(SMSTaskHandler())
TaskQueue.register_handler(NotificationTaskHandler())
TaskQueue.register_handler(ContractReminderTaskHandler())


class AsyncTaskService:
    _worker_thread: Optional[threading.Thread] = None
    _stop_event: threading.Event = threading.Event()
    _processing: bool = False
    
    @classmethod
    def submit_email(
        cls,
        recipient: str,
        subject: str,
        body: Optional[str] = None,
        html: Optional[str] = None,
        scheduled_at: Optional[datetime] = None,
        user_id: Optional[int] = None
    ) -> AsyncTask:
        payload = {
            "recipient": recipient,
            "subject": subject,
            "body": body,
            "html": html
        }
        
        task = AsyncTask.create_task(
            task_type=AsyncTaskType.EMAIL,
            payload=json.dumps(payload, ensure_ascii=False),
            scheduled_at=scheduled_at,
            user_id=user_id
        )
        
        return task
    
    @classmethod
    def submit_sms(
        cls,
        phone_number: str,
        message: Optional[str] = None,
        template_id: Optional[str] = None,
        template_params: Optional[Dict[str, Any]] = None,
        scheduled_at: Optional[datetime] = None,
        user_id: Optional[int] = None
    ) -> AsyncTask:
        payload = {
            "phone_number": phone_number,
            "message": message,
            "template_id": template_id,
            "template_params": template_params or {}
        }
        
        task = AsyncTask.create_task(
            task_type=AsyncTaskType.SMS,
            payload=json.dumps(payload, ensure_ascii=False),
            scheduled_at=scheduled_at,
            user_id=user_id
        )
        
        return task
    
    @classmethod
    def submit_notification(
        cls,
        user_id: int,
        title: str,
        content: str,
        notification_type: Optional[str] = None,
        related_id: Optional[int] = None,
        related_type: Optional[str] = None,
        scheduled_at: Optional[datetime] = None
    ) -> AsyncTask:
        payload = {
            "user_id": user_id,
            "title": title,
            "content": content,
            "type": notification_type,
            "related_id": related_id,
            "related_type": related_type
        }
        
        task = AsyncTask.create_task(
            task_type=AsyncTaskType.NOTIFICATION,
            payload=json.dumps(payload, ensure_ascii=False),
            scheduled_at=scheduled_at,
            user_id=user_id
        )
        
        return task
    
    @classmethod
    def submit_contract_reminder(
        cls,
        scheduled_at: Optional[datetime] = None
    ) -> AsyncTask:
        payload = {"action": "check_all"}
        
        task = AsyncTask.create_task(
            task_type=AsyncTaskType.CONTRACT_REMINDER,
            payload=json.dumps(payload),
            scheduled_at=scheduled_at
        )
        
        return task
    
    @classmethod
    def process_pending_tasks(cls, limit: int = 100) -> int:
        if cls._processing:
            return 0
        
        cls._processing = True
        processed_count = 0
        
        try:
            tasks = AsyncTask.get_pending_tasks(limit)
            
            for task in tasks:
                if cls._stop_event.is_set():
                    break
                
                try:
                    task.start()
                    
                    handler = TaskQueue.get_handler(task.task_type)
                    if not handler:
                        task.fail(f"没有找到处理任务类型 {task.task_type.value} 的处理器", can_retry=False)
                        continue
                    
                    payload = json.loads(task.payload)
                    result = handler.handle(payload)
                    
                    task.complete(json.dumps(result, ensure_ascii=False) if result else None)
                    processed_count += 1
                    
                except Exception as e:
                    error_msg = str(e)
                    task.fail(error_msg)
                    current_app.logger.error(f"任务处理失败 [task_id={task.id}]: {error_msg}")
        
        finally:
            cls._processing = False
        
        return processed_count
    
    @classmethod
    def start_worker(cls, poll_interval: int = 5):
        if cls._worker_thread and cls._worker_thread.is_alive():
            return
        
        cls._stop_event.clear()
        
        def worker_loop():
            while not cls._stop_event.is_set():
                try:
                    cls.process_pending_tasks(limit=50)
                except Exception as e:
                    current_app.logger.error(f"Worker循环异常: {str(e)}")
                
                cls._stop_event.wait(poll_interval)
        
        cls._worker_thread = threading.Thread(target=worker_loop, daemon=True)
        cls._worker_thread.start()
    
    @classmethod
    def stop_worker(cls):
        cls._stop_event.set()
        if cls._worker_thread and cls._worker_thread.is_alive():
            cls._worker_thread.join(timeout=10)
    
    @classmethod
    def get_task_status(cls, task_id: str) -> Optional[Dict]:
        task = AsyncTask.query.get(task_id)
        if not task:
            return None
        return task.to_dict()
    
    @classmethod
    def retry_failed_tasks(cls, task_ids: Optional[list] = None) -> int:
        query = AsyncTask.query.filter(
            AsyncTask.status.in_([AsyncTaskStatus.FAILED, AsyncTaskStatus.RETRYING])
        )
        
        if task_ids:
            query = query.filter(AsyncTask.id.in_(task_ids))
        
        tasks = query.all()
        retry_count = 0
        
        for task in tasks:
            task.status = AsyncTaskStatus.PENDING
            task.retry_count = 0
            task.error_message = None
            task.result = None
            task.scheduled_at = None
            task.started_at = None
            task.completed_at = None
            db.session.commit()
            retry_count += 1
        
        return retry_count


def init_async_tasks(app):
    if app.config.get('ASYNC_TASK_ENABLED', True):
        if app.config.get('ASYNC_TASK_AUTO_START_WORKER', True):
            with app.app_context():
                AsyncTaskService.start_worker(
                    poll_interval=app.config.get('ASYNC_TASK_POLL_INTERVAL', 5)
                )
