# KenFilm

Единый HTML5-плеер для каталога фильмов MCU.

- `index.html` — каталог.
- `catalog.json` — 34 записи, ключ фильма — TMDB ID.
- `player.html` — HLS/MP4, аудиодорожки, готовые субтитры и дополнительное локальное распознавание речи.
- Сервер: `https://api.yuukadrop.me`.
- Плеер читает `/kenfilm/streams.json` с VPS. Локальный JSON из репозитория не используется.
- `tools/streams-admin.py` — проверка и атомарная публикация разрешённого каталога видео.

## Управление каталогом на VPS

```bash
python3 tools/streams-admin.py status
python3 tools/streams-admin.py validate /path/to/authorized-streams.json
python3 tools/streams-admin.py publish /path/to/authorized-streams.json --rights-confirmed
```

Команда publish заменяет весь каталог `/var/www/kenfilm/streams.json`; пустая замена запрещена по умолчанию. Сохраняйте имеющиеся записи при подготовке нового файла. Не публикуйте секретные токены и ссылки, для которых нет прав на показ.

Формат записи: объект с ключом TMDB ID, полями `url` (HTTPS), `type` (hls/mp4), необязательным массивом `subtitles` с полями `lang`, `label`, `url`.

## Текущие ограничения

Публичный тестовый зал удалён. HTTPS API настроен; интеграция получения видео из Lampac не реализована. Наличие разрешённых прямых потоков для фильмов не подтверждено. Плеер показывает сообщение о недоступности вместо подстановки постороннего видео.
