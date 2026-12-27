#!/usr/bin/env bash
# Mata instâncias antigas do polybar e inicia um por monitor conectado
DIR="$(cd "$(dirname "$0")" && pwd)"

# encerra polybars anteriores
pkill -u "$(id -u)" polybar 2>/dev/null
sleep 0.5

if type "xrandr" >/dev/null 2>&1; then
  for m in $(xrandr --query | grep " connected" | cut -d" " -f1); do
    MONITOR="$m" polybar --reload main -c "$DIR/config.ini" &
  done
else
  polybar --reload main -c "$DIR/config.ini" &
fi