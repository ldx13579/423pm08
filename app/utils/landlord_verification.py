from datetime import datetime
from flask import current_app
from app import db
from app.models import User, LandlordVerification, LandlordVerificationStatus, VerificationStatus
from app.utils.notification import NotificationService
from app.utils.file_upload import save_image

class LandlordVerificationService:
    
    @staticmethod
    def create_verification_request(
        landlord_id,
        id_card_front_file,
        id_card_back_file,
        id_number,
        real_name,
        property_proof_files=None,
        property_proof_type=None,
        additional_notes=None
    ):
        landlord = User.query.get(landlord_id)
        if not landlord:
            raise ValueError("用户不存在")
        
        if not landlord.is_landlord():
            raise ValueError("只有房东可以申请实名认证")
        
        existing_pending = LandlordVerification.query.filter(
            LandlordVerification.landlord_id == landlord_id,
            LandlordVerification.status == LandlordVerificationStatus.PENDING
        ).first()
        
        if existing_pending:
            raise ValueError("您已有待审核的认证申请，请等待审核结果")
        
        existing_verified = LandlordVerification.query.filter(
            LandlordVerification.landlord_id == landlord_id,
            LandlordVerification.status == LandlordVerificationStatus.VERIFIED
        ).first()
        
        if existing_verified:
            raise ValueError("您已经通过实名认证，无需重复申请")
        
        id_card_front_result = save_image(id_card_front_file, 'verification')
        if not id_card_front_result:
            raise ValueError("身份证正面上传失败")
        
        id_card_back_result = save_image(id_card_back_file, 'verification')
        if not id_card_back_result:
            raise ValueError("身份证背面上传失败")
        
        property_proof_urls = []
        if property_proof_files:
            for file in property_proof_files:
                if file and file.filename:
                    result = save_image(file, 'verification')
                    if result:
                        property_proof_urls.append(result['url'])
        
        verification = LandlordVerification(
            landlord_id=landlord_id,
            id_card_front_url=id_card_front_result['url'],
            id_card_back_url=id_card_back_result['url'],
            id_number=id_number,
            real_name=real_name,
            property_proof_type=property_proof_type,
            additional_notes=additional_notes,
            status=LandlordVerificationStatus.PENDING
        )
        
        if property_proof_urls:
            verification.set_property_proof_urls(property_proof_urls)
        
        db.session.add(verification)
        db.session.commit()
        
        return verification
    
    @staticmethod
    def get_verification_by_id(verification_id):
        return LandlordVerification.query.get(verification_id)
    
    @staticmethod
    def get_landlord_verification(landlord_id):
        return LandlordVerification.query.filter_by(
            landlord_id=landlord_id
        ).order_by(LandlordVerification.created_at.desc()).first()
    
    @staticmethod
    def get_pending_verifications(page=1, per_page=20):
        query = LandlordVerification.query.filter_by(
            status=LandlordVerificationStatus.PENDING
        ).order_by(LandlordVerification.created_at.asc())
        
        return query.paginate(page=page, per_page=per_page, error_out=False)
    
    @staticmethod
    def approve_verification(verification_id, reviewer_id, review_notes=None):
        verification = LandlordVerification.query.get(verification_id)
        
        if not verification:
            raise ValueError("认证申请不存在")
        
        if verification.status != LandlordVerificationStatus.PENDING:
            raise ValueError("只能审核待处理的申请")
        
        verification.approve(reviewer_id, review_notes)
        db.session.commit()
        
        NotificationService.notify_landlord_verification_approved(verification)
        
        return verification
    
    @staticmethod
    def reject_verification(verification_id, reviewer_id, review_notes):
        verification = LandlordVerification.query.get(verification_id)
        
        if not verification:
            raise ValueError("认证申请不存在")
        
        if verification.status != LandlordVerificationStatus.PENDING:
            raise ValueError("只能审核待处理的申请")
        
        if not review_notes:
            raise ValueError("请提供拒绝原因")
        
        verification.reject(reviewer_id, review_notes)
        db.session.commit()
        
        NotificationService.notify_landlord_verification_rejected(verification)
        
        return verification
    
    @staticmethod
    def is_landlord_verified(landlord_id):
        landlord = User.query.get(landlord_id)
        if not landlord:
            return False
        
        if landlord.id_verification_status == VerificationStatus.VERIFIED:
            return True
        
        verified = LandlordVerification.query.filter(
            LandlordVerification.landlord_id == landlord_id,
            LandlordVerification.status == LandlordVerificationStatus.VERIFIED
        ).first()
        
        return verified is not None
    
    @staticmethod
    def require_verification(landlord_id, action="发布房源"):
        if not LandlordVerificationService.is_landlord_verified(landlord_id):
            raise ValueError(f"您需要完成房东实名认证才能{action}。请先提交认证申请。")
        return True
    
    @staticmethod
    def get_verification_status(landlord_id):
        landlord = User.query.get(landlord_id)
        if not landlord:
            return None
        
        latest_verification = LandlordVerification.query.filter_by(
            landlord_id=landlord_id
        ).order_by(LandlordVerification.created_at.desc()).first()
        
        is_verified = LandlordVerificationService.is_landlord_verified(landlord_id)
        
        return {
            'landlord_id': landlord_id,
            'is_verified': is_verified,
            'latest_verification': latest_verification.to_dict() if latest_verification else None,
            'user_verification_status': landlord.id_verification_status.value if landlord.id_verification_status else 'pending'
        }
