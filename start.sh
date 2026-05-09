#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Cria .env se não existir
if [ ! -f .env ]; then
  cp .env.example .env
  echo "⚠  .env criado a partir do .env.example — configure sua ANTHROPIC_API_KEY"
fi

# Instala dependências se necessário
if [ ! -d backend/.venv ]; then
  echo "📦 Criando ambiente virtual..."
  python3 -m venv backend/.venv
fi

source backend/.venv/bin/activate
pip install -q -r backend/requirements.txt

echo ""
echo "🚀 Iniciando CarouselAI em http://localhost:8000"
echo "   Pressione Ctrl+C para parar"
echo ""

cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
