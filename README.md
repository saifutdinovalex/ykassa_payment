<b>1. Создание платежа</b>

Endpoint: POST /api/create-payment

Пример запроса:

<code>
{
  "unique_token": "invoice_12345",
  "amount": 1000.50,
  "return_url": "https://example.com/success"
}
</code>

Ответ:
<code>
{
  "payment_id": 1,
  "confirmation_url": "https://yookassa.ru/confirmation/xxx",
  "yookassa_payment_id": "2a1e2b3c-4d5e-6f7g-8h9i-0j1k2l3m4n5o"
}
</code>

Поле confirmation_url необходимо для редиректа пользователя на страницу оплаты ЮKassa.

<b>2. Вебхук для уведомлений ЮKassa</b>

Endpoint: POST /api/webhook/yookassa

Этот эндпоинт должен быть настроен в личном кабинете ЮKassa. ЮKassa будет присылать сюда уведомления об изменении статуса платежа.

Проверка подписи:
Если в настройках задан YOOKASSA_WEBHOOK_SECRET, модуль автоматически проверит подпись вебхука. При несовпадении подписи уведомление будет проигнорировано.

<b>3. Дополнительные эндпоинты (опционально)</b>

Можно добавить эндпоинты для получения статуса платежа по unique_token или yookassa_payment_id.
