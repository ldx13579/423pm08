from datetime import datetime
from dateutil.relativedelta import relativedelta
from app import db
from app.models import Contract, RentalApplication, Property, ContractStatus, Booking, BookingStatus, ApplicationStatus
from app.utils.notification import NotificationService
from app.utils.payment import PaymentService

class ContractService:
    
    @staticmethod
    def _validate_contract_eligibility(contract: Contract):
        if contract.property:
            if contract.property.owner_id != contract.landlord_id:
                raise ValueError(f"合同中的房源不属于签约房东。房源归属: {contract.property.owner_id}, 签约房东: {contract.landlord_id}")
        else:
            property_obj = Property.query.get(contract.property_id)
            if property_obj and property_obj.owner_id != contract.landlord_id:
                raise ValueError(f"合同中的房源不属于签约房东。房源归属: {property_obj.owner_id}, 签约房东: {contract.landlord_id}")
        
        ContractService._validate_tenant_has_booking_or_application(
            tenant_id=contract.tenant_id,
            property_id=contract.property_id,
            application_id=contract.application_id
        )
    
    @staticmethod
    def _validate_tenant_has_booking_or_application(tenant_id, property_id, application_id=None):
        has_valid_application = False
        if application_id:
            application = RentalApplication.query.filter_by(
                id=application_id,
                tenant_id=tenant_id,
                property_id=property_id
            ).first()
            if application:
                has_valid_application = True
        
        if not has_valid_application:
            application = RentalApplication.query.filter_by(
                tenant_id=tenant_id,
                property_id=property_id
            ).filter(
                RentalApplication.status.in_([
                    ApplicationStatus.APPROVED,
                    ApplicationStatus.PENDING
                ])
            ).first()
            if application:
                has_valid_application = True
        
        has_valid_booking = Booking.query.filter_by(
            tenant_id=tenant_id,
            property_id=property_id
        ).filter(
            Booking.status.in_([
                BookingStatus.PENDING,
                BookingStatus.CONFIRMED,
                BookingStatus.COMPLETED
            ])
        ).first() is not None
        
        if not has_valid_application and not has_valid_booking:
            raise ValueError(
                f"租客(ID: {tenant_id}) 没有该房源(ID: {property_id}) 的有效预约或租房申请记录。"
                f"签约前必须先预约看房或提交租房申请。"
            )
        
        return True
    
    @staticmethod
    def create_contract_from_application(application: RentalApplication):
        if application.status.value != 'approved':
            raise ValueError("租房申请未通过审核，无法创建合同")
        
        property_obj = application.property
        if not property_obj:
            raise ValueError("房源信息不存在")
        
        landlord = property_obj.owner
        if not landlord:
            raise ValueError("房东信息不存在")
        
        start_date = application.expected_move_in_date
        end_date = start_date + relativedelta(months=application.lease_months)
        
        contract = Contract(
            property_id=property_obj.id,
            tenant_id=application.tenant_id,
            landlord_id=landlord.id,
            application_id=application.id,
            start_date=start_date,
            end_date=end_date,
            monthly_rent=application.monthly_rent,
            deposit_amount=application.deposit_amount,
            payment_method='monthly',
            payment_day=1,
            status=ContractStatus.DRAFT
        )
        
        contract.generate_contract_number()
        
        contract.contract_content = ContractService._generate_contract_content(contract, property_obj, application)
        
        db.session.add(contract)
        db.session.commit()
        
        NotificationService.notify_contract_signature_request(contract, application.tenant)
        NotificationService.notify_contract_signature_request(contract, landlord)
        
        return contract
    
    @staticmethod
    def _generate_contract_content(contract: Contract, property_obj: Property, application: RentalApplication):
        landlord = property_obj.owner
        tenant = application.tenant
        
        content = f"""
========================================
         房屋租赁合同
========================================

合同编号: {contract.contract_number}
签订日期: {datetime.utcnow().strftime('%Y年%m月%d日')}

----------------------------------------
【第一条 当事人信息】

1.1 出租人（甲方）：
    姓名: {landlord.real_name if landlord and landlord.real_name else '待填写'}
    身份证号: {landlord.id_number if landlord and landlord.id_number else '待填写'}
    联系电话: {landlord.phone if landlord and landlord.phone else '待填写'}

1.2 承租人（乙方）：
    姓名: {application.tenant_name if application.tenant_name else (tenant.real_name if tenant else '待填写')}
    身份证号: {application.tenant_id_number if application.tenant_id_number else (tenant.id_number if tenant else '待填写')}
    联系电话: {application.tenant_phone if application.tenant_phone else (tenant.phone if tenant else '待填写')}

----------------------------------------
【第二条 房屋基本情况】

2.1 房屋坐落于: {property_obj.get_location()}
2.2 房屋建筑面积: {property_obj.area} 平方米
2.3 房屋户型: {property_obj.bedrooms}室{property_obj.living_rooms}厅{property_obj.bathrooms}卫
2.4 房屋用途: 居住
2.5 房屋装修情况: {property_obj.decoration if property_obj.decoration else '普通装修'}

----------------------------------------
【第三条 租赁期限】

3.1 租赁期限自 {contract.start_date.strftime('%Y年%m月%d日')} 
    至 {contract.end_date.strftime('%Y年%m月%d日')}，共计 {application.lease_months} 个月。
3.2 租赁期满或合同解除后，甲方有权收回房屋。

----------------------------------------
【第四条 租金及支付方式】

4.1 月租金: 人民币 ¥{contract.monthly_rent:,} 元整
4.2 租金支付方式: 按月支付
4.3 支付日期: 每月 {contract.payment_day} 日前支付当月租金
4.4 押金: 人民币 ¥{contract.deposit_amount:,} 元整
    押金作为房屋及附属设施的保证金，租赁期满或合同解除后，在扣除应由乙方承担的费用后，剩余部分应退还乙方。

----------------------------------------
【第五条 房屋交付及使用】

5.1 甲方应于 {contract.start_date.strftime('%Y年%m月%d日')} 前将房屋交付给乙方。
5.2 乙方应合理使用房屋及其附属设施，如因使用不当造成损坏的，应负责修复或赔偿。
5.3 租赁期间，乙方应遵守国家法律法规，不得利用房屋从事违法活动。

----------------------------------------
【第六条 房屋维护及维修】

6.1 正常的房屋大修理费用由甲方承担；日常的房屋维修费用由乙方承担。
6.2 因乙方管理使用不善造成房屋及其相连设备的损失和维修费用，由乙方承担并赔偿损失。

----------------------------------------
【第七条 合同的解除】

7.1 经甲乙双方协商一致，可以解除本合同。
7.2 因不可抗力导致本合同无法继续履行的，本合同自行解除。
7.3 乙方有下列情形之一的，甲方有权单方解除合同，收回房屋：
    （1）不按照约定支付租金达 7 日的；
    （2）欠缴各项费用达 ¥{contract.monthly_rent} 元的；
    （3）擅自改变房屋用途的；
    （4）擅自拆改变动或损坏房屋主体结构的；
    （5）利用房屋从事违法活动的。

----------------------------------------
【第八条 违约责任】

8.1 租赁期内，甲方需提前收回房屋的，应提前 30 日通知乙方，并按月租金的 200% 支付违约金。
8.2 租赁期内，乙方需提前退租的，应提前 30 日通知甲方，并按月租金的 200% 支付违约金。
8.3 乙方逾期支付租金的，每逾期一日应按日租金的 0.5% 支付滞纳金。

----------------------------------------
【第九条 其他约定事项】

{contract.special_terms if contract.special_terms else '无特别约定'}

----------------------------------------
【第十条 争议解决】

本合同项下发生的争议，由双方当事人协商解决；协商不成的，依法向房屋所在地人民法院起诉。

----------------------------------------
【第十一条 合同生效】

本合同经双方签字（或盖章）后生效。本合同一式两份，甲乙双方各执一份，具有同等法律效力。

========================================
【甲方（出租人）签字】
签字日期: ____________________

【乙方（承租人）签字】
签字日期: ____________________
========================================
"""
        return content
    
    @staticmethod
    def sign_contract(contract: Contract, user_id: int, signature_url: str = None):
        if not contract:
            raise ValueError("合同不存在")
        
        if contract.status.value == 'signed' or contract.status.value == 'active':
            raise ValueError("合同已签署完成")
        
        if contract.status.value == 'terminated' or contract.status.value == 'expired':
            raise ValueError("合同已终止或过期")
        
        if user_id == contract.landlord_id:
            ContractService._validate_contract_eligibility(contract)
        
        if user_id == contract.tenant_id:
            if contract.tenant_signed:
                raise ValueError("租客已签署合同")
            
            contract.tenant_sign(signature_url)
            
        elif user_id == contract.landlord_id:
            if contract.landlord_signed:
                raise ValueError("房东已签署合同")
            
            contract.landlord_sign(signature_url)
            
        else:
            raise ValueError("无权签署此合同")
        
        if contract.is_fully_signed():
            contract.activate()
            
            if contract.property:
                contract.property.mark_as_rented()
            
            PaymentService._create_monthly_payments_without_commit(contract)
        
        db.session.commit()
        
        if contract.is_fully_signed():
            NotificationService.notify_contract_signed(contract)
        
        return contract
    
    @staticmethod
    def get_contract_by_id(contract_id):
        return Contract.query.get(contract_id)
    
    @staticmethod
    def get_user_contracts(user_id, user_role=None):
        query = Contract.query
        
        if user_role == 'tenant' or not user_role:
            query_tenant = Contract.query.filter_by(tenant_id=user_id)
        else:
            query_tenant = Contract.query.filter_by(id=-1)
        
        if user_role == 'landlord' or not user_role:
            query_landlord = Contract.query.filter_by(landlord_id=user_id)
        else:
            query_landlord = Contract.query.filter_by(id=-1)
        
        from sqlalchemy import union_all
        query = query_tenant.union_all(query_landlord)
        
        return query.order_by(Contract.created_at.desc()).all()
    
    @staticmethod
    def terminate_contract(contract: Contract, reason: str, user_id: int):
        if not contract.is_active():
            raise ValueError("只有活跃状态的合同可以终止")
        
        if user_id not in [contract.landlord_id, contract.tenant_id]:
            raise ValueError("只有合同双方可以终止合同")
        
        contract.terminate(reason)
        db.session.commit()
        
        return contract
    
    @staticmethod
    def check_contract_expiry():
        from datetime import datetime
        
        expiring_contracts = Contract.query.filter(
            Contract.status == ContractStatus.ACTIVE,
            Contract.end_date <= datetime.utcnow()
        ).all()
        
        for contract in expiring_contracts:
            contract.status = ContractStatus.EXPIRED
            if contract.property:
                contract.property.status = 'available'
        
        db.session.commit()
        return expiring_contracts
