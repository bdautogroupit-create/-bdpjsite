# ไฟล์นี้ทำอะไร: ตัวช่วยคำนวณสถานะประกันอุปกรณ์ (ไม่ผูกกับฐานข้อมูล ทดสอบง่าย)
WARRANTY_SOON_DAYS = 90  # เหลือประกันไม่เกินกี่วันถึงเรียกว่า "ใกล้หมดประกัน"


def warranty_state(end_date, today):
    """สถานะประกัน ณ วันที่ today: หมดประกันแล้ว / ใกล้หมดประกัน / ในประกัน (ไม่ระบุวันหมดประกัน = ข้อความว่าง)"""
    if end_date is None:
        return ""
    days = (end_date - today).days
    if days < 0:
        return "หมดประกันแล้ว"
    if days <= WARRANTY_SOON_DAYS:
        return "ใกล้หมดประกัน"
    return "ในประกัน"
