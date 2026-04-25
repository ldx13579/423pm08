from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from app import db
from app.models import Contract, ContractStatus, ContractReminder, ContractReminderType
from app.utils.notification import NotificationService

class ContractReminderService:
    
    REMINDER_SCHEDULE = [
        {'type': ContractReminderType.EXPIRY_15_DAYS, 'days_before': 15},
        {'type': ContractReminderType.EXPIRY_7_DAYS, 'days_before': 7},
        {'type': ContractReminderType.EXPIRY_1_DAY, 'days_before': 1},
    ]
    
    @staticmethod
    def create_reminders_for_contract(contract):
        if not contract or not contract.is_active():
            return []
        
        reminders = []
        
        for schedule in ContractReminderService.REMINDER_SCHEDULE:
            existing = ContractReminder.query.filter_by(
                contract_id=contract.id,
                reminder_type=schedule['type']
            ).first()
            
            if not existing:
                reminder = ContractReminder(
                    contract_id=contract.id,
                    reminder_type=schedule['type'],
                    reminder_days_before=schedule['days_before'],
                    is_sent=False
                )
                db.session.add(reminder)
                reminders.append(reminder)
        
        if reminders:
            db.session.commit()
        
        return reminders
    
    @staticmethod
    def check_and_send_reminders():
        now = datetime.utcnow()
        today = now.date()
        
        active_contracts = Contract.query.filter(
            Contract.status == ContractStatus.ACTIVE,
            Contract.end_date > now
        ).all()
        
        sent_count = 0
        
        for contract in active_contracts:
            ContractReminderService.create_reminders_for_contract(contract)
            
            for schedule in ContractReminderService.REMINDER_SCHEDULE:
                reminder = ContractReminder.query.filter_by(
                    contract_id=contract.id,
                    reminder_type=schedule['type'],
                    is_sent=False
                ).first()
                
                if not reminder:
                    continue
                
                reminder_date = contract.end_date.date() - timedelta(days=schedule['days_before'])
                
                if today >= reminder_date:
                    NotificationService.notify_contract_expiry(
                        contract, schedule['days_before']
                    )
                    
                    reminder.mark_as_sent()
                    sent_count += 1
        
        if sent_count > 0:
            db.session.commit()
        
        return sent_count
    
    @staticmethod
    def get_upcoming_expiring_contracts(user_id, user_role=None, days_before=30):
        from datetime import datetime, timedelta
        
        threshold_date = datetime.utcnow() + timedelta(days=days_before)
        
        query = Contract.query.filter(
            Contract.status == ContractStatus.ACTIVE,
            Contract.end_date <= threshold_date
        ).order_by(Contract.end_date.asc())
        
        if user_role == 'landlord':
            query = query.filter(Contract.landlord_id == user_id)
        elif user_role == 'tenant':
            query = query.filter(Contract.tenant_id == user_id)
        
        contracts = query.all()
        
        result = []
        for contract in contracts:
            days_until_expiry = (contract.end_date - datetime.utcnow()).days
            
            reminders_sent = []
            for reminder in contract.reminders:
                if reminder.is_sent:
                    reminders_sent.append({
                        'type': reminder.reminder_type.value,
                        'days_before': reminder.reminder_days_before,
                        'sent_at': reminder.sent_at.isoformat() if reminder.sent_at else None
                    })
            
            result.append({
                'contract': contract.to_dict(include_related=True),
                'days_until_expiry': days_until_expiry,
                'reminders_sent': reminders_sent
            })
        
        return result
    
    @staticmethod
    def get_contract_reminders(contract_id):
        reminders = ContractReminder.query.filter_by(
            contract_id=contract_id
        ).order_by(ContractReminder.reminder_days_before.desc()).all()
        
        return [
            {
                'id': r.id,
                'type': r.reminder_type.value,
                'days_before': r.reminder_days_before,
                'is_sent': r.is_sent,
                'sent_at': r.sent_at.isoformat() if r.sent_at else None,
                'created_at': r.created_at.isoformat() if r.created_at else None
            }
            for r in reminders
        ]
