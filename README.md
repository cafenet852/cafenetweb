# CafeNet File Receiver

برنامه دسکتاپ فارسی برای دریافت خودکار اسناد مشتری از Supabase (Private Storage + Realtime) و سازماندهی آن‌ها در پوشه‌های محلی.

## ساختار پروژه

```
cafenet-file-receiver/
├── main.py                     # نقطه ورود برنامه (PySide6 + System Tray)
├── config/                     # تنظیمات و ذخیره رازها (Windows Credential Manager)
├── core/                       # 버스 رویداد، وضعیت برنامه، خطاها
├── database/                   # SQLite (پیگیری دانلودها، همگام‌سازی)
├── services/                   # سرویس‌های Supabase، JWT، Realtime، دانلود، همگام‌سازی
├── storage/                    # مدیریت پوشه محلی و تایید اعتبار فایل
├── ui/                         # رابط کاربری PySide6 (4 برگ، تایت، استایل)
├── website/                    # سایت آپلود GitHub Pages (index.html)
├── tests/                      # تست‌هایpytest (Unit + Integration)
├── resources/                  # آیکون و استایل QSS
├── requirements.txt            # وابستگی‌های پایتون
├── pyproject.toml              # پیکربندی پروژه
├── build.spec                  # پیکربندی PyInstaller
├── .env.example                # مثال فایل محیطی
├── .gitignore
└── README.md
```

## آماده‌سازی و اجرا

### 1. فایل محیطی
فایل `.env.example` را کپی کرده و نام آن را `.env` بگذارید، سپس مقادیر زیر را در آن پر کنید:

```env
SUPABASE_URL=https://프로젝트.supabase.co
SUPABASE_ANON_KEY=anon-키
JWT_SECRET=راز-منحصر-به-فرد-برای-JWT
LOCAL_STORAGE_BASE=D:\CafeNet\Customers
```

مهم‌ترین متغیرها `SUPABASE_URL` و `SUPABASE_ANON_KEY` هستند که از داشبورد Supabase (Settings > API) می‌گیرید.

### 2. نصب وابستگی‌ها
```powershell
python -m pip install -r requirements.txt
```

### 3. اجرا
```powershell
python main.py
```

### 4. ساخت EXE (اختیاری)
```powershell
python -m pip install pyinstaller
pyinstaller build.spec
```

## وب‌سایت آپلود (GitHub Pages)

فایل `website/index.html` یک فرم آپلود است که با Supabase JS Client کار می‌کند. برای استفاده در GitHub Pages:
1. فایل را در یک repository جدید در GitHub بارگذاری کنید.
2. GitHub Pages را فعال کنید.
3. مقادیر `{{SUPABASE_URL}}` و `{{SUPABASE_ANON_KEY}}` را در HTML با مقادیر واقعی پروژه Supabase جایگزین کنید.
4. Edge Function‌های `create-customer` و `create-order` را در Supabase triểnک کنید (بخش 3.3 برنامه‌ریزی).

## تست‌ها
```powershell
python -m pytest tests
```

## لایسنس
مختص کافیت است.