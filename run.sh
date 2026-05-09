#!/bin/bash
# Script para ejecutar Music Downloader

cd "$(dirname "$0")"
source venv/bin/activate
python main.py
