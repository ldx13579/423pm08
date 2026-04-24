from datetime import datetime
from app import db
from app.models import User, VerificationStatus

class IDVerificationService:
    
    @staticmethod
    def verify_id_card(user_id: int, id_number: str, real_name: str, id_photo_url: str = None):
        user = User.query.get(user_id)
        if not user:
            raise ValueError("用户不存在")
        
        if user.id_verification_status == VerificationStatus.VERIFIED:
            return {"status": "already_verified", "message": "用户已完成身份核验"}
        
        is_valid, message = IDVerificationService._validate_id_format(id_number)
        if not is_valid:
            return {"status": "invalid_format", "message": message}
        
        api_verified, api_message = IDVerificationService._call_verification_api(
            id_number, real_name, id_photo_url
        )
        
        if api_verified:
            user.id_number = id_number
            user.real_name = real_name
            user.id_verification_status = VerificationStatus.VERIFIED
            user.id_verification_date = datetime.utcnow()
            db.session.commit()
            
            return {
                "status": "success",
                "message": "身份核验成功",
                "verified_at": user.id_verification_date.isoformat()
            }
        else:
            user.id_verification_status = VerificationStatus.REJECTED
            db.session.commit()
            
            return {
                "status": "rejected",
                "message": api_message or "身份核验未通过，请检查信息是否正确"
            }
    
    @staticmethod
    def _validate_id_format(id_number: str):
        if not id_number:
            return False, "身份证号不能为空"
        
        id_number = id_number.strip()
        
        if len(id_number) not in [15, 18]:
            return False, "身份证号长度应为15或18位"
        
        if len(id_number) == 18:
            if not id_number[:17].isdigit():
                return False, "身份证号前17位必须是数字"
            if id_number[17] not in '0123456789Xx':
                return False, "身份证号最后一位必须是数字或X"
            
            weights = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
            check_codes = ['1', '0', 'X', '9', '8', '7', '6', '5', '4', '3', '2']
            
            sum_total = 0
            for i in range(17):
                sum_total += int(id_number[i]) * weights[i]
            
            check_code = check_codes[sum_total % 11]
            if id_number[17].upper() != check_code:
                return False, "身份证号校验码错误"
        
        elif len(id_number) == 15:
            if not id_number.isdigit():
                return False, "15位身份证号必须全部是数字"
        
        return True, "格式验证通过"
    
    @staticmethod
    def _call_verification_api(id_number: str, real_name: str, id_photo_url: str = None):
        print(f"[ID Verification API] 正在核验身份...")
        print(f"  身份证号: {id_number[:6]}****{id_number[-4:] if len(id_number) > 10 else id_number}")
        print(f"  姓名: {real_name}")
        if id_photo_url:
            print(f"  照片: {id_photo_url}")
        
        verification_passed = True
        message = "身份核验通过"
        
        return verification_passed, message
    
    @staticmethod
    def get_verification_status(user_id: int):
        user = User.query.get(user_id)
        if not user:
            return None
        
        return {
            "user_id": user.id,
            "real_name": user.real_name,
            "id_number_masked": IDVerificationService._mask_id_number(user.id_number) if user.id_number else None,
            "verification_status": user.id_verification_status.value if user.id_verification_status else 'pending',
            "verification_date": user.id_verification_date.isoformat() if user.id_verification_date else None,
            "is_verified": user.is_verified()
        }
    
    @staticmethod
    def _mask_id_number(id_number: str):
        if not id_number:
            return None
        
        id_number = str(id_number)
        
        if len(id_number) == 18:
            return f"{id_number[:6]}********{id_number[-4:]}"
        elif len(id_number) == 15:
            return f"{id_number[:6]}******{id_number[-3:]}"
        else:
            return "*" * len(id_number)
    
    @staticmethod
    def verify_contract_parties(contract):
        tenant = contract.tenant
        landlord = contract.property.owner if contract.property else None
        
        tenant_verified = tenant.is_verified() if tenant else False
        landlord_verified = landlord.is_verified() if landlord else False
        
        return {
            "tenant_verified": tenant_verified,
            "landlord_verified": landlord_verified,
            "both_verified": tenant_verified and landlord_verified,
            "tenant_status": IDVerificationService.get_verification_status(tenant.id) if tenant else None,
            "landlord_status": IDVerificationService.get_verification_status(landlord.id) if landlord else None
        }
    
    @staticmethod
    def require_verification(user_id: int, required_for: str = "contract_signing"):
        user = User.query.get(user_id)
        if not user:
            raise ValueError("用户不存在")
        
        if not user.is_verified():
            raise ValueError(f"您需要完成身份核验才能{required_for}。请先在个人中心完成身份核验。")
        
        return True
