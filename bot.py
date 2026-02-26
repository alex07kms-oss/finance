from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
import os


TOKEN = "8526384406:AAH0bdmvJcOYMuEgsz_GdFKO67rUmsBNeGs"
DATA_FILE = "data.txt"


def parse_amount(text, total_income):
    text = text.strip().replace(" ", "")
    if text.endswith("%"):
        try:
            percent = float(text[:-1])
            return total_income * percent / 100
        except:
            return None
    else:
        try:
            return float(text)
        except:
            return None


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Я помогу распределить твой бюджет на месяц 💰\n"
        "Напиши свой доход (например: 40000)"
    )


async def show_budget(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not os.path.exists(DATA_FILE):
        await update.message.reply_text("У тебя пока нет сохранённого бюджета 😅")
        return

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith(str(user_id)+","):
                _, income, housing, savings, fun, personal = line.strip().split(",")
                await update.message.reply_text(f"""
💾 Текущий сохранённый бюджет:

💰 Доход: {income} ₽
Обязательные расходы: {housing} ₽
Накопления: {savings} ₽
Развлечения: {fun} ₽
Личные траты: {personal} ₽
""")
                return
    await update.message.reply_text("У тебя пока нет сохранённого бюджета 😅")


async def calculate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_data = context.user_data
    user_id = update.effective_user.id
    msg = update.message.text

    
    if "step" not in user_data and os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()
        for line in lines:
            if line.startswith(str(user_id)+","):
                return  

    
    if "step" not in user_data:
        try:
            income = float(msg)
            user_data["income"] = income
            user_data["step"] = "housing"
            await update.message.reply_text(
                f"Отлично! Твой доход: {income} ₽\n"
                "Сколько у тебя расходов на жильё/коммуналку в месяц? Можно вводить число или процент (например 40%)"
            )
        except:
            await update.message.reply_text("Введи число, например 40000")
        return

    income = user_data["income"]

    
    if user_data["step"] == "housing":
        housing = parse_amount(msg, income)
        if housing is None:
            await update.message.reply_text("Неправильный формат. Введи число или процент (например 15000 или 30%)")
            return
        user_data["housing"] = housing
        user_data["step"] = "savings"
        await update.message.reply_text("Сколько хочешь откладывать на накопления в месяц? Можно в рублях или процентах.")
        return

    
    if user_data["step"] == "savings":
        savings = parse_amount(msg, income)
        if savings is None:
            await update.message.reply_text("Неправильный формат. Введи число или процент (например 5000 или 10%)")
            return
        user_data["savings"] = savings
        user_data["step"] = "fun"
        await update.message.reply_text("Сколько хочешь тратить на развлечения? Можно в рублях или процентах.")
        return

    
    if user_data["step"] == "fun":
        fun = parse_amount(msg, income)
        if fun is None:
            await update.message.reply_text("Неправильный формат. Введи число или процент (например 5000 или 10%)")
            return
        
        housing = user_data["housing"]
        savings = user_data["savings"]
        personal = income - (housing + savings + fun)
        if personal < 0:
            personal = 0

        
        lines = []
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                lines = f.readlines()

        updated = False
        for i, line in enumerate(lines):
            if line.startswith(str(user_id)+","):
                lines[i] = f"{user_id},{income},{housing},{savings},{fun},{personal}\n"
                updated = True
                break
        if not updated:
            lines.append(f"{user_id},{income},{housing},{savings},{fun},{personal}\n")

        with open(DATA_FILE, "w", encoding="utf-8") as f:
            f.writelines(lines)

       
        await update.message.reply_text(f"""
💰 Твой доход: {income} ₽

📊 Индивидуальное распределение бюджета:
Обязательные расходы — {housing:.0f} ₽
Накопления — {savings:.0f} ₽
Развлечения — {fun:.0f} ₽
Личные траты — {personal:.0f} ₽
""")
        user_data.clear()


app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("show", show_budget))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, calculate))


app.run_polling()
