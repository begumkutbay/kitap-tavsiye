"""Supabase bağlantısı. İkisi de boşsa uygulama üyeliksiz, yalnızca cihazda çalışır.

ANAHTAR yalnızca "Publishable key" (sb_publishable_...) olmalı. Bu anahtar herkese açık
olacak biçimde tasarlanmıştır; verileri supabase/kurulum.sql içindeki kurallar korur.
"Secret key" (sb_secret_...) ya da "service_role" BURAYA ASLA YAZILMAZ.
"""

URL = "https://vulcnkoklzotmlovmepl.supabase.co"
ANAHTAR = "sb_publishable_lf6-A4WIBsfZIEMtJgjUCQ_viBqcxki"
