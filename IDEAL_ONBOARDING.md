# Oracle HCM Connector — идеальный первый запуск

Источник: `ONBOARDING_FIRST_LAUNCH_STANDARD.md`. Целевой пользователь: HR Operations
менеджер enterprise-компании на Oracle Fusion HCM Cloud.

## 1. Credential type
Двойной режим авторизации: `auth_mode` = basic (username+password) ИЛИ bearer
(ready-issued OAuth token) — редкий явный выбор режима внутри одной формы.

## 2. Идеальный флоу
1. **Первое открытие** — `Empty` со ссылкой на получение tenant URL + явный выбор
   auth_mode ДО показа соответствующих полей (Basic vs Bearer) — форма должна
   динамически показывать только релевантные поля выбранному режиму, не все сразу.
2. **Basic путь** — base_url + username + password (interation user, не личный логин
   HR-специалиста — явно указать это различие).
3. **Bearer путь** — base_url + bearer_token (готовый токен, полученный отдельно через
   Oracle IDCS) — пояснить, откуда его взять.
4. **После успеха** — сводка по организации: активные сотрудники, транзакции на
   утверждении — сразу.
5. **Approval queue emphasis** — транзакции, ожидающие утверждения дольше среднего,
   должны визуально выделяться — это прямой bottleneck HR-процессов.
6. **Ошибка "tenant unreachable"** — Oracle Fusion tenant URL специфичен по формату
   (`*.fa.us2.oraclecloud.com` и подобные) — client-side подсказка при явно неверном
   формате.

## 3. Разница с реализацией сейчас
См. `UI_COMPONENT_PLAN.md` §0.
