```shell
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

docker compose up -d

fastapi dev recommend_api.py

fastapi dev chat/recommend_api_chat.py
pyaudioop.py
```

