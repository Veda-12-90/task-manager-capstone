import re

from playwright.sync_api import Page, expect


def task_item(page: Page, title: str):
    return page.locator(".task-item").filter(has_text=title)


def add_task(page: Page, title: str, deadline: str | None = None):
    page.fill("#task-title", title)
    if deadline:
        page.fill("#task-deadline", deadline)
    page.get_by_role("button", name="Add Task").click()


def open_edit(page: Page, title: str):
    task_item(page, title).get_by_role("button", name="Edit").click()


# ---- EPMCDMETST-79314: title validation ----

def test_create_task_with_valid_title(page):
    page.goto("/")
    add_task(page, "Learn Python")
    expect(task_item(page, "Learn Python")).to_be_visible()
    expect(page.locator("#task-title")).to_have_value("")
    expect(page.locator("#task-error")).to_be_hidden()


def test_title_of_exactly_100_characters_is_accepted(page):
    page.goto("/")
    add_task(page, "A" * 100)
    expect(task_item(page, "A" * 100)).to_be_visible()


def test_empty_title_is_blocked_by_the_form(page):
    page.goto("/")
    page.get_by_role("button", name="Add Task").click()
    assert page.eval_on_selector("#task-title", "el => el.validity.valueMissing")
    expect(page.locator(".task-item")).to_have_count(0)


def test_whitespace_title_is_rejected_by_the_server(page):
    page.goto("/")
    add_task(page, "     ")
    expect(page.locator("#task-error")).to_be_visible()
    expect(page.locator("#task-error")).to_have_text("Title is required.")
    expect(page.locator(".task-item")).to_have_count(0)


def test_title_over_100_characters_is_rejected_by_the_server(page):
    page.goto("/")
    # fill() honours maxlength and would truncate to 100 characters, so remove
    # the browser limit to make the 101-character title reach the server
    page.eval_on_selector("#task-title", "el => el.removeAttribute('maxlength')")
    add_task(page, "A" * 101)
    expect(page.locator("#task-error")).to_have_text(
        "Title must not exceed 100 characters."
    )
    expect(page.locator(".task-item")).to_have_count(0)


def test_title_input_stops_typing_at_100_characters(page):
    page.goto("/")
    page.locator("#task-title").press_sequentially("A" * 101)
    assert len(page.input_value("#task-title")) == 100


# ---- EPMCDMETST-79313: edit form ----

def test_edit_opens_prefilled_form_without_a_prompt(page, create_task):
    create_task("Buy milk", "2026-12-20")
    page.goto("/")
    open_edit(page, "Buy milk")
    expect(page.locator("#edit-form-container")).to_be_visible()
    expect(page.locator("#edit-task-title")).to_have_value("Buy milk")
    expect(page.locator("#edit-task-deadline")).to_have_value("2026-12-20")
    # the fixture also fails the test if any browser dialog appeared


def test_edit_title_and_save(page, create_task):
    create_task("Buy milk")
    page.goto("/")
    open_edit(page, "Buy milk")
    page.fill("#edit-task-title", "Buy oat milk")
    page.get_by_role("button", name="Save Changes").click()
    expect(page.locator("#edit-form-container")).to_be_hidden()
    expect(task_item(page, "Buy oat milk")).to_be_visible()
    expect(page.locator(".task-item")).to_have_count(1)


def test_edit_cancel_discards_changes(page, create_task):
    create_task("Buy milk")
    page.goto("/")
    open_edit(page, "Buy milk")
    page.fill("#edit-task-title", "Something else")
    page.get_by_role("button", name="Cancel").click()
    expect(page.locator("#edit-form-container")).to_be_hidden()
    expect(task_item(page, "Buy milk")).to_be_visible()
    expect(task_item(page, "Something else")).to_have_count(0)


def test_edit_with_empty_title_shows_error_and_keeps_task(page, create_task):
    create_task("Buy milk")
    page.goto("/")
    open_edit(page, "Buy milk")
    page.fill("#edit-task-title", "")
    page.get_by_role("button", name="Save Changes").click()
    expect(page.locator("#edit-form-container")).to_be_visible()
    expect(page.locator("#edit-task-error")).to_have_text("Title is required.")
    expect(task_item(page, "Buy milk")).to_be_visible()


def test_edit_with_title_over_100_characters_is_rejected(page, create_task):
    create_task("Buy milk")
    page.goto("/")
    open_edit(page, "Buy milk")
    # fill() honours maxlength and would truncate to 100 characters, so remove
    # the browser limit to make the 101-character title reach the server
    page.eval_on_selector("#edit-task-title", "el => el.removeAttribute('maxlength')")
    page.fill("#edit-task-title", "A" * 101)
    page.get_by_role("button", name="Save Changes").click()
    expect(page.locator("#edit-task-error")).to_have_text(
        "Title must not exceed 100 characters."
    )
    expect(task_item(page, "Buy milk")).to_be_visible()


def test_edit_error_is_cleared_when_form_is_reopened(page, create_task):
    create_task("Buy milk")
    page.goto("/")
    open_edit(page, "Buy milk")
    page.fill("#edit-task-title", "")
    page.get_by_role("button", name="Save Changes").click()
    expect(page.locator("#edit-task-error")).to_be_visible()
    page.get_by_role("button", name="Cancel").click()
    open_edit(page, "Buy milk")
    expect(page.locator("#edit-task-error")).to_be_hidden()


# ---- EPMCDMETST-79312: deadlines ----

def test_add_task_with_deadline(page):
    page.goto("/")
    add_task(page, "Pay bills", "2026-12-20")
    expect(task_item(page, "Pay bills").locator(".deadline-label")).to_have_text(
        "Deadline: 2026-12-20"
    )


def test_add_task_without_deadline_shows_no_label(page):
    page.goto("/")
    add_task(page, "Walk dog")
    expect(task_item(page, "Walk dog")).to_be_visible()
    expect(task_item(page, "Walk dog").locator(".deadline-label")).to_have_count(0)


def test_update_deadline_through_edit_form(page, create_task):
    create_task("Pay bills", "2026-12-20")
    page.goto("/")
    open_edit(page, "Pay bills")
    page.fill("#edit-task-deadline", "2026-12-31")
    page.get_by_role("button", name="Save Changes").click()
    expect(task_item(page, "Pay bills").locator(".deadline-label")).to_have_text(
        "Deadline: 2026-12-31"
    )


def test_clear_deadline_through_edit_form(page, create_task, base_url):
    task = create_task("Pay bills", "2026-12-20")
    page.goto("/")
    open_edit(page, "Pay bills")
    page.fill("#edit-task-deadline", "")
    page.get_by_role("button", name="Save Changes").click()
    expect(task_item(page, "Pay bills").locator(".deadline-label")).to_have_count(0)
    assert page.request.get(f"{base_url}/tasks/{task['id']}").json()["deadline"] is None


def test_editing_title_keeps_the_deadline(page, create_task):
    create_task("Pay bills", "2026-12-20")
    page.goto("/")
    open_edit(page, "Pay bills")
    page.fill("#edit-task-title", "Pay all bills")
    page.get_by_role("button", name="Save Changes").click()
    expect(task_item(page, "Pay all bills").locator(".deadline-label")).to_have_text(
        "Deadline: 2026-12-20"
    )


# ---- EPMCDMETST-79312: overdue indicators (browser date fixed at 2026-12-15) ----

def test_past_deadline_on_open_task_is_overdue(page, create_task):
    create_task("Late task", "2026-12-14")
    page.goto("/")
    label = task_item(page, "Late task").locator(".deadline-label")
    expect(label).to_have_text("Deadline: 2026-12-14 - OVERDUE")
    expect(label).to_have_class(re.compile(r"\boverdue-label\b"))


def test_deadline_today_or_future_is_not_overdue(page, create_task):
    create_task("Due today", "2026-12-15")
    create_task("Due later", "2026-12-16")
    page.goto("/")
    for title, text in [("Due today", "Deadline: 2026-12-15"),
                        ("Due later", "Deadline: 2026-12-16")]:
        label = task_item(page, title).locator(".deadline-label")
        expect(label).to_have_text(text)
        expect(label).not_to_have_class(re.compile(r"overdue-label"))


def test_completed_task_with_past_deadline_is_not_overdue(page, create_task):
    create_task("Done task", "2026-12-01", completed=True)
    page.goto("/")
    label = task_item(page, "Done task").locator(".deadline-label")
    expect(label).to_have_text("Deadline: 2026-12-01")
    expect(label).not_to_have_class(re.compile(r"overdue-label"))


def test_completing_an_overdue_task_removes_the_indicator(page, create_task):
    create_task("Late task", "2026-12-14")
    page.goto("/")
    label = task_item(page, "Late task").locator(".deadline-label")
    expect(label).to_have_class(re.compile(r"overdue-label"))
    task_item(page, "Late task").locator(".form-check-input").click()
    expect(label).not_to_have_class(re.compile(r"overdue-label"))


def test_clearing_deadline_removes_overdue_indicator(page, create_task):
    create_task("Late task", "2026-12-14")
    page.goto("/")
    open_edit(page, "Late task")
    page.fill("#edit-task-deadline", "")
    page.get_by_role("button", name="Save Changes").click()
    expect(task_item(page, "Late task").locator(".deadline-label")).to_have_count(0)
