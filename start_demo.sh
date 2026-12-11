#!/usr/bin/env bash
# Starts every MedAI demo service in the background. Logs go to ./logs/
ROOT="$(cd "$(dirname "$0")" && pwd)"
PY="$ROOT/.venv/Scripts/python.exe"
export PYTHONIOENCODING=utf-8
mkdir -p "$ROOT/logs"

up() { curl -s -m 2 -o /dev/null -f "http://127.0.0.1:$1/$2"; }

start_py() { # dir module port log
  up "$3" docs && { echo "$3 already up"; return; }
  (cd "$ROOT/$1" && nohup "$PY" -m uvicorn "$2" --port "$3" > "$ROOT/logs/$4" 2>&1 &)
  echo "started $1 on $3"
}

start_py ProWellChatDoc                         app:app      8010 chat.log
start_py LLMSMedicalnsightAPIWithJSONRefRanges  app:app      8001 insight.log
start_py Biological_Age_Prediction              main:app     8002 bio_xgb.log
start_py Biological_age                         Modelapi:app 8003 bio_v2.log

if ! up 9100 ""; then
  (cd "$ROOT/combined" && PORT=9100 nohup "$PY" gateway.py > "$ROOT/logs/gateway.log" 2>&1 &)
  echo "started gateway on 9100"
fi
if ! up 3100 health; then
  (cd "$ROOT/DocAva/apps/backend" && nohup node server.js > "$ROOT/logs/docava-backend.log" 2>&1 &)
  echo "started DocAva backend on 3100"
fi
if ! up 5173 ""; then
  (cd "$ROOT/DocAva/apps/frontend" && nohup npx vite --host --port 5173 --strictPort > "$ROOT/logs/docava-frontend.log" 2>&1 &)
  echo "started DocAva frontend on 5173"
fi

echo "Waiting for services..."
for i in $(seq 1 40); do
  ok=1; for p in 8010 8001 8002 8003; do up $p docs || ok=0; done
  up 9100 "" || ok=0; up 5173 "" || ok=0
  [ $ok = 1 ] && break; sleep 2
done
curl -s -m 15 http://127.0.0.1:9100/api/health; echo
echo "Demo:   http://localhost:9100"
echo "Avatar: http://127.0.0.1:5173"
