#!/bin/sh
cd /app/DocAva/apps/backend && PORT=3100 node server.js &
cd /app/DocAva/apps/frontend && exec npx vite preview --host 0.0.0.0 --port 5173 --strictPort
