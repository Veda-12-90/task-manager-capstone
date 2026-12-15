@EPMCDMETST-79313
Feature: Edit a task using an edit form
  As a user of the Task Manager web UI
  I want to edit a task in an on-page edit form
  So that I can change its title and deadline without a browser prompt

  Background:
    Given I am on the Task Manager page
    And a task exists with the title "Buy milk" and the deadline "2026-12-20"

  # ---------- Positive scenarios ----------

  @positive
  Scenario: Clicking Edit opens the edit form pre-filled with the task values
    When I click "Edit" on the task "Buy milk"
    Then the edit form is visible
    And the edit title field contains "Buy milk"
    And the edit deadline field contains "2026-12-20"
    And no browser prompt dialog is shown

  @positive
  Scenario: Edit form for a task without a deadline shows an empty deadline field
    Given a task exists with the title "Walk dog" and no deadline
    When I click "Edit" on the task "Walk dog"
    Then the edit deadline field is empty

  @positive
  Scenario: Save a changed title
    Given I opened the edit form for the task "Buy milk"
    When I change the edit title to "Buy oat milk"
    And I click "Save Changes"
    Then the edit form is hidden
    And the task list shows "Buy oat milk"
    And the task list does not show "Buy milk"

  @positive
  Scenario: Save a changed deadline
    Given I opened the edit form for the task "Buy milk"
    When I change the edit deadline to "2026-12-31"
    And I click "Save Changes"
    Then the edit form is hidden
    And the task "Buy milk" shows the deadline "2026-12-31"

  @positive
  Scenario: Cancel discards the changes
    Given I opened the edit form for the task "Buy milk"
    When I change the edit title to "Something else"
    And I click "Cancel"
    Then the edit form is hidden
    And the task list shows "Buy milk"
    And the task list does not show "Something else"

  @positive
  Scenario: Editing the title does not change the completed status
    Given the task "Buy milk" is marked as completed
    And I opened the edit form for the task "Buy milk"
    When I change the edit title to "Buy oat milk"
    And I click "Save Changes"
    Then the task "Buy oat milk" is still marked as completed

  # ---------- Negative scenarios ----------

  @negative
  Scenario: Saving an empty title shows an error and keeps the form open
    Given I opened the edit form for the task "Buy milk"
    When I clear the edit title
    And I click "Save Changes"
    Then the edit form stays visible
    And an error message is shown in the edit form
    And the task list shows "Buy milk"

  @negative
  Scenario: Saving a whitespace-only title shows a server error and keeps the task unchanged
    Given I opened the edit form for the task "Buy milk"
    When I change the edit title to "     "
    And I click "Save Changes"
    Then the edit form stays visible
    And an error message is shown in the edit form
    And the stored title of the task is still "Buy milk"

  @negative
  Scenario: The edit title field limits input to 100 characters
    Given I opened the edit form for the task "Buy milk"
    When I type 101 characters into the edit title field
    Then the edit title field contains only 100 characters

  @negative
  Scenario: A title over 100 characters sent to the API is rejected on update
    Given a task exists with the title "Buy milk"
    When I update that task through the API with a title of 101 characters
    Then the response status is 400
    And the stored title of the task is still "Buy milk"

  @negative
  Scenario: Updating a task that does not exist returns 404
    When I update the task with id 99999 through the API with the title "Ghost"
    Then the response status is 404

  @negative
  Scenario: An old error message is cleared when the edit form is reopened
    Given I opened the edit form for the task "Buy milk"
    And I clear the edit title
    And I click "Save Changes"
    And an error message is shown in the edit form
    When I click "Cancel"
    And I click "Edit" on the task "Buy milk"
    Then no error message is shown in the edit form
