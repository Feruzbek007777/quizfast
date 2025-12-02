# Telegram Bot — Quiz / Fast Words / Translate / Rating

## Quick Start
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install pytelegrambotapi deep-translator gTTS
python main.py
```

Token `config.py` ichida allaqachon qo'yilgan.

- /start — main menu
- Quiz — A2/B1/B2/C1/MIX, 3 inline options
- Fast Words — fuzzy ≥ 0.85, +1 score
- Translate — EN↔UZ, inline 🔊 voice & ⬅️ back
- Rating — Top-10 + your rank