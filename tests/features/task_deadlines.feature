@EPMCDMETST-79312
Feature: Task deadlines, clearing deadlines and overdue indicators
  As a user of the Task Manager
  I want to give tasks an optional deadline, remove it later, and see overdue tasks
  So that I can tell which tasks need attention

  Background:
    Given the Task Manager API is running with an empty task list

  # ---------- Positive scenarios: API ----------

  @positive @api
  Scenario: Create a task with a deadline
    When I create a task with the title "Pay bills" and the deadline "2026-12-20"
    Then the response status is 201
    And the response task deadline is "2026-12-20"

  @positive @api
  Scenario: Create a task without a deadline
    When I create a task with the title "Walk dog" and no deadline
    Then the response status is 201
    And the response task deadline is null

  @positive @api
  Scenario: An empty deadline value on create means no deadline
    When I create a task with the title "Walk dog" and the deadline ""
    Then the response status is 201
    And the response task deadline is null

  @positive @api
  Scenario: Update the deadline of an existing task
    Given a task exists with the title "Pay bills" and the deadline "2026-12-20"
    When I update that task with the deadline "2026-12-31"
    Then the response status is 200
    And the response task deadline is "2026-12-31"

  @positive @api
  Scenario: Clear a deadline by sending null
    Given a task exists with the title "Pay bills" and the deadline "2026-12-20"
    When I update that task with the deadline null
    Then the response status is 200
    And the response task deadline is null
    And fetching the task again shows a null deadline

  @positive @api
  Scenario: An update that omits the deadline preserves it
    Given a task exists with the title "Pay bills" and the deadline "2026-12-20"
    When I update that task with only completed set to true
    Then the response status is 200
    And the response task deadline is "2026-12-20"

  @positive @api
  Scenario: Updating only the title preserves the deadline
    Given a task exists with the title "Pay bills" and the deadline "2026-12-20"
    When I update that task with the title "Pay all bills"
    Then the response status is 200
    And the response task deadline is "2026-12-20"

  # ---------- Positive scenarios: UI ----------

  @positive @ui
  Scenario: The new task form has an optional deadline date picker
    Given I am on the Task Manager page
    Then I see a "Deadline (Optional)" date field in the new task form

  @positive @ui
  Scenario: Add a task with a deadline from the UI
    Given I am on the Task Manager page
    When I enter the title "Pay bills" and the deadline "2026-12-20"
    And I click "Add Task"
    Then the task "Pay bills" shows the deadline "2026-12-20"

  @positive @ui
  Scenario: Clear a deadline from the edit form
    Given I am on the Task Manager page
    And a task exists with the title "Pay bills" and the deadline "2026-12-20"
    When I click "Edit" on the task "Pay bills"
    And I empty the edit deadline field
    And I click "Save Changes"
    Then the task "Pay bills" shows no deadline

  @positive @ui @overdue
  Scenario: A past deadline on an open task is flagged as overdue
    Given today is "2026-12-15"
    And a task exists with the title "Late task" and the deadline "2026-12-14"
    When I open the Task Manager page
    Then the task "Late task" shows "Deadline: 2026-12-14 - OVERDUE"
    And the deadline label is highlighted as overdue

  @positive @ui @overdue
  Scenario Outline: Tasks that are not overdue have no overdue indicator
    Given today is "2026-12-15"
    And a task exists with the title "Some task" and the deadline "<deadline>"
    When I open the Task Manager page
    Then the task "Some task" shows "Deadline: <deadline>"
    And the task "Some task" has no overdue indicator

    # 2026-12-15 is due today (not overdue); 2026-12-16 is in the future
    Examples:
      | deadline   |
      | 2026-12-15 |
      | 2026-12-16 |

  @positive @ui @overdue
  Scenario: A completed task with a past deadline is not flagged as overdue
    Given today is "2026-12-15"
    And a task exists with the title "Done task" and the deadline "2026-12-01"
    And the task "Done task" is marked as completed
    When I open the Task Manager page
    Then the task "Done task" has no overdue indicator

  @positive @ui @overdue
  Scenario: Clearing the deadline removes the overdue indicator
    Given today is "2026-12-15"
    And a task exists with the title "Late task" and the deadline "2026-12-14"
    When I clear the deadline of the task "Late task" using the edit form
    Then the task "Late task" shows no deadline
    And the task "Late task" has no overdue indicator

  @positive @ui @overdue
  Scenario: A task without a deadline never shows an overdue indicator
    Given a task exists with the title "Open ended" and no deadline
    When I open the Task Manager page
    Then the task "Open ended" has no overdue indicator

  # ---------- Negative scenarios ----------

  @negative @api
  Scenario Outline: An invalid deadline format is rejected on create
    When I create a task with the title "Bad date" and the deadline "<deadline>"
    Then the response status is 400
    And no task is stored

    Examples:
      | deadline   |
      | 20-12-2026 |
      | 2026/12/20 |
      | tomorrow   |
      | 2026-13-01 |
      | 2026-02-30 |

  @negative @api
  Scenario: An invalid deadline format is rejected on update and the task is unchanged
    Given a task exists with the title "Pay bills" and the deadline "2026-12-20"
    When I update that task with the deadline "not-a-date"
    Then the response status is 400
    And fetching the task again shows the deadline "2026-12-20"

  @negative @api
  Scenario: A deadline update is not applied when the title is invalid
    Given a task exists with the title "Pay bills" and the deadline "2026-12-20"
    When I update that task with a title of 101 characters and the deadline "2026-12-31"
    Then the response status is 400
    And fetching the task again shows the deadline "2026-12-20"
    And fetching the task again shows the title "Pay bills"

  @negative @api
  Scenario: Updating the deadline of a task that does not exist returns 404
    When I update the task with id 99999 with the deadline "2026-12-31"
    Then the response status is 404

  @negative @ui
  Scenario: The UI does not mark a future deadline as overdue after a failed save
    Given I am on the Task Manager page
    And a task exists with the title "Pay bills" and the deadline "2099-01-01"
    When I click "Edit" on the task "Pay bills"
    And I clear the edit title
    And I click "Save Changes"
    Then an error message is shown in the edit form
    And the task "Pay bills" shows the deadline "2099-01-01"
    And the task "Pay bills" has no overdue indicator
