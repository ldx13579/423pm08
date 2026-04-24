from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from flask import current_app
from app import db
from app.models import Payment, Contract, Receipt, PaymentStatus
from app.utils.notification import NotificationService

DAILY_LATE_FEE_RATE = 0.005
LATE_FEE_GRACE_DAYS = 3

class PaymentService:
    
    @staticmethod
    def _get_daily_late_fee_rate():
        return current_app.config.get('DAILY_LATE_FEE_RATE', DAILY_LATE_FEE_RATE)
    
    @staticmethod
    def _get_late_fee_grace_days():
        return current_app.config.get('LATE_FEE_GRACE_DAYS', LATE_FEE_GRACE_DAYS)
    
    @staticmethod
    def _calculate_lease_months(start_date, end_date):
        if start_date >= end_date:
            return 0
        
        months = (end_date.year - start_date.year) * 12 + (end_date.month - start_date.month)
        
        if end_date.day > start_date.day:
            months += 1
        
        return max(1, months)
    
    @staticmethod
    def _generate_payments_list(contract: Contract):
        from dateutil.relativedelta import relativedelta
        
        start_date = contract.start_date
        end_date = contract.end_date
        
        payments = []
        
        if contract.deposit_amount > 0:
            deposit_payment = Payment(
                contract_id=contract.id,
                tenant_id=contract.tenant_id,
                amount=contract.deposit_amount,
                late_fee=0,
                total_amount=contract.deposit_amount,
                due_date=start_date,
                status=PaymentStatus.PENDING,
                payment_period='押金',
                is_deposit=True
            )
            deposit_payment.generate_payment_number()
            payments.append(deposit_payment)
        
        lease_months = PaymentService._calculate_lease_months(start_date, end_date)
        
        current_date = start_date
        for month_index in range(lease_months):
            payment_period = f"{current_date.strftime('%Y年%m月')}"
            
            monthly_payment = Payment(
                contract_id=contract.id,
                tenant_id=contract.tenant_id,
                amount=contract.monthly_rent,
                late_fee=0,
                total_amount=contract.monthly_rent,
                due_date=current_date,
                status=PaymentStatus.PENDING,
                payment_period=payment_period,
                is_deposit=False
            )
            monthly_payment.generate_payment_number()
            payments.append(monthly_payment)
            
            current_date = current_date + relativedelta(months=1)
        
        return payments
    
    @staticmethod
    def _create_monthly_payments_without_commit(contract: Contract):
        payments = PaymentService._generate_payments_list(contract)
        
        for payment in payments:
            db.session.add(payment)
        
        return payments
    
    @staticmethod
    def create_monthly_payments(contract: Contract):
        payments = PaymentService._create_monthly_payments_without_commit(contract)
        db.session.commit()
        return payments
    
    @staticmethod
    def process_payment(payment: Payment, payment_method: str, transaction_id: str = None):
        if payment.status != PaymentStatus.PENDING:
            raise ValueError("该账单不是待支付状态")
        
        if payment.is_overdue():
            daily_rate = PaymentService._get_daily_late_fee_rate()
            grace_days = PaymentService._get_late_fee_grace_days()
            payment.calculate_late_fee(daily_rate, grace_days)
        
        payment.mark_as_paid(payment_method, transaction_id)
        
        receipt = PaymentService._create_receipt(payment)
        
        db.session.commit()
        
        NotificationService.notify_payment_confirmed(payment)
        
        return payment, receipt
    
    @staticmethod
    def _create_receipt(payment: Payment):
        receipt = Receipt(
            payment_id=payment.id,
            tenant_id=payment.tenant_id,
            amount=payment.total_amount,
            payment_date=payment.paid_at or datetime.utcnow(),
            payment_method=payment.payment_method
        )
        receipt.generate_receipt_number()
        
        receipt_content = PaymentService._generate_receipt_content(payment, receipt)
        receipt.receipt_file = None
        
        db.session.add(receipt)
        return receipt
    
    @staticmethod
    def _generate_receipt_content(payment: Payment, receipt: Receipt):
        contract = payment.contract
        property_obj = contract.property if contract else None
        
        daily_rate_percent = PaymentService._get_daily_late_fee_rate() * 100
        grace_days = PaymentService._get_late_fee_grace_days()
        
        content = f"""
========================================
         电子租金收据
========================================

收据编号: {receipt.receipt_number}
开具日期: {receipt.created_at.strftime('%Y-%m-%d %H:%M:%S')}

----------------------------------------
【收款信息】
收款人: {property_obj.owner.real_name if property_obj and property_obj.owner else '房东'}
收款日期: {payment.paid_at.strftime('%Y-%m-%d') if payment.paid_at else '未知'}
收款金额: ¥{payment.total_amount:,}
支付方式: {payment.payment_method or '未知'}

----------------------------------------
【账单明细】
房源: {property_obj.title if property_obj else '未知'}
地址: {property_obj.get_location() if property_obj else '未知'}
账单周期: {payment.payment_period}
账单类型: {'押金' if payment.is_deposit else '租金'}

租金: ¥{payment.amount:,}
滞纳金: ¥{payment.late_fee:,}
合计: ¥{payment.total_amount:,}

----------------------------------------
【滞纳金规则说明】
- 宽限期: 逾期后 {grace_days} 天内不计滞纳金
- 日利率: 逾期每日按应付金额的 {daily_rate_percent}% 计算
- 计算公式: 滞纳金 = 应付金额 × {daily_rate_percent}% × 逾期天数

----------------------------------------
【双方信息】
租客: {payment.tenant.real_name if payment.tenant else '未知'}
联系电话: {payment.tenant.phone if payment.tenant else '未知'}

========================================
此收据为电子凭证，具有同等法律效力
========================================
"""
        return content
    
    @staticmethod
    def get_receipt_content(receipt: Receipt):
        payment = receipt.payment
        if not payment:
            return None
        return PaymentService._generate_receipt_content(payment, receipt)
    
    @staticmethod
    def check_overdue_payments():
        from datetime import datetime
        
        overdue_payments = Payment.query.filter(
            Payment.status == PaymentStatus.PENDING,
            Payment.due_date < datetime.utcnow()
        ).all()
        
        daily_rate = PaymentService._get_daily_late_fee_rate()
        grace_days = PaymentService._get_late_fee_grace_days()
        
        for payment in overdue_payments:
            payment.status = PaymentStatus.OVERDUE
            
            if not payment.late_notice_sent:
                days_overdue = (datetime.utcnow() - payment.due_date).days
                
                if days_overdue > grace_days:
                    payment.calculate_late_fee(daily_rate, grace_days)
                    NotificationService.notify_payment_overdue(payment)
        
        db.session.commit()
        return overdue_payments
    
    @staticmethod
    def send_due_reminders(days_before=3):
        from datetime import datetime, timedelta
        
        due_date_threshold = datetime.utcnow() + timedelta(days=days_before)
        
        upcoming_payments = Payment.query.filter(
            Payment.status == PaymentStatus.PENDING,
            Payment.due_date <= due_date_threshold,
            Payment.due_date > datetime.utcnow()
        ).all()
        
        for payment in upcoming_payments:
            days_until_due = (payment.due_date - datetime.utcnow()).days
            if days_until_due <= days_before:
                NotificationService.notify_payment_due(payment)
        
        return upcoming_payments
    
    @staticmethod
    def get_payment_history(tenant_id, limit=50):
        return Payment.query.filter_by(
            tenant_id=tenant_id
        ).order_by(
            Payment.due_date.desc()
        ).limit(limit).all()
    
    @staticmethod
    def get_contract_payments(contract_id):
        return Payment.query.filter_by(
            contract_id=contract_id
        ).order_by(
            Payment.due_date.asc()
        ).all()
