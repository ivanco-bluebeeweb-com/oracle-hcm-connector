# Oracle HCM Connector — что видит и чем управляет пользователь после подключения

## 1. Целевой пользователь
HR Operations менеджер в enterprise-компании, использующей Oracle Fusion HCM Cloud как
основную систему записи сотрудников, компенсаций и организационной структуры.

## 2. Момент истины после подключения
Сразу после `connect_oracle_hcm` — сводка по организации: сколько активных сотрудников,
сколько транзакций (переводы, изменения зарплаты) ожидает утверждения.

## 3. Что пользователь видит
- Сотрудников с полным профилем (job, compensation, assignment) — `list_workers`,
  `get_worker`.
- Организационную структуру и позиции (positions) — `list_organizations`,
  `list_positions`.
- Транзакции, ожидающие согласования (worker transactions) — `list_pending_approvals`.
- Открытые вакансии и кандидатов (Oracle Recruiting Cloud) — `list_job_requisitions`,
  `list_candidates`.
- Записи об отсутствии (absence records) — `list_absence_records`.
- Compensation-записи (зарплатные диапазоны, бонусы) — `get_compensation`.

## 4. Чем пользователь может управлять
- Инициировать транзакцию по сотруднику (перевод, изменение зарплаты, увольнение) —
  `initiate_worker_transaction`.
- Утверждать/отклонять транзакцию в очереди согласования —
  `approve_worker_transaction`, `reject_worker_transaction`.
- Создавать/обновлять вакансию, продвигать кандидата — `create_job_requisition`,
  `move_candidate_stage`.
- Утверждать запрос на отсутствие — `approve_absence_request`.
- Обновлять данные позиции (position management) — `update_position`.

## 5. "Вау"-момент для демо потенциальному клиенту
"Смотри — говорю Webbee: 'какие транзакции по зарплате ждут моего утверждения?'. Она
находит через `list_pending_approvals`, а я прошу утвердить одну — `approve_worker_
transaction` делает это без захода в Oracle HCM worklist."

## 6. Что делает это "заточенным под него"
`list_positions`/`list_organizations` отражают РЕАЛЬНУЮ иерархию именно этой компании
(её отделы, её позиции) — Webbee работает с уже настроенной структурой, не абстракцией.
