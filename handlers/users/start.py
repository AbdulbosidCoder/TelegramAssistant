from aiogram import types
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.types import FSInputFile, KeyboardButton, ReplyKeyboardMarkup

from loader import dp, bot, db

@dp.message(CommandStart())
async def start_command(message:types.Message, state: FSMContext):
    state.clear()

    user_id = message.from_user.id
    
    # Check if the user already exists in the database
    existing_user = db.get_user(user_id)
    
    if existing_user:
        return
    
    contact_button = KeyboardButton("📱 Share Contact", request_contact=True)
    reply_markup = ReplyKeyboardMarkup([[contact_button]], resize_keyboard=True, one_time_keyboard=True)

    # If the user does not exist, ask for phone number
    await message.answer("Iltimos, telefon raqamingizni kiriting.", reply_markup=reply_markup)
    await state.set_state("awaiting_contact")  


@dp.message(state="awaiting_contact", content_types=types.ContentType.CONTACT)
async def handle_contact(message: types.Message, state: FSMContext):
    if message.contact and message.contact.user_id == message.from_user.id:
        phone_number = message.contact.phone_number
        user_id = message.from_user.id
        
    else:
        await message.answer("Iltimos, faqat o'zingizning kontakt ma'lumotlaringizni yuboring.")


