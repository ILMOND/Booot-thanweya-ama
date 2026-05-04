"""
╔══════════════════════════════════════════════════════════════╗
║                    🚀 INQAZ BOT 🚀                           ║
║         بوت إنقاذ طلاب تالته ثانوي - الثانوية العامة        ║
║                  Built with aiogram + Gemini                  ║
╚══════════════════════════════════════════════════════════════╝

للرفع على GitHub: ضع الـ API Keys في متغيرات البيئة أو عدّلها هنا.
"""

import asyncio
import logging
import json
import os
import traceback
from datetime import datetime, timedelta
from typing import Optional

from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ChatMemberStatus, ParseMode, ChatType
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    BotCommand,
    CallbackQuery,
    ChatPermissions,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

import google.generativeai as genai

# ─────────────────────────────────────────────────────────────
#  🔑  API KEYS — عدّل هنا أو ضعها في متغيرات البيئة
# ─────────────────────────────────────────────────────────────
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY_HERE")
ADMIN_IDS: list[int] = [
    int(x.strip()) for x in os.getenv("ADMIN_IDS", "0").split(",") if x.strip().lstrip("-").isdigit()
]

# ─────────────────────────────────────────────────────────────
#  ⚙️  إعدادات عامة
# ─────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("InqazBot")

genai.configure(api_key=GEMINI_API_KEY)

# الموديلات بالترتيب — تم اختبارهم مع الـ API key
GEMINI_MODELS = [
    "gemini-2.5-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-2.5-flash",
    "gemini-flash-latest",
    "gemini-2.0-flash-lite-001",
    "gemini-2.0-flash-001",
]
gemini_model = genai.GenerativeModel(GEMINI_MODELS[0])

# قاعدة بيانات بسيطة في الذاكرة (يمكن استبدالها بـ SQLite لاحقاً)
users_db: dict[int, dict] = {}
camp_timers: dict[int, asyncio.Task] = {}

# روابط الملخصات — يمكن للأدمن تعديلها عبر /admin
summaries_db: dict[str, dict] = {
    "physics": {
        "name": "⚛️ فيزياء",
        "links": (
            "📌 ملخص الفيزياء الشامل:\n"
            "• الميكانيكا: https://bit.ly/physics-mech\n"
            "• الكهرباء والمغناطيسية: https://bit.ly/physics-elec\n"
            "• الضوء والموجات: https://bit.ly/physics-waves\n"
            "• الفيزياء الحديثة والنووية: https://bit.ly/physics-modern\n"
            "• مراجعة نهائية شاملة: https://bit.ly/physics-final"
        ),
    },
    "chemistry": {
        "name": "🧪 كيمياء",
        "links": (
            "📌 ملخص الكيمياء الشامل:\n"
            "• الكيمياء العضوية: https://bit.ly/chem-organic\n"
            "• الكيمياء غير العضوية: https://bit.ly/chem-inorganic\n"
            "• الكيمياء الفيزيائية: https://bit.ly/chem-physical\n"
            "• الجداول والمعادلات: https://bit.ly/chem-tables\n"
            "• مراجعة نهائية شاملة: https://bit.ly/chem-final"
        ),
    },
    "biology": {
        "name": "🧬 أحياء",
        "links": (
            "📌 ملخص الأحياء الشامل:\n"
            "• الخلية والوراثة: https://bit.ly/bio-cell\n"
            "• التشريح وعلم وظائف الأعضاء: https://bit.ly/bio-anatomy\n"
            "• النبات والبيئة: https://bit.ly/bio-plant\n"
            "• التكنولوجيا الحيوية: https://bit.ly/bio-biotech\n"
            "• مراجعة نهائية شاملة: https://bit.ly/bio-final"
        ),
    },
    "math": {
        "name": "📐 رياضيات",
        "links": (
            "📌 ملخص الرياضيات الشامل:\n"
            "• الجبر والتفاضل والتكامل: https://bit.ly/math-calculus\n"
            "• الهندسة الفضائية والتحليلية: https://bit.ly/math-geometry\n"
            "• الإحصاء والاحتمالات: https://bit.ly/math-stats\n"
            "• المثلثات: https://bit.ly/math-trig\n"
            "• مراجعة نهائية شاملة: https://bit.ly/math-final"
        ),
    },
    "arabic": {
        "name": "📖 لغة عربية",
        "links": (
            "📌 ملخص اللغة العربية الشامل:\n"
            "• النحو والصرف: https://bit.ly/arabic-nahw\n"
            "• البلاغة والنصوص: https://bit.ly/arabic-balagha\n"
            "• الأدب والتاريخ الأدبي: https://bit.ly/arabic-adab\n"
            "• التعبير والإنشاء: https://bit.ly/arabic-essay\n"
            "• مراجعة نهائية شاملة: https://bit.ly/arabic-final"
        ),
    },
    "english": {
        "name": "🇬🇧 لغة إنجليزية",
        "links": (
            "📌 ملخص اللغة الإنجليزية الشامل:\n"
            "• Grammar & Vocabulary: https://bit.ly/eng-grammar\n"
            "• Reading & Comprehension: https://bit.ly/eng-reading\n"
            "• Writing & Composition: https://bit.ly/eng-writing\n"
            "• Literature Units: https://bit.ly/eng-lit\n"
            "• Final Revision: https://bit.ly/eng-final"
        ),
    },
    "history": {
        "name": "🏛️ تاريخ",
        "links": (
            "📌 ملخص التاريخ الشامل:\n"
            "• تاريخ مصر القديم: https://bit.ly/hist-ancient\n"
            "• التاريخ الإسلامي: https://bit.ly/hist-islamic\n"
            "• التاريخ الحديث: https://bit.ly/hist-modern\n"
            "• التاريخ المعاصر: https://bit.ly/hist-contemp\n"
            "• مراجعة نهائية شاملة: https://bit.ly/hist-final"
        ),
    },
    "geography": {
        "name": "🌍 جغرافيا",
        "links": (
            "📌 ملخص الجغرافيا الشامل:\n"
            "• جغرافية مصر: https://bit.ly/geo-egypt\n"
            "• الجغرافيا الطبيعية: https://bit.ly/geo-natural\n"
            "• الجغرافيا البشرية: https://bit.ly/geo-human\n"
            "• الخرائط والإحداثيات: https://bit.ly/geo-maps\n"
            "• مراجعة نهائية شاملة: https://bit.ly/geo-final"
        ),
    },
}

# ─────────────────────────────────────────────────────────────
#  📅  جدول المذاكرة المكثف — 30 يوم
# ─────────────────────────────────────────────────────────────
INTENSIVE_SCHEDULE = """
╔══════════════════════════════════╗
║  📅 جدول إنقاذ آخر 30 يوم 🔥   ║
╚══════════════════════════════════╝

🗓️ الأسبوع الأول (أيام 1–7)
━━━━━━━━━━━━━━━━━━━━━━━━━
📌 التركيز على: المواد الأساسية الثقيلة
• يوم 1 — رياضيات: التفاضل والتكامل (ذاكر من ص1 لص40، حل نماذج)
• يوم 2 — فيزياء: الميكانيكا والديناميكا (ص1–ص35، مسائل)
• يوم 3 — لغة عربية: النحو والصرف بالكامل + نصوص
• يوم 4 — كيمياء: الكيمياء العضوية (الفصلين 1 و2)
• يوم 5 — رياضيات: الهندسة التحليلية + الفضائية
• يوم 6 — أحياء: الخلية والوراثة + مسائل مندل
• يوم 7 — مراجعة الأسبوع الأول + حل امتحانات سابقة

🗓️ الأسبوع الثاني (أيام 8–14)
━━━━━━━━━━━━━━━━━━━━━━━━━━━
📌 التركيز على: إتمام المواد وتعميق الفهم
• يوم 8  — فيزياء: الكهرباء والمغناطيسية (ص36–ص70)
• يوم 9  — كيمياء: الكيمياء غير العضوية + الحرارية
• يوم 10 — رياضيات: الإحصاء والاحتمالات + المثلثات
• يوم 11 — لغة إنجليزية: Grammar + Reading Units
• يوم 12 — أحياء: التشريح والجهاز العصبي والهرمونات
• يوم 13 — تاريخ وجغرافيا: مذاكرة شاملة وسريعة
• يوم 14 — مراجعة الأسبوع الثاني + امتحانات تجريبية

🗓️ الأسبوع الثالث (أيام 15–21)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📌 التركيز على: التطبيق والحل والمراجعة
• يوم 15 — فيزياء: الضوء والموجات + الفيزياء الحديثة
• يوم 16 — رياضيات: حل 3 نماذج امتحان كاملة بتوقيت
• يوم 17 — كيمياء: الكيمياء الفيزيائية + التوازن الكيميائي
• يوم 18 — لغة عربية: البلاغة + الأدب + تدريبات الإنشاء
• يوم 19 — أحياء: النبات + الإيكولوجيا + التكنولوجيا الحيوية
• يوم 20 — لغة إنجليزية: Writing + Literature Units
• يوم 21 — يوم استراحة نشطة ⚡ (مراجعة خفيفة + نوم مبكر)

🗓️ الأسبوع الرابع (أيام 22–28)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📌 التركيز على: المراجعة النهائية الشاملة
• يوم 22 — رياضيات: مراجعة شاملة + أصعب المسائل
• يوم 23 — فيزياء: مراجعة شاملة + نماذج وزارية
• يوم 24 — كيمياء: مراجعة شاملة + جداول التفاعلات
• يوم 25 — أحياء: مراجعة شاملة + رسومات ومخططات
• يوم 26 — لغة عربية + إنجليزية: مراجعة نهائية
• يوم 27 — التاريخ والجغرافيا: مراجعة نهائية
• يوم 28 — يوم المحاكاة الكاملة 🎯 (امتحانات بتوقيت حقيقي)

🗓️ الأيام الأخيرة (29–30)
━━━━━━━━━━━━━━━━━━━━━━━
• يوم 29 — راجع فقط النقاط الضعيفة والهفوات
• يوم 30 — ارتاح، نام مبكر، ثق في نفسك 💪

💡 نصائح الجدول:
• اذاكر من 8 صباحاً لـ 12 ظهراً ثم من 4 عصراً لـ 8 مساءً
• خلي فترات راحة 15 دقيقة كل ساعة ونصف
• مرجعش تسهر أكتر من 12 الليل — النوم بيحفظ المعلومات!
"""

# ─────────────────────────────────────────────────────────────
#  📋  خطط المذاكرة حسب الشعبة
# ─────────────────────────────────────────────────────────────
STUDY_PLAN_SCIENCE = """
╔══════════════════════════════════╗
║  🔬 خطة الشعبة العلمية 📊       ║
╚══════════════════════════════════╝

🚨 فايتك كتير؟ — ابدأ كده:

1️⃣ الخطوة الأولى: تقييم الوضع (يوم واحد بس)
   • اعمل ورقة وقسّم المواد: مذاكر / مش مذاكر / محتاج مراجعة
   • رتّب حسب الأهمية والثقل في الدرجات

2️⃣ أولويات الشعبة العلمية:
   🔴 أولوية قصوى: رياضيات + فيزياء (الأعلى درجات)
   🟠 أولوية عالية: كيمياء + أحياء
   🟡 أولوية متوسطة: لغة عربية + إنجليزية

3️⃣ استراتيجية "3×3":
   • 3 مواد كل يوم بالتناوب
   • 3 ساعات لكل مادة
   • 3 نماذج حل في الأسبوع

4️⃣ تقنية الفهم السريع:
   ✅ شرح يوتيوب (15 دقيقة) → ملخص في ورقة → حل مسائل
   ✅ لا تقرأ الكتاب من أوله — ابدأ بالملخصات والمراجعات

5️⃣ الأيام قبل الامتحان مباشرة:
   • يوم قبل: راجع معادلات وقوانين فقط
   • ليلة الامتحان: نام 8 ساعات، مش تذاكر!

⚡ نصيحة ذهبية للعلمي:
"المسألة اللي مش فاهمها، خد عليها 5 دقائق وأعملها على جنب.
خلّص الباقي الأول، ارجعلها في الآخر."
"""

STUDY_PLAN_ARTS = """
╔══════════════════════════════════╗
║  📚 خطة الشعبة الأدبية ✍️       ║
╚══════════════════════════════════╝

🚨 فايتك كتير؟ — ابدأ كده:

1️⃣ الخطوة الأولى: تقييم الوضع (يوم واحد بس)
   • اعمل ورقة وقسّم المواد: مذاكر / مش مذاكر / محتاج مراجعة
   • ركّز على اللي درجاته أعلى في الشهادة

2️⃣ أولويات الشعبة الأدبية:
   🔴 أولوية قصوى: لغة عربية + تاريخ (الأعلى درجات)
   🟠 أولوية عالية: جغرافيا + علم نفس واجتماع
   🟡 أولوية متوسطة: إنجليزية + فلسفة ومنطق

3️⃣ استراتيجية "القراءة الذكية":
   • مش المهم تقرأ كل حاجة — المهم تقرأ الصح
   • أسئلة متكررة في الامتحانات السابقة = أكتر المواضيع تكرار
   • ركّز على: التعريفات + المقارنات + الخلاصات

4️⃣ تقنية "الخريطة الذهنية":
   ✅ كل درس اعمله في خريطة ذهنية (فرع رئيسي وفروع فرعية)
   ✅ استخدم ألوان مختلفة = تذكر أسهل
   ✅ اشرح الدرس لصاحبك = فهم أعمق

5️⃣ اللغة العربية تحديداً:
   • النحو: اعمل جدول بالقواعد الأساسية مش أكتر
   • البلاغة: افهم الفرق بين المحسنات، متحفظش تعريفات بس
   • الأدب: كتابة جمل نقدية جاهزة، عدّلها حسب السؤال

⚡ نصيحة ذهبية للأدبي:
"المادة الأدبية بتحتاج فهم مش حفظ.
فاهم 50% بعمق أحسن من حافظ 100% من غير فهم."
"""

# ─────────────────────────────────────────────────────────────
#  🎛️  FSM States
# ─────────────────────────────────────────────────────────────
class AdminStates(StatesGroup):
    waiting_broadcast_message = State()
    waiting_summary_subject = State()
    waiting_summary_content = State()
    waiting_camp_duration = State()


class ChatStates(StatesGroup):
    chatting_with_ai = State()


# ─────────────────────────────────────────────────────────────
#  🛠️  Helper Functions
# ─────────────────────────────────────────────────────────────
def register_user(user_id: int, username: str, full_name: str) -> None:
    if user_id not in users_db:
        users_db[user_id] = {
            "username": username,
            "full_name": full_name,
            "joined_at": datetime.now().isoformat(),
            "messages_count": 0,
            "ai_requests": 0,
        }
    users_db[user_id]["messages_count"] = users_db[user_id].get("messages_count", 0) + 1


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def _gemini_generate_sync(prompt: str) -> str:
    """تجرّب كل الموديلات بالترتيب حتى ينجح واحد."""
    last_err = None
    for model_name in GEMINI_MODELS:
        try:
            model = genai.GenerativeModel(model_name)
            response = model.generate_content(prompt)
            logger.info(f"✅ Gemini success with model: {model_name}")
            return response.text.strip()
        except Exception as e:
            logger.warning(f"⚠️ Model {model_name} failed: {e}")
            last_err = e
    raise last_err


async def generate_ai_tip(context: str = "") -> str:
    prompt = (
        "أنت مساعد تعليمي متحمس لطلاب الثانوية العامة المصرية (تالته ثانوي). "
        "اكتب نصيحة تشجيعية قصيرة وعملية (5-7 أسطر بحد أقصى) باللغة العربية "
        "لطالب يذاكر للامتحانات. اجعلها حماسية، إيجابية، ومفيدة عملياً. "
        f"{context}"
        "لا تكرر نفس الكلام. كن مبدعاً ومحفزاً."
    )
    try:
        result = await asyncio.to_thread(_gemini_generate_sync, prompt)
        return result
    except Exception as e:
        logger.error(f"Gemini tip error: {e}\n{traceback.format_exc()}")
        return (
            "💪 أنت قادر على النجاح!\n"
            "كل دقيقة مذاكرة دلوقتي بتفرق في مستقبلك.\n"
            "ابدأ بأصعب مادة عندك، وبعدها كل حاجة هتبقى أسهل.\n"
            "ثق في نفسك — أنت أقوى مما تتخيل! 🌟"
        )


async def ask_gemini(question: str) -> str:
    system_prompt = (
        "أنت مدرس خبير ومتخصص في شرح مناهج الثانوية العامة المصرية. "
        "تشرح بأسلوب سهل وواضح، وتستخدم أمثلة من الحياة اليومية. "
        "إذا كان السؤال في مادة معينة، اشرحها بالتفصيل. "
        "إذا كان السؤال عام أو غير أكاديمي، ردّ ببساطة وأعِد التوجيه للمذاكرة. "
        "استخدم اللغة العربية العامية المصرية البسيطة."
    )
    try:
        full_prompt = f"{system_prompt}\n\nسؤال الطالب: {question}"
        answer = await asyncio.to_thread(_gemini_generate_sync, full_prompt)
        if len(answer) > 3500:
            answer = answer[:3500] + "\n\n...(يتبع — اسأل للمزيد)"
        return answer
    except Exception as e:
        logger.error(f"Gemini ask error: {e}\n{traceback.format_exc()}")
        return (
            "😕 عذراً، في مشكلة مؤقتة في الذكاء الاصطناعي.\n"
            "حاول تاني بعد شوية. أو اسأل سؤال أبسط! 🙏"
        )


# ─────────────────────────────────────────────────────────────
#  🎨  Keyboards
# ─────────────────────────────────────────────────────────────
def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🔥 جدول إنقاذ 30 يوم", callback_data="schedule_30"),
            InlineKeyboardButton(text="📋 خطة المذاكرة", callback_data="study_plan"),
        ],
        [
            InlineKeyboardButton(text="💡 نصيحة اليوم بالـ AI", callback_data="daily_tip"),
            InlineKeyboardButton(text="📚 ملخصات المواد", callback_data="summaries"),
        ],
        [
            InlineKeyboardButton(text="🤖 اسأل الذكاء الاصطناعي", callback_data="start_ai_chat"),
        ],
        [
            InlineKeyboardButton(text="🏕️ تشغيل المعسكر", callback_data="camp_menu"),
            InlineKeyboardButton(text="ℹ️ عن البوت", callback_data="about"),
        ],
    ])


def study_plan_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🔬 علمي (Science)", callback_data="plan_science"),
            InlineKeyboardButton(text="📚 أدبي (Arts)", callback_data="plan_arts"),
        ],
        [InlineKeyboardButton(text="🔙 القائمة الرئيسية", callback_data="main_menu")],
    ])


def summaries_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    subjects = list(summaries_db.items())
    for i in range(0, len(subjects), 2):
        row = []
        key1, val1 = subjects[i]
        row.append(InlineKeyboardButton(text=val1["name"], callback_data=f"summary_{key1}"))
        if i + 1 < len(subjects):
            key2, val2 = subjects[i + 1]
            row.append(InlineKeyboardButton(text=val2["name"], callback_data=f"summary_{key2}"))
        buttons.append(row)
    buttons.append([InlineKeyboardButton(text="🔙 القائمة الرئيسية", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def back_to_main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 القائمة الرئيسية", callback_data="main_menu")],
    ])


def admin_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📊 الإحصائيات", callback_data="admin_stats"),
            InlineKeyboardButton(text="📢 إذاعة للكل", callback_data="admin_broadcast"),
        ],
        [
            InlineKeyboardButton(text="✏️ تعديل روابط ملخص", callback_data="admin_edit_summary"),
        ],
        [InlineKeyboardButton(text="🔙 القائمة الرئيسية", callback_data="main_menu")],
    ])


def camp_menu_keyboard(chat_type: str) -> InlineKeyboardMarkup:
    if chat_type in (ChatType.GROUP, ChatType.SUPERGROUP):
        return InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="⏱️ 30 دقيقة", callback_data="camp_30"),
                InlineKeyboardButton(text="⏱️ 60 دقيقة", callback_data="camp_60"),
            ],
            [
                InlineKeyboardButton(text="⏱️ 90 دقيقة", callback_data="camp_90"),
                InlineKeyboardButton(text="⏱️ 120 دقيقة", callback_data="camp_120"),
            ],
            [InlineKeyboardButton(text="🔓 افتح الجروب الآن", callback_data="camp_unlock")],
            [InlineKeyboardButton(text="🔙 القائمة الرئيسية", callback_data="main_menu")],
        ])
    else:
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⚠️ الأمر ده بيشتغل في الجروبات بس", callback_data="noop")],
            [InlineKeyboardButton(text="🔙 القائمة الرئيسية", callback_data="main_menu")],
        ])


# ─────────────────────────────────────────────────────────────
#  📨  Routers
# ─────────────────────────────────────────────────────────────
router = Router()


# ── /start ──────────────────────────────────────────────────
@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    register_user(
        message.from_user.id,
        message.from_user.username or "",
        message.from_user.full_name,
    )
    welcome = (
        f"✨ <b>أهلاً وسهلاً {message.from_user.first_name}!</b> ✨\n\n"
        "🎓 أنا <b>بوت إنقاذ</b> — رفيقك في رحلة الثانوية العامة!\n\n"
        "📌 هقدر أساعدك في:\n"
        "   🔥 جدول مذاكرة مكثف لـ 30 يوم\n"
        "   📋 خطة مذاكرة حسب شعبتك\n"
        "   💡 نصائح يومية بالذكاء الاصطناعي\n"
        "   📚 ملخصات كل المواد\n"
        "   🤖 شرح وإجابة أسئلتك بالـ AI\n"
        "   🏕️ نظام معسكر المذاكرة الجماعية\n\n"
        "👇 اختار من القائمة:"
    )
    await message.answer(welcome, reply_markup=main_menu_keyboard(), parse_mode=ParseMode.HTML)


# ── /myid ───────────────────────────────────────────────────
@router.message(Command("myid"))
async def cmd_myid(message: Message) -> None:
    uid = message.from_user.id
    is_adm = "✅ أنت أدمن!" if is_admin(uid) else "❌ لست أدمن"
    await message.answer(
        f"🆔 <b>معرّفك على تيليجرام:</b>\n<code>{uid}</code>\n\n{is_adm}\n\n"
        f"📋 الأدمن المسجّلين: <code>{ADMIN_IDS}</code>",
        parse_mode=ParseMode.HTML,
    )


# ── /help ───────────────────────────────────────────────────
@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    help_text = (
        "📖 <b>دليل الأوامر:</b>\n\n"
        "/start — القائمة الرئيسية\n"
        "/help — هذه القائمة\n"
        "/tip — نصيحة عشوائية بالـ AI\n"
        "/ask [سؤالك] — اسأل الذكاء الاصطناعي مباشرة\n"
        "/start_camp [دقائق] — ابدأ معسكر المذاكرة (في الجروب)\n"
        "/admin — لوحة تحكم الأدمن (للأدمن فقط)\n\n"
        "💬 أو كلمني بالعربي وهرد عليك!"
    )
    await message.answer(help_text, parse_mode=ParseMode.HTML, reply_markup=back_to_main_keyboard())


# ── /tip ────────────────────────────────────────────────────
@router.message(Command("tip"))
async def cmd_tip(message: Message) -> None:
    await message.answer("⏳ بولّد نصيحة ليك...")
    tip = await generate_ai_tip()
    await message.answer(
        f"💡 <b>نصيحة اليوم:</b>\n\n{tip}",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 نصيحة تانية", callback_data="daily_tip")],
            [InlineKeyboardButton(text="🔙 القائمة الرئيسية", callback_data="main_menu")],
        ]),
    )


# ── /ask ────────────────────────────────────────────────────
@router.message(Command("ask"))
async def cmd_ask(message: Message) -> None:
    args = message.text.partition(" ")[2].strip()
    if not args:
        await message.answer(
            "📝 استخدم الأمر كده:\n/ask [سؤالك هنا]\n\nمثال: /ask اشرحلي قانون نيوتن الثالث"
        )
        return
    await message.answer("🤔 <b>بفكر في إجابتك...</b>", parse_mode=ParseMode.HTML)
    if message.from_user.id in users_db:
        users_db[message.from_user.id]["ai_requests"] = (
            users_db[message.from_user.id].get("ai_requests", 0) + 1
        )
    answer = await ask_gemini(args)
    await message.answer(
        f"🤖 <b>إجابة الذكاء الاصطناعي:</b>\n\n{answer}",
        parse_mode=ParseMode.HTML,
        reply_markup=back_to_main_keyboard(),
    )


# ── /start_camp ─────────────────────────────────────────────
@router.message(Command("start_camp"))
async def cmd_start_camp(message: Message, bot: Bot) -> None:
    if message.chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        await message.answer("⚠️ الأمر ده بيشتغل في الجروبات بس!")
        return
    member = await bot.get_chat_member(message.chat.id, message.from_user.id)
    if member.status not in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.CREATOR):
        await message.answer("🚫 الأمر ده للأدمن بس!")
        return
    args = message.text.partition(" ")[2].strip()
    try:
        minutes = int(args) if args else 30
        if minutes <= 0 or minutes > 300:
            raise ValueError
    except ValueError:
        await message.answer("❌ ادخل عدد دقائق صح (1–300)")
        return
    await start_camp(message.chat.id, minutes, bot, message)


# ── /admin ──────────────────────────────────────────────────
@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await message.answer("🚫 مش عندك صلاحية للوحة الأدمن.")
        return
    await message.answer(
        "🛠️ <b>لوحة تحكم الأدمن</b>",
        parse_mode=ParseMode.HTML,
        reply_markup=admin_keyboard(),
    )


# ─────────────────────────────────────────────────────────────
#  🏕️  Camp Functions
# ─────────────────────────────────────────────────────────────
async def start_camp(chat_id: int, minutes: int, bot: Bot, message: Message) -> None:
    try:
        await bot.set_chat_permissions(
            chat_id,
            ChatPermissions(
                can_send_messages=False,
                can_send_polls=False,
                can_send_other_messages=False,
                can_add_web_page_previews=False,
                can_change_info=False,
                can_invite_users=False,
                can_pin_messages=False,
            ),
        )
        unlock_time = datetime.now() + timedelta(minutes=minutes)
        await message.answer(
            f"🏕️ <b>معسكر المذاكرة بدأ!</b> 🔒\n\n"
            f"⏱️ مدة الجلسة: <b>{minutes} دقيقة</b>\n"
            f"🔓 الجروب هيتفتح في: <b>{unlock_time.strftime('%H:%M')}</b>\n\n"
            f"📵 الرسائل موقفة — وقت المذاكرة دلوقتي!\n"
            f"💪 ركّز وهتلاقي الفرق!",
            parse_mode=ParseMode.HTML,
        )
        if chat_id in camp_timers and not camp_timers[chat_id].done():
            camp_timers[chat_id].cancel()
        camp_timers[chat_id] = asyncio.create_task(
            unlock_camp_after(chat_id, minutes, bot)
        )
    except Exception as e:
        logger.error(f"Camp lock error: {e}")
        await message.answer("❌ مش قادر أقفل الجروب. تأكد إن البوت أدمن مع صلاحية إدارة الأعضاء.")


async def unlock_camp_after(chat_id: int, minutes: int, bot: Bot) -> None:
    await asyncio.sleep(minutes * 60)
    try:
        await bot.set_chat_permissions(
            chat_id,
            ChatPermissions(
                can_send_messages=True,
                can_send_polls=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True,
                can_invite_users=True,
            ),
        )
        await bot.send_message(
            chat_id,
            "🎉 <b>انتهى معسكر المذاكرة!</b> 🔓\n\n"
            f"✅ عملتوا {minutes} دقيقة مذاكرة — برافو عليكم!\n"
            "☕ خدوا راحة 15 دقيقة وبعدين تاني جلسة!\n"
            "💪 أنتوا تقدروا!",
            parse_mode=ParseMode.HTML,
        )
    except Exception as e:
        logger.error(f"Camp unlock error: {e}")


# ─────────────────────────────────────────────────────────────
#  📲  Callback Query Handlers
# ─────────────────────────────────────────────────────────────

@router.callback_query(F.data == "main_menu")
async def cb_main_menu(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        "🏠 <b>القائمة الرئيسية</b> — اختار اللي تحتاجه:",
        parse_mode=ParseMode.HTML,
        reply_markup=main_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "schedule_30")
async def cb_schedule(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        INTENSIVE_SCHEDULE,
        reply_markup=back_to_main_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "study_plan")
async def cb_study_plan(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "📋 <b>خطة المذاكرة</b>\n\nاختار شعبتك:",
        parse_mode=ParseMode.HTML,
        reply_markup=study_plan_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "plan_science")
async def cb_plan_science(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        STUDY_PLAN_SCIENCE,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📚 الأدبي", callback_data="plan_arts")],
            [InlineKeyboardButton(text="🔙 القائمة الرئيسية", callback_data="main_menu")],
        ]),
    )
    await callback.answer()


@router.callback_query(F.data == "plan_arts")
async def cb_plan_arts(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        STUDY_PLAN_ARTS,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔬 العلمي", callback_data="plan_science")],
            [InlineKeyboardButton(text="🔙 القائمة الرئيسية", callback_data="main_menu")],
        ]),
    )
    await callback.answer()


@router.callback_query(F.data == "daily_tip")
async def cb_daily_tip(callback: CallbackQuery) -> None:
    await callback.answer("⏳ بجيب نصيحة...")
    await callback.message.edit_text("💡 <b>جاري توليد نصيحة بالذكاء الاصطناعي...</b> ⏳", parse_mode=ParseMode.HTML)
    if callback.from_user.id in users_db:
        users_db[callback.from_user.id]["ai_requests"] = (
            users_db[callback.from_user.id].get("ai_requests", 0) + 1
        )
    tip = await generate_ai_tip()
    await callback.message.edit_text(
        f"💡 <b>نصيحة اليوم بالـ AI:</b>\n\n{tip}",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 نصيحة تانية", callback_data="daily_tip")],
            [InlineKeyboardButton(text="🔙 القائمة الرئيسية", callback_data="main_menu")],
        ]),
    )


@router.callback_query(F.data == "summaries")
async def cb_summaries(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "📚 <b>ملخصات المواد</b>\n\nاختار المادة اللي تريد ملخصها:",
        parse_mode=ParseMode.HTML,
        reply_markup=summaries_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("summary_"))
async def cb_summary_subject(callback: CallbackQuery) -> None:
    subject_key = callback.data.replace("summary_", "")
    subject = summaries_db.get(subject_key)
    if not subject:
        await callback.answer("❌ المادة مش موجودة", show_alert=True)
        return
    await callback.message.edit_text(
        f"📖 <b>ملخصات {subject['name']}</b>\n\n{subject['links']}",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 باقي المواد", callback_data="summaries")],
            [InlineKeyboardButton(text="🏠 القائمة الرئيسية", callback_data="main_menu")],
        ]),
    )
    await callback.answer()


@router.callback_query(F.data == "start_ai_chat")
async def cb_start_ai_chat(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ChatStates.chatting_with_ai)
    await callback.message.edit_text(
        "🤖 <b>محادثة مع الذكاء الاصطناعي</b>\n\n"
        "اكتب سؤالك أو الدرس اللي محتاج شرحه وهرد عليك!\n\n"
        "مثال: «اشرحلي التفاضل والتكامل»\n"
        "مثال: «ما هو قانون أوم؟»\n\n"
        "اكتب /stop للخروج من وضع المحادثة.",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❌ إيقاف المحادثة", callback_data="stop_ai_chat")],
        ]),
    )
    await callback.answer()


@router.callback_query(F.data == "stop_ai_chat")
async def cb_stop_ai_chat(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        "✅ تم إيقاف المحادثة مع الذكاء الاصطناعي.",
        reply_markup=main_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "camp_menu")
async def cb_camp_menu(callback: CallbackQuery) -> None:
    chat_type = callback.message.chat.type
    if chat_type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        await callback.message.edit_text(
            "🏕️ <b>نظام معسكر المذاكرة</b>\n\n"
            "⚠️ الميزة دي بتشتغل في الجروبات فقط!\n\n"
            "📌 أضف البوت في جروب مذاكرتك وابعت /start_camp لتبدأ.",
            parse_mode=ParseMode.HTML,
            reply_markup=back_to_main_keyboard(),
        )
    else:
        await callback.message.edit_text(
            "🏕️ <b>معسكر المذاكرة الجماعية</b>\n\n"
            "اختار مدة جلسة المذاكرة:\n"
            "(الجروب هيتقفل للرسائل خلال الوقت ده)",
            parse_mode=ParseMode.HTML,
            reply_markup=camp_menu_keyboard(chat_type),
        )
    await callback.answer()


@router.callback_query(F.data.startswith("camp_"))
async def cb_camp_duration(callback: CallbackQuery, bot: Bot) -> None:
    data = callback.data
    if data == "camp_unlock":
        chat_id = callback.message.chat.id
        try:
            await bot.set_chat_permissions(
                chat_id,
                ChatPermissions(
                    can_send_messages=True,
                    can_send_polls=True,
                    can_send_other_messages=True,
                    can_add_web_page_previews=True,
                    can_invite_users=True,
                ),
            )
            if chat_id in camp_timers and not camp_timers[chat_id].done():
                camp_timers[chat_id].cancel()
            await callback.message.edit_text(
                "🔓 <b>تم فتح الجروب يدوياً!</b>\n\nاستمتعوا بالراحة ☕",
                parse_mode=ParseMode.HTML,
                reply_markup=back_to_main_keyboard(),
            )
        except Exception as e:
            await callback.answer(f"❌ خطأ: {e}", show_alert=True)
        return

    if data == "camp_menu":
        return

    minutes_map = {"camp_30": 30, "camp_60": 60, "camp_90": 90, "camp_120": 120}
    minutes = minutes_map.get(data)
    if not minutes:
        await callback.answer()
        return
    await callback.answer()
    await start_camp(callback.message.chat.id, minutes, bot, callback.message)


@router.callback_query(F.data == "about")
async def cb_about(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "ℹ️ <b>عن بوت إنقاذ</b>\n\n"
        "🎓 <b>الهدف:</b> مساعدة طلاب تالته ثانوي على المذاكرة والنجاح\n\n"
        "⚙️ <b>التقنيات المستخدمة:</b>\n"
        "  • Python + aiogram 3\n"
        "  • Google Gemini AI\n\n"
        "✨ <b>المميزات:</b>\n"
        "  📅 جدول مذاكرة مكثف 30 يوم\n"
        "  📋 خطط مقترحة للشعبتين\n"
        "  💡 نصائح يومية بالـ AI\n"
        "  📚 ملخصات جميع المواد\n"
        "  🤖 مساعد ذكاء اصطناعي للشرح\n"
        "  🏕️ نظام معسكر المذاكرة\n\n"
        "💪 بالتوفيق في امتحاناتك! 🌟",
        parse_mode=ParseMode.HTML,
        reply_markup=back_to_main_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "noop")
async def cb_noop(callback: CallbackQuery) -> None:
    await callback.answer()


# ─────────────────────────────────────────────────────────────
#  👑  Admin Callbacks
# ─────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_stats")
async def cb_admin_stats(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer("🚫 ممنوع!", show_alert=True)
        return
    total_users = len(users_db)
    total_messages = sum(u.get("messages_count", 0) for u in users_db.values())
    total_ai = sum(u.get("ai_requests", 0) for u in users_db.values())
    today_users = sum(
        1 for u in users_db.values()
        if u.get("joined_at", "")[:10] == datetime.now().strftime("%Y-%m-%d")
    )
    stats_text = (
        "📊 <b>إحصائيات البوت</b>\n\n"
        f"👥 إجمالي المستخدمين: <b>{total_users}</b>\n"
        f"🆕 مستخدمين اليوم: <b>{today_users}</b>\n"
        f"💬 إجمالي الرسائل: <b>{total_messages}</b>\n"
        f"🤖 طلبات الذكاء الاصطناعي: <b>{total_ai}</b>\n"
        f"🏕️ معسكرات نشطة: <b>{len([t for t in camp_timers.values() if not t.done()])}</b>\n\n"
        f"⏰ آخر تحديث: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )
    await callback.message.edit_text(
        stats_text,
        parse_mode=ParseMode.HTML,
        reply_markup=admin_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "admin_broadcast")
async def cb_admin_broadcast(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer("🚫 ممنوع!", show_alert=True)
        return
    await state.set_state(AdminStates.waiting_broadcast_message)
    await callback.message.edit_text(
        "📢 <b>إرسال إذاعة</b>\n\n"
        "اكتب الرسالة اللي تريد إرسالها لجميع المستخدمين:\n\n"
        "• تقدر تستخدم HTML للتنسيق\n"
        "• اكتب /cancel للإلغاء",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❌ إلغاء", callback_data="admin_cancel")],
        ]),
    )
    await callback.answer()


@router.callback_query(F.data == "admin_edit_summary")
async def cb_admin_edit_summary(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer("🚫 ممنوع!", show_alert=True)
        return
    subjects_list = "\n".join(
        f"• <code>{key}</code> — {val['name']}" for key, val in summaries_db.items()
    )
    await state.set_state(AdminStates.waiting_summary_subject)
    await callback.message.edit_text(
        f"✏️ <b>تعديل روابط الملخصات</b>\n\n"
        f"المواد المتاحة:\n{subjects_list}\n\n"
        f"اكتب <b>اسم المادة</b> (مثال: physics) لتعديل روابطها:\n"
        f"اكتب /cancel للإلغاء",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❌ إلغاء", callback_data="admin_cancel")],
        ]),
    )
    await callback.answer()


@router.callback_query(F.data == "admin_cancel")
async def cb_admin_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        "❌ تم الإلغاء.",
        reply_markup=admin_keyboard(),
    )
    await callback.answer()


# ─────────────────────────────────────────────────────────────
#  📝  Admin Message Handlers (FSM)
# ─────────────────────────────────────────────────────────────

@router.message(AdminStates.waiting_broadcast_message)
async def handle_broadcast_message(message: Message, state: FSMContext, bot: Bot) -> None:
    if message.text and message.text.startswith("/cancel"):
        await state.clear()
        await message.answer("❌ تم إلغاء الإذاعة.", reply_markup=admin_keyboard())
        return
    broadcast_text = message.text or message.caption or ""
    if not broadcast_text:
        await message.answer("❌ الرسالة فاضية. ابعت نص للإذاعة.")
        return
    await state.clear()
    success_count = 0
    fail_count = 0
    status_msg = await message.answer(f"📢 جاري الإرسال لـ {len(users_db)} مستخدم...")
    for user_id in users_db:
        try:
            await bot.send_message(
                user_id,
                f"📣 <b>إذاعة من الإدارة:</b>\n\n{broadcast_text}",
                parse_mode=ParseMode.HTML,
            )
            success_count += 1
        except Exception:
            fail_count += 1
        await asyncio.sleep(0.05)
    await status_msg.edit_text(
        f"✅ <b>انتهت الإذاعة!</b>\n\n"
        f"✔️ نجحت: {success_count}\n"
        f"❌ فشلت: {fail_count}",
        parse_mode=ParseMode.HTML,
        reply_markup=admin_keyboard(),
    )


@router.message(AdminStates.waiting_summary_subject)
async def handle_summary_subject(message: Message, state: FSMContext) -> None:
    if message.text and message.text.startswith("/cancel"):
        await state.clear()
        await message.answer("❌ تم الإلغاء.", reply_markup=admin_keyboard())
        return
    subject_key = message.text.strip().lower()
    if subject_key not in summaries_db:
        await message.answer(
            f"❌ المادة '{subject_key}' مش موجودة.\n"
            f"المواد المتاحة: {', '.join(summaries_db.keys())}"
        )
        return
    await state.update_data(editing_subject=subject_key)
    await state.set_state(AdminStates.waiting_summary_content)
    await message.answer(
        f"✏️ اكتب المحتوى الجديد لملخصات <b>{summaries_db[subject_key]['name']}</b>:\n\n"
        f"المحتوى الحالي:\n{summaries_db[subject_key]['links']}\n\n"
        f"اكتب /cancel للإلغاء",
        parse_mode=ParseMode.HTML,
    )


@router.message(AdminStates.waiting_summary_content)
async def handle_summary_content(message: Message, state: FSMContext) -> None:
    if message.text and message.text.startswith("/cancel"):
        await state.clear()
        await message.answer("❌ تم الإلغاء.", reply_markup=admin_keyboard())
        return
    data = await state.get_data()
    subject_key = data.get("editing_subject")
    if subject_key and subject_key in summaries_db:
        summaries_db[subject_key]["links"] = message.text.strip()
        await state.clear()
        await message.answer(
            f"✅ تم تحديث ملخصات {summaries_db[subject_key]['name']} بنجاح!",
            reply_markup=admin_keyboard(),
        )
    else:
        await state.clear()
        await message.answer("❌ حصل خطأ. حاول تاني.", reply_markup=admin_keyboard())


# ─────────────────────────────────────────────────────────────
#  🤖  AI Chat Handler
# ─────────────────────────────────────────────────────────────

@router.message(ChatStates.chatting_with_ai)
async def handle_ai_chat(message: Message, state: FSMContext) -> None:
    if message.text and message.text.strip() in ("/stop", "/start", "/help"):
        await state.clear()
        await message.answer(
            "✅ تم الخروج من وضع المحادثة.",
            reply_markup=main_menu_keyboard(),
        )
        return
    register_user(message.from_user.id, message.from_user.username or "", message.from_user.full_name)
    if message.from_user.id in users_db:
        users_db[message.from_user.id]["ai_requests"] = (
            users_db[message.from_user.id].get("ai_requests", 0) + 1
        )
    thinking_msg = await message.answer("🤔 <b>بفكر في إجابتك...</b>", parse_mode=ParseMode.HTML)
    answer = await ask_gemini(message.text or "")
    await thinking_msg.delete()
    await message.answer(
        f"🤖 {answer}",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❌ إيقاف المحادثة", callback_data="stop_ai_chat")],
        ]),
    )


# ─────────────────────────────────────────────────────────────
#  💬  Fallback Message Handler (Private Chat)
# ─────────────────────────────────────────────────────────────

@router.message(F.chat.type == ChatType.PRIVATE)
async def handle_private_message(message: Message) -> None:
    register_user(message.from_user.id, message.from_user.username or "", message.from_user.full_name)
    greetings = ["هاي", "مرحبا", "السلام", "أهلا", "هلو", "hi", "hello", "hey"]
    text_lower = (message.text or "").lower().strip()
    if any(g in text_lower for g in greetings):
        await message.answer(
            f"أهلاً {message.from_user.first_name}! 👋\n"
            "استخدم القائمة دي للوصول لكل المميزات:",
            reply_markup=main_menu_keyboard(),
        )
    else:
        await message.answer(
            "📌 استخدم الأزرار دي أو اكتب /help للمساعدة:",
            reply_markup=main_menu_keyboard(),
        )


# ─────────────────────────────────────────────────────────────
#  🚀  Main Entry Point
# ─────────────────────────────────────────────────────────────

async def main() -> None:
    logger.info("🚀 Starting Inqaz Bot...")

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    # مسح أي webhook قديم قبل بدء الـ polling
    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("✅ Webhook deleted, starting polling...")

    await bot.set_my_commands([
        BotCommand(command="start", description="القائمة الرئيسية"),
        BotCommand(command="help", description="المساعدة والأوامر"),
        BotCommand(command="tip", description="نصيحة يومية بالـ AI"),
        BotCommand(command="ask", description="اسأل الذكاء الاصطناعي"),
        BotCommand(command="start_camp", description="ابدأ معسكر المذاكرة (في الجروب)"),
        BotCommand(command="admin", description="لوحة تحكم الأدمن"),
    ])

    me = await bot.get_me()
    logger.info(f"✅ Bot @{me.username} is running!")
    logger.info(f"👑 Admin IDs configured: {ADMIN_IDS}")

    try:
        await dp.start_polling(bot, skip_updates=True)
    finally:
        for task in camp_timers.values():
            task.cancel()
        await bot.session.close()
        logger.info("👋 Bot stopped.")


if __name__ == "__main__":
    asyncio.run(main())
