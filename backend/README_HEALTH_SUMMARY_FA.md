# خلاصه سلامت اتصال ARVAN AI

ماژول `backend/health_summary.py` خلاصه‌ای از وضعیت اتصال ترمینال MT5، ورود حساب و تازگی tick می‌سازد. ورودی باید از قبل توسط لایه اتصال جمع‌آوری شده باشد؛ این ماژول خودش MT5 را صدا نمی‌زند.

نمونه:

```python
from backend.health_summary import summarize_bridge_health

result = summarize_bridge_health({
    "connected": True,
    "account_logged_in": True,
    "tick_age_seconds": 4.5,
})
print(result["status"])  # healthy
```

اگر tick قدیمی یا داده اتصال ناقص باشد، وضعیت `degraded` و هشدارهای مناسب بازگردانده می‌شود. کلید `orders_enabled` همیشه `False` است. این تشخیص تضمین‌کننده سلامت معامله یا سود نیست.
