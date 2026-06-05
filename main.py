from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, CallbackQueryHandler, filters

# --- KONFIGURASI ---
TOKEN = os.environ.get('TOKEN')
CHANNEL_ID = '@VibeMenfess' 
GRUP_KOMUNITAS_ID = -1004292017619  # Ganti dengan ID angka
ADMIN_GROUP_ID = -1003571413480     # Ganti dengan ID angka
TEXT_SYARAT = "🫧" 

async def is_member(user_id, context, chat_id):
    try:
        member = await context.bot.get_chat_member(chat_id=chat_id, user_id=user_id)
        return member.status in ['member', 'administrator', 'creator']
    except: return False

def get_join_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Channel Menfess", url="https://t.me/VibeMenfess")],
        [InlineKeyboardButton("Group Menfess", url="https://t.me/+Han8dd7htBYyNzE9")],
        [InlineKeyboardButton("🔄 Reload", callback_data="check_join")]
    ])

async def handle_menfess(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    user = update.effective_user
    
    # Bot diam di Grup Komunitas
    if chat.id == GRUP_KOMUNITAS_ID: return

    # Bypass Admin
    if chat.id == ADMIN_GROUP_ID:
        text = update.message.text or update.message.caption or ""
        if update.message.photo: await context.bot.send_photo(CHANNEL_ID, update.message.photo[-1].file_id, caption=text)
        elif update.message.video: await context.bot.send_video(CHANNEL_ID, update.message.video.file_id, caption=text)
        else: await context.bot.send_message(CHANNEL_ID, text)
        return

    # Filter User
    if not (await is_member(user.id, context, CHANNEL_ID) and await is_member(user.id, context, GRUP_KOMUNITAS_ID)):
        await update.message.reply_text("<b>❌ Join Channel & Group terlebih dahulu!</b>", reply_markup=get_join_keyboard(), parse_mode='HTML')
        return

    caption = update.message.caption or ""
    if not (update.message.photo or update.message.video) or TEXT_SYARAT not in caption:
        await update.message.reply_text(f"<b>❌ Menfess wajib pakai media & teks diawali emoji {TEXT_SYARAT}</b>", parse_mode='HTML')
        return

    # Simpan sementara untuk konfirmasi
    context.application.bot_data[f"temp_{user.id}"] = {
        'msg_id': update.message.message_id,
        'caption': caption.replace(TEXT_SYARAT, "").strip(),
        'type': 'photo' if update.message.photo else 'video',
        'file': update.message.photo[-1].file_id if update.message.photo else update.message.video.file_id
    }
    
    kb = [[InlineKeyboardButton("Ya", callback_data="conf_yes"), InlineKeyboardButton("Tidak", callback_data="conf_no")]]
    await update.message.reply_text("<b>Apakah anda yakin ingin mengirim menfess ini?</b>", reply_markup=InlineKeyboardMarkup(kb), parse_mode='HTML')

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    # Konfirmasi Kirim
    if query.data.startswith("conf_"):
        temp_key = f"temp_{query.from_user.id}"
        data = context.application.bot_data.get(temp_key)
        
        if query.data == "conf_yes" and data:
            sent_msg = await query.edit_message_text("<b>⏳ Menunggu persetujuan!</b>", parse_mode='HTML')
            forwarded = await context.bot.forward_message(ADMIN_GROUP_ID, query.message.chat.id, data['msg_id'])
            
            context.application.bot_data[forwarded.message_id] = {**data, 'user_id': query.from_user.id, 'status_msg_id': sent_msg.message_id}
            
            kb = [[InlineKeyboardButton("✅ Setuju", callback_data=f"app_{forwarded.message_id}"), 
                   InlineKeyboardButton("❌ Tolak", callback_data=f"rej_{forwarded.message_id}")]]
            await context.bot.send_message(ADMIN_GROUP_ID, "<b>Ada menfess baru, setujui?</b>", 
                                           reply_to_message_id=forwarded.message_id, 
                                           reply_markup=InlineKeyboardMarkup(kb), parse_mode='HTML')
            del context.application.bot_data[temp_key]
        else:
            await query.edit_message_text("<b>❌ Pengiriman dibatalkan.</b>", parse_mode='HTML')
            if temp_key in context.application.bot_data: del context.application.bot_data[temp_key]
        return

    # Logika yang sudah ada
    if query.data == "check_join":
        if await is_member(query.from_user.id, context, CHANNEL_ID) and await is_member(query.from_user.id, context, GRUP_KOMUNITAS_ID):
            await query.edit_message_text(f"<b>✅ Terverifikasi! Menfess wajib pakai media & diawali dengan emoji {TEXT_SYARAT}.</b>", parse_mode='HTML')
        else: await query.answer("❌ Kamu belum join!")
        return

    data_parts = query.data.split("_")
    action, msg_id = data_parts[0], int(data_parts[1])
    data = context.application.bot_data.get(msg_id)
    
    if not data:
        await query.edit_message_text("<b>❌ Data tidak ditemukan.</b>", parse_mode='HTML')
        return

    if action == "app":
        if data['type'] == 'photo': await context.bot.send_photo(CHANNEL_ID, data['file'], caption=data['caption'])
        else: await context.bot.send_video(CHANNEL_ID, data['file'], caption=data['caption'])
        await context.bot.edit_message_text(chat_id=data['user_id'], message_id=data['status_msg_id'], 
                                            text="<b>✨ Menfess kamu berhasil diposting!</b>", parse_mode='HTML')
        await query.message.delete()
    else:
        await query.message.delete()
    
    del context.application.bot_data[msg_id]

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(MessageHandler(filters.ALL, handle_menfess))
app.add_handler(CallbackQueryHandler(button_callback))
app.run_polling()
