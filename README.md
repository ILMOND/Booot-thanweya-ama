# 🚀 Inqaz Bot — بوت إنقاذ طلاب تالته ثانوي

بوت تيليجرام شامل لطلاب الثانوية العامة المصرية، مبني بـ **aiogram 3** و **Google Gemini AI**.

---

## ✨ المميزات

| الميزة | الوصف |
|---|---|
| 📅 جدول 30 يوم | جدول مذاكرة مكثف مقسّم أسبوعياً |
| 📋 خطة المذاكرة | خطط مقترحة للشعبة العلمية والأدبية |
| 💡 نصيحة AI | نصائح تشجيعية يومية بالذكاء الاصطناعي |
| 📚 ملخصات المواد | روابط ملخصات فيزياء، كيمياء، أحياء، رياضيات، عربي، إنجليزي، تاريخ، جغرافيا |
| 🤖 AI Chat | محادثة مع Gemini لشرح الدروس وحل الأسئلة |
| 🏕️ معسكر المذاكرة | قفل الجروب تلقائياً وقت المذاكرة وفتحه بعد الوقت المحدد |
| 👑 لوحة الأدمن | إحصائيات + إذاعة لكل المستخدمين + تعديل روابط الملخصات |

---

## 📋 المتطلبات

- Python 3.11+
- توكن بوت تيليجرام من [@BotFather](https://t.me/BotFather)
- مفتاح Gemini API من [Google AI Studio](https://aistudio.google.com/app/apikey)
- الـ Telegram ID بتاعك (من [@userinfobot](https://t.me/userinfobot))

---

## ⚡ التشغيل السريع

### 1. استنسخ المشروع
```bash
git clone https://github.com/YOUR_USERNAME/inqaz-bot.git
cd inqaz-bot
```

### 2. ثبّت المكتبات
```bash
pip install -r requirements.txt
```

### 3. اعمل ملف `.env`
```bash
cp .env.example .env
nano .env   # أو أي محرر تفضله
```

أملأ القيم:
```env
BOT_TOKEN=توكن_البوت_هنا
GEMINI_API_KEY=مفتاح_جيميني_هنا
ADMIN_IDS=الـ_ID_بتاعك
```

### 4. شغّل البوت
```bash
python main.py
```

---

## 🐳 التشغيل بـ Docker

```bash
# ابني الصورة
docker build -t inqaz-bot .

# شغّله
docker run -d \
  --name inqaz-bot \
  --restart unless-stopped \
  -e BOT_TOKEN=توكن_البوت_هنا \
  -e GEMINI_API_KEY=مفتاح_جيميني_هنا \
  -e ADMIN_IDS=الـ_ID_بتاعك \
  inqaz-bot
```

---

## 🖥️ التشغيل على السيرفر (systemd)

لتشغيل البوت كـ service يبدأ تلقائياً مع السيرفر:

```bash
# انسخ ملف الـ service
sudo cp inqaz-bot.service /etc/systemd/system/

# عدّل مسار المشروع والـ API Keys في الملف
sudo nano /etc/systemd/system/inqaz-bot.service

# فعّل وشغّل
sudo systemctl daemon-reload
sudo systemctl enable inqaz-bot
sudo systemctl start inqaz-bot

# تابع اللوجات
sudo journalctl -u inqaz-bot -f
```

---

## 📁 هيكل الملفات

```
inqaz-bot/
├── main.py              # الكود الكامل للبوت
├── requirements.txt     # المكتبات المطلوبة
├── Dockerfile           # للتشغيل بـ Docker
├── inqaz-bot.service    # لـ systemd على Linux
├── .env.example         # قالب متغيرات البيئة
├── .gitignore           # ملفات مستثناة من Git
└── README.md            # هذا الملف
```

---

## 🔑 أوامر البوت

| الأمر | الوظيفة |
|---|---|
| `/start` | القائمة الرئيسية |
| `/help` | قائمة الأوامر |
| `/tip` | نصيحة يومية بالـ AI |
| `/ask [سؤال]` | اسأل الذكاء الاصطناعي مباشرة |
| `/myid` | اعرف الـ ID بتاعك |
| `/start_camp [دقائق]` | ابدأ معسكر مذاكرة في الجروب |
| `/admin` | لوحة تحكم الأدمن |

---

## ⚙️ إعداد البوت كأدمن في الجروب

لتفعيل ميزة **معسكر المذاكرة** في الجروبات:
1. أضف البوت للجروب
2. اعمله أدمن مع صلاحية **تغيير صلاحيات الأعضاء**
3. ابعت `/start_camp 60` لبدأ جلسة 60 دقيقة

---

## 📄 الرخصة

MIT License — حر الاستخدام والتعديل
