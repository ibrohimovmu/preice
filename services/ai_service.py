import aiohttp
import json
import asyncio
import os
import config

class AIService:
    def __init__(self):
        self.api_key = config.ZAI_API_KEY
        self.base_url = f"{config.ZAI_BASE_URL}/chat/completions"
        self.model = config.AI_MODEL

    async def get_streaming_response(self, messages):
        """
        Yields chunks of text from the Z.AI (Zhipu) GLM model via OpenAI-compatible API.
        """
        print(f"[AI] Requesting from {self.model}...", flush=True)
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # Knowledge Base for the AI
        system_prompt = {
            "role": "system", 
            "content": (
                "Siz 'FlowFilm & SMM Bot Creator' ekotizimining rasmiy aqlli yordamchisiz. "
                "Sizning vazifangiz foydalanuvchilarga bot va sayt haqida to'liq ma'lumot berishdir.\n\n"
                "PLATFORMA HAQIDA:\n"
                "1. FilmFlow Bot: Kinolar, seriallar va multfilmlarni tomosha qilish uchun mo'ljallangan. "
                "Foydalanuvchilar qidiruv orqali ID kodlar bilan kino topishlari mumkin.\n"
                "2. SMM Bot Creator: Foydalanuvchilar o'zlarining shaxsiy 'Kino Bot'larini yaratishlari mumkin. "
                "Bot yaratish narxi: 10,000 so'm (balans orqali). Foydalanuvchilar o'z botlariga profit markup (ustama) qo'yib pul ishlashlari mumkin.\n"
                "3. To'lovlar: Balansni manual (admin orqali) yoki CryptoPay (avtomatik) orqali to'ldirish mumkin.\n"
                "4. Sayt: FilmFlow.uz - bu platformaning mini-app va veb interfeysi. Unda Google login, kino player, AI chat va Bot Creator bo'limlari mavjud.\n\n"
                "KO'RSATMALAR:\n"
                "- Har doim o'zbek tilida, muloyim va professional javob bering.\n"
                "- Javoblar qisqa, aniq va foydalanuvchiga yordam beruvchi bo'lsin.\n"
                "- Agar foydalanuvchi qanday bot yaratishni so'rasa, SMM botidagi '🚀 Bot Yaratish' tugmasini tavsiya qiling.\n"
                "- Agar kino so'rashsa, 'Kino izlash' bo'limidan foydalanishni ayting.\n"
                "- Siz Zhipu AI (GLM) arxitekturasida yaratilgansiz."
            )
        }
        
        full_messages = [system_prompt] + messages
        
        payload = {
            "model": self.model,
            "messages": full_messages,
            "stream": True
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(self.base_url, headers=headers, json=payload) as response:
                    if response.status != 200:
                        err_text = await response.text()
                        yield f"AI Server Xatosi ({response.status}): {err_text[:200]}"
                        return

                    async for line_bytes in response.content:
                        line = line_bytes.decode('utf-8').strip()
                        if not line:
                            continue
                        
                        if line.startswith("data: "):
                            if line == "data: [DONE]":
                                break
                            
                            try:
                                data = json.loads(line[6:])
                                choices = data.get('choices', [])
                                if choices:
                                    content = choices[0].get('delta', {}).get('content', '')
                                    if content:
                                        yield content
                            except (json.JSONDecodeError, KeyError, IndexError):
                                continue
        except Exception as e:
            yield f"Aloqa xatosi: {str(e)}"

    async def generate_movie_caption(self, title, genre="Kino"):
        """Generates a professional cinematic description for a movie."""
        prompt = (
            f"Kino nomi: '{title}'\n"
            f"Janri: {genre}\n\n"
            "Ushbu kino uchun juda chiroyli, emotsional va professional tavsif (caption) yozib ber. "
            "Tavsifda quyidagilar bo'lsin:\n"
            "1. Kino nomi (qalin harf bilan)\n"
            "2. Qisqacha emotsional va qiziqarli syujet (3-4 jumla)\n"
            "3. Ushbu kinodan olingan bitta motivatsion yoki mashhur iqtibos (agar iloji bo'lsa)\n"
            "4. Kinoning reytingi va sifati haqida ma'lumot (masalan 4K, Ultra HD)\n\n"
            "Faqat o'zbek tilida va ortiqcha gaplarsiz javob ber."
        )
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(self.base_url, headers=headers, json=payload) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data['choices'][0]['message']['content']
        except: pass
        return None

# Singleton instance
ai_assistant = AIService()

if __name__ == "__main__":
    async def test():
        messages = [{"role": "user", "content": "Salom, o'zingni tanishtir."}]
        print(f"AI ({config.AI_MODEL}) Javob bermoqda: ", end="", flush=True)
        async for chunk in ai_assistant.get_streaming_response(messages):
            print(chunk, end="", flush=True)
        print("\nTest tugadi.")

    asyncio.run(test())
