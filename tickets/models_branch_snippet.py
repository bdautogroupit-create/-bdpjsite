# นำฟิลด์ branch นี้ไปเพิ่มในคลาส Ticket ในไฟล์ tickets/models.py
# และนำ 'branch' ไปแสดงใน __str__ หรือเมธอดที่ต้องการได้ทันที

    branch = models.ForeignKey(
        'assets.Branch',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="สาขา"
    )
