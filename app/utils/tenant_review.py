from datetime import datetime
from app import db
from app.models import User, Contract, ContractStatus, TenantReview, TenantCredit
from app.utils.notification import NotificationService

class TenantReviewService:
    
    @staticmethod
    def can_review_contract(landlord_id, contract_id):
        contract = Contract.query.get(contract_id)
        
        if not contract:
            return False, "合同不存在"
        
        if contract.landlord_id != landlord_id:
            return False, "您不是该合同的房东"
        
        if contract.status not in [ContractStatus.EXPIRED, ContractStatus.TERMINATED]:
            return False, "只能评价已结束或已终止的合同"
        
        existing_review = TenantReview.query.filter_by(
            contract_id=contract_id,
            landlord_id=landlord_id
        ).first()
        
        if existing_review:
            return False, "您已经评价过该租客"
        
        return True, "可以评价"
    
    @staticmethod
    def create_review(
        landlord_id,
        contract_id,
        payment_score=5,
        cleanliness_score=5,
        communication_score=5,
        comment=None,
        is_anonymous=False
    ):
        can_review, message = TenantReviewService.can_review_contract(landlord_id, contract_id)
        
        if not can_review:
            raise ValueError(message)
        
        contract = Contract.query.get(contract_id)
        
        for score, name in [(payment_score, '付款'), (cleanliness_score, '卫生'), (communication_score, '沟通')]:
            if score < 1 or score > 5:
                raise ValueError(f"{name}评分必须在1-5分之间")
        
        review = TenantReview(
            tenant_id=contract.tenant_id,
            landlord_id=landlord_id,
            contract_id=contract_id,
            property_id=contract.property_id,
            payment_score=payment_score,
            cleanliness_score=cleanliness_score,
            communication_score=communication_score,
            comment=comment,
            is_anonymous=is_anonymous
        )
        
        review.calculate_overall_score()
        
        credit_profile = TenantCredit.query.filter_by(
            tenant_id=contract.tenant_id
        ).first()
        
        if not credit_profile:
            credit_profile = TenantCredit(tenant_id=contract.tenant_id)
            db.session.add(credit_profile)
        
        credit_profile.add_review(review)
        credit_profile.completed_contracts += 1
        
        db.session.add(review)
        db.session.commit()
        
        NotificationService.notify_new_review_received(review)
        
        return review
    
    @staticmethod
    def get_tenant_reviews(tenant_id, page=1, per_page=20):
        query = TenantReview.query.filter_by(
            tenant_id=tenant_id
        ).order_by(TenantReview.created_at.desc())
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return pagination
    
    @staticmethod
    def get_landlord_reviews(landlord_id, page=1, per_page=20):
        query = TenantReview.query.filter_by(
            landlord_id=landlord_id
        ).order_by(TenantReview.created_at.desc())
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return pagination
    
    @staticmethod
    def get_tenant_credit(tenant_id):
        credit_profile = TenantCredit.query.filter_by(
            tenant_id=tenant_id
        ).first()
        
        if not credit_profile:
            tenant = User.query.get(tenant_id)
            if not tenant:
                return None
            
            credit_profile = TenantCredit(tenant_id=tenant_id)
            db.session.add(credit_profile)
            db.session.commit()
        
        return credit_profile
    
    @staticmethod
    def record_payment_history(tenant_id, is_on_time):
        credit_profile = TenantCredit.query.filter_by(
            tenant_id=tenant_id
        ).first()
        
        if not credit_profile:
            credit_profile = TenantCredit(tenant_id=tenant_id)
            db.session.add(credit_profile)
        
        credit_profile.record_payment(is_on_time)
        db.session.commit()
        
        return credit_profile
    
    @staticmethod
    def get_contract_review(contract_id):
        return TenantReview.query.filter_by(
            contract_id=contract_id
        ).first()
    
    @staticmethod
    def get_review_by_id(review_id):
        return TenantReview.query.get(review_id)
    
    @staticmethod
    def get_tenant_average_score(tenant_id):
        credit_profile = TenantCredit.query.filter_by(
            tenant_id=tenant_id
        ).first()
        
        if not credit_profile:
            return 5.0, 0
        
        return credit_profile.average_score, credit_profile.total_reviews
    
    @staticmethod
    def get_pending_review_contracts(landlord_id):
        from datetime import datetime
        
        ended_contracts = Contract.query.filter(
            Contract.landlord_id == landlord_id,
            Contract.status.in_([ContractStatus.EXPIRED, ContractStatus.TERMINATED])
        ).order_by(Contract.end_date.desc()).all()
        
        pending_contracts = []
        for contract in ended_contracts:
            review = TenantReview.query.filter_by(
                contract_id=contract.id,
                landlord_id=landlord_id
            ).first()
            
            if not review:
                pending_contracts.append({
                    'contract': contract.to_dict(include_related=True),
                    'can_review': True
                })
        
        return pending_contracts
