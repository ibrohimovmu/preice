---
description: [how to deploy the application]
---

# Botni Hostingga qo'shish (Deploy)

Botni 24/7 ishlashi uchun quyidagi variantlardan birini tanlashingiz mumkin:

## 1. PythonAnywhere (Tavsiya etiladi - Bepul/Arzon)
1. [PythonAnywhere](https://www.pythonanywhere.com/) saytida ro'yxatdan o'ting.
2. **Files** bo'limiga `main.py` va `movies_bot.db` fayllarini yuklang.
3. **Consoles** -> **Bash** konsolini oching.
4. Quyidagi buyruqlarni yozing:
   - `pip3 install aiogram --user`
   - `python3 main.py`

## 2. Heroku (Professional)
1. GitHub-da yangi repozitoriya yarating va fayllarni yuklang.
2. [Heroku](https://www.heroku.com/) saytiga kiring.
3. Yangi **App** yarating.
4. GitHub-ni ulang va **Deploy branch** tugmasini bosing.
5. **Resources** bo'limida `worker: python main.py` ni yoqing.

## 3. VPS (Ubuntu)
1. Serverga kiring: `ssh root@ip_manzili`
2. Python va kinolarni yuklang.
3. Botni fon rejimida yoqing:
   - `nohup python3 main.py &`

// turbo
To run the bot locally and ensure it's working:
```
python main.py
```
