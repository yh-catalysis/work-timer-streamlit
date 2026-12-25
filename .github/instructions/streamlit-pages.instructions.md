---
description: "Use when creating or modifying Streamlit pages in pages/. Covers auth guard, session state, mobile layout, and DB interaction patterns."
applyTo: "pages/**/*.py"
---

# Streamlit Page Conventions

## Required Boilerplate (top of every page)

```python
from utils import work_logs
from utils.auth import require_user_id

user_id = require_user_id()
```

## Session State

| Key                 | Type            | Description                                 |
| ------------------- | --------------- | ------------------------------------------- |
| `active_log_id`     | `str` or `None` | ID of in-progress work_log record           |
| `timer_initialized` | `bool`          | Guards one-time DB check on timer page load |

Always check `if "key" not in st.session_state` before initializing.

## DB Interaction

- Query only through `utils/work_logs.py`, passing `user_id`. The secret key bypasses RLS,
  so a missing `user_id` filter exposes other users' records
- After any INSERT/UPDATE/DELETE that changes displayed state, call `st.rerun()`

## Mobile-First Layout

- Use `width='stretch'` on all buttons and inputs
- Prefer single-column layouts; avoid multi-column on small screens
- Global mobile CSS is already injected by `app.py` — do not re-inject

## Timer Page Specifics

- Disable the "End" button when `client` or `task_detail` is empty:
  ```python
  st.button("終了", disabled=not (client and task_detail))
  ```
- Update the live elapsed-time counter with `@st.fragment(run_every=1)`. Never loop the whole page with
  `time.sleep(1); st.rerun()`: the run never finishes, so widgets from the previous screen stay visible
