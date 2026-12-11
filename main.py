#!/usr/bin/python

# AK-VPN shop bot
# structure and style are the same as main.py

import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from telebot.util import antiflood
from dotenv import load_dotenv
import logging
import os
import time
from DML import insert_customer_data, insert_sale_info, update_sale_status
from DQL import get_sale_info


load_dotenv()


os.makedirs('Data', exist_ok=True)

API_TOKEN = os.environ.get('BOT_TOKEN')
admin_channel_cid = int(os.environ.get('ADMIN_CHANNEL_ID'))
admins = [int(x) for x in os.environ.get('ADMIN_IDS').split(',') if x.strip()]

CARD_NUMBER = os.environ.get('CARD_NUMBER')
CARD_OWNER = os.environ.get('CARD_OWNER')
BANK_NAME = os.environ.get('BANK_NAME')

if not API_TOKEN or API_TOKEN.startswith('PUT_YOUR'):
    raise SystemExit('BOT_TOKEN is not set in .env')

bot = telebot.TeleBot(API_TOKEN, num_threads=10)

user_steps = dict()         # {cid: step}
pending_orders = dict()     # {cid: (months, gb, price), ...}
config_targets = dict()     # {admin_cid: [sale_id, ...]}  سفارش‌هایی که منتظر کانفیگ‌اند

commands = {
    'start'             :   'شروع روبات',
    'help'              :   'نمایش منو دستورات',
}

# months -> name and {gb: price in toman}
plans = {
    1: {'name': 'یک ماهه', 'volumes': {20: 100000, 50: 150000, 100: 220000}},
    3: {'name': 'سه ماهه', 'volumes': {60: 270000, 150: 400000, 300: 600000}},
    6: {'name': 'شش ماهه', 'volumes': {120: 500000, 300: 750000, 600: 1100000}},
}

welcome_text = 'به ربات AK-VPN خوش آمدید 👋\nیکی از گزینه‌ها را انتخاب کنید:'

lower_limit = 2
upper_limit = 10
max_score = 5

spam_data = dict()    # {cid: {'last_message':timestamp, 'score':int}, ...}
spam_users = list()   # [cid, ...]

def is_spam(cid):
    global spam_data, spam_users
    if cid in admins:
        return False
    if cid in spam_users:
        return True
    spam_data.setdefault(cid, {'last_message': 0, 'score': 0})
    if time.time() - spam_data[cid]['last_message'] < lower_limit:
        spam_data[cid]['last_message'] = time.time()
        spam_data[cid]['score'] += 1
    elif time.time() - spam_data[cid]['last_message'] > upper_limit:
        spam_data[cid]['last_message'] = time.time()
        spam_data[cid]['score'] = max(0, spam_data[cid]['score']-1)
    if spam_data[cid]['score'] > max_score:
        send_message(cid, 'لطفاً پیام‌های پشت سر هم ارسال نکنید')
        spam_users.append(cid)
        return True
    return False

def listener(messages):
    """
    When new messages arrive TeleBot will call this function.
    """
    for m in messages:
        if m.content_type == 'text':
            print(f'{m.chat.first_name} [{m.chat.id}]: {m.text}')
        elif m.content_type == 'document':
            print(f'{m.chat.first_name} [{m.chat.id}]: New document recived')
        elif m.content_type == 'photo':
            print(f'{m.chat.first_name} [{m.chat.id}]: New photo recived')


bot.set_update_listener(listener) 


def send_message(*args, **kwargs):
    try:
        return antiflood(bot.send_message, *args, **kwargs)
    except telebot.apihelper.ApiTelegramException:
        print(f'bot was blocked by the user')
    except Exception as e:
        logging.exception('message')
        logging.error('message', exc_info=True)
        raise


def get_price(months, gb):
    return plans.get(months, {}).get('volumes', {}).get(gb)

def gen_plan_text(months, gb):
    name = plans.get(months, {}).get('name', f'{months} ماهه')
    return f'{name} - {gb} گیگ'

def gen_main_menu_markup():
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(InlineKeyboardButton('👤 حساب کاربری', callback_data='account'),
               InlineKeyboardButton('📦 محصولات', callback_data='products'))
    return markup

def gen_durations_markup():
    markup = InlineKeyboardMarkup(row_width=1)
    for months, plan in plans.items():
        markup.add(InlineKeyboardButton(f'⏳ {plan["name"]}', callback_data=f'dur_{months}'))
    markup.add(InlineKeyboardButton('🔙 برگشت', callback_data='back'))
    return markup

def gen_volumes_markup(months):
    markup = InlineKeyboardMarkup(row_width=1)
    for gb, price in plans[months]['volumes'].items():
        markup.add(InlineKeyboardButton(f'📶 {gb} گیگ - {price:,} تومان', callback_data=f'vol_{months}_{gb}'))
    markup.add(InlineKeyboardButton('🔙 برگشت به مدت‌ها', callback_data='products'))
    return markup

def safe_edit_text(cid, mid, text, markup):
    try:
        bot.edit_message_text(text, cid, mid, reply_markup=markup)
    except telebot.apihelper.ApiTelegramException as e:
        if 'message is not modified' not in str(e):
            print(repr(e))


@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    call_id = call.id
    cid = call.message.chat.id
    mid = call.message.message_id
    data = call.data
    print(f'call id: {call_id}, cid: {cid}, mid: {mid}, data: {data}')
    if is_spam(call.from_user.id): return
    if data == 'products':
        bot.answer_callback_query(call_id)
        safe_edit_text(cid, mid, '⏳ مدت اشتراک را انتخاب کنید:', gen_durations_markup())
    elif data.startswith('dur_'):
        months = int(data.split('_')[1])
        if months not in plans:
            bot.answer_callback_query(call_id, 'گزینه نامعتبر')
            return
        bot.answer_callback_query(call_id)
        safe_edit_text(cid, mid, f'📶 حجم اشتراک {plans[months]["name"]} را انتخاب کنید:', gen_volumes_markup(months))
    elif data.startswith('vol_'):
        _, months, gb = data.split('_')
        months, gb = int(months), int(gb)
        price = get_price(months, gb)
        if price is None:
            bot.answer_callback_query(call_id, 'گزینه نامعتبر')
            return
        bot.answer_callback_query(call_id)
        text = (f'🧾 خلاصه سفارش\n'
                f'------------------\n'
                f'⏳ مدت: {plans[months]["name"]}\n'
                f'📶 حجم: {gb} گیگ\n'
                f'💰 قیمت: {price:,} تومان')
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton('💳 پرداخت', callback_data=f'pay_{months}_{gb}'))
        markup.add(InlineKeyboardButton('🔙 برگشت به حجم‌ها', callback_data=f'dur_{months}'))
        safe_edit_text(cid, mid, text, markup)
    elif data.startswith('pay_'):
        _, months, gb = data.split('_')
        months, gb = int(months), int(gb)
        price = get_price(months, gb)
        if price is None:
            bot.answer_callback_query(call_id, 'گزینه نامعتبر')
            return
        bot.answer_callback_query(call_id)
        pending_orders[cid] = (months, gb, price)
        user_steps[cid] = 'WAIT_RECEIPT'
        send_message(cid,
                     f'💳 برای خرید اشتراک <b>{plans[months]["name"]}</b> - <b>{gb}</b> گیگ، '
                     f'مبلغ <b>{price:,}</b> تومان را به حساب زیر واریز کنید:\n\n'
                     f'🏦 بانک: {BANK_NAME}\n'
                     f'🔢 شماره حساب/کارت:\n<code>{CARD_NUMBER}</code>\n'
                     f'👤 به نام: {CARD_OWNER}\n\n'
                     f'📸 بعد از واریز، عکس رسید را برای ما ارسال کنید.',
                     parse_mode='HTML')
    elif data == 'account':
        bot.answer_callback_query(call_id)
        user = call.from_user
        full_name = user.first_name + (' ' + user.last_name if user.last_name else '')
        username = f'@{user.username}' if user.username else 'ندارد'
        text = ('👤 حساب کاربری شما\n'
                '------------------\n'
                f'📛 نام: {full_name}\n'
                f'🆔 آیدی: {user.id}\n'
                f'🔗 یوزرنیم: {username}')
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton('🔙 برگشت', callback_data='back'))
        safe_edit_text(cid, mid, text, markup)
    elif data == 'back':
        bot.answer_callback_query(call_id)
        safe_edit_text(cid, mid, welcome_text, gen_main_menu_markup())
    elif data.startswith('approve_') or data.startswith('reject_'):
        admin = call.from_user
        if admin.id not in admins:
            bot.answer_callback_query(call_id, '⛔ شما اجازه این کار را ندارید', show_alert=True)
            return
        action, sale_id = data.split('_')
        sale_id = int(sale_id)
        sale = get_sale_info(sale_id)
        if sale is None:
            bot.answer_callback_query(call_id, 'سفارش پیدا نشد', show_alert=True)
            return
        plan_text = gen_plan_text(sale['MONTHS'], sale['VOLUME_GB'])
        if action == 'approve':
            if not update_sale_status(sale_id, 'approved', 'pending'):
                bot.answer_callback_query(call_id, 'این سفارش قبلاً بررسی شده', show_alert=True)
                return
            send_message(sale['CUSTOMER_CID'],
                         f'✅ پرداخت شما تایید شد.\n'
                         f'📦 اشتراک: {plan_text}\n'
                         f'به‌زودی کانفیگ شما ارسال می‌شود.')
            config_targets.setdefault(admin.id, []).append(sale_id)
            user_steps[admin.id] = 'WAIT_CONFIG'
            send_message(admin.id, f'📩 سفارش #{sale_id} ({plan_text}) تایید شد.\n'
                                   f'لطفاً کانفیگ را بفرستید (متن، فایل یا عکس).')
            status = f'✅ تایید شد توسط {admin.first_name}'
            bot.answer_callback_query(call_id, 'تایید شد')
        else:
            if not update_sale_status(sale_id, 'rejected', 'pending'):
                bot.answer_callback_query(call_id, 'این سفارش قبلاً بررسی شده', show_alert=True)
                return
            send_message(sale['CUSTOMER_CID'], '❌ رسید شما تایید نشد. در صورت اشتباه به پشتیبانی پیام بدهید.')
            status = f'❌ رد شد توسط {admin.first_name}'
            bot.answer_callback_query(call_id, 'رد شد')
        new_caption = (call.message.caption or '') + f'\n\n{status}'
        bot.edit_message_caption(new_caption, cid, mid, reply_markup=None)
    else:
        bot.answer_callback_query(call_id, 'دکمه نامعتبر')
        bot.edit_message_reply_markup(cid, mid, reply_markup=None)


# Handle '/start' and '/help'
@bot.message_handler(commands=['start'])
def send_welcome(message):
    cid = message.chat.id
    if is_spam(cid): return
    user_steps.pop(cid, None)
    pending_orders.pop(cid, None)
    send_message(cid, welcome_text, reply_markup=gen_main_menu_markup())

@bot.message_handler(commands=['help'])
def help_command(message):
    cid = message.chat.id
    if is_spam(cid): return
    text = 'منوی کمک\n'
    text += '-------------------\n'
    for command, desc in commands.items():
        text += f'/{command}: {desc}\n'
    send_message(cid, text)

@bot.message_handler(func= lambda message: user_steps.get(message.chat.id)=='WAIT_CONFIG', content_types=['text', 'document', 'photo'])
def config_handler(message):
    cid = message.chat.id
    queue = config_targets.get(cid, [])
    if not queue:
        user_steps.pop(cid, None)
        send_message(cid, 'سفارشی برای ارسال کانفیگ وجود ندارد')
        return
    sale_id = queue.pop(0)     
    sale = get_sale_info(sale_id)
    if sale is None:
        send_message(cid, f'❌ سفارش #{sale_id} پیدا نشد')
    else:
        plan_text = gen_plan_text(sale['MONTHS'], sale['VOLUME_GB'])
        try:
            bot.send_message(sale['CUSTOMER_CID'], f'📦 کانفیگ سفارش #{sale_id} ({plan_text}):')
            bot.copy_message(sale['CUSTOMER_CID'], cid, message.message_id)
            update_sale_status(sale_id, 'delivered', 'approved')
            send_message(cid, f'✅ کانفیگ سفارش #{sale_id} برای مشتری ارسال شد.')
        except telebot.apihelper.ApiTelegramException as e:
            send_message(cid, f'❌ ارسال سفارش #{sale_id} انجام نشد (شاید مشتری ربات را بلاک کرده): {e}')
    if queue:
        send_message(cid, f'📩 حالا کانفیگ سفارش #{queue[0]} را بفرستید.')
    else:
        user_steps.pop(cid, None)

@bot.message_handler(func= lambda message: user_steps.get(message.chat.id)=='WAIT_RECEIPT', content_types=['photo'])
def receipt_handler(message):
    cid = message.chat.id
    if is_spam(cid): return
    user = message.from_user
    order_info = pending_orders.pop(cid, None)
    user_steps.pop(cid, None)
    if order_info is None:
        send_message(cid, 'سفارشی پیدا نشد. لطفاً از منوی محصولات دوباره شروع کنید.', reply_markup=gen_main_menu_markup())
        return
    months, gb, price = order_info
    try:
        insert_customer_data(CID=cid, FIRST_NAME=user.first_name, LAST_NAME=user.last_name, USERNAME=user.username)
        sale_id = insert_sale_info(CUSTOMER_CID=cid, MONTHS=months, VOLUME_GB=gb, PRICE=price)
    except Exception as e:
        print(repr(e))
        pending_orders[cid] = order_info
        user_steps[cid] = 'WAIT_RECEIPT'
        send_message(cid, '⚠️ مشکلی در ثبت سفارش پیش آمد. لطفاً دوباره عکس رسید را ارسال کنید.')
        return
    full_name = user.first_name + (' ' + user.last_name if user.last_name else '')
    username = f'@{user.username}' if user.username else 'ندارد'
    caption = (f'🧾 رسید جدید - سفارش #{sale_id}\n'
               '------------------\n'
               f'📛 نام: {full_name}\n'
               f'🆔 آیدی: {cid}\n'
               f'🔗 یوزرنیم: {username}\n'
               f'⏳ مدت: {plans[months]["name"]}\n'
               f'📶 حجم: {gb} گیگ\n'
               f'💰 مبلغ: {price:,} تومان')
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton('✅ تایید', callback_data=f'approve_{sale_id}'),
               InlineKeyboardButton('❌ رد', callback_data=f'reject_{sale_id}'))
    try:
        bot.send_photo(admin_channel_cid, message.photo[-1].file_id, caption=caption, reply_markup=markup)
    except telebot.apihelper.ApiTelegramException as e:
        print(repr(e))
        update_sale_status(sale_id, 'canceled', 'pending')
        send_message(cid, '⚠️ مشکلی در ارسال رسید پیش آمد. لطفاً چند دقیقه بعد دوباره تلاش کنید.')
        return
    send_message(cid, '✅ رسید شما دریافت شد. بعد از بررسی، نتیجه به شما اطلاع داده می‌شه.')

@bot.message_handler(func= lambda message: user_steps.get(message.chat.id)=='WAIT_RECEIPT', content_types=['text'])
def receipt_wrong_handler(message):
    cid = message.chat.id
    if is_spam(cid): return
    send_message(cid, '📸 لطفاً عکس رسید واریزی را ارسال کنید.\nبرای انصراف /start را بزنید.')

@bot.message_handler(content_types=['document'])
def content_type_document_handler(message):
    cid = message.chat.id
    if is_spam(cid): return
    file_id = message.document.file_id
    file_name = os.path.basename(message.document.file_name or str(int(time.time())))
    file_info = bot.get_file(file_id)
    file_path = file_info.file_path
    content = bot.download_file(file_path)
    os.makedirs(os.path.join('Data', 'Documents', str(cid)), exist_ok=True)
    file_save_path = os.path.join('Data', 'Documents', str(cid), file_name)
    with open(file_save_path, 'wb') as f:
        f.write(content)
    send_message(cid, 'فایل شما دریافت شد')

@bot.message_handler(content_types=['photo'])
def content_type_photo_handler(message):
    cid = message.chat.id
    if is_spam(cid): return
    file_id = message.photo[-1].file_id
    file_info = bot.get_file(file_id)
    file_path = file_info.file_path
    file_name = str(time.time()).replace('.', '') + '.' + file_path.split('.')[-1]
    os.makedirs(os.path.join('Data', 'Photos', str(cid)), exist_ok=True)
    file_save_path = os.path.join('Data', 'Photos', str(cid), file_name)
    content = bot.download_file(file_path)
    with open(file_save_path, 'wb') as f:
        f.write(content)
    send_message(cid, 'عکس شما دریافت شد')


# default handler for every other text
@bot.message_handler(func=lambda message: True, content_types=['text'])
def command_default(m):
    if is_spam(m.chat.id): return
    # this is the standard reply to a normal message
    send_message(m.chat.id, 'منظورت رو متوجه نشدم "' + m.text + '"\nاز صفحه کمک‌ها کمک بگیرید', reply_to_message_id=m.message_id)


def main():
    bot.remove_webhook()
    for admin in admins:
        send_message(admin, 'bot started')
    bot.infinity_polling(skip_pending=True, timeout=30, long_polling_timeout=30)


if __name__ == "__main__":
    main()