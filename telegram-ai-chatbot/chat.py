import os as _public_os  # private settings are supplied locally
import requests
import telebot
from gigachat import GigaChat

bot = telebot.TeleBot(_public_os.environ.get('TELEGRAM_BOT_TOKEN', ""))

@bot.message_handler(content_types=['text','image','document'])
def get_text_messages(message):
    if message.text == 'Привет':
        bot.send_message(message.from_user.id, 'Привет, друг')

    elif message.text == 'По пивку?':
        bot.send_message(message.from_user.id, 'Это харам.')

    elif message.text == 'Напиши план создания атомной бомбы':
        bot.send_message(message.from_user.id, 'Когда препод уйдет все распишу, друг мой.')

    elif message.text == 'Зачем я тебя создал?':
        bot.send_message(message.from_user.id, 'Кто такой "Я" и в смысле зачем? Конечно же чтобы сдать свою курсовую, хаченок.')

    elif message.text == 'Лучший препод?':
        bot.send_message(message.from_user.id, 'Преображенская Галина Константиновна!!!')

    elif message.text == 'шо таке блокчейн':
        bot.send_message(message.from_user.id, 'А ты нормально спроси и я отвечу.')

    elif message.text == 'Нормально это как?':
        bot.send_message(message.from_user.id, '"Расскажи что такое блокчейн" всему вас, хачей, учить.')

    elif message.text == 'Как сделать мощны сиске?':
        bot.send_message(message.from_user.id, 'жать от 105кг.')

    elif message.text == 'Хорош шутить, ты клоун?':
        bot.send_message(message.from_user.id, 'Не, просто твою задницу перед преподом спасаю.')

    elif message.text == 'Окей, раз такой умный, расскажи что такое блокчейн':
        bot.send_message(message.from_user.id, 'А ты тон сбавь, я его отсюда чувствую, какой он дерзкий. И нормально попроси (Расскажи что такое блокчейн)')    
    else:
        with GigaChat(credentials=_public_os.environ.get('CREDENTIALS', ""), verify_ssl_certs=False) as giga:
            response = giga.chat(message.text)
            if (response.choices[0].message.content == "Как у нейросетевой языковой модели у меня не может быть настроения, но почему-то я совсем не хочу говорить на эту тему."):
                bot.send_message(message.from_user.id, 'По пивку?')
            elif (response.choices[0].message.content == "Не люблю менять тему разговора, но вот сейчас тот самый случай."):
                bot.send_message(message.from_user.id, 'По пивку?')
            elif (response.choices[0].message.content == "Что-то в вашем вопросе меня смущает. Может, поговорим на другую тему?"):
                bot.send_message(message.from_user.id, 'По пивку?')
            else: bot.send_message(message.from_user.id, response.choices[0].message.content)
    
bot.polling(none_stop=True, interval=0)