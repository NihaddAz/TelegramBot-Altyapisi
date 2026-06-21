import telebot
import random
import sqlite3
from datetime import datetime, timedelta
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# =====================================================================
# 🛠️ AYARLAR (SETTINGS)
# =====================================================================
API_TOKEN = '8216434663:AAFHNMqebILJaQdc2TpjO7OMRDgHelQa16c'
bot = telebot.TeleBot(API_TOKEN)

ADMIN_ID = 7460274254  
ADMIN_USERNAME = "panterr0"
CHANNELS = ["@deneme3211230193"] 

ADMIN_STATE = {}
DB_NAME = 'taptaze_bot_database.db'

# =====================================================================
# 🗄️ VERİTABANI BAĞLANTISI VƏ AYARLARIN YÜKLƏNMƏSİ
# =====================================================================
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS vip_users 
                      (username TEXT PRIMARY KEY, expire_date TEXT, user_id TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS books 
                      (id INTEGER PRIMARY KEY AUTOINCREMENT, book_name TEXT, message TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS settings 
                      (key TEXT PRIMARY KEY, value TEXT)''')
    
    # Defolt mətn ayarları
    cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('start_btn_text', '📖 Kitap Almaya Başla')")
    cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('profile_main_text', 'Kitap indirme paneline geçiş yapabilir, hakkımızda bilgi alabilir veya iletişim kurabilirsiniz.')")
    cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('about_text', 'Biz kaliteli kitap içerikleri sunan gelişmiş bir platformuz.')")
    cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('contact_text', 'Herhangi bir sorun veya işbirliği için bizimle iletişime geçin.')")
    
    conn.commit()
    conn.close()

def get_setting(key, default=""):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT value FROM settings WHERE key = ?', (key,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else default

def set_setting(key, value):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)', (key, value))
    conn.commit()
    conn.close()

# =====================================================================
# 🗄️ DİGƏR BAZA FUNKSİYALARI (VIP, BUTON, MESAJ)
# =====================================================================
def add_vip_db(username, days, user_id="Bilinmiyor"):
    username = username.replace("@", "").strip().lower()
    
    # 0 daxil edildikdə Sınırsız təyin olunur
    if days == 0:
        expire_str = "Sınırsız"
    else:
        expire_dt = datetime.now() + timedelta(days=days)
        expire_str = expire_dt.strftime("%Y-%m-%d %H:%M:%S")
        
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('INSERT OR REPLACE INTO vip_users (username, expire_date, user_id) VALUES (?, ?, ?)', 
                   (username, expire_str, str(user_id)))
    conn.commit()
    conn.close()
    return expire_str

def del_vip_db(username):
    username = username.replace("@", "").strip().lower()
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM vip_users WHERE username = ? OR user_id = ?', (username, username))
    conn.commit()
    conn.close()

def is_vip_db(username, user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    if username:
        username = username.lower()
        cursor.execute('SELECT expire_date FROM vip_users WHERE username = ? OR user_id = ?', (username, str(user_id)))
    else:
        cursor.execute('SELECT expire_date FROM vip_users WHERE user_id = ?', (str(user_id),))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        if row[0] == "Sınırsız":
            return True
            
        expire_dt = datetime.strptime(row[0], "%Y-%m-%d %H:%M:%S")
        if datetime.now() < expire_dt: 
            return True
        else:
            if username: 
                del_vip_db(username)
    return False

def add_book_btn_only(book_name):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(DISTINCT book_name) FROM books')
    if cursor.fetchone()[0] >= 20:
        conn.close()
        return "limit_exceeded"
    cursor.execute('SELECT COUNT(*) FROM books WHERE book_name = ?', (book_name,))
    if cursor.fetchone()[0] > 0:
        conn.close()
        return "exists"
    cursor.execute('INSERT INTO books (book_name, message) VALUES (?, ?)', (book_name, ""))
    conn.commit()
    conn.close()
    return "success"

def add_message_to_book(book_name, message):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT id, message FROM books WHERE book_name = ? AND message = ""', (book_name,))
    row = cursor.fetchone()
    if row:
        cursor.execute('UPDATE books SET message = ? WHERE id = ?', (message, row[0]))
    else:
        cursor.execute('INSERT INTO books (book_name, message) VALUES (?, ?)', (book_name, message))
    conn.commit()
    conn.close()

def del_book_completely(book_name):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM books WHERE book_name = ?', (book_name,))
    conn.commit()
    conn.close()

def del_specific_message(msg_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT book_name FROM books WHERE id = ?', (msg_id,))
    row = cursor.fetchone()
    if row:
        book_name = row[0]
        cursor.execute('DELETE FROM books WHERE id = ?', (msg_id,))
        cursor.execute('SELECT COUNT(*) FROM books WHERE book_name = ?', (book_name,))
        if cursor.fetchone()[0] == 0:
            cursor.execute('INSERT INTO books (book_name, message) VALUES (?, ?)', (book_name, ""))
        conn.commit()
    conn.close()

def get_all_books_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT DISTINCT book_name FROM books')
    rows = cursor.fetchall()
    conn.close()
    return [r[0] for r in rows]

def get_book_messages_raw(book_name):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT id, message FROM books WHERE book_name = ? AND message != ""', (book_name,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_book_messages_db(book_name):
    return [r[1] for r in get_book_messages_raw(book_name)]

def get_all_vips_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT username, expire_date, user_id FROM vip_users')
    rows = cursor.fetchall()
    conn.close()
    return rows

# =====================================================================
# ⚙️ MEXANİZM VƏ STRUKTUR MENYULARI
# =====================================================================
def is_user_subscribed(user_id):
    for channel in CHANNELS:
        try:
            member = bot.get_chat_member(channel, user_id)
            if member.status in ['left', 'kicked']: return False
        except Exception: return False
    return True

def get_user_header(user_obj):
    u_id = user_obj.id
    u_name = f"@{user_obj.username}" if user_obj.username else "Yok"
    f_name = user_obj.first_name if user_obj.first_name else "Kullanıcı"
    return f"👤 KULLANICI BİLGİLERİNİZ:\n\n🆔 ID: {u_id}\n🏷️ Kullanıcı Adı: {u_name}\n✍️ Adı: {f_name}\n"

def get_profile_menu():
    markup = InlineKeyboardMarkup(row_width=2)
    btn_start = InlineKeyboardButton(get_setting("start_btn_text"), callback_data="go_to_selection")
    btn_about = InlineKeyboardButton("ℹ️ Hakkımda", callback_data="user_view_about")
    btn_contact = InlineKeyboardButton("📞 İletişim", callback_data="user_view_contact")
    markup.add(btn_start)
    markup.add(btn_about, btn_contact)
    return markup

def get_books_menu():
    markup = InlineKeyboardMarkup(row_width=2)
    buttons = []
    for book_name in get_all_books_db():
        buttons.append(InlineKeyboardButton(f"📘 {book_name}", callback_data=f"book_{book_name}"))
    markup.add(*buttons)
    markup.add(InlineKeyboardButton("🔙 Geri Çık", callback_data="go_back_profile"))
    return markup

def get_premium_required_menu():
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("👤 Admin ile İletişime Geç (Satın Al)", url=f"https://t.me/{ADMIN_USERNAME}"))
    return markup

def get_admin_panel():
    markup = InlineKeyboardMarkup(row_width=1)
    btn_add_vip = InlineKeyboardButton("➕ VIP Üye Ekle", callback_data="admin_add_vip")
    btn_del_vip = InlineKeyboardButton("❌ VIP Üye SİL", callback_data="admin_del_vip")
    btn_list_vip = InlineKeyboardButton("📋 VIP Listesi Kontrolü", callback_data="admin_list_vip")
    btn_btn_mgr = InlineKeyboardButton("⚙️ BUTON İŞLEMLERİ (Ekle/Sil)", callback_data="admin_manage_buttons")
    btn_msg_mgr = InlineKeyboardButton("💬 MESAJ İŞLEMLERİ (Ekle/Sil)", callback_data="admin_manage_messages")
    btn_txt_mgr = InlineKeyboardButton("📝 PANEL METİNLERİNİ GÜNCELLE", callback_data="admin_manage_texts")
    markup.add(btn_add_vip, btn_del_vip, btn_list_vip, btn_btn_mgr, btn_msg_mgr, btn_txt_mgr)
    return markup

# =====================================================================
# 👑 ADMİN TOPLU BUTON ƏMRİ
# =====================================================================
@bot.message_handler(func=lambda message: message.from_user.id == ADMIN_ID and message.text.strip().lower().startswith("/buton"))
def handle_bulk_button_command(message):
    content = message.text.strip()[6:].strip()
    if not content:
        bot.reply_to(message, "⚠️ Format yanlışdır! Doğru istifadə:\n`/buton Kitab 1, Kitab 2`", parse_mode="Markdown")
        return
    added_books, skipped_books = [], []
    limit_reached = False
    for name in content.split(","):
        clean_name = name.strip()
        if not clean_name: continue
        result = add_book_btn_only(clean_name)
        if result == "success": added_books.append(clean_name)
        elif result == "exists": skipped_books.append(clean_name)
        elif result == "limit_exceeded":
            limit_reached = True
            break
    response = "📊 **Toplu Buton Nəticəsi:**\n\n"
    if added_books: response += f"✅ **Yaradılan Boş Butonlar:** {', '.join(added_books)}\n"
    if skipped_books: response += f"⚠️ **Zatən mövcud olanlar:** {', '.join(skipped_books)}\n"
    if limit_reached: response += "🚫 **Maksimum 20 fərqli buton limitinə çatıldı!**"
    bot.reply_to(message, response, parse_mode="Markdown")

# =====================================================================
# 💬 BOTUN ƏMR MEXANİZMİ (USER INTERFACE)
# =====================================================================
@bot.message_handler(commands=['start'])
def start_command(message):
    user_id = message.from_user.id
    if is_user_subscribed(user_id):
        send_profile_msg(user_id, message.from_user)
    else:
        markup = InlineKeyboardMarkup(row_width=1)
        markup.add(InlineKeyboardButton("📣 Kanala Katıl", url="https://t.me/deneme3211230193"),
                   InlineKeyboardButton("✅ Katıldım, Kontrol Et", callback_data="check_subscription"))
        bot.send_message(user_id, f"👋 Merhaba {message.from_user.first_name}!\n\n⚠️ Botu kullanabilmek için sponsor kanala katılmanız zorunludur.", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "check_subscription")
def check_callback(call):
    user_id = call.from_user.id
    if is_user_subscribed(user_id):
        bot.answer_callback_query(call.id, "✅ Giriş onaylandı!")
        send_profile_msg(user_id, call.from_user, edit_msg_id=call.message.message_id)
    else:
        bot.answer_callback_query(call.id, "❌ Henüz kanala katılmamışsınız!", show_alert=True)

def send_profile_msg(chat_id, user_obj, edit_msg_id=None):
    header = get_user_header(user_obj)
    custom_text = get_setting("profile_main_text")
    full_text = f"{header}\n=========================\n\n{custom_text}"
    
    try:
        if edit_msg_id: bot.edit_message_text(chat_id=chat_id, message_id=edit_msg_id, text=full_text, reply_markup=get_profile_menu())
        else: bot.send_message(chat_id, full_text, reply_markup=get_profile_menu())
    except Exception: bot.send_message(chat_id, full_text, reply_markup=get_profile_menu())

@bot.callback_query_handler(func=lambda call: call.data == "go_to_selection")
def open_selection_list(call):
    try: bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="📚 SEÇİM LİSTESİ\n\nLütfen indirmek istediğiniz kitabın butonuna tıklayın:", reply_markup=get_books_menu())
    except Exception: pass

@bot.callback_query_handler(func=lambda call: call.data == "go_back_profile")
def back_to_profile_callback(call):
    send_profile_msg(call.message.chat.id, call.from_user, edit_msg_id=call.message.message_id)

# --- Hakkımda & İletişim Pencereleri ---
@bot.callback_query_handler(func=lambda call: call.data in ["user_view_about", "user_view_contact"])
def handle_user_sub_views(call):
    user_obj = call.from_user
    header = get_user_header(user_obj)
    markup = InlineKeyboardMarkup()
    
    if call.data == "user_view_about":
        custom_msg = get_setting("about_text")
        full_text = f"{header}\n=========================\n\n{custom_msg}"
        markup.add(InlineKeyboardButton("📢 Duyuru Kanalı", url="https://t.me/deneme3211230193"))
        markup.add(InlineKeyboardButton("🔙 Geri Dön", callback_data="go_back_profile"))
        
    elif call.data == "user_view_contact":
        custom_msg = get_setting("contact_text")
        full_text = f"{header}\n=========================\n\n{custom_msg}"
        markup.add(InlineKeyboardButton("👨‍💻 Kodlayıcım", url=f"https://t.me/{ADMIN_USERNAME}"))
        markup.add(InlineKeyboardButton("📢 Duyuru Kanalı", url="https://t.me/deneme3211230193"))
        markup.add(InlineKeyboardButton("🔙 Geri Dön", callback_data="go_back_profile"))
        
    try: bot.edit_message_text(chat_id=user_obj.id, message_id=call.message.message_id, text=full_text, reply_markup=markup)
    except Exception: pass

# --- SORGU BUTONUNA TIKLANDIĞINDA ---
@bot.callback_query_handler(func=lambda call: call.data.startswith("book_"))
def handle_book_click(call):
    user_id = call.from_user.id
    if not is_vip_db(call.from_user.username, user_id) and user_id != ADMIN_ID:
        bot.answer_callback_query(call.id, "⚠️ VIP Abonelik Gerekli!", show_alert=True)
        bot.send_message(user_id, "🚫 Bu sorguları yapabilmek için VIP Abonelik almalısınız!", reply_markup=get_premium_required_menu())
        return
    book_name = call.data.replace("book_", "")
    ADMIN_STATE[user_id] = {"step": "waiting_for_sxrgu_cmd", "book_name": book_name}
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔙 Liste Ekranına Dön", callback_data="go_to_selection"))
    bot.edit_message_text(chat_id=user_id, message_id=call.message.message_id, text=f"🔎 **'{book_name}'** sorgusu aktiftir.\n\nLütfen aşağıdaki komut şablonunu kullanarak sorgulanacak veriyi girin:\n\n`/sxrgu veri_buraya_yazılacak`", reply_markup=markup, parse_mode="Markdown")

# --- /sxrgu KOMUTUNUN İŞLENMESİ (MÜXTLƏLİF ŞABLONLARDAN YALNIZ BİR RANDOM SEÇİM) ---
@bot.message_handler(func=lambda m: m.from_user.id in ADMIN_STATE and ADMIN_STATE[m.from_user.id]["step"] == "waiting_for_sxrgu_cmd")
def process_sxrgu_command(message):
    user_id = message.from_user.id
    text = message.text.strip()
    book_name = ADMIN_STATE[user_id]["book_name"]
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("📚 Yeni Sorgu Seç", callback_data="go_to_selection"))
    
    if not text.lower().startswith("/sxrgu"):
        bot.send_message(user_id, "⚠️ Hatalı format! Lütfen komutu `/sxrgu aranacak_değer` şeklinde yazın.", reply_markup=markup, parse_mode="Markdown")
        return
        
    sorgu_degeri = text[6:].strip()
    if not sorgu_degeri:
        bot.send_message(user_id, "⚠️ Lütfen komutun yanına sorgulamak istediğiniz veriyi yazın.", reply_markup=markup)
        return
        
    messages = get_book_messages_db(book_name)
    
    if messages and messages[0] != "":
        # Daxil edilən fərqli şablonların içindən TAMAMİLƏ RANDOM (təsadüfi) yalnız bircə dənəsini seçirik
        secilen_sablon = random.choice(messages)
        
        if "{sorgu}" in secilen_sablon:
            final_response = secilen_sablon.replace("{sorgu}", sorgu_degeri)
        else:
            final_response = f"Daxil edilən Veri: {sorgu_degeri}\n\n{secilen_sablon}"
            
        bot.send_message(user_id, final_response, reply_markup=markup)
    else:
        bot.send_message(user_id, "⚠️ Bu butona ait henüz bir şablon mesaj eklenmemiş. Lütfen admin ile görüşün.", reply_markup=markup)
        
    if user_id in ADMIN_STATE: del ADMIN_STATE[user_id]

# =====================================================================
# 👑 ADMİN PANEL MEXANİZMİ VƏ ALT SƏHİFƏLƏR
# =====================================================================
@bot.message_handler(commands=['admin'])
def admin_panel_cmd(message):
    if message.from_user.id != ADMIN_ID: return
    bot.send_message(ADMIN_ID, "⚙️ Yönetici Gelişmiş Paneli\n\nYapmak istediğiniz işlemi seçin:", reply_markup=get_admin_panel())

@bot.callback_query_handler(func=lambda call: call.data == "admin_go_back_main")
def admin_back_to_main_menu(call):
    if call.from_user.id != ADMIN_ID: return
    if ADMIN_ID in ADMIN_STATE: del ADMIN_STATE[ADMIN_ID]
    bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text="⚙️ Yönetici Gelişmiş Paneli\n\nYapmak istediğiniz işlemi seçin:", reply_markup=get_admin_panel())

@bot.callback_query_handler(func=lambda call: call.data.startswith("admin_"))
def admin_callback(call):
    if call.from_user.id != ADMIN_ID: return
    action = call.data
    back_markup = InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Admin Panele Dön", callback_data="admin_go_back_main"))
    
    if action == "admin_add_vip":
        ADMIN_STATE[ADMIN_ID] = {"step": "waiting_vip_username"}
        bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text="📝 VIP yapılacak kullanıcının Kullanıcı Adını veya direkt ID numarasını yazın:", reply_markup=back_markup)
    elif action == "admin_del_vip":
        ADMIN_STATE[ADMIN_ID] = {"step": "waiting_del_username"}
        bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text="❌ VIP yetkisi silinecek Kullanıcı Adını veya ID'yi yazın:", reply_markup=back_markup)
    elif action == "admin_list_vip":
        vips = get_all_vips_db()
        if not vips: bot.answer_callback_query(call.id, "📋 VIP listesi boş!", show_alert=True)
        else:
            txt = "📋 Aktif VIP Aboneleri:\n\n"
            for v in vips: txt += f"• @{v[0]} (ID: {v[2]}) -> Bitiş: {v[1]}\n"
            bot.send_message(ADMIN_ID, txt, reply_markup=back_markup)
        
    # --- BUTON MENYUSU ---
    elif action == "admin_manage_buttons":
        markup = InlineKeyboardMarkup(row_width=1)
        markup.add(InlineKeyboardButton("➕ Tək-tək Buton Əlavə Et", callback_data="sub_add_single_button"),
                   InlineKeyboardButton("🗑️ Tək-tək Buton SİL (Tamamən)", callback_data="sub_delete_button_select"),
                   InlineKeyboardButton("🔙 Geri Dön", callback_data="admin_go_back_main"))
        bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text="⚙️ **BUTON İDARƏETMƏSİ:**", reply_markup=markup)
        
    # --- MESAJ MENYUSU ---
    elif action == "admin_manage_messages":
        markup = InlineKeyboardMarkup(row_width=1)
        markup.add(InlineKeyboardButton("➕ Butona Şablon Mesaj Əlavə Et", callback_data="sub_add_msg_select_btn"),
                   InlineKeyboardButton("🗑️ Butondan Sırf Mesaj SİL", callback_data="sub_del_msg_select_btn"),
                   InlineKeyboardButton("🔙 Geri Dön", callback_data="admin_go_back_main"))
        bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text="⚙️ **ŞABLON MESAJ İDARƏETMƏSİ:**\nNot: Mesaj daxil edərkən istifadəçinin yazacağı yerə `{sorgu}` yazmağı unutmayın.", reply_markup=markup)

    # --- TEXT MƏTN MENYUSU ---
    elif action == "admin_manage_texts":
        markup = InlineKeyboardMarkup(row_width=1)
        markup.add(InlineKeyboardButton("📝 Giriş Buton Yazısını Güncelle", callback_data="admin_change_btn_txt"),
                   InlineKeyboardButton("📝 Giriş Profil Metnini Güncelle", callback_data="admin_change_prof_txt"),
                   InlineKeyboardButton("📝 Hakkımda Metnini Güncelle", callback_data="admin_change_about_txt"),
                   InlineKeyboardButton("📝 İletişim Metnini Güncelle", callback_data="admin_change_contact_txt"),
                   InlineKeyboardButton("🔙 Geri Dön", callback_data="admin_go_back_main"))
        bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text="📝 **METİN ÖZELLEŞTİRME PANELİ:**", reply_markup=markup)

    # --- Mətn Dəyişdirmə Addımları ---
    elif action == "admin_change_btn_txt":
        ADMIN_STATE[ADMIN_ID] = {"step": "waiting_new_btn_txt"}
        bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text="📝 Giriş ekranındaki butonunun yeni metnini yazın:", reply_markup=back_markup)
    elif action == "admin_change_prof_txt":
        ADMIN_STATE[ADMIN_ID] = {"step": "waiting_new_prof_txt"}
        bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text="📝 Yeni **Giriş Profil Mətnini** daxil edin:", reply_markup=back_markup)
    elif action == "admin_change_about_txt":
        ADMIN_STATE[ADMIN_ID] = {"step": "waiting_new_about_txt"}
        bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text="📝 Yeni **Hakkımda Mətnini** daxil edin:", reply_markup=back_markup)
    elif action == "admin_change_contact_txt":
        ADMIN_STATE[ADMIN_ID] = {"step": "waiting_new_contact_txt"}
        bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text="📝 Yeni **İletişim Mətnini** daxil edin:", reply_markup=back_markup)

# =====================================================================
# 🔄 SUB-CALLBACKS (BUTON VE MESAJ ALT PROSESLERI)
# =====================================================================
@bot.callback_query_handler(func=lambda call: call.data.startswith("sub_"))
def handle_sub_panels(call):
    if call.from_user.id != ADMIN_ID: return
    action = call.data
    back_btn_mgr = InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Buton Menusuna Dön", callback_data="admin_manage_buttons"))
    
    if action == "sub_add_single_button":
        ADMIN_STATE[ADMIN_ID] = {"step": "waiting_single_btn_name"}
        bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text="📝 Əlavə etmək istədiyiniz **Butonun Adını** yazın:", reply_markup=back_btn_mgr)
    elif action == "sub_delete_button_select":
        markup = InlineKeyboardMarkup()
        for b in get_all_books_db(): markup.add(InlineKeyboardButton(f"🗑️ {b} Tam Sil", callback_data=f"bcomdel_{b}"))
        markup.add(InlineKeyboardButton("🔙 Geri Dön", callback_data="admin_manage_buttons"))
        bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text="⚠️ Silmək istədiyiniz butonu seçin:", reply_markup=markup)
    elif action == "sub_add_msg_select_btn":
        markup = InlineKeyboardMarkup()
        for b in get_all_books_db(): markup.add(InlineKeyboardButton(f"📘 {b}", callback_data=f"msgaddbtn_{b}"))
        markup.add(InlineKeyboardButton("🔙 Geri Dön", callback_data="admin_manage_messages"))
        bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text="📝 Hansı butona şablon mesaj bağlamaq istəyirsiniz? Seçin:", reply_markup=markup)
    elif action == "sub_del_msg_select_btn":
        markup = InlineKeyboardMarkup()
        for b in get_all_books_db(): markup.add(InlineKeyboardButton(f"📘 {b}", callback_data=f"msgdelbtn_{b}"))
        markup.add(InlineKeyboardButton("🔙 Geri Dön", callback_data="admin_manage_messages"))
        bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text="🗑️ İçindən şablon silmək istədiyiniz butonu seçin:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("bcomdel_"))
def confirm_complete_button_delete(call):
    book_name = call.data.replace("bcomdel_", "")
    del_book_completely(book_name)
    markup = InlineKeyboardMarkup().add(InlineKeyboardButton("⚙️ Buton Menusuna Dön", callback_data="admin_manage_buttons"))
    bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text=f"✅ '{book_name}' buotnu silindi!", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("msgaddbtn_"))
def process_msg_add_step(call):
    book_name = call.data.replace("msgaddbtn_", "")
    ADMIN_STATE[ADMIN_ID] = {"step": "waiting_msg_text_for_btn", "book_name": book_name}
    markup = InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Ləğv Et", callback_data="admin_manage_messages"))
    bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text=f"📝 **'{book_name}'** sorgusu üçün çıxacaq mətni yazın.\n\n⚠️ **Vacib Qeyd:** İstifadəçinin yazdığı məlumatın düşməsini istədiyiniz yerə mütləq **{{sorgu}}** yazın.\n\nNümunə:\nAd Soyad: {{sorgu}}\nTC: 123456\nİl: Bakı", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("msgdelbtn_"))
def list_messages_of_button(call):
    book_name = call.data.replace("msgdelbtn_", "")
    raw_msgs = get_book_messages_raw(book_name)
    markup = InlineKeyboardMarkup()
    if not raw_msgs:
        markup.add(InlineKeyboardButton("🔙 Qayıt", callback_data="admin_manage_messages"))
        bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text=f"⚠️ '{book_name}' butonunda mesaj tapılmadı.", reply_markup=markup)
        return
    for m_id, m_text in raw_msgs:
        short_text = m_text[:30] + "..." if len(m_text) > 30 else m_text
        markup.add(InlineKeyboardButton(f"❌ {short_text}", callback_data=f"singlemgdel_{m_id}"))
    markup.add(InlineKeyboardButton("🔙 Geri Dön", callback_data="admin_manage_messages"))
    bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text=f"🗑️ Silmək istədiyiniz şablonun üzərinə klikləyin:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("singlemgdel_"))
def delete_single_message_confirm(call):
    msg_id = int(call.data.replace("singlemgdel_", ""))
    del_specific_message(msg_id)
    markup = InlineKeyboardMarkup().add(InlineKeyboardButton("⚙️ Mesaj Menusuna Dön", callback_data="admin_manage_messages"))
    bot.edit_message_text(chat_id=ADMIN_ID, message_id=call.message.message_id, text="✅ Seçilmiş şablon mətn uğurla silindi!", reply_markup=markup)

# =====================================================================
# 🎛️ TEXT INPUT HANDLING (YAZILI GİRİŞLƏRİN BAZAYA YAZILMASI)
# =====================================================================
@bot.message_handler(func=lambda message: message.from_user.id == ADMIN_ID and ADMIN_ID in ADMIN_STATE)
def handle_admin_inputs(message):
    state_data = ADMIN_STATE[ADMIN_ID]
    step = state_data["step"]
    text = message.text.strip()
    
    back_txt_mgr = InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Metin Menüsüne Dön", callback_data="admin_manage_texts"))
    back_main = InlineKeyboardMarkup().add(InlineKeyboardButton("⚙️ Admin Panele Dön", callback_data="admin_go_back_main"))

    # --- Mətnlərin Yenilənməsi ---
    if step == "waiting_new_btn_txt":
        set_setting("start_btn_text", text)
        bot.send_message(ADMIN_ID, f"✅ Giriş butonu yazısı '{text}' olarak değiştirildi!", reply_markup=back_txt_mgr)
        del ADMIN_STATE[ADMIN_ID]
    elif step == "waiting_new_prof_txt":
        set_setting("profile_main_text", text)
        bot.send_message(ADMIN_ID, "✅ **Giriş Profil Mətni** uğurla yeniləndi!", reply_markup=back_txt_mgr)
        del ADMIN_STATE[ADMIN_ID]
    elif step == "waiting_new_about_txt":
        set_setting("about_text", text)
        bot.send_message(ADMIN_ID, "✅ **Hakkımda Mətni** uğurla yeniləndi!", reply_markup=back_txt_mgr)
        del ADMIN_STATE[ADMIN_ID]
    elif step == "waiting_new_contact_txt":
        set_setting("contact_text", text)
        bot.send_message(ADMIN_ID, "✅ **İletişim Mətni** uğurla yeniləndi!", reply_markup=back_txt_mgr)
        del ADMIN_STATE[ADMIN_ID]

    # --- Buton və Şablon Əlavə Etmə ---
    elif step == "waiting_single_btn_name":
        res = add_book_btn_only(text)
        if res == "success": bot.send_message(ADMIN_ID, f"✅ '{text}' adlı boş buton əlavə edildi!", reply_markup=back_main)
        del ADMIN_STATE[ADMIN_ID]
    elif step == "waiting_msg_text_for_btn":
        b_name = state_data["book_name"]
        add_message_to_book(b_name, text)
        bot.send_message(ADMIN_ID, f"✅ Yeni şablon '{b_name}' butonuna bağlandı və yadda saxlanıldı!", reply_markup=back_main)
        del ADMIN_STATE[ADMIN_ID]
        
    # --- VIP İşləmləri ---
    elif step == "waiting_vip_username":
        u_id = "Bilinmiyor"
        if text.isdigit(): u_id = text; text = f"user_{text}"
        ADMIN_STATE[ADMIN_ID] = {"step": "waiting_vip_days", "vip_username": text, "user_id": u_id}
        bot.send_message(ADMIN_ID, f"⏳ Kaç GÜN VIP yetkisi verilsin?\n(Sınırsız/Ömürlük etmək üçün 0 yazın):", reply_markup=back_main)
    elif step == "waiting_vip_days":
        try:
            days = int(text)
            if days < 0:
                bot.send_message(ADMIN_ID, "⚠️ Keçərli gün daxil edin (0 və ya daha böyük).", reply_markup=back_main)
                return
                
            expire_time = add_vip_db(state_data["vip_username"], days, state_data["user_id"])
            
            if days == 0:
                bot.send_message(ADMIN_ID, f"🚀 VIP Verildi!\n📅 Müddət: SINIRSIZ (Ömürlük)", reply_markup=back_main)
            else:
                bot.send_message(ADMIN_ID, f"🚀 VIP Verildi!\n📅 Bitiş: {expire_time}", reply_markup=back_main)
                
        except ValueError: 
            bot.send_message(ADMIN_ID, "⚠️ Keçərli gün daxil edin.", reply_markup=back_main)
        del ADMIN_STATE[ADMIN_ID]
    elif step == "waiting_del_username":
        del_vip_db(text)
        bot.send_message(ADMIN_ID, f"❌ {text} VIP yetkisi silindi.", reply_markup=back_main)
        del ADMIN_STATE[ADMIN_ID]

# =====================================================================
# 🚀 BOTU BAŞLATMA
# =====================================================================
if __name__ == '__main__':
    init_db()  
    print("Bot tam şəkildə stabil işləyir...")
    bot.infinity_polling(timeout=10, long_polling_timeout=5)