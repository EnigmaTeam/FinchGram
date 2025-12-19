import time
import os
from instagrapi import Client
import telebot

# --- تنظیمات ---
INSTA_USERNAME = 'your_fake_insta_username'  # نام کاربری
INSTA_PASSWORD = 'your_password'             # رمز عبور
TELEGRAM_TOKEN = 'YOUR_TELEGRAM_BOT_TOKEN'   # توکن تلگرام
MY_TELEGRAM_ID = 'YOUR_NUMERIC_CHAT_ID'      # آیدی عددی شما
SESSION_FILE = "session.json"                # نام فایل ذخیره سشن

# راه اندازی ربات تلگرام
bot = telebot.TeleBot(TELEGRAM_TOKEN)

# راه اندازی کلاینت اینستاگرام
cl = Client()

def login_user():
    """
    تلاش برای ورود با استفاده از سشن ذخیره شده.
    اگر سشن نبود یا کار نکرد، ورود معمولی انجام می‌شود و سشن جدید ذخیره می‌گردد.
    """
    print("🔄 در حال تلاش برای ورود...")
    
    # اگر فایل سشن وجود داشت، آن را بارگذاری کن
    if os.path.exists(SESSION_FILE):
        print("📂 فایل سشن پیدا شد. در حال بارگذاری...")
        try:
            cl.load_settings(SESSION_FILE)
        except Exception as e:
            print(f"⚠️ فایل سشن مشکل داشت، نادیده گرفته شد: {e}")

    try:
        # لاگین اصلی (خود کتابخانه اگر کوکی‌ها معتبر باشند از پسورد استفاده نمی‌کند)
        cl.login(INSTA_USERNAME, INSTA_PASSWORD)
        print("✅ ورود موفقیت‌آمیز بود!")
        
        # ذخیره سشن جدید برای استفاده‌های بعدی
        cl.dump_settings(SESSION_FILE)
        print("💾 سشن جدید ذخیره شد.")
        
    except Exception as e:
        print(f"❌ خطا در ورود: {e}")
        # اگر ورود ناموفق بود، شاید نیاز به تایید دو مرحله‌ای یا صبر کردن باشد

def process_media(media_pk):
    """دانلود مدیا از اینستاگرام و ارسال به تلگرام"""
    try:
        media_info = cl.media_info(media_pk)
        caption = media_info.caption_text or "بدون کپشن"
        
        # لینک پست برای اطمینان
        post_link = f"https://www.instagram.com/p/{media_info.code}/"
        caption_with_link = f"{caption}\n\n🔗 {post_link}"

        bot.send_message(MY_TELEGRAM_ID, f"⏳ در حال دانلود پست...\n{post_link}")

        # ویدیو
        if media_info.media_type == 2 and media_info.product_type == 'feed':
            path = cl.video_download(media_pk)
            with open(path, 'rb') as video:
                bot.send_video(MY_TELEGRAM_ID, video, caption=caption_with_link)
            os.remove(path)
            
        # عکس
        elif media_info.media_type == 1:
            path = cl.photo_download(media_pk)
            with open(path, 'rb') as photo:
                bot.send_photo(MY_TELEGRAM_ID, photo, caption=caption_with_link)
            os.remove(path)
            
        # پست‌های آلبومی یا ریلز خاص
        else:
             bot.send_message(MY_TELEGRAM_ID, f"⚠️ نوع پست پشتیبانی نشد یا آلبومی است:\n{post_link}")

    except Exception as e:
        bot.send_message(MY_TELEGRAM_ID, f"❌ خطا در پردازش مدیا: {e}")

def check_directs():
    """حلقه اصلی بررسی دایرکت‌ها"""
    processed_messages = [] # لیستی برای نگه داشتن پیام‌های پردازش شده در حافظه موقت

    while True:
        try:
            # دریافت تردها
            threads = cl.direct_threads(amount=1)
            if not threads:
                time.sleep(20)
                continue

            thread = threads[0]
            last_message = thread.messages[0]
            
            # بررسی اینکه آیا این پیام قبلاً پردازش شده یا نه
            if last_message.id in processed_messages:
                time.sleep(15)
                continue

            # اگر پیام حاوی پست اشتراکی (Media Share) باشد
            if last_message.item_type == 'media_share':
                # اضافه کردن به لیست پردازش شده‌ها
                processed_messages.append(last_message.id)
                
                # برای جلوگیری از پر شدن حافظه، لیست را محدود نگه داریم
                if len(processed_messages) > 50:
                    processed_messages.pop(0)

                media_pk = last_message.media_share.pk
                print(f"📩 پست جدید دریافت شد: {media_pk}")
                process_media(media_pk)
            else:
                # اگر پیام متنی معمولی بود هم آن را به لیست اضافه کنیم تا دوباره چک نشود
                if last_message.id not in processed_messages:
                    processed_messages.append(last_message.id)

            time.sleep(20 + int(time.time() % 10)) # تاخیر تصادفی بین 20 تا 30 ثانیه

        except Exception as e:
            print(f"⚠️ خطا در حلقه اصلی: {e}")
            time.sleep(60)
            # تلاش مجدد برای لاگین در صورت نیاز
            # login_user()

if __name__ == "__main__":
    login_user()
    print("🚀 ربات روشن شد و منتظر دایرکت است...")
    check_directs()
