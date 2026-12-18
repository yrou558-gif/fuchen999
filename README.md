# 府城發展大戰（台南桌遊）

前端：`templates/index.html`（純 HTML / CSS / JS）　後端：Flask（`app.py`、`game_logic.py`、`game_data.py`）

## 本機執行
```bash
pip install -r requirements.txt
python app.py        # 開啟 http://localhost:5000
```

## 部署到 GitHub
```bash
git init
git add .
git commit -m "init: tainan board game"
git branch -M main
git remote add origin https://github.com/<你的帳號>/<repo名稱>.git
git push -u origin main
```

## 部署到 Render
1. 登入 https://render.com → New → Web Service，連接上面的 GitHub repo
2. 若看到 `render.yaml`，選 Blueprint 即可自動設定；手動設定則填：
   - Build Command：`pip install -r requirements.txt`
   - Start Command：`gunicorn app:app --workers 1 --threads 4 --bind 0.0.0.0:$PORT`
3. 部署完成後開啟 Render 給你的網址

注意：遊戲存在伺服器記憶體中，所以必須只用 1 個 worker；Render 免費方案閒置後休眠或重啟時，進行中的遊戲會重置。
