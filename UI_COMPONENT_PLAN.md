# Oracle HCM Connector — UI component plan

Источники: `Docs/session-notes/UI_COMPONENT_VOCABULARY.md`, `UI_INTERFACE_STANDARD.md`,
`concepts/panels.md`. Основано на функционале `oracle-hcm-connector`.

## 1. Компоненты

| Экран | Примитивы | Почему именно эти |
|---|---|---|
| Sidebar (left) | `ui.Column`(align="start") + `ui.Text`(tenant/pod) + `ui.Divider` + navigation `ui.ListItem`(Workers/Approvals/Absences/Positions) + `ui.Button`("App settings") | Без карточек по стандарту. |
| Worker List (center, `center_overlay=True`) | `ui.Stats`(Headcount/Open positions/Pending approvals) + `ui.Input`(param_name="query", placeholder="Найти сотрудника по имени...", on_submit=Call) + `ui.DataTable`(name, department, job, status Badge; sortable) | Поиск + табличный обзор Workforce Structures. |
| Worker Detail | Back-button + `ui.KeyValue`(permitted assignment/job/manager fields) + `ui.Timeline`(assignment history: hire→promotion→transfer) | `Timeline` отражает историю переводов/повышений работника. |
| Approvals Queue (BPM Worklist) | `ui.DataTable`(task type, subject, initiated_by, due date; sortable) + `ui.Row`(Button "Approve", "Reject", "Reassign") | Табличная очередь согласований BPM Worklist с явными действиями. |
| Absence Requests | `ui.DataTable`(worker, type, dates, status Badge; sortable) + `ui.Row`(Button "Approve", "Reject") | Управление заявками на отсутствие. |
| Position/Org Hierarchy | `ui.Tree`(positions/organizations hierarchy) | Иерархия позиций — точное соответствие Tree. |
| Payroll Flow Status (если включён Payroll) | `ui.DataTable`(flow name, status Badge, run date; sortable) | Табличный обзор статусов расчётных потоков. |
| Data Quality Audit | `ui.Alert`(variant="warn" по каждой найденной проблеме) + `ui.DataTable`(record, missing fields) | Флаги проблем качества данных. |
| App Settings | `ui.Accordion`([Connections+Disconnect, Tenant/OAuth Config]) | Централизованные настройки по стандарту. |

## 2. User flow (валидно по panel lifecycle)

1. **SESSION INIT** → `__panel__oraclehcm_sidebar` рендерит tenant + разделы,
   `auto_action` открывает Worker List.
2. Worker List: `Input`(query) → `on_submit` вызывает `search_workers` →
   `refresh_panels` перерисовывает `DataTable`.
3. Клик по строке → `ui.Call(worker_id=...)` → Worker Detail на том же center
   handler — `KeyValue` + `Timeline` истории назначений.
4. Approvals Queue: клик "Approve"/"Reject" на строке → `ui.Dialog` с
   опциональным комментарием (для reject — обязателен) → `ui.Call` →
   `refresh_panels` убирает обработанный item из очереди.
5. Absence Requests: аналогичный approve/reject flow.
6. Position Hierarchy: `Tree` разворачивается клиентски; клик на узле →
   Worker List отфильтрован по этой позиции/оргюниту.
7. Payroll Flow Status: read-only DataTable, обновляется по `refresh_panels`
   на интервале или вручную кнопкой "Обновить".
8. App Settings: доступен из sidebar в любой момент, единственное место
   с disconnect-действием.

## 3. Экраны/карточки (конкретно для этого приложения)

- **Screen: Sidebar** — `ListItem` секции: Workers, Approvals (с Badge
  количества pending), Absences, Positions.
- **Screen: Worker List** — Stats(3) + Input(search) + DataTable(4 колонки).
- **Screen: Worker Detail** — KeyValue(permitted fields) + Timeline
  (assignment history).
- **Screen: Approvals Queue** — DataTable + inline Row(Approve/Reject/Reassign).
- **Screen: Absence Requests** — DataTable + inline Row(Approve/Reject).
- **Screen: Position Hierarchy** — единый Tree на весь center.
- **Screen: Payroll Flow Status** — DataTable, read-only.
- **Screen: App Settings** — Accordion(2 секции).

Ограничение SDK, учтённое в плане: нет отдельного org-chart примитива —
иерархия закрывается `Tree`; нет drag-and-drop reassignment — только через
`Select`/`Dialog` на конкретной записи.
