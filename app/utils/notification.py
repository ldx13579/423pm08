from datetime import datetime
from app import db
from app.models import Notification, NotificationType, User, Booking, RentalApplication, Contract, Payment
from app.utils.async_task import AsyncTaskService


class NotificationService:
    
    @staticmethod
    def create_notification(user_id, notification_type, title, content, related_id=None, related_type=None):
        notification = Notification(
            user_id=user_id,
            notification_type=notification_type,
            title=title,
            content=content,
            related_id=related_id,
            related_type=related_type
        )
        db.session.add(notification)
        db.session.commit()
        
        NotificationService._send_external_notification_async(user_id, notification_type, title, content)
        
        return notification
    
    @staticmethod
    def _send_external_notification_async(user_id, notification_type, title, content):
        user = User.query.get(user_id)
        if not user:
            return
        
        if user.email:
            AsyncTaskService.submit_email(
                recipient=user.email,
                subject=f"【租房平台】{title}",
                body=content,
                user_id=user_id
            )
        
        if user.phone:
            AsyncTaskService.submit_sms(
                phone_number=user.phone,
                message=content[:200] if len(content) > 200 else content,
                user_id=user_id
            )
    
    @staticmethod
    def _send_external_notification(user_id, notification_type, title, content):
        user = User.query.get(user_id)
        if not user:
            return
        
        if user.email:
            NotificationService._send_email(user.email, title, content)
        
        if user.phone:
            NotificationService._send_sms(user.phone, title, content)
    
    @staticmethod
    def _send_email(email, title, content):
        print(f"[EMAIL] To: {email}, Subject: {title}, Content: {content[:100]}...")
        return True
    
    @staticmethod
    def _send_sms(phone, title, content):
        print(f"[SMS] To: {phone}, Title: {title}, Content: {content[:100]}...")
        return True
    
    @staticmethod
    def notify_booking_request(booking: Booking):
        landlord = booking.property.owner
        
        title = "新的看房预约请求"
        content = f"您的房源「{booking.property.title}」收到新的看房预约请求。\n" \
                  f"预约人：{booking.contact_name}\n" \
                  f"联系电话：{booking.contact_phone}\n" \
                  f"预约日期：{booking.booking_date.strftime('%Y-%m-%d')}\n" \
                  f"期望时间：{booking.preferred_time}"
        
        NotificationService.create_notification(
            user_id=landlord.id,
            notification_type=NotificationType.BOOKING_REQUEST,
            title=title,
            content=content,
            related_id=booking.id,
            related_type='booking'
        )
    
    @staticmethod
    def notify_booking_confirmed(booking: Booking):
        tenant = booking.tenant
        confirmed_time = booking.confirmed_time or booking.booking_date
        
        title = "看房预约已确认"
        content = f"您预约的房源「{booking.property.title}」看房时间已确认。\n" \
                  f"确认时间：{confirmed_time.strftime('%Y-%m-%d %H:%M')}\n" \
                  f"房东留言：{booking.landlord_message or '无'}"
        
        NotificationService.create_notification(
            user_id=tenant.id,
            notification_type=NotificationType.BOOKING_CONFIRMED,
            title=title,
            content=content,
            related_id=booking.id,
            related_type='booking'
        )
    
    @staticmethod
    def notify_booking_rejected(booking: Booking):
        tenant = booking.tenant
        
        title = "看房预约已被拒绝"
        content = f"您预约的房源「{booking.property.title}」看房请求已被房东拒绝。\n" \
                  f"拒绝原因：{booking.landlord_message or '无'}"
        
        NotificationService.create_notification(
            user_id=tenant.id,
            notification_type=NotificationType.BOOKING_REJECTED,
            title=title,
            content=content,
            related_id=booking.id,
            related_type='booking'
        )
    
    @staticmethod
    def notify_application_submitted(application: RentalApplication):
        landlord = application.property.owner
        
        title = "新的租房申请"
        content = f"您的房源「{application.property.title}」收到新的租房申请。\n" \
                  f"申请人：{application.tenant_name}\n" \
                  f"联系电话：{application.tenant_phone}\n" \
                  f"期望入住日期：{application.expected_move_in_date.strftime('%Y-%m-%d')}\n" \
                  f"租期：{application.lease_months}个月\n" \
                  f"申请租金：¥{application.monthly_rent}/月"
        
        NotificationService.create_notification(
            user_id=landlord.id,
            notification_type=NotificationType.APPLICATION_SUBMITTED,
            title=title,
            content=content,
            related_id=application.id,
            related_type='application'
        )
    
    @staticmethod
    def notify_application_approved(application: RentalApplication):
        tenant = application.tenant
        
        title = "租房申请已通过"
        content = f"恭喜您！您的租房申请已通过。\n" \
                  f"房源：{application.property.title}\n" \
                  f"房东反馈：{application.landlord_feedback or '无'}\n" \
                  f"请尽快完成电子签约。"
        
        NotificationService.create_notification(
            user_id=tenant.id,
            notification_type=NotificationType.APPLICATION_APPROVED,
            title=title,
            content=content,
            related_id=application.id,
            related_type='application'
        )
    
    @staticmethod
    def notify_application_rejected(application: RentalApplication):
        tenant = application.tenant
        
        title = "租房申请未通过"
        content = f"很抱歉，您的租房申请未通过。\n" \
                  f"房源：{application.property.title}\n" \
                  f"拒绝原因：{application.landlord_feedback or '无'}"
        
        NotificationService.create_notification(
            user_id=tenant.id,
            notification_type=NotificationType.APPLICATION_REJECTED,
            title=title,
            content=content,
            related_id=application.id,
            related_type='application'
        )
    
    @staticmethod
    def notify_contract_signature_request(contract: Contract, user: User):
        title = "请签署租房合同"
        content = f"您需要签署租房合同。\n" \
                  f"合同编号：{contract.contract_number}\n" \
                  f"房源：{contract.property.title if contract.property else '未知'}\n" \
                  f"租期：{contract.start_date.strftime('%Y-%m-%d')} 至 {contract.end_date.strftime('%Y-%m-%d')}\n" \
                  f"月租金：¥{contract.monthly_rent}"
        
        NotificationService.create_notification(
            user_id=user.id,
            notification_type=NotificationType.CONTRACT_SIGNATURE_REQUEST,
            title=title,
            content=content,
            related_id=contract.id,
            related_type='contract'
        )
    
    @staticmethod
    def notify_contract_signed(contract: Contract):
        landlord_notification_title = "合同已签署完成"
        landlord_notification_content = f"租房合同已由双方签署完成。\n" \
                                        f"合同编号：{contract.contract_number}\n" \
                                        f"租客：{contract.tenant.real_name if contract.tenant else '未知'}\n" \
                                        f"租期：{contract.start_date.strftime('%Y-%m-%d')} 至 {contract.end_date.strftime('%Y-%m-%d')}"
        
        NotificationService.create_notification(
            user_id=contract.landlord_id,
            notification_type=NotificationType.CONTRACT_SIGNED,
            title=landlord_notification_title,
            content=landlord_notification_content,
            related_id=contract.id,
            related_type='contract'
        )
        
        tenant_notification_title = "合同已签署完成"
        tenant_notification_content = f"租房合同已由双方签署完成。\n" \
                                      f"合同编号：{contract.contract_number}\n" \
                                      f"房东：{contract.property.owner.real_name if contract.property and contract.property.owner else '未知'}\n" \
                                      f"租期：{contract.start_date.strftime('%Y-%m-%d')} 至 {contract.end_date.strftime('%Y-%m-%d')}"
        
        NotificationService.create_notification(
            user_id=contract.tenant_id,
            notification_type=NotificationType.CONTRACT_SIGNED,
            title=tenant_notification_title,
            content=tenant_notification_content,
            related_id=contract.id,
            related_type='contract'
        )
    
    @staticmethod
    def notify_payment_due(payment: Payment):
        tenant = payment.tenant
        contract = payment.contract
        
        title = "租金即将到期提醒"
        content = f"您的租金即将到期，请及时支付。\n" \
                  f"账单周期：{payment.payment_period}\n" \
                  f"应付金额：¥{payment.total_amount}\n" \
                  f"到期日期：{payment.due_date.strftime('%Y-%m-%d')}"
        
        NotificationService.create_notification(
            user_id=tenant.id,
            notification_type=NotificationType.PAYMENT_DUE,
            title=title,
            content=content,
            related_id=payment.id,
            related_type='payment'
        )
    
    @staticmethod
    def notify_payment_overdue(payment: Payment):
        tenant = payment.tenant
        
        title = "租金已逾期，请尽快支付"
        content = f"您的租金已逾期，请尽快支付。\n" \
                  f"账单周期：{payment.payment_period}\n" \
                  f"应付金额：¥{payment.amount}\n" \
                  f"滞纳金：¥{payment.late_fee}\n" \
                  f"应付总额：¥{payment.total_amount}\n" \
                  f"逾期天数：{(datetime.utcnow() - payment.due_date).days}天"
        
        NotificationService.create_notification(
            user_id=tenant.id,
            notification_type=NotificationType.PAYMENT_OVERDUE,
            title=title,
            content=content,
            related_id=payment.id,
            related_type='payment'
        )
        
        payment.late_notice_sent = True
        payment.late_notice_sent_at = datetime.utcnow()
        db.session.commit()
    
    @staticmethod
    def notify_payment_confirmed(payment: Payment):
        tenant = payment.tenant
        contract = payment.contract
        landlord = contract.property.owner if contract and contract.property else None
        
        tenant_title = "租金支付成功"
        tenant_content = f"您的租金已支付成功。\n" \
                         f"账单周期：{payment.payment_period}\n" \
                         f"支付金额：¥{payment.total_amount}\n" \
                         f"支付时间：{payment.paid_at.strftime('%Y-%m-%d %H:%M') if payment.paid_at else '未知'}"
        
        NotificationService.create_notification(
            user_id=tenant.id,
            notification_type=NotificationType.PAYMENT_CONFIRMED,
            title=tenant_title,
            content=tenant_content,
            related_id=payment.id,
            related_type='payment'
        )
        
        if landlord:
            landlord_title = "收到租金支付"
            landlord_content = f"收到租客租金支付。\n" \
                              f"房源：{contract.property.title if contract and contract.property else '未知'}\n" \
                              f"租客：{tenant.real_name if tenant else '未知'}\n" \
                              f"账单周期：{payment.payment_period}\n" \
                              f"收到金额：¥{payment.total_amount}"
            
            NotificationService.create_notification(
                user_id=landlord.id,
                notification_type=NotificationType.PAYMENT_CONFIRMED,
                title=landlord_title,
                content=landlord_content,
                related_id=payment.id,
                related_type='payment'
            )
    
    @staticmethod
    def get_user_notifications(user_id, unread_only=False, limit=20):
        query = Notification.query.filter_by(user_id=user_id)
        
        if unread_only:
            query = query.filter_by(is_read=False)
        
        return query.order_by(Notification.created_at.desc()).limit(limit).all()
    
    @staticmethod
    def mark_all_as_read(user_id):
        Notification.query.filter_by(user_id=user_id, is_read=False).update(
            {'is_read': True, 'read_at': datetime.utcnow()}
        )
        db.session.commit()
    
    @staticmethod
    def get_unread_count(user_id):
        return Notification.query.filter_by(user_id=user_id, is_read=False).count()
    
    @staticmethod
    def notify_contract_expiry(contract, days_before):
        landlord_title = f"合同即将到期提醒（{days_before}天后）"
        landlord_content = f"您的租房合同即将到期。\n" \
                          f"合同编号：{contract.contract_number}\n" \
                          f"房源：{contract.property.title if contract.property else '未知'}\n" \
                          f"租客：{contract.tenant.real_name if contract.tenant else '未知'}\n" \
                          f"到期日期：{contract.end_date.strftime('%Y-%m-%d')}\n" \
                          f"请及时与租客确认是否续租或办理退租手续。"
        
        NotificationService.create_notification(
            user_id=contract.landlord_id,
            notification_type=NotificationType.CONTRACT_EXPIRY_REMINDER,
            title=landlord_title,
            content=landlord_content,
            related_id=contract.id,
            related_type='contract'
        )
        
        tenant_title = f"合同即将到期提醒（{days_before}天后）"
        tenant_content = f"您的租房合同即将到期。\n" \
                        f"合同编号：{contract.contract_number}\n" \
                        f"房源：{contract.property.title if contract.property else '未知'}\n" \
                        f"房东：{contract.property.owner.real_name if contract.property and contract.property.owner else '未知'}\n" \
                        f"到期日期：{contract.end_date.strftime('%Y-%m-%d')}\n" \
                        f"请及时与房东确认是否续租或办理退租手续。"
        
        NotificationService.create_notification(
            user_id=contract.tenant_id,
            notification_type=NotificationType.CONTRACT_EXPIRY_REMINDER,
            title=tenant_title,
            content=tenant_content,
            related_id=contract.id,
            related_type='contract'
        )
    
    @staticmethod
    def notify_landlord_verification_approved(verification):
        landlord = verification.landlord
        if not landlord:
            return
        
        title = "房东实名认证已通过"
        content = f"恭喜您！您的房东实名认证已通过审核。\n" \
                  f"现在您可以发布房源了。\n" \
                  f"审核时间：{verification.reviewed_at.strftime('%Y-%m-%d %H:%M') if verification.reviewed_at else '未知'}"
        
        NotificationService.create_notification(
            user_id=landlord.id,
            notification_type=NotificationType.LANDLORD_VERIFICATION_APPROVED,
            title=title,
            content=content,
            related_id=verification.id,
            related_type='landlord_verification'
        )
    
    @staticmethod
    def notify_landlord_verification_rejected(verification):
        landlord = verification.landlord
        if not landlord:
            return
        
        title = "房东实名认证未通过"
        content = f"很抱歉，您的房东实名认证未通过审核。\n" \
                  f"拒绝原因：{verification.review_notes or '请重新提交更清晰的证明材料'}\n" \
                  f"审核时间：{verification.reviewed_at.strftime('%Y-%m-%d %H:%M') if verification.reviewed_at else '未知'}"
        
        NotificationService.create_notification(
            user_id=landlord.id,
            notification_type=NotificationType.LANDLORD_VERIFICATION_REJECTED,
            title=title,
            content=content,
            related_id=verification.id,
            related_type='landlord_verification'
        )
    
    @staticmethod
    def notify_new_review_received(review):
        tenant = review.tenant
        if not tenant:
            return
        
        title = "收到新的租客评价"
        content = f"您收到了房东的评价。\n" \
                  f"房源：{review.property.title if review.property else '未知'}\n" \
                  f"综合评分：{review.overall_score}分\n" \
                  f"评价内容：{review.comment or '无'}"
        
        NotificationService.create_notification(
            user_id=tenant.id,
            notification_type=NotificationType.NEW_REVIEW_RECEIVED,
            title=title,
            content=content,
            related_id=review.id,
            related_type='tenant_review'
        )
